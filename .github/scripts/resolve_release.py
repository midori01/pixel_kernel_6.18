#!/usr/bin/env python3
"""Find the kernel source and toolchain that belong to a GrapheneOS release.

The prebuilt modules name the kernel commit they were built with. A manifest
can already be newer than the modules of the same release, so the pins come
from the newest manifest that has exactly this commit.
"""
import hashlib
import json
import os.path
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ElementTree

RAW = "https://raw.githubusercontent.com"
AOSP = "https://android.googlesource.com"
RELEASES = "https://releases.grapheneos.org"


def fail(message):
    sys.exit(f"::error::{message}")


def fetch(url):
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return b""
            reason = error
        except OSError as error:
            reason = error
        time.sleep(5 * attempt)
    fail(f"{url}: {reason}")


def modules_pins(config, release):
    base = f"{RAW}/{config['prebuilts_repo']}/{release}/grapheneos/{config['device']}"
    names = fetch(f"{base}/vendor_kernel_boot.modules.load")
    if not names:
        fail(f"GrapheneOS has not published kernel modules for {release}")
    module = fetch(f"{base}/{os.path.basename(names.split()[0].decode())}")
    series = re.escape(config["kernel_repo"].rsplit("-", 1)[1])
    found = re.search(rf"vermagic=({series}\.\d+)(-android\d+-\d+-g([0-9a-f]{{12}})-{config['device']})-4k "
                      r"[ -~]*RANDSTRUCT_([0-9a-f]{64})\0".encode(), module)
    if not found:
        fail(f"The modules of {release} are not built for this kernel series")
    version, localversion, commit, seed = (group.decode() for group in found.groups())
    if hashlib.sha256(hashlib.sha256(localversion.encode()).hexdigest().encode()).hexdigest() != seed:
        fail(f"The structure randomization seed of {release} cannot be reproduced")
    return version, localversion, commit, seed


def manifest_pins(config, release, commit):
    refs = subprocess.run(["git", "ls-remote", "--tags", "--refs", f"https://github.com/{config['manifest_repo']}"],
                          check=True, capture_output=True, text=True).stdout
    names = re.findall(rf"\trefs/tags/(\d{{10}}(?:-{config['family']})?)$", refs, re.M)
    for name in sorted((n for n in names if n[:10] <= release), reverse=True):
        manifest = fetch(f"{RAW}/{config['manifest_repo']}/{name}/aosp_manifest.xml")
        pins = {p.get("name"): p.get("revision") for p in ElementTree.fromstring(manifest or "<manifest/>").iter("project")}
        if (pins.get(config["kernel_repo"].split("/")[1]) or "").startswith(commit):
            return pins
    fail(f"No manifest has the kernel commit {commit} of {release}")


def main():
    with open(sys.argv[1]) as file:
        config = json.load(file)
    release = sys.argv[2].strip() or fetch(f"{RELEASES}/{config['device']}-stable").decode().split(" ")[0]
    if not re.fullmatch(r"\d{10}", release):
        fail(f"Not a GrapheneOS release: {release!r}")
    version, localversion, commit, seed = modules_pins(config, release)
    pins = manifest_pins(config, release, commit)
    commit = pins[config["kernel_repo"].split("/")[1]]
    constants = fetch(f"{RAW}/{config['kernel_repo']}/{commit}/bazel/constants.scl").decode()
    tools = dict(re.findall(r'^(CLANG_VERSION|RUSTC_VERSION) *= *"([\w.]+)"$', constants, re.M))
    if len(tools) != 2:
        fail(f"No toolchain versions in the kernel source {commit}")
    config.update({
        "release": release,
        "kernel_version": version,
        "kernel_commit": commit,
        "localversion": localversion,
        "randstruct_hash": seed,
        "clang_version": tools["CLANG_VERSION"],
        "clang_commit": pins.get("platform/prebuilts/clang/host/linux-x86", ""),
        "rust_version": tools["RUSTC_VERSION"],
        "rust_commit": pins.get("platform/prebuilts/rust-toolchain/linux-x86", ""),
        "build_tools_commit": pins.get("kernel/prebuilts/build-tools", ""),
        "clang_tools_commit": pins.get(config["clang_tools_repo"].split("/")[1], ""),
    })
    for key, value in config.items():
        if not re.fullmatch(r"[\w./-]+", value):
            fail(f"Unexpected {key}: {value!r}")
        if key.endswith("_commit") and not re.fullmatch(r"[0-9a-f]{40}", value):
            fail(f"{key} is not a commit: {value!r}")

    def asset(item, name, url):
        return {"item": item, "asset": f"{name}.tar.gz", "url": url}

    device, github = config["device"], "https://codeload.github.com"
    assets = [
        asset("clang", f"clang-{config['clang_version']}-{config['clang_commit'][:12]}",
              f"{AOSP}/platform/prebuilts/clang/host/linux-x86/+archive/{config['clang_commit']}/clang-{config['clang_version']}.tar.gz"),
        asset("rust", f"rust-{config['rust_version']}-{config['rust_commit'][:12]}",
              f"{AOSP}/platform/prebuilts/rust-toolchain/linux-x86/+archive/{config['rust_commit']}/{config['rust_version']}.tar.gz"),
        asset("build-tools", f"build-tools-{config['build_tools_commit'][:12]}",
              f"{AOSP}/kernel/prebuilts/build-tools/+archive/{config['build_tools_commit']}/linux_musl-x86.tar.gz"),
        asset("clang-tools", f"clang-tools-{config['clang_tools_commit'][:12]}",
              f"{github}/{config['clang_tools_repo']}/tar.gz/{config['clang_tools_commit']}"),
        asset("kernel", f"kernel-{commit[:12]}", f"{github}/{config['kernel_repo']}/tar.gz/{commit}"),
        asset("prebuilts", f"prebuilts-{device}-{release}",
              f"{github}/{config['prebuilts_repo']}/tar.gz/refs/tags/{release}"),
        asset("partitions", f"partitions-{device}-{release}", f"{RELEASES}/{device}-ota_update-{release}.zip"),
    ]
    print(json.dumps({"config": config, "assets": assets}))


if __name__ == "__main__":
    main()
