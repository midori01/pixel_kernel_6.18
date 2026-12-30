#!/usr/bin/env python3
"""Compare the structure layouts in the BTF of two kernel images."""
import struct
import sys
from pathlib import Path

PTR, ARRAY, STRUCT, UNION = 2, 3, 4, 5
MODIFIERS = {8, 9, 10, 11, 18}
EXTRA = {1: 4, 3: 12, 14: 4, 17: 4}
PER_ITEM = {4: 12, 5: 12, 6: 8, 13: 8, 15: 12, 19: 12}


class Btf:
    def __init__(self, path):
        data = Path(path).read_bytes()
        start = -1
        while True:
            start = data.find(b"\x9f\xeb\x01\x00", start + 1)
            if start < 0:
                sys.exit(f"{path}: no kernel BTF found")
            _, _, _, hdr, toff, tlen, soff, slen = struct.unpack_from("<HBBIIIII", data, start)
            if hdr == 24 and tlen > 1 << 20 and soff == toff + tlen:
                break
        base = start + hdr
        self.strings = data[base + soff:base + soff + slen]
        self.types = [None]
        pos, end = base + toff, base + toff + tlen
        while pos < end:
            name, info, size = struct.unpack_from("<III", data, pos)
            pos += 12
            kind, vlen, flag = info >> 24 & 31, info & 0xFFFF, info >> 31
            length = EXTRA.get(kind, 0) + PER_ITEM.get(kind, 0) * vlen
            body = data[pos:pos + length] if kind in (ARRAY, STRUCT, UNION) else b""
            self.types.append((name, kind, flag, size, body))
            pos += length

    def name(self, offset):
        return self.strings[offset:self.strings.index(b"\0", offset)].decode()

    def size(self, kind):
        while self.types[kind] and self.types[kind][1] in MODIFIERS:
            kind = self.types[kind][3]
        if not self.types[kind]:
            return 0
        _, what, _, size, body = self.types[kind]
        if what == ARRAY:
            element, _, count = struct.unpack("<III", body)
            return count * self.size(element)
        return 8 if what == PTR else size

    def members(self, body, flag, base=0):
        for name, kind, offset in struct.iter_unpack("<III", body):
            width = offset >> 24 if flag else 0
            offset = base + (offset & 0xFFFFFF if flag else offset)
            if name:
                yield self.name(name), offset, width or self.size(kind) * 8
                continue
            while self.types[kind][1] in MODIFIERS:
                kind = self.types[kind][3]
            _, inner, inner_flag, _, inner_body = self.types[kind]
            if inner in (STRUCT, UNION):
                yield from self.members(inner_body, inner_flag, offset)

    def layouts(self):
        found = {}
        for entry in self.types[1:]:
            name, kind, flag, size, body = entry
            if name and kind in (STRUCT, UNION):
                layout = (size, tuple(self.members(body, flag)))
                found.setdefault((kind, self.name(name)), set()).add(layout)
        return found


# Local to fs/readdir.c, extended by SUSFS
PRIVATE = {
    "getdents_callback", "getdents_callback64",
    "compat_getdents_callback", "compat_readdir_callback",
}


def compatible(old, new):
    return old[0] == new[0] and set(old[1]) <= set(new[1])


def main():
    old, new = Btf(sys.argv[1]).layouts(), Btf(sys.argv[2]).layouts()
    common = [k for k in old if k in new and k[1] not in PRIVATE]
    changed = [k for k in common if not all(any(compatible(a, b) for b in new[k]) for a in old[k])
               or not all(any(compatible(a, b) for a in old[k]) for b in new[k])]
    print(f"structures: {len(old)} prebuilt, {len(new)} built, {len(common)} in both")
    print(f"changed layouts: {len(changed)}")
    for kind, name in sorted(changed, key=lambda k: k[1])[:60]:
        a, b = min(old[kind, name]), min(new[kind, name])
        print(f"  {'struct' if kind == STRUCT else 'union'} {name}: size {a[0]} -> {b[0]}")
    if len(common) < 1000:
        sys.exit("FAILED: too few structures to compare")
    if changed:
        sys.exit("FAILED: structure layouts differ from the prebuilt kernel")
    print("PASSED: every shared structure has the same layout")


if __name__ == "__main__":
    main()
