#!/usr/bin/env python3
"""Extract the module signing certificate embedded in a prebuilt kernel image."""
import ssl
import sys
from pathlib import Path

image, system_map, output = sys.argv[1:4]
symbols = {}
for line in Path(system_map).read_text().splitlines():
    address, _, name = line.split()[:3]
    symbols.setdefault(name, int(address, 16))
start, end = (symbols[s] - symbols["_text"] for s in ("__cert_list_start", "__cert_list_end"))
der = Path(image).read_bytes()[start:end]
length = 4 + int.from_bytes(der[2:4], "big")
if der[:2] != b"\x30\x82" or any(der[length:]):
    sys.exit("expected exactly one certificate in the prebuilt image")
Path(output).write_text(ssl.DER_cert_to_PEM_cert(der[:length]))
