#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Build Rango's vendor_kernel_boot, dtbo and DLKM images from raw make outputs."""

import argparse
import ast
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile

from elftools.elf.elffile import ELFFile

import gen_kbuild as kb


PIXEL = Path(__file__).resolve().parents[1]
DEVICES = PIXEL / "private/devices/google"
BOOT = "vendor_ramdisk"
SYSTEM = "system_dlkm"
VENDOR = "vendor_dlkm"
# Partition sizes of Rango on Android 17 QPR3 Beta
LIMITS = {SYSTEM: 13373440, VENDOR: 39878656, "vendor_kernel_boot": 67108864, "dtbo": 16777216}


def external(key):
    rule = kb.resolve(key)
    if rule["kind"] == "kernel_module_group":
        for src in kb.refs(rule, "srcs"):
            yield from external(src)
    else:
        yield Path("extra", rule["pkg"], rule["out"])


def module_lists(rango):
    load = {p: set() for p in (BOOT, SYSTEM, VENDOR)}
    blocked = {p: [] for p in (SYSTEM, VENDOR)}
    extra = []
    for rule in (kb.resolve(rango["base_device"]), rango):
        pkg = rule["pkg"]
        # gen_kbuild skips gki_module() and intree_module(). Keep their literal paths.
        tree = ast.parse((PIXEL / pkg / "BUILD.bazel").read_text())
        attrs = {kw.arg: kw.value for kw in ast.walk(tree) if isinstance(kw, ast.keyword)}
        for part in load:
            for suffix in ("_modules", "_modules_blocklisted"):
                attr = part + suffix
                if attr not in rule:
                    continue
                paths = [Path("kernel", ast.literal_eval(n.args[0]))
                         for n in attrs[attr].elts if isinstance(n, ast.Call)]
                for name in rule[attr]:
                    if name:
                        modules = list(external(kb.label(pkg, name)))
                        extra.extend(modules)
                        paths.extend(modules)
                load[part].update(paths)
                if suffix == "_modules_blocklisted":
                    blocked[part].extend(paths)
    return load, blocked, list(dict.fromkeys(extra))


def kernel_order(out):
    return [Path("kernel", line).with_suffix(".ko")
            for line in (out / "modules.order").read_text().splitlines()]


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def check_modules(gki, modules):
    release = (gki / "include/config/kernel.release").read_bytes().strip()
    image = (gki / "arch/arm64/boot/Image").read_bytes()
    magic = re.search(re.escape(release) + rb" SMP [^\0]+", image)[0]
    exports = {}
    for line in (gki / "Module.symvers").read_text().splitlines():
        crc, name, owner = line.split()[:3]
        if owner == "vmlinux":
            exports[name] = int(crc, 16)

    imports = {}
    for path in modules:
        with path.open("rb") as f:
            elf = ELFFile(f)
            section = elf.get_section_by_name
            if b"vermagic=" + magic not in section(".modinfo").data().split(b"\0"):
                raise SystemExit(f"{path.name}: vermagic differs from Image")
            if section("__version_ext_crcs"):
                names = section("__version_ext_names").data().rstrip(b"\0").split(b"\0")
                crcs = struct.iter_unpack("<I", section("__version_ext_crcs").data())
                versions = {n.decode(): c for n, (c,) in zip(names, crcs, strict=True)}
            else:
                entries = struct.iter_unpack("<Q56s", section("__versions").data())
                versions = {n.rstrip(b"\0").decode(): c for c, n in entries}
            imports[path.name] = versions
            table = section("__kcrctab")
            data = table.data() if table else b""
            for sym in section(".symtab").iter_symbols():
                if sym["st_shndx"] == "SHN_UNDEF" and sym["st_info"]["bind"] == "STB_GLOBAL":
                    if sym.name not in versions:
                        raise SystemExit(f"{path.name}: unversioned import {sym.name}")
                elif sym.name.startswith("__crc_"):
                    name = sym.name[6:]
                    if name in exports:
                        raise SystemExit(f"{path.name}: duplicate export {name}")
                    exports[name], = struct.unpack_from("<I", data, sym["st_value"])

    for module, versions in imports.items():
        for name, crc in versions.items():
            if exports.get(name) != crc:
                raise SystemExit(f"{module}: {name} needs {crc:#x}, found {exports.get(name)}")


def depmod(gki, root, modules, check=True):
    version = (gki / "include/config/kernel.release").read_text().strip()
    dest = root / "lib/modules" / version
    dest.mkdir(parents=True)
    for path in modules.values():
        shutil.copyfile(path, dest / path.name)
    for name in ("modules.builtin", "modules.builtin.modinfo"):
        shutil.copyfile(gki / name, dest / name)
    (dest / "modules.order").write_text("".join(f"{name}\n" for name in modules))
    flags = ["-e", "-F", gki / "System.map"] if check else []
    result = subprocess.run(["depmod", *flags, "-b", root, version],
                            stderr=subprocess.PIPE, text=True)
    sys.stderr.write(result.stderr)
    result.check_returncode()
    if "needs unknown symbol" in result.stderr:
        raise SystemExit(f"Unresolved symbols in {root.name}")
    return dest


def stage_modules(out, gki, modules, tmp, rango):
    load, blocked, extra = module_lists(rango)
    load[VENDOR] -= load[BOOT]
    system = [m for m in kernel_order(gki) if m in load[SYSTEM]]
    order = dict.fromkeys(system + kernel_order(out) + extra)
    staged = {}
    for part in (BOOT, SYSTEM, VENDOR):
        dest = tmp / part / "lib/modules"
        dest.mkdir(parents=True)
        missing = load[part].difference(order)
        if missing:
            raise SystemExit(f"Missing from {part} modules.order: {sorted(map(str, missing))}")
        staged[part] = files = {}
        for m in order:
            if m not in load[part]:
                continue
            target = dest / m.name
            files[m.name] = target
            if part == SYSTEM and m in load[BOOT]:
                shutil.copyfile(staged[BOOT][m.name], target)
                continue
            if m.parts[0] == "extra":
                src = modules / m.stem / m.name
            else:
                src = (gki if m in load[SYSTEM] else out) / m.relative_to("kernel")
            run("llvm-strip", "--strip-debug", "-o", target, src)
            target.chmod(0o644)
            if m in load[SYSTEM]:
                run(gki / "scripts/sign-file", "sha256", gki / "certs/signing_key.pem",
                    gki / "certs/signing_key.x509", target)
        if part == BOOT:
            (dest / "modules.options").touch()
        else:
            (dest / "modules.blocklist").write_text("".join(
                f"blocklist {m.stem.replace('-', '_')}\n" for m in blocked[part]))
        (dest / "modules.load").write_text("".join(f"{name}\n" for name in files))
        print(f"{part}: {len(files)} modules")

        # Vendor metadata includes system_dlkm. Boot providers are already loaded.
        providers = staged[SYSTEM] | files if part == VENDOR else files
        index = depmod(gki, tmp / f"{part}.depmod", providers, check=part != VENDOR)
        for name in ("modules.alias", "modules.softdep"):
            shutil.copyfile(index / name, dest / name)
        deps = (index / "modules.dep").read_text()
        paths = {}
        for name in providers:
            prefix = "" if part == BOOT else "/system" if name in staged[SYSTEM] else "/vendor"
            paths[name] = f"{prefix}/lib/modules/{name}"
        (dest / "modules.dep").write_text(re.sub(r"[^:\s]+\.ko", lambda m: paths[m[0]], deps))

    packaged = staged[BOOT] | staged[SYSTEM] | staged[VENDOR]
    check_modules(gki, packaged.values())
    depmod(gki, tmp / "package.depmod", packaged)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="kernel output directory")
    parser.add_argument("modules", type=Path, help="directory containing unstripped Pixel modules")
    parser.add_argument("dt", type=Path, help="Rango dtbs output directory")
    parser.add_argument("dist", type=Path, help="image output directory")
    parser.add_argument("--gki", type=Path, help="base kernel output for a separate mixed build")
    args = parser.parse_args()
    os.umask(0o022)
    args.dist.mkdir(parents=True, exist_ok=True)
    rango = kb.resolve("//private/devices/google/rango:rango")
    with tempfile.TemporaryDirectory(dir=args.dist) as directory:
        tmp = Path(directory).resolve()
        stage_modules(args.out.resolve(), (args.gki or args.out).resolve(), args.modules, tmp, rango)
        etc = tmp / VENDOR / "etc"
        etc.mkdir()
        for cfg in (DEVICES / "rango/insmod_cfg").glob("*.cfg"):
            shutil.copyfile(cfg, etc / cfg.name)
        for part in (SYSTEM, VENDOR):
            props = tmp / f"{part}.props"
            props.write_text("fs_type=ext4\nuse_dynamic_partition_size=true\n"
                             f"mount_point={part}\n"
                             f"selinux_fc={DEVICES}/common/sepolicy/{part}_file_contexts\n"
                             "ext_mkuserimg=mkuserimg_mke2fs\next4_share_dup_blocks=true\n"
                             "journal_size=0\n")
            image = tmp / f"{part}.img"
            run("build_image", tmp / part, props, image, "/dev/null")
            run("avbtool", "add_hashtree_footer", "--partition_name", part,
                "--hash_algorithm", "sha256", "--image", image)

        dtbs = {p.name: p for p in args.dt.rglob("*.dtb")}
        dtb = tmp / "dtb"
        dtb.write_bytes(b"".join(dtbs[name].read_bytes() for name in rango["dtb_outs"]))
        run("mkdtimg", "create", tmp / "dtbo.img", "--page_size=4096",
            "--id=/:board_id", "--rev=/:board_rev", *(args.dt / n for n in rango["dtbo_outs"]))
        cpio = tmp / "initramfs.cpio"
        with cpio.open("wb") as output:
            run("mkbootfs", tmp / BOOT, stdout=output)
        ramdisk = tmp / "initramfs.lz4"
        with ramdisk.open("wb") as output:
            run("lz4", "-c", "-l", "-12", "--favor-decSpeed", cpio, stdout=output)
        run("mkbootimg", "--header_version", "4", "--pagesize", "2048", "--dtb", dtb,
            "--vendor_ramdisk", ramdisk, "--vendor_boot", tmp / "vendor_kernel_boot.img")
        for part, limit in LIMITS.items():
            image = tmp / f"{part}.img"
            size = image.stat().st_size
            if size > limit:
                raise SystemExit(f"{image.name}: {size} bytes exceeds {limit}")
            image.replace(args.dist / image.name)


if __name__ == "__main__":
    main()
