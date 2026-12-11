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

// Windows drive-access probe for the disc back-end evaluation (Task 3.4).
// For each CD-ROM volume it opens the device as an SPTI adapter would, sends
// INQUIRY and GET CONFIGURATION, and with --blank sends BLANK to show whether
// Windows lets a standard user's write-class command reach the drive.
// BLANK is only sent to write-once media, which the drive must reject, so the
// probe never erases a disc.

#include <windows.h>
#include <ntddscsi.h>
#include <winioctl.h>

#include <cstdio>
#include <cstring>
#include <string>

namespace {

struct Sense {
    UCHAR key = 0, asc = 0, ascq = 0;
};

struct PassThrough {
    SCSI_PASS_THROUGH_DIRECT sptd;
    ULONG align;
    UCHAR sense[32];
};

class Handle {
public:
    explicit Handle(HANDLE h) : h_(h) {}
    ~Handle()
    {
        if (valid())
            CloseHandle(h_);
    }
    Handle(const Handle&) = delete;
    Handle& operator=(const Handle&) = delete;
    bool valid() const { return h_ != INVALID_HANDLE_VALUE; }
    HANDLE get() const { return h_; }

private:
    HANDLE h_;
};

bool is_elevated()
{
    HANDLE token = nullptr;
    if (!OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, &token))
        return false;
    TOKEN_ELEVATION elevation{};
    DWORD size = 0;
    const bool ok =
        GetTokenInformation(token, TokenElevation, &elevation, sizeof elevation, &size);
    CloseHandle(token);
    return ok && elevation.TokenIsElevated != 0;
}

// Sends one CDB. Returns the Win32 error (0 when DeviceIoControl succeeded);
// SCSI status and sense come back through the out-parameters.
DWORD run_command(HANDLE device, const UCHAR* cdb, UCHAR cdb_size, void* buffer, ULONG length,
                  UCHAR direction, UCHAR& status, Sense& sense)
{
    PassThrough pt{};
    pt.sptd.Length = sizeof(SCSI_PASS_THROUGH_DIRECT);
    pt.sptd.CdbLength = cdb_size;
    pt.sptd.SenseInfoLength = sizeof pt.sense;
    pt.sptd.DataIn = direction;
    pt.sptd.DataTransferLength = length;
    pt.sptd.TimeOutValue = 30;
    pt.sptd.DataBuffer = buffer;
    pt.sptd.SenseInfoOffset = offsetof(PassThrough, sense);
    std::memcpy(pt.sptd.Cdb, cdb, cdb_size);
    DWORD returned = 0;
    if (!DeviceIoControl(device, IOCTL_SCSI_PASS_THROUGH_DIRECT, &pt, sizeof pt, &pt, sizeof pt,
                         &returned, nullptr))
        return GetLastError();
    status = pt.sptd.ScsiStatus;
    sense = {static_cast<UCHAR>(pt.sense[2] & 0x0f), pt.sense[12], pt.sense[13]};
    return 0;
}

void report(const char* name, DWORD error, UCHAR status, const Sense& sense)
{
    if (error != 0)
        std::printf("    %s: DeviceIoControl failed, Win32 error %lu\n", name, error);
    else
        std::printf("    %s: SCSI status 0x%02x, sense %x/%02x/%02x\n", name, status, sense.key,
                    sense.asc, sense.ascq);
}

bool is_write_once(unsigned profile)
{
    switch (profile) {
    case 0x09: // CD-R
    case 0x11: // DVD-R sequential
    case 0x15: // DVD-R DL sequential
    case 0x1b: // DVD+R
    case 0x2b: // DVD+R DL
    case 0x41: // BD-R sequential
        return true;
    default:
        return false;
    }
}

void lock_and_dismount(HANDLE volume)
{
    DWORD returned = 0;
    const BOOL locked =
        DeviceIoControl(volume, FSCTL_LOCK_VOLUME, nullptr, 0, nullptr, 0, &returned, nullptr);
    std::printf("    FSCTL_LOCK_VOLUME: %s (error %lu)\n", locked ? "ok" : "failed",
                locked ? 0 : GetLastError());
    const BOOL dismounted =
        DeviceIoControl(volume, FSCTL_DISMOUNT_VOLUME, nullptr, 0, nullptr, 0, &returned, nullptr);
    std::printf("    FSCTL_DISMOUNT_VOLUME: %s (error %lu)\n", dismounted ? "ok" : "failed",
                dismounted ? 0 : GetLastError());
}

void probe_drive(char letter, bool lock, bool blank)
{
    const std::string path = std::string("\\\\.\\") + letter + ":";
    std::printf("  drive %c:\n", letter);
    Handle device(CreateFileA(path.c_str(), GENERIC_READ | GENERIC_WRITE,
                              FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr, OPEN_EXISTING, 0,
                              nullptr));
    if (!device.valid()) {
        std::printf("    open for read and write failed, Win32 error %lu\n", GetLastError());
        return;
    }
    std::printf("    opened for read and write\n");
    if (lock)
        lock_and_dismount(device.get());

    UCHAR status = 0;
    Sense sense;
    UCHAR inquiry[36] = {};
    const UCHAR inquiry_cdb[6] = {0x12, 0, 0, 0, sizeof inquiry, 0};
    DWORD error = run_command(device.get(), inquiry_cdb, sizeof inquiry_cdb, inquiry,
                              sizeof inquiry, SCSI_IOCTL_DATA_IN, status, sense);
    report("INQUIRY", error, status, sense);
    if (error == 0 && status == 0)
        std::printf("    INQUIRY: '%.8s' '%.16s' '%.4s'\n", inquiry + 8, inquiry + 16,
                    inquiry + 32);

    UCHAR config[8] = {};
    const UCHAR config_cdb[10] = {0x46, 0x02, 0, 0, 0, 0, 0, 0, sizeof config, 0};
    error = run_command(device.get(), config_cdb, sizeof config_cdb, config, sizeof config,
                        SCSI_IOCTL_DATA_IN, status, sense);
    report("GET CONFIGURATION", error, status, sense);
    const unsigned profile = (config[6] << 8) | config[7];
    if (error == 0 && status == 0)
        std::printf("    current profile: 0x%04x\n", profile);

    if (!blank)
        return;
    if (!is_write_once(profile)) {
        std::printf("    BLANK skipped: profile 0x%04x is not write-once and could be erased\n",
                    profile);
        return;
    }
    // BLANK, "minimal" type, IMMED set. On write-once media the drive must
    // reject it with ILLEGAL REQUEST; Windows refusing it shows as a Win32 error.
    const UCHAR blank_cdb[12] = {0xa1, 0x11, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
    error = run_command(device.get(), blank_cdb, sizeof blank_cdb, nullptr, 0,
                        SCSI_IOCTL_DATA_UNSPECIFIED, status, sense);
    report("BLANK", error, status, sense);
    if (error == 0)
        std::printf("    the command reached the drive\n");
}

} // namespace

int main(int argc, char** argv)
{
    bool lock = false;
    bool blank = false;
    for (int i = 1; i < argc; ++i) {
        if (std::strcmp(argv[i], "--lock") == 0) {
            lock = true;
        } else if (std::strcmp(argv[i], "--blank") == 0) {
            blank = true;
        } else {
            std::fprintf(stderr, "usage: spti_probe [--lock] [--blank]\n");
            return 64;
        }
    }
    std::printf("elevated: %s\n", is_elevated() ? "yes" : "no");
    int count = 0;
    const DWORD drives = GetLogicalDrives();
    for (char letter = 'A'; letter <= 'Z'; ++letter) {
        const std::string root = std::string(1, letter) + ":\\";
        if ((drives & (1u << (letter - 'A'))) != 0 && GetDriveTypeA(root.c_str()) == DRIVE_CDROM) {
            ++count;
            probe_drive(letter, lock, blank);
        }
    }
    std::printf("CD-ROM volumes: %d\n", count);
    return 0;
}
