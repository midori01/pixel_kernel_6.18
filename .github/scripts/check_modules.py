#!/usr/bin/env python3
"""Check that prebuilt modules can link against a freshly built kernel."""
import struct
import sys
from pathlib import Path


class Module:
    def __init__(self, path):
        self.path = path
        self.data = data = path.read_bytes()
        shoff, = struct.unpack_from("<Q", data, 0x28)
        shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 0x3A)
        headers = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * shentsize) for i in range(shnum)]
        names = self._body(headers[shstrndx])
        self.sections = {self._string(names, h[0]): h for h in headers}
        self.exports, self.undefined = set(), set()
        symtab = self.sections[".symtab"]
        strings = self._body(headers[symtab[6]])
        for name, info, _, shndx, _, _ in struct.iter_unpack("<IBBHQQ", self._body(symtab)):
            name = self._string(strings, name)
            if name.startswith("__ksymtab_") and shndx:
                self.exports.add(name[len("__ksymtab_"):])
            elif name and not shndx and info >> 4 == 1:
                self.undefined.add(name)

    @staticmethod
    def _string(table, offset):
        return table[offset:table.index(b"\0", offset)].decode()

    def _body(self, header):
        return b"" if header[1] == 8 else self.data[header[4]:header[4] + header[5]]

    def section(self, name):
        return self._body(self.sections[name]) if name in self.sections else b""

    def versions(self):
        found = {}
        for crc, name in struct.iter_unpack("<Q56s", self.section("__versions")):
            found[name.split(b"\0")[0].decode()] = crc & 0xFFFFFFFF
        crcs = [c for c, in struct.iter_unpack("<I", self.section("__version_ext_crcs"))]
        names = self.section("__version_ext_names").split(b"\0")
        found.update((n.decode(), c) for n, c in zip(names, crcs))
        found.pop("", None)
        return found

    def vermagic(self):
        for entry in self.section(".modinfo").split(b"\0"):
            if entry.startswith(b"vermagic="):
                return entry[9:].decode().strip()
        return ""


def main():
    symvers, vermagic, directory = sys.argv[1:4]
    kernel = {}
    for line in Path(symvers).read_text().splitlines():
        crc, name = line.split("\t")[:2]
        kernel[name] = int(crc, 16)
    files = {p.name: p for p in Path(directory).rglob("*.ko")}
    lists = list(Path(directory).rglob("*.modules.load"))
    loaded = {Path(line).name for path in lists for line in path.read_text().split()}
    if len(lists) != 3 or loaded - set(files):
        sys.exit(f"FAILED: incomplete prebuilts, {len(lists)} load lists, missing {sorted(loaded - set(files))}")
    print(f"not loaded, skipped: {len(set(files) - loaded)}")
    modules = [Module(files[name]) for name in sorted(loaded)]
    exported = set().union(*(m.exports for m in modules))
    expected = Path(vermagic).read_text().strip()
    wrong, missing, magic, unversioned, duplicate, used = {}, {}, [], {}, {}, set()
    for module in modules:
        name = module.path.name
        # With modversions the kernel ignores the release, the first word
        if module.vermagic().split()[1:] != expected.split()[1:]:
            magic.append(name)
        for symbol in module.exports & set(kernel):
            duplicate.setdefault(symbol, []).append(name)
        versions = module.versions()
        for symbol in module.undefined - set(versions):
            unversioned.setdefault(symbol, []).append(name)
        for symbol, crc in versions.items():
            if symbol in kernel:
                used.add(symbol)
                if kernel[symbol] != crc:
                    wrong.setdefault(symbol, []).append(name)
            elif symbol not in exported:
                missing.setdefault(symbol, []).append(name)

    print(f"modules: {len(modules)}, kernel symbols used: {len(used)}, kernel exports: {len(kernel)}")
    print(f"kernel vermagic: {expected}")
    if magic:
        print(f"vermagic mismatch: {len(magic)} modules, for example {magic[0]}")
    for title, table in (("CRC mismatch", wrong), ("missing symbol", missing), ("symbol without version", unversioned),
                         ("exported twice", duplicate)):
        print(f"{title}: {len(table)}")
        for symbol in sorted(table)[:40]:
            print(f"  {symbol} ({len(table[symbol])} modules, {table[symbol][0]})")
    if not modules or not used or magic or wrong or missing or unversioned or duplicate:
        sys.exit("FAILED: the prebuilt modules do not match this kernel")
    print("PASSED: every prebuilt module matches this kernel")


if __name__ == "__main__":
    main()
