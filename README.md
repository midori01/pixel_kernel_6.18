# pixel_kernel_6.18

A 6.18 kernel with KernelSU and SUSFS for the Pixel 10 Pro Fold (`rango`) on the stock ROM.

It is built from the [GrapheneOS kernel source](https://github.com/GrapheneOS/kernel_common-6.18) and packaged by default with the prebuilt drivers of the matching GrapheneOS release. Every build is checked against these drivers before it is packaged.

> [!WARNING]
> Tested on one device with one firmware build. The installer can replace the driver partitions as well as the kernel. Back up the partitions listed below and make sure fastboot works before you flash it. Use it at your own risk.

## Tested with

| | |
|---|---|
| Device | Pixel 10 Pro Fold (`rango`) |
| Firmware | Android 17 QPR3 Beta 6 (`DP11.261109.014`) |
| Drivers | GrapheneOS `2026122600` (kernel 6.18.70) |

## Features

- KernelSU: `MidoriSU-XX` (default), `KX`, `NX`, `OX`, `BK`, or none
- SUSFS
- TCP BBRv3
- ADIOS I/O scheduler
- Droidspaces and NTSync
- Re:Kernel and ReKernel-X
- NoMount
- VPNHide Next
- IPSET and enhanced NAT
- Unicode bypass and FUSE-BPF leak fixes
- fgetpriority (off by default) and rkpvb

Most features can be turned on or off for each build.

## Building

1. Fork this repository, keep it public, and enable Actions.
2. Run **Build Kernel** and select the options. Keep **Package Driver Partitions** on for the first installation and whenever the drivers change.
3. Download the package from the artifacts of the run.

Builds use the latest stable GrapheneOS release. The matching kernel source, toolchain and drivers are found automatically and mirrored to a release of this repository. To stay on or return to another release, enter its number in **GrapheneOS Release**. GrapheneOS deletes older downloads after a while, but releases your repository has already mirrored stay available.

## Installation

Requires an unlocked bootloader, root, enabled verity and no pending system update.

1. Back up `boot`, `dtbo`, `vendor_kernel_boot`, `vendor_dlkm`, `system_dlkm`, `vbmeta` and `vbmeta_system` to another device.
2. Flash the package to the active slot with a kernel flasher.
3. Reboot when the installer reports `Everything was written and verified. Reboot now.` or asks you to reboot before trying again.

If it reports `DO NOT REBOOT TO ANDROID`, restore the backups to the same slot: the physical partitions in the bootloader first, then `vendor_dlkm` and `system_dlkm` in fastbootd. Stop on any error.

The stock kernel and the 6.18 drivers do not work together, so never restore only one of them.

After a system update, check that the drivers support the new firmware before you flash this kernel again.

## Credits

- [GrapheneOS](https://github.com/GrapheneOS)
- [KernelSU](https://github.com/tiann/KernelSU)
- [SUSFS](https://gitlab.com/simonpunk/susfs4ksu)
- [AnyKernel3](https://github.com/osm0sis/AnyKernel3)

Not affiliated with or endorsed by GrapheneOS or Google.
