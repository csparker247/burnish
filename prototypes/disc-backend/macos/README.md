# macOS probe (Task 3.3)

Two checks for option (f), libburnia with a new macOS adapter, from the [disc back-end evaluation](../../../conductor/tracks/_archive/disc-backend-eval_20261211/spec.md). The findings are in [`docs/research/disc-backend.md`](../../../docs/research/disc-backend.md), section 4.

## 1. libburnia builds and runs natively

libburn 1.5.8 and libisofs 1.5.8.pl02, built from the release tarballs on macOS 27.2.1 (arm64, Apple clang 21):

```sh
./configure --prefix=$PREFIX --disable-libcdio && make && make install   # in each source tree
c++ -std=c++20 -I$PREFIX/include -o burn_probe ../libburn/burn_probe.cpp \
    $(PKG_CONFIG_PATH=$PREFIX/lib/pkgconfig pkg-config --cflags --libs libburn-1 libisofs-1)
```

- Both build without errors (libburn: 15 warnings, 13 of them unused variables or functions; libisofs: 125 warnings). The pkg-config files point into `include/libburn` and `include/libisofs`, so `<libburn/libburn.h>` needs `-I$PREFIX/include` as well.
- libburn picks `sg-dummy.c` and says so in a deliberate compiler warning (`This_libburn_will_not_be_able_to_operate_on_real_CD_drives`) and at run time ("No MMC transport adapter is present. Running on sg-dummy.c.", 0x2016b).
- [`burn_probe`](../libburn/burn_probe.cpp) behaves exactly as on Linux against `stdio:` targets: media info, a 64 MiB on-the-fly write in about 1 s, read-back with Rock Ridge, Joliet, Unicode names and kept file modes, and cancel at 31%.

So on macOS, everything above the transport adapter already works. `stdio:` tests run here, as they do on Linux.

## 2. Drive access: `iokit_probe`

[`iokit_probe.cpp`](iokit_probe.cpp) follows the steps a libburn IOKit adapter would take, and reports the result of each one:

1. Find MMC devices that offer the authoring user client (`SCSITaskDeviceCategory` = `SCSITaskAuthoringDevice`).
2. Only with `--unmount`, and only for CD, DVD or BD media: unmount with `DADiskUnmount` and claim with `DADiskClaim`.
3. Open the MMC user client, get the SCSITask device interface, and call `ObtainExclusiveAccess`.
4. Send INQUIRY and GET CONFIGURATION (current profile).
5. List the drives DiscRecording sees.

It writes nothing to the disc.

```sh
clang++ -std=c++20 -o iokit_probe iokit_probe.cpp \
    -framework CoreFoundation -framework IOKit -framework DiskArbitration -framework DiscRecording
./iokit_probe              # report only
./iokit_probe --unmount    # unmount and claim the optical disc first
```

**Status: hardware test deferred.** This Mac has no optical drive, so the probe reports 0 MMC peripherals, 0 authoring devices and 0 DiscRecording devices. To finish Task 3.3, run it as a standard (non-admin) user with a drive attached:

- with a disc inserted and mounted, without and with `--unmount`;
- with a blank disc;
- once more from a signed app inside the App Sandbox, if the app will be sandboxed.

## Safety lesson for a real adapter

The first version of this probe put the authoring property directly in the matching dictionary. That dictionary matched every service in the registry (2,398 of them), and the probe called `DADiskUnmount` on the BSD names it found, including internal disks. The requests either failed or had nothing to unmount, and no volume was unmounted. A real adapter must:

- match property values under `IOPropertyMatch`;
- check `IOObjectConformsTo(service, "IOSCSIPeripheralDeviceType05")`;
- check the DiskArbitration media kind (`IOCDMedia`, `IODVDMedia`, `IOBDMedia`) before unmounting anything.

The probe now does all three.
