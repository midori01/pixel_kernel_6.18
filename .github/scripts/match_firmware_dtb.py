#!/usr/bin/env python3
"""Give the CPM GPIO controller the layout of the Android 17 beta firmware.

Its device tree reserves pads 0-7, the GrapheneOS one only pads 0-5. The
driver reads every pad that is not reserved, so drop pads 6 and 7. The tree
is edited in place, removed cells become FDT_NOP. Trees that already have this
layout are left alone, any other layout is an error.
"""
import struct
import sys

NODE = b"pinctrl@5280000"
PADS = 2


def edit(image, base):
    """Change the tree at base, return whether that was necessary."""
    _, struct_off, strings = struct.unpack_from(">3I", image, base + 4)
    pos, depth, node, props = base + struct_off, 0, 0, {}

    while True:
        token = struct.unpack_from(">I", image, pos)[0]
        pos += 4
        if token == 1:
            end = image.index(b"\0", pos)
            depth += 1
            if depth == 2 and image[pos:end] == NODE:
                node = depth
            pos = (end + 4) & ~3
        elif token == 2:
            node = 0 if node == depth else node
            depth -= 1
        elif token == 3:
            length, name = struct.unpack_from(">2I", image, pos)
            start = base + strings + name
            if node == depth and node:
                props[bytes(image[start:image.index(b"\0", start)])] = pos, length
            pos = (pos + 8 + length + 3) & ~3
        elif token == 9:
            break

    def cells(name):
        at, length = props[name]
        return list(struct.unpack_from(f">{length // 4}I", image, at + 8))

    reserved, pads = cells(b"gpio-reserved-ranges"), cells(b"irq-pad-mapping")
    assert b"interrupts-extended" not in props and len(cells(b"interrupts")) == len(pads) * 4
    if reserved == [0, 8] and min(pads) >= 8:
        return False
    assert reserved == [0, 6] and pads[:PADS] == [6, 7] and min(pads[PADS:]) >= 8, (reserved, pads)
    struct.pack_into(">2I", image, props[b"gpio-reserved-ranges"][0] + 8, 0, 8)
    for name, drop in ((b"irq-pad-mapping", PADS), (b"interrupts", PADS * 4)):
        values = cells(name)
        at = props[name][0]
        struct.pack_into(">I", image, at, len(values[drop:]) * 4)
        struct.pack_into(f">{len(values)}I", image, at + 8, *values[drop:], *[4] * drop)
    return True


path = sys.argv[1]
image = bytearray(open(path, "rb").read())
trees = changed = pos = 0
while (pos := image.find(b"\xd0\x0d\xfe\xed", pos)) >= 0:
    size = struct.unpack_from(">I", image, pos + 4)[0]
    if size > 100000 and pos + size <= len(image):
        changed += edit(image, pos)
        trees += 1
        pos += size
    else:
        pos += 4
assert trees == 2, trees
open(path, "wb").write(image)
print(f"{path}: {changed} of {trees} device trees changed")
