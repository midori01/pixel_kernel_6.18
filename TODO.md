# Linux 7.3 on the Pixel 10 Pro Fold

`android18-7.3-lts` with the Pixel drivers of GrapheneOS in `pixel/`. It boots on the device since 2027-01-02.

## Kernel & Drivers

- [x] Port the kernel changes and vendor hooks the drivers use
- [x] Build all 312 driver targets with make
- [x] Build the device trees, identical to the running ones except for the reserved GPIO pads
- [x] Bring back what Android 17 needs: PELT multiplier, USB accessory mode, process events
- [x] Port GCMA and cleancache for the camera heaps
- [x] Restore the USB host cleanup and the clock snapshot of 6.18
- [x] Work with the stock firmware: GCMA under its own name, no wait for AoC acknowledgements

## Features of the 6.18 Branch

- [x] KernelSU XX with all three hook modes, SUSFS, NoMount
- [x] Re:Kernel, Re:Kernel-X, VPNHide Next, fgetpriority, RKP vb_state
- [x] ADIOS, BBRv3, Droidspaces, NTSync, IP sets
- [x] Unicode and FUSE-BPF fixes
- [x] Workflow with the same structure and switches
