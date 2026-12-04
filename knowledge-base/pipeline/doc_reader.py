"""Minimal pure-Python reader for legacy Word 97-2003 .doc files.

No antiword / LibreOffice is available in the build environment, so the text
is read straight from the OLE container using the documented piece table
(FIB.fcClx -> Clx -> PlcPcd). Field instructions (between 0x13 and 0x14) are
dropped; field results are kept. Files that are really RTF/HTML with a .doc
extension are detected and handled separately.
"""
from __future__ import annotations

import re
import struct

import olefile


def _clean(t: str) -> str:
    # drop field instructions: \x13 instr \x14 result \x15  -> result
    out, depth_instr = [], []
    for ch in t:
        if ch == "\x13":
            depth_instr.append(True)
            continue
        if ch == "\x14":
            if depth_instr:
                depth_instr[-1] = False
            continue
        if ch == "\x15":
            if depth_instr:
                depth_instr.pop()
            continue
        if depth_instr and depth_instr[-1]:
            continue
        out.append(ch)
    t = "".join(out)
    t = t.replace("\r", "\n").replace("\x07", "\t").replace("\x0b", "\n").replace("\x0c", "\n\f\n")
    t = re.sub(r"[\x00-\x08\x0e-\x1f]", "", t)
    return t


def read_doc(path: str) -> dict:
    with open(path, "rb") as f:
        head = f.read(8)
    if head.startswith(b"{\\rtf"):
        raw = open(path, "rb").read().decode("latin-1")
        txt = re.sub(r"\\[a-z]+-?\d* ?|[{}]", " ", raw)
        return {"text": txt, "format": "rtf-as-doc", "pages": None}
    if head[:5].lower() in (b"<html", b"<!doc") or head[:3] == b"\xef\xbb\xbf":
        raw = open(path, "rb").read().decode("utf-8", "replace")
        return {"text": re.sub(r"<[^>]+>", " ", raw), "format": "html-as-doc", "pages": None}
    ole = olefile.OleFileIO(path)
    wd = ole.openstream("WordDocument").read()
    ident, = struct.unpack_from("<H", wd, 0)
    if ident != 0xA5EC:
        raise ValueError(f"not a Word 97 document (wIdent={ident:#x})")
    flags, = struct.unpack_from("<H", wd, 0x0A)
    if flags & 0x0100:
        raise PermissionError("document is encrypted (fEncrypted)")
    table_name = "1Table" if flags & 0x0200 else "0Table"
    table = ole.openstream(table_name).read()
    fcClx, lcbClx = struct.unpack_from("<II", wd, 0x01A2)
    clx = table[fcClx:fcClx + lcbClx]
    i = 0
    while i < len(clx) and clx[i] == 0x01:  # skip Prc
        cb, = struct.unpack_from("<H", clx, i + 1)
        i += 3 + cb
    if i >= len(clx) or clx[i] != 0x02:
        raise ValueError("piece table not found")
    lcb, = struct.unpack_from("<I", clx, i + 1)
    plc = clx[i + 5:i + 5 + lcb]
    n = (lcb - 4) // 12
    cps = struct.unpack_from(f"<{n + 1}I", plc, 0)
    parts = []
    for k in range(n):
        off = 4 * (n + 1) + 8 * k
        fc, = struct.unpack_from("<I", plc, off + 2)
        cnt = cps[k + 1] - cps[k]
        if fc & 0x40000000:
            start = (fc & ~0x40000000) // 2
            parts.append(wd[start:start + cnt].decode("cp1252", "replace"))
        else:
            parts.append(wd[fc:fc + 2 * cnt].decode("utf-16-le", "replace"))
    ole.close()
    return {"text": _clean("".join(parts)), "format": "word97", "pages": None}


if __name__ == "__main__":
    import sys
    r = read_doc(sys.argv[1])
    print(r["format"], len(r["text"]))
    print(r["text"][:1500])
