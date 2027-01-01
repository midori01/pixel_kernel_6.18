#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Generate an external Kbuild tree for the Rango Pixel drivers."""

import argparse
import ast
import functools
from pathlib import Path
import re
import shlex
import subprocess
from types import SimpleNamespace


PIXEL = Path(__file__).resolve().parents[1]
KERNEL = PIXEL.parent
DEVICES = PIXEL / "private/devices/google"
MODULES = PIXEL / "private/google-modules"
HEADERS = "//common:all_headers_aarch64"
RULES = {}
FLAGS = {}
for device in ("lga", "rango"):
    for line in (DEVICES / device / "device.bazelrc").read_text().splitlines():
        if " --//" in line:
            key, value = line.split(" --")[1].split("=", 1)
            FLAGS[key] = True if value == "True" else value


def label(pkg, name):
    if name.startswith("//"):
        return name if ":" in name else name + ":" + name.rsplit("/", 1)[1]
    return f"//{pkg}:{name.lstrip(':')}"


@functools.cache
def is_package(d):
    return (d / "BUILD.bazel").is_file()


def evaluate(pkg, path):
    def rule(kind, name, **attrs):
        key = label(pkg, name)
        RULES[key] = dict(attrs, kind=kind, pkg=pkg, key=key)
        if "build_setting_default" in attrs:
            FLAGS.setdefault(key, attrs["build_setting_default"])

    def matches(key):
        if key.startswith("//private/devices/google/common:"):
            return key.split(":")[1] in ("soc_is_laguna", "soc_is_laguna_or_later")
        if key == "//build/kernel/kleaf:allow_ddk_unsafe_headers_set":
            return True
        # PowerVR evaluates select() in sources_copts.bzl before defining its settings.
        if pkg.endswith("/powervr"):
            return key == ":lga_production"
        setting = resolve(label(pkg, key))
        for flag, value in setting["flag_values"].items():
            actual = FLAGS[label(setting["pkg"], flag)]
            if isinstance(actual, bool):
                if actual != (value in ("true", "1")):
                    return False
            elif actual != value:
                return False
        return True

    def select(choices):
        for key, value in choices.items():
            if key != "//conditions:default" and matches(key):
                return value
        return choices["//conditions:default"]

    def load(src, *names, **aliases):
        if src.startswith(("@", "//build/", "//private/devices/google/common/")):
            return
        owner, file = label(pkg, src)[2:].split(":")
        symbols = evaluate(owner, PIXEL / owner / file)
        env.update({name: symbols[name] for name in names})
        env.update({name: symbols[orig] for name, orig in aliases.items()})

    def glob(include, exclude=(), **kwargs):
        root = PIXEL / pkg
        files = {f for pat in include if pat.endswith((".c", ".S"))
                 for f in root.glob(pat) if f.is_file()}
        if files:
            for pat in exclude:
                files.difference_update(root.glob(pat))
        return sorted(str(f.relative_to(root)) for f in files
                      if not any(is_package(d)
                                 for d in f.parents if root in d.parents))

    kinds = ("ddk_module ddk_library ddk_headers ddk_config kernel_module_group "
             "filegroup bool_flag label_flag string_flag config_setting alias device_build")
    env = {kind: functools.partial(rule, kind) for kind in kinds.split()}
    env.update(load=load, glob=glob, select=select, native=SimpleNamespace(**env))
    for name in ("package", "checkpatch", "checkpatch_strict", "exports_files",
                 "ddk_uapi_headers", "gki_module", "intree_module"):
        env[name] = lambda *args, **kwargs: None
    tree = ast.parse(path.read_text(), str(path))
    if pkg == "common":
        tree.body = [n for n in tree.body if isinstance(n, ast.Expr)
                     and isinstance(n.value, ast.Call) and n.value.func.id == "ddk_headers"]
    exec(compile(tree, str(path), "exec"), env)
    return env


@functools.cache
def package(pkg):
    root = KERNEL if pkg == "common" else PIXEL / pkg
    evaluate(pkg, root / "BUILD.bazel")


def resolve(key):
    if key not in RULES:
        package(key[2:].split(":")[0])
    r = RULES[key]
    if r["kind"] in ("alias", "label_flag"):
        return resolve(label(r["pkg"], FLAGS.get(key, r.get("actual"))))
    return r


def refs(r, *attrs):
    for attr in attrs:
        for name in r.get(attr, []):
            yield label(r["pkg"], name)


def targets():
    modules = {}

    def visit(key):
        r = resolve(key)
        if r["kind"] == "kernel_module_group":
            for dep in refs(r, "srcs"):
                visit(dep)
        elif r["kind"] in ("ddk_module", "ddk_library") and r["key"] not in modules:
            modules[r["key"]] = r
            for dep in refs(r, "deps"):
                visit(dep)

    for device in ("lga:lga_base", "rango:rango"):
        r = resolve("//private/devices/google/" + device)
        for attr, entries in r.items():
            if attr.endswith(("_modules", "_modules_blocklisted")):
                for key in entries:
                    if key:
                        visit(label(r["pkg"], key))
    return list(modules.values())


def providers(r, *attrs):
    for name in refs(r, *attrs):
        if name.startswith("//build/"):
            continue
        pkg = name[2:].split(":")[0]
        package(pkg)
        if name in RULES:
            yield resolve(name)


def headers(r):
    yield r
    for dep in providers(r, "hdrs", "textual_hdrs"):
        yield from headers(dep)


def includes(r, attr):
    paths = {}
    order = [r]
    for dep in [*providers(r, "deps", "hdrs", "textual_hdrs"), resolve(HEADERS)]:
        order.extend(headers(dep))
    for h in order:
        root = KERNEL if h["pkg"] == "common" else PIXEL / h["pkg"]
        for path in h.get(attr, []):
            paths[root / path] = None
    return list(paths)


@functools.cache
def fragments(key):
    r = resolve(key)
    kconfigs, defconfigs = {}, {}
    parents = [resolve(label(r["pkg"], r["config"]))] if "config" in r else []
    for dep in parents + list(providers(r, "deps", "hdrs", "textual_hdrs")):
        if dep["kind"] in ("ddk_module", "ddk_config", "ddk_library", "ddk_headers"):
            k, d = fragments(dep["key"])
            kconfigs.update(dict.fromkeys(k))
            defconfigs.update(dict.fromkeys(d))
    root = PIXEL / r["pkg"]
    for attr, paths in (("kconfig", kconfigs), ("defconfig", defconfigs)):
        for path in r.get(attr + "s", []):
            paths[root / path] = None
        if attr in r:
            paths[root / r[attr]] = None
    return tuple(kconfigs), tuple(defconfigs)


def sources(r, entries):
    for item in entries:
        if item.startswith(("//", ":")):
            group = resolve(label(r["pkg"], item))
            for path in sources(group, group["srcs"]):
                yield str((Path(group["pkg"]) / path).relative_to(r["pkg"]))
        else:
            yield item


def options(r, asm=False):
    flags = ["-D" + d.replace("$", "$$") for d in r.get("local_defines", [])]
    flags += [f"-I{d}" for d in includes(r, "includes")]
    if asm:
        return flags
    for opt in r.get("copts", []):
        if opt.startswith("$(location "):
            path, = sources(r, [opt[11:-1]])
            opt = str(PIXEL / r["pkg"] / path)
        flags.append(opt.replace("$(ROOT_DIR)", str(PIXEL)))
    return flags


def configure(out, base, mods):
    base.mkdir(parents=True, exist_ok=True)
    prefixes = {"KCONFIG_EXT_MODULES_PREFIX": PIXEL,
                "KCONFIG_SOC_GS_PREFIX": MODULES / "soc/gs",
                "KCONFIG_SOC_RDO_PREFIX": MODULES / "soc/rdo"}
    device_files = {}
    parts = [out / ".config"]
    for device in ("lga", "rango"):
        text = (DEVICES / device / f"Kconfig.ext.{device}").read_text()
        for key, value in prefixes.items():
            text = text.replace(f"$({key})", f"{value}/")
        device_files.update(dict.fromkeys(map(Path, re.findall(r'^source "(.+)"', text, re.M))))
        if not (out / "Kconfig.ext").exists():
            parts.append(DEVICES / device / (device + "_defconfig"))

    kconfigs, defconfigs = {}, {}
    for r in mods:
        k, d = fragments(r["key"])
        kconfigs.update(dict.fromkeys(k))
        defconfigs.update(dict.fromkeys(d))
    (base / "Kconfig.ext").write_text("".join(f'source "{p}"\n' for p in device_files | kconfigs))
    settings = {}
    for part in [*parts, *defconfigs]:
        for line in part.read_text().splitlines():
            match = re.match(r"(?:# )?(CONFIG_\w+)(?:=| is not set)", line)
            if match:
                settings[match[1]] = line
    (base / ".config").write_text("\n".join(settings.values()) + "\n")
    subprocess.run(["make", "-s", "-j1", "-C", KERNEL, f"O={base}", "ARCH=arm64", "LLVM=1",
                    f"KCONFIG_EXT_PREFIX={base}/", *(f"{k}={v}/" for k, v in prefixes.items()),
                    "olddefconfig", "syncconfig"], check=True)
    return kconfigs.keys() - device_files.keys(), defconfigs


def prepare_device(gki):
    out = gki / "device"
    configure(gki, out, [])
    builtins = set(re.findall(r"^CONFIG_\w+=y$", (gki / ".config").read_text(), re.M))
    missing = builtins.difference((out / ".config").read_text().splitlines())
    if missing:
        raise SystemExit("Missing GKI built-ins:\n" + "\n".join(sorted(missing)))
    modules = resolve("//private/devices/google/rango:rango")["module_outs"]
    (out / "modules.list").write_text("".join(f"{m}\n" for m in modules))
    # The device and Pixel builds replace these GKI providers.
    replaced = set(modules) | {"drivers/android/wonder/wonder.ko"}
    with (out / "vmlinux.symvers").open("w") as symvers:
        for line in (gki / "Module.symvers").read_text().splitlines(keepends=True):
            if line.split()[2] + ".ko" not in replaced:
                symvers.write(line)


def write_module(r, root, directory, hidden):
    hyp = r.get("pkvm_el2", False)
    name = "hyp-obj" if hyp else Path(r["out"]).stem
    dest = root / directory
    dest.mkdir(parents=True, exist_ok=True)
    # Separate search roots let the host and EL2 compile files from the same package.
    tree = "nvhe" if hyp else "sources"
    link = root / tree / directory
    link.parent.mkdir(parents=True, exist_ok=True)
    if not link.is_symlink():
        link.symlink_to(PIXEL / r["pkg"])

    generated = dest / "generated"
    generated.mkdir(exist_ok=True)
    config = root / "merged/include/generated/autoconf.h"
    (generated / "autoconf.h").write_text(f'#include "{config}"\n' + "".join(
        f"#undef {symbol}\n#undef {symbol}_MODULE\n" for symbol in hidden))

    # Kleaf hides the other headers of these directories, so search them last.
    linux = " ".join(
        f"{'-idirafter ' if p.relative_to(KERNEL).parts[0] in ('drivers', 'sound') else '-I'}{p}"
        for p in includes(r, "linux_includes"))
    # Trace headers name themselves relative to common/include of a Kleaf tree.
    linux += f" -idirafter {DEVICES.parent}"
    lines = [f"vpath %.c $(srcroot)/{tree}", f"vpath %.S $(srcroot)/{tree}",
             f"src := {PIXEL / r['pkg']}", "include $(srcroot)/merged/include/config/auto.conf",
             *(f"undefine {s}" for s in hidden),
             f"LINUXINCLUDE := {linux} -I$(obj) $(pixel_linuxinclude)"]
    groups = [(None, True, r.get("srcs", []))]
    for key, choices in r.get("conditional_srcs", {}).items():
        groups.extend((key, value, files) for value, files in choices.items())
    objects = []
    for key, value, files in groups:
        for s in sources(r, files):
            if s.endswith((".c", ".S")):
                objects.append((key, value, Path(s).with_suffix(".o")))

    flags = options(r)
    if not hyp:
        lines.append(f"obj-m += {name}.o")
        for dep in providers(r, "deps"):
            if dep.get("pkvm_el2"):
                objects.append((None, True, Path("hyp/kvm_nvhe.o")))
                lines += ["$(obj)/hyp/kvm_nvhe.o: FORCE",
                          "\t$(Q)$(MAKE) $(build)=$(obj)/hyp $@"]
        info = dest / "ddk_modinfo.c"
        info.write_text('#include <linux/compiler.h>\nstatic const char __UNIQUE_ID(built_with)[] '
                        '__used __section(".modinfo") __aligned(1) = "built_with=DDK";\n')
        if len({obj for _, _, obj in objects}) > 1:
            objects.append((None, True, Path("ddk_modinfo.o")))
        else:
            flags = ["-include", str(info)] + flags

    for key, value, obj in objects:
        if obj == Path(name + ".o"):
            continue
        suffix = f"$({key})" if key and value else "y"
        if not value:
            lines.append(f"ifeq ($({key}),)")
        lines.append(f"{name}-{suffix} += {obj}")
        if not value:
            lines.append("endif")
    if hyp:
        lines.append("include $(srctree)/arch/arm64/kvm/hyp/nvhe/Makefile.module")
        for _, _, obj in objects:
            lines.append(f"CFLAGS_{obj.with_suffix('.nvhe.o')} += {shlex.join(flags)}")
    else:
        lines.append("ccflags-y += " + shlex.join(flags))
        lines.append("asflags-y += " + shlex.join(options(r, asm=True)))
    (dest / "Kbuild").write_text("\n".join(lines) + "\n")


def enabled(path):
    return set(re.findall(r"^(CONFIG_\w+)=", path.read_text(), re.M))


def generate(root, mods, kconfigs, defconfigs):
    # A DDK defconfig applies only to its transitive users. In particular the
    # KUnit targets share sources with production modules but enable mocks.
    owner = {}
    for p in kconfigs:
        for sym in re.findall(r"^(?:menu)?config\s+(\w+)", p.read_text(), re.M):
            owner["CONFIG_" + sym] = p
    for p in defconfigs:
        owner.update(dict.fromkeys(enabled(p), p))

    active = enabled(root / "merged/.config")
    disabled = enabled(root.parent / ".config") - active
    top = ["export pixel_linuxinclude := $(LINUXINCLUDE)",
           "subdir-ccflags-y += -D__ANDROID_COMMON_KERNEL__ -Wmissing-declarations "
           "-Wmissing-prototypes"]
    for r in mods:
        if r.get("pkvm_el2"):
            continue
        name = Path(r["out"]).stem
        top.append(f"obj-m += {name}/")
        libraries = [d for d in providers(r, "deps") if d.get("pkvm_el2")]
        for m in [r, *libraries]:
            k, d = fragments(m["key"])
            hidden = sorted(disabled | {s for s in owner.keys() & active if owner[s] not in k + d})
            directory = name if m is r else name + "/hyp"
            write_module(m, root, directory, hidden)
    (root / "Kbuild").write_text("\n".join(top) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="configured arm64 kernel output directory")
    parser.add_argument("--device", action="store_true", help="prepare the Rango mixed build")
    parser.add_argument("--build", action="store_true", help="also run the external module build")
    args = parser.parse_args()
    out = args.out.resolve()
    if args.device:
        prepare_device(out)
        return
    mods = targets()
    generate(out / "pixel", mods, *configure(out, out / "pixel/merged", mods))
    if args.build:
        subprocess.run(["make", "-C", KERNEL, f"O={out}", "ARCH=arm64", "LLVM=1",
                        f"M={out}/pixel", "modules"], check=True)


if __name__ == "__main__":
    main()
