#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check the external modules and summarize the first compiler error in each source."""

from collections import defaultdict
from pathlib import Path
import re
import subprocess
import sys


out = Path("out/device/pixel")
missing = []
built = 0
if out.is_dir():
    from gen_kbuild import targets

    release = Path("out/include/config/kernel.release").read_text().strip()
    for driver in targets():
        if driver.get("pkvm_el2"):
            continue
        mod = Path(driver["out"])
        path = out / mod.stem / mod
        if not path.is_file():
            missing.append(f"{mod} missing")
            continue
        info = subprocess.run(["modinfo", "-F", "vermagic", path], text=True, stdout=subprocess.PIPE)
        if info.returncode or not info.stdout.startswith(release + " "):
            missing.append(f"{mod} invalid vermagic")
            continue
        built += 1

hyp = (out / "arm_smmu_v3_kvm/hyp/kvm_nvhe.o").is_file()
total = built + int(hyp)
if out.is_dir() and not hyp:
    missing.append("kvm_nvhe.o missing")

errors = defaultdict(dict)
for line in sys.stdin:
    match = re.search(r"([\w./+-]+\.(?:[chS]|rs)):(\d+):\d+: (?:fatal )?error: (.*)", line)
    if match:
        path = Path(match[1])
        base = out if path.parts[0] in ("sources", "nvhe") else out.parent
        name = str((base / path).resolve()).removeprefix(str(Path.cwd()) + "/")
        errors[name].setdefault(match[2], match[3].strip())

print(f"{total} of 312 driver targets build ({built} modules, EL2 {'built' if hyp else 'missing'}).\n")
if errors:
    print("| File | Errors | First error |\n| --- | --- | --- |")
for name, found in sorted(errors.items(), key=lambda item: -len(item[1])):
    line, message = next(iter(found.items()))
    print(f"| `{name}` | {len(found)} | {line}: `{message.replace('|', chr(92) + '|')}` |")
if missing:
    print("\n<details><summary>Missing or incompatible outputs</summary>\n")
    print("\n".join(f"- {item}" for item in missing))
    print("\n</details>")
sys.exit(bool(missing) or total != 312)
