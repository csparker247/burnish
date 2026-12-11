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

// macOS drive-access probe for the disc back-end evaluation (Task 3.3).
// For each optical drive it tries the path a libburn IOKit adapter would take:
// DiskArbitration unmount and claim, the MMC user client, exclusive access,
// then INQUIRY and GET CONFIGURATION. It writes nothing to the disc.
// Usage: iokit_probe [--unmount]
// Without --unmount it never unmounts; with it, only optical media is touched.

#include <CoreFoundation/CoreFoundation.h>
#include <DiscRecording/DiscRecording.h>
#include <DiskArbitration/DiskArbitration.h>
#include <IOKit/IOKitLib.h>
#include <IOKit/IOBSD.h>
#include <IOKit/scsi/SCSITaskLib.h>

#include <unistd.h>

#include <cstdio>
#include <cstring>
#include <memory>
#include <string>

namespace {

std::string cf_string(CFTypeRef value)
{
    if (value == nullptr || CFGetTypeID(value) != CFStringGetTypeID())
        return "";
    char buffer[256] = "";
    CFStringGetCString(static_cast<CFStringRef>(value), buffer, sizeof buffer,
                       kCFStringEncodingUTF8);
    return buffer;
}

const char* io_return_name(IOReturn result)
{
    switch (result) {
    case kIOReturnSuccess: return "success";
    case kIOReturnBusy: return "kIOReturnBusy (device busy, media probably mounted)";
    case kIOReturnExclusiveAccess: return "kIOReturnExclusiveAccess (held by another client)";
    case kIOReturnNotPermitted: return "kIOReturnNotPermitted";
    case kIOReturnNotPrivileged: return "kIOReturnNotPrivileged";
    case kIOReturnUnsupported: return "kIOReturnUnsupported";
    case kIOReturnNoDevice: return "kIOReturnNoDevice";
    default: return "other";
    }
}

std::string property_text(io_service_t service, CFStringRef dict_key, CFStringRef key)
{
    CFTypeRef dict = IORegistryEntrySearchCFProperty(
        service, kIOServicePlane, dict_key, kCFAllocatorDefault,
        kIORegistryIterateRecursively | kIORegistryIterateParents);
    if (dict == nullptr)
        return "";
    std::string text;
    if (CFGetTypeID(dict) == CFDictionaryGetTypeID())
        text = cf_string(CFDictionaryGetValue(static_cast<CFDictionaryRef>(dict), key));
    CFRelease(dict);
    return text;
}

int count_services(const char* class_name)
{
    io_iterator_t iter = IO_OBJECT_NULL;
    if (IOServiceGetMatchingServices(kIOMainPortDefault, IOServiceMatching(class_name), &iter) !=
        kIOReturnSuccess)
        return -1;
    int count = 0;
    for (io_object_t s; (s = IOIteratorNext(iter)) != IO_OBJECT_NULL; IOObjectRelease(s))
        ++count;
    IOObjectRelease(iter);
    return count;
}

// Waits for a DiskArbitration callback and records whether it was dissented.
struct DaResult {
    bool done = false;
    DAReturn status = kDAReturnSuccess;
};

void da_callback(DADiskRef, DADissenterRef dissenter, void* context)
{
    auto* result = static_cast<DaResult*>(context);
    result->status = dissenter != nullptr ? DADissenterGetStatus(dissenter) : kDAReturnSuccess;
    result->done = true;
    CFRunLoopStop(CFRunLoopGetCurrent());
}

bool wait_for(DaResult& result)
{
    for (int i = 0; i < 100 && !result.done; ++i)
        CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.1, true);
    return result.done;
}

// True only for CD, DVD and BD media, as DiskArbitration describes them.
bool is_optical_media(DADiskRef disk)
{
    CFDictionaryRef description = DADiskCopyDescription(disk);
    if (description == nullptr)
        return false;
    const std::string kind =
        cf_string(CFDictionaryGetValue(description, kDADiskDescriptionMediaKindKey));
    CFRelease(description);
    return kind == "IOCDMedia" || kind == "IODVDMedia" || kind == "IOBDMedia";
}

// Holds a DiskArbitration claim on the drive's media for the probe's lifetime.
class MediaClaim {
public:
    explicit MediaClaim(const std::string& bsd_name)
    {
        session_ = DASessionCreate(kCFAllocatorDefault);
        DASessionScheduleWithRunLoop(session_, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);
        disk_ = DADiskCreateFromBSDName(kCFAllocatorDefault, session_, bsd_name.c_str());
        if (disk_ == nullptr) {
            std::printf("    DiskArbitration: no disk object for %s\n", bsd_name.c_str());
            return;
        }
        if (!is_optical_media(disk_)) {
            std::printf("    %s is not optical media; leaving it alone\n", bsd_name.c_str());
            return;
        }
        DaResult unmount;
        DADiskUnmount(disk_, kDADiskUnmountOptionWhole, da_callback, &unmount);
        std::printf("    DADiskUnmount: %s (status 0x%x)\n",
                    wait_for(unmount) ? (unmount.status == 0 ? "ok" : "dissented") : "timed out",
                    unmount.status);
        DaResult claim;
        DADiskClaim(disk_, kDADiskClaimOptionDefault, nullptr, nullptr, da_callback, &claim);
        claimed_ = wait_for(claim) && claim.status == 0;
        std::printf("    DADiskClaim: %s (status 0x%x)\n", claimed_ ? "ok" : "failed", claim.status);
    }
    ~MediaClaim()
    {
        if (claimed_)
            DADiskUnclaim(disk_);
        if (disk_ != nullptr)
            CFRelease(disk_);
        DASessionUnscheduleFromRunLoop(session_, CFRunLoopGetCurrent(), kCFRunLoopDefaultMode);
        CFRelease(session_);
    }
    MediaClaim(const MediaClaim&) = delete;
    MediaClaim& operator=(const MediaClaim&) = delete;

private:
    DASessionRef session_ = nullptr;
    DADiskRef disk_ = nullptr;
    bool claimed_ = false;
};

bool run_command(SCSITaskDeviceInterface** device, const UInt8* cdb, UInt8 cdb_size,
                 UInt8* buffer, UInt32 length, const char* name)
{
    SCSITaskInterface** task = (*device)->CreateSCSITask(device);
    if (task == nullptr) {
        std::printf("    %s: CreateSCSITask failed\n", name);
        return false;
    }
    SCSITaskSGElement range{reinterpret_cast<IOVirtualAddress>(buffer), length};
    SCSI_Sense_Data sense{};
    SCSITaskStatus status = kSCSITaskStatus_No_Status;
    UInt64 transferred = 0;
    (*task)->SetCommandDescriptorBlock(task, const_cast<UInt8*>(cdb), cdb_size);
    (*task)->SetScatterGatherEntries(task, &range, 1, length,
                                     kSCSIDataTransfer_FromTargetToInitiator);
    (*task)->SetTimeoutDuration(task, 10000);
    const IOReturn result = (*task)->ExecuteTaskSync(task, &sense, &status, &transferred);
    (*task)->Release(task);
    std::printf("    %s: IOReturn 0x%x, SCSI status 0x%x, %llu bytes, sense key 0x%x\n", name,
                result, status, transferred, sense.SENSE_KEY & 0x0f);
    return result == kIOReturnSuccess && status == kSCSITaskStatus_GOOD;
}

void probe_drive(io_service_t service, bool unmount)
{
    std::printf("  drive: %s %s\n",
                property_text(service, CFSTR("Device Characteristics"), CFSTR("Vendor Name")).c_str(),
                property_text(service, CFSTR("Device Characteristics"), CFSTR("Product Name")).c_str());

    const std::string bsd_name = cf_string(IORegistryEntrySearchCFProperty(
        service, kIOServicePlane, CFSTR(kIOBSDNameKey), kCFAllocatorDefault,
        kIORegistryIterateRecursively));
    std::printf("    media BSD name: %s\n", bsd_name.empty() ? "(none: no disc)" : bsd_name.c_str());

    std::unique_ptr<MediaClaim> claim;
    if (!bsd_name.empty() && unmount)
        claim = std::make_unique<MediaClaim>(bsd_name);
    else if (!bsd_name.empty())
        std::printf("    not unmounting (pass --unmount); expect exclusive access to fail\n");

    IOCFPlugInInterface** plugin = nullptr;
    SInt32 score = 0;
    IOReturn result = IOCreatePlugInInterfaceForService(service, kIOMMCDeviceUserClientTypeID,
                                                        kIOCFPlugInInterfaceID, &plugin, &score);
    std::printf("    IOCreatePlugInInterfaceForService: 0x%x %s\n", result, io_return_name(result));
    if (result != kIOReturnSuccess || plugin == nullptr)
        return;

    MMCDeviceInterface** mmc = nullptr;
    (*plugin)->QueryInterface(plugin, CFUUIDGetUUIDBytes(kIOMMCDeviceInterfaceID),
                              reinterpret_cast<LPVOID*>(&mmc));
    IODestroyPlugInInterface(plugin);
    if (mmc == nullptr) {
        std::printf("    QueryInterface(MMCDeviceInterface) failed\n");
        return;
    }
    SCSITaskDeviceInterface** device = (*mmc)->GetSCSITaskDeviceInterface(mmc);
    if (device == nullptr) {
        std::printf("    GetSCSITaskDeviceInterface failed\n");
        (*mmc)->Release(mmc);
        return;
    }
    std::printf("    IsExclusiveAccessAvailable: %s\n",
                (*device)->IsExclusiveAccessAvailable(device) ? "yes" : "no");
    result = (*device)->ObtainExclusiveAccess(device);
    std::printf("    ObtainExclusiveAccess: 0x%x %s\n", result, io_return_name(result));
    if (result == kIOReturnSuccess) {
        UInt8 inquiry[36] = {};
        const UInt8 inquiry_cdb[6] = {0x12, 0, 0, 0, sizeof inquiry, 0};
        if (run_command(device, inquiry_cdb, sizeof inquiry_cdb, inquiry, sizeof inquiry,
                        "INQUIRY"))
            std::printf("    INQUIRY: '%.8s' '%.16s' '%.4s'\n", inquiry + 8, inquiry + 16,
                        inquiry + 32);
        UInt8 config[8] = {};
        const UInt8 config_cdb[10] = {0x46, 0x02, 0, 0, 0, 0, 0, 0, sizeof config, 0};
        if (run_command(device, config_cdb, sizeof config_cdb, config, sizeof config,
                        "GET CONFIGURATION"))
            std::printf("    current profile: 0x%04x\n", (config[6] << 8) | config[7]);
        (*device)->ReleaseExclusiveAccess(device);
    }
    (*device)->Release(device);
    (*mmc)->Release(mmc);
}

void probe_iokit(bool unmount)
{
    std::printf("IOKit\n");
    std::printf("  MMC peripherals (IOSCSIPeripheralDeviceType05): %d\n",
                count_services("IOSCSIPeripheralDeviceType05"));
    for (const char* name : {"IOCDServices", "IODVDServices", "IOBDServices"})
        std::printf("  %s: %d\n", name, count_services(name));

    // A bare property key in a matching dictionary matches every service;
    // property matches have to go under IOPropertyMatch.
    CFMutableDictionaryRef property = CFDictionaryCreateMutable(
        kCFAllocatorDefault, 0, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
    CFDictionarySetValue(property, CFSTR(kIOPropertySCSITaskDeviceCategory),
                         CFSTR(kIOPropertySCSITaskAuthoringDevice));
    CFMutableDictionaryRef match = CFDictionaryCreateMutable(
        kCFAllocatorDefault, 0, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
    CFDictionarySetValue(match, CFSTR(kIOPropertyMatchKey), property);
    CFRelease(property);
    io_iterator_t iter = IO_OBJECT_NULL;
    if (IOServiceGetMatchingServices(kIOMainPortDefault, match, &iter) != kIOReturnSuccess) {
        std::printf("  authoring device lookup failed\n");
        return;
    }
    int count = 0;
    for (io_service_t s; (s = IOIteratorNext(iter)) != IO_OBJECT_NULL; IOObjectRelease(s)) {
        if (!IOObjectConformsTo(s, "IOSCSIPeripheralDeviceType05")) {
            std::printf("  skipping a non-MMC service that matched\n");
            continue;
        }
        ++count;
        probe_drive(s, unmount);
    }
    IOObjectRelease(iter);
    std::printf("  authoring-capable devices: %d\n", count);
}

void probe_disc_recording()
{
    std::printf("DiscRecording\n");
    CFArrayRef devices = DRCopyDeviceArray();
    const CFIndex count = devices == nullptr ? 0 : CFArrayGetCount(devices);
    std::printf("  devices: %ld\n", static_cast<long>(count));
    for (CFIndex i = 0; i < count; ++i) {
        auto device = static_cast<DRDeviceRef>(const_cast<void*>(CFArrayGetValueAtIndex(devices, i)));
        CFDictionaryRef info = DRDeviceCopyInfo(device);
        std::printf("  %s %s\n", cf_string(CFDictionaryGetValue(info, kDRDeviceVendorNameKey)).c_str(),
                    cf_string(CFDictionaryGetValue(info, kDRDeviceProductNameKey)).c_str());
        CFRelease(info);
    }
    if (devices != nullptr)
        CFRelease(devices);
}

} // namespace

int main(int argc, char** argv)
{
    const bool unmount = argc == 2 && std::strcmp(argv[1], "--unmount") == 0;
    if (argc > 2 || (argc == 2 && !unmount)) {
        std::fprintf(stderr, "usage: iokit_probe [--unmount]\n");
        return 64;
    }
    std::printf("uid %d, euid %d\n", getuid(), geteuid());
    probe_iokit(unmount);
    probe_disc_recording();
    return 0;
}
