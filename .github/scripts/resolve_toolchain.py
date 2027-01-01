#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""List the Rango toolchain assets and their pinned Gitiles archives."""

from pathlib import Path
import re
import xml.etree.ElementTree as ET


manifest = ET.parse(".github/toolchain.xml")
projects = {p.get("path"): p.attrib for p in manifest.iter("project")}
constants = Path("bazel/constants.scl").read_text()
versions = dict(re.findall(r'^(\w+_VERSION)="([^"]+)"$', constants, re.M))


def archive(project, path=""):
    pin = projects[project]
    revision = pin["revision"]
    url = f"https://android.googlesource.com/{pin['name']}/+archive/{revision}"
    if path:
        url += "/" + path
    return revision[:12], url + ".tar.gz"


clang = versions["CLANG_VERSION"]
rust = versions["RUSTC_VERSION"]
rev, url = archive("prebuilts/clang/host/linux-x86", "clang-" + clang)
print("clang", f"clang-{clang}-{rev}.tar.gz", url)
rev, url = archive("prebuilts/rust-toolchain/linux-musl-x86", rust)
print("rust", f"rust-{rust}-{rev}.tar.gz", url)
rev, url = archive("prebuilts/kernel-build-tools", "linux_musl-x86")
libc_rev, libc_url = archive("prebuilts/build-tools", "sysroots/x86_64-unknown-linux-musl")
print("build-tools", f"build-tools-{rev}-{libc_rev}.tar.gz", url, libc_url)
rev, url = archive("prebuilts/clang-tools", "linux-x86")
print("clang-tools", f"clang-tools-{rev}.tar.gz", url)
rev, url = archive("external/dwarves")
print("pahole", f"pahole-{rev}.tar.gz", url)
