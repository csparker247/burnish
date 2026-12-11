/*
 * Burnish - CD/DVD/Blu-ray burning software
 * Copyright (C) 2026 The Burnish contributors
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program. If not, see <https://www.gnu.org/licenses/>.
 */

// Disc back-end prototype: drives libburn and libisofs in-process.
// Usage:
//   burn_probe list
//   burn_probe info   <drive>
//   burn_probe write  <drive> <dir> [--simulate] [--cancel-at=<percent>] [--profile=<0|1|2>]
//   burn_probe blank  <drive>
//   burn_probe import <image file>
// <drive> is a libburn address such as /dev/sr0 or stdio:/path/to/file.

// libisofs.h uses uint32_t without including <stdint.h> itself.
#include <cstdint>
#include <libburn/libburn.h>
#include <libisofs/libisofs.h>

#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <string>
#include <string_view>
#include <thread>

// In C++, libburn.h declares everything inside namespace burn.
using namespace burn;

namespace {

using namespace std::chrono_literals;

const char* disc_status_name(burn_disc_status status)
{
    switch (status) {
    case BURN_DISC_UNREADY: return "unready";
    case BURN_DISC_BLANK: return "blank";
    case BURN_DISC_EMPTY: return "empty (no media)";
    case BURN_DISC_APPENDABLE: return "appendable";
    case BURN_DISC_FULL: return "full";
    case BURN_DISC_UNGRABBED: return "ungrabbed";
    case BURN_DISC_UNSUITABLE: return "unsuitable";
    }
    return "unknown";
}

const char* drive_role_name(int role)
{
    switch (role) {
    case 0: return "no drive";
    case 1: return "real MMC drive";
    case 2: return "stdio file, random access";
    case 3: return "stdio file, sequential write-only";
    case 4: return "stdio file, read-only";
    case 5: return "stdio file, write-only random access";
    }
    return "unknown";
}

// Prints and clears libburn's message queue, so errors show their numeric
// codes as well as their text.
void drain_messages()
{
    int code = 0;
    int os_errno = 0;
    char text[BURN_MSGS_MESSAGE_LEN];
    char severity[80];
    while (burn_msgs_obtain(const_cast<char*>("ALL"), &code, text, &os_errno, severity) == 1)
        std::printf("  [libburn %s 0x%x errno=%d] %s\n", severity, code, os_errno, text);
}

// Owns a grabbed drive and releases it on scope exit.
class GrabbedDrive {
public:
    explicit GrabbedDrive(const std::string& address)
    {
        std::string adr = address;
        if (burn_drive_scan_and_grab(&info_, adr.data(), 1) == 1)
            drive_ = info_[0].drive;
        drain_messages();
    }
    ~GrabbedDrive()
    {
        if (drive_ != nullptr)
            burn_drive_release(drive_, 0);
        if (info_ != nullptr)
            burn_drive_info_free(info_);
    }
    GrabbedDrive(const GrabbedDrive&) = delete;
    GrabbedDrive& operator=(const GrabbedDrive&) = delete;

    burn_drive* get() const { return drive_; }
    const burn_drive_info& info() const { return info_[0]; }

private:
    burn_drive_info* info_ = nullptr;
    burn_drive* drive_ = nullptr;
};

void wait_until_idle(burn_drive* drive, int cancel_at_percent, burn::burn_source* fifo = nullptr)
{
    while (burn_drive_get_status(drive, nullptr) == BURN_DRIVE_SPAWNING)
        std::this_thread::sleep_for(10ms);

    burn_progress progress{};
    bool cancelled = false;
    int last_percent = -1;
    while (burn_drive_get_status(drive, &progress) != BURN_DRIVE_IDLE) {
        if (progress.sectors > 0) {
            const int percent = static_cast<int>(100LL * progress.sector / progress.sectors);
            if (percent / 10 != last_percent / 10) {
                int fifo_size = 0;
                int fifo_free = 0;
                char* fifo_state = nullptr;
                if (fifo != nullptr)
                    burn_fifo_inquire_status(fifo, &fifo_size, &fifo_free, &fifo_state);
                const int fifo_fill = fifo_size == 0 ? 0 : 100 - 100 * fifo_free / fifo_size;
                std::printf("  progress: %3d%%  sector %d of %d  drive buffer %u of %u free  "
                            "fifo %d%% full\n",
                            percent, progress.sector, progress.sectors,
                            progress.buffer_available, progress.buffer_capacity, fifo_fill);
                last_percent = percent;
            }
            if (!cancelled && cancel_at_percent >= 0 && percent >= cancel_at_percent) {
                std::printf("  cancelling at %d%%\n", percent);
                burn_drive_cancel(drive);
                cancelled = true;
            }
        }
        std::this_thread::sleep_for(20ms);
    }
}

int cmd_list()
{
    burn_drive_info* drives = nullptr;
    unsigned int count = 0;
    int scan = 0;
    while ((scan = burn_drive_scan(&drives, &count)) == 0)
        std::this_thread::sleep_for(10ms);
    if (scan < 0) {
        drain_messages();
        std::printf("drive scan failed\n");
        return 1;
    }
    std::printf("%u drive(s) found\n", count);
    for (unsigned int i = 0; i < count; ++i) {
        char adr[BURN_DRIVE_ADR_LEN];
        burn_drive_get_adr(&drives[i], adr);
        std::printf("  %s  %s %s %s\n", adr, drives[i].vendor, drives[i].product,
                    drives[i].revision);
    }
    burn_drive_info_free(drives);
    drain_messages();
    return 0;
}

int cmd_info(const std::string& address)
{
    GrabbedDrive drive(address);
    if (drive.get() == nullptr) {
        std::printf("could not grab %s\n", address.c_str());
        return 1;
    }
    burn_drive* d = drive.get();
    std::printf("drive:     %s %s %s\n", drive.info().vendor, drive.info().product,
                drive.info().revision);
    std::printf("role:      %s\n", drive_role_name(burn_drive_get_drive_role(d)));

    int profile = 0;
    char profile_name[80] = "";
    burn_disc_get_profile(d, &profile, profile_name);
    std::printf("profile:   0x%04x %s\n", profile, profile_name);
    std::printf("status:    %s\n", disc_status_name(burn_disc_get_status(d)));
    std::printf("erasable:  %s\n", burn_disc_erasable(d) ? "yes" : "no");
    std::printf("free:      %lld bytes\n",
                static_cast<long long>(burn_disc_available_space(d, nullptr)));
    std::printf("max write: %d kB/s\n", burn_drive_get_write_speed(d));

    burn_multi_caps* caps = nullptr;
    if (burn_disc_get_multi_caps(d, BURN_WRITE_NONE, &caps, 0) > 0 && caps != nullptr) {
        std::printf("multisession: %s, simulate: %s, write types: %s%s%s\n",
                    caps->multi_session ? "yes" : "no", caps->might_simulate ? "yes" : "no",
                    caps->might_do_tao ? "TAO " : "", caps->might_do_sao ? "SAO " : "",
                    caps->might_do_raw ? "RAW" : "");
    }
    if (caps != nullptr)
        burn_disc_free_multi_caps(&caps);
    drain_messages();
    return 0;
}

struct IsoImageDeleter {
    void operator()(IsoImage* image) const { iso_image_unref(image); }
};
struct IsoWriteOptsDeleter {
    void operator()(IsoWriteOpts* opts) const { iso_write_opts_free(opts); }
};

// Builds an ISO9660 + Rock Ridge + Joliet tree from `dir` and returns it as a
// libburn data source. libisofs produces the image on demand, so nothing is
// staged on disk. Profile 1 keeps file modes; profile 2 resets them.
burn::burn_source* make_iso_source(const std::string& dir, int profile)
{
    IsoImage* raw_image = nullptr;
    if (iso_image_new("BURNISH_PROBE", &raw_image) < 0)
        return nullptr;
    std::unique_ptr<IsoImage, IsoImageDeleter> image(raw_image);
    iso_tree_set_follow_symlinks(image.get(), 0);
    if (iso_tree_add_dir_rec(image.get(), iso_image_get_root(image.get()), dir.c_str()) < 0)
        return nullptr;

    IsoWriteOpts* raw_opts = nullptr;
    if (iso_write_opts_new(&raw_opts, profile) < 0)
        return nullptr;
    std::unique_ptr<IsoWriteOpts, IsoWriteOptsDeleter> opts(raw_opts);
    iso_write_opts_set_iso_level(opts.get(), 3);
    iso_write_opts_set_rockridge(opts.get(), 1);
    iso_write_opts_set_joliet(opts.get(), 1);

    // libisofs declares its own global struct burn_source with libburn's layout;
    // in C++ the two are distinct types, so convert at this boundary.
    ::burn_source* source = nullptr;
    if (iso_image_create_burn_source(image.get(), opts.get(), &source) < 0)
        return nullptr;
    return reinterpret_cast<burn::burn_source*>(source);
}

int cmd_write(const std::string& address, const std::string& dir, bool simulate,
              int cancel_at_percent, int profile)
{
    GrabbedDrive drive(address);
    if (drive.get() == nullptr) {
        std::printf("could not grab %s\n", address.c_str());
        return 1;
    }
    burn::burn_source* iso = make_iso_source(dir, profile);
    if (iso == nullptr) {
        std::printf("could not build the ISO image from %s\n", dir.c_str());
        return 1;
    }
    // A FIFO decouples the image producer from the drive, as a real burn needs.
    burn::burn_source* fifo = burn_fifo_source_new(iso, 2048, 2048, 0);

    burn_disc* disc = burn_disc_create();
    burn_session* session = burn_session_create();
    burn_track* track = burn_track_create();
    burn_disc_add_session(disc, session, BURN_POS_END);
    burn_track_define_data(track, 0, 0, 1, BURN_MODE1);
    burn_track_set_source(track, fifo);
    burn_session_add_track(session, track, BURN_POS_END);

    burn_write_opts* opts = burn_write_opts_new(drive.get());
    burn_write_opts_set_perform_opc(opts, 0);
    burn_write_opts_set_underrun_proof(opts, 1);
    burn_write_opts_set_simulate(opts, simulate ? 1 : 0);
    char reasons[BURN_REASONS_LEN];
    const burn_write_types type = burn_write_opts_auto_write_type(opts, disc, reasons, 0);
    int result = 0;
    if (type == BURN_WRITE_NONE) {
        std::printf("no usable write type: %s\n", reasons);
        result = 1;
    } else {
        std::printf("write type: %s%s\n", type == BURN_WRITE_SAO ? "SAO" : "TAO",
                    simulate ? " (simulated)" : "");
        burn_drive_set_speed(drive.get(), 0, 0);
        const auto start = std::chrono::steady_clock::now();
        burn_disc_write(opts, disc);
        wait_until_idle(drive.get(), cancel_at_percent, fifo);
        const auto ms = std::chrono::duration_cast<std::chrono::milliseconds>(
            std::chrono::steady_clock::now() - start);
        const bool ok = burn_drive_wrote_well(drive.get()) == 1;
        std::printf("finished in %lld ms: %s\n", static_cast<long long>(ms.count()),
                    ok ? "wrote well" : "did not write well");
        result = ok ? 0 : 2;
    }
    drain_messages();

    burn_write_opts_free(opts);
    burn_source_free(fifo);
    burn_source_free(iso);
    burn_track_free(track);
    burn_session_free(session);
    burn_disc_free(disc);
    return result;
}

int cmd_blank(const std::string& address)
{
    GrabbedDrive drive(address);
    if (drive.get() == nullptr) {
        std::printf("could not grab %s\n", address.c_str());
        return 1;
    }
    std::printf("status before: %s, erasable: %s\n",
                disc_status_name(burn_disc_get_status(drive.get())),
                burn_disc_erasable(drive.get()) ? "yes" : "no");
    burn_disc_erase(drive.get(), 1);
    wait_until_idle(drive.get(), -1);
    drain_messages();
    std::printf("status after:  %s\n", disc_status_name(burn_disc_get_status(drive.get())));
    return 0;
}

void list_tree(IsoDir* dir, const std::string& prefix)
{
    IsoDirIter* iter = nullptr;
    if (iso_dir_get_children(dir, &iter) < 0)
        return;
    IsoNode* node = nullptr;
    while (iso_dir_iter_next(iter, &node) == 1) {
        const std::string path = prefix + "/" + iso_node_get_name(node);
        switch (iso_node_get_type(node)) {
        case LIBISO_DIR:
            std::printf("  %s/\n", path.c_str());
            list_tree(reinterpret_cast<IsoDir*>(node), path);
            break;
        case LIBISO_FILE:
            std::printf("  %s  %lld bytes  mode %o\n", path.c_str(),
                        static_cast<long long>(iso_file_get_size(reinterpret_cast<IsoFile*>(node))),
                        iso_node_get_permissions(node));
            break;
        case LIBISO_SYMLINK:
            std::printf("  %s -> %s\n", path.c_str(),
                        iso_symlink_get_dest(reinterpret_cast<IsoSymlink*>(node)));
            break;
        default:
            std::printf("  %s (other)\n", path.c_str());
        }
    }
    iso_dir_iter_free(iter);
}

// Reads the tree of an existing image back, as multisession import does.
int cmd_import(const std::string& path)
{
    IsoDataSource* source = nullptr;
    if (iso_data_source_new_from_file(path.c_str(), &source) < 0) {
        std::printf("cannot open %s\n", path.c_str());
        return 1;
    }
    IsoReadOpts* opts = nullptr;
    iso_read_opts_new(&opts, 0);
    IsoImage* raw_image = nullptr;
    iso_image_new("IMPORT", &raw_image);
    std::unique_ptr<IsoImage, IsoImageDeleter> image(raw_image);
    IsoReadImageFeatures* features = nullptr;
    const int result = iso_image_import(image.get(), source, opts, &features);
    iso_read_opts_free(opts);
    iso_data_source_unref(source);
    if (result < 0) {
        std::printf("import failed: %s\n", iso_error_to_msg(result));
        return 1;
    }
    std::printf("image: %u blocks, Rock Ridge: %s, Joliet: %s, El Torito: %s\n",
                iso_read_image_features_get_size(features),
                iso_read_image_features_has_rockridge(features) ? "yes" : "no",
                iso_read_image_features_has_joliet(features) ? "yes" : "no",
                iso_read_image_features_has_eltorito(features) ? "yes" : "no");
    iso_read_image_features_destroy(features);
    list_tree(iso_image_get_root(image.get()), "");
    return 0;
}

int usage()
{
    std::fprintf(stderr, "usage: burn_probe list | info <drive> | write <drive> <dir> "
                         "[--simulate] [--cancel-at=N] [--profile=N] | blank <drive> | import <file>\n");
    return 64;
}

} // namespace

int main(int argc, char** argv)
{
    if (argc < 2)
        return usage();
    const std::string_view command = argv[1];

    if (iso_init() < 0 || burn_initialize() != 1) {
        std::printf("library initialisation failed\n");
        return 1;
    }
    // Queue every message for drain_messages() instead of printing to stderr.
    burn_msgs_set_severities(const_cast<char*>("ALL"), const_cast<char*>("NEVER"),
                             const_cast<char*>("burn_probe"));
    iso_set_msgs_severities(const_cast<char*>("NEVER"), const_cast<char*>("FAILURE"),
                            const_cast<char*>("libisofs"));

    int result = 0;
    if (command == "list" && argc == 2) {
        result = cmd_list();
    } else if (command == "info" && argc == 3) {
        result = cmd_info(argv[2]);
    } else if (command == "write" && argc >= 4) {
        bool simulate = false;
        int cancel_at = -1;
        int profile = 2;
        for (int i = 4; i < argc; ++i) {
            const std::string_view arg = argv[i];
            if (arg == "--simulate")
                simulate = true;
            else if (arg.starts_with("--cancel-at="))
                cancel_at = std::atoi(argv[i] + std::strlen("--cancel-at="));
            else if (arg.starts_with("--profile="))
                profile = std::atoi(argv[i] + std::strlen("--profile="));
        }
        result = cmd_write(argv[2], argv[3], simulate, cancel_at, profile);
    } else if (command == "blank" && argc == 3) {
        result = cmd_blank(argv[2]);
    } else if (command == "import" && argc == 3) {
        result = cmd_import(argv[2]);
    } else {
        result = usage();
    }

    burn_finish();
    iso_finish();
    return result;
}
