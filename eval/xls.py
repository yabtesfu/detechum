"""Minimal reader of a BIFF8 .xls file (Excel 97 to 2003), standard library only.

Used for the list of texts of TECCL (corpora.teccl). Reads the shared strings and the text and number cells of
every sheet; formulas, dates and styles are not interpreted (a date or time stays a number).
"""

import struct
def ole_stream(data, name):
    ssz = 1 << struct.unpack_from("<H", data, 30)[0]
    nfat, dir_start = struct.unpack_from("<I", data, 44)[0], struct.unpack_from("<I", data, 48)[0]
    mini_cut, mfat_start, nmfat = struct.unpack_from("<III", data, 56)
    difat_start, ndifat = struct.unpack_from("<II", data, 68)
    sec = lambda i: data[512 + i * ssz: 512 + (i + 1) * ssz]
    difat = list(struct.unpack_from("<109I", data, 76))
    s = difat_start
    for _ in range(ndifat):
        d = struct.unpack(f"<{ssz//4}I", sec(s)); difat += d[:-1]; s = d[-1]
    fat = []
    for i in difat[:nfat]: fat += struct.unpack(f"<{ssz//4}I", sec(i))
    def chain(start):
        out, i = [], start
        while i < 0xFFFFFFFA: out.append(i); i = fat[i]
        return out
    dirs = b"".join(sec(i) for i in chain(dir_start))
    for k in range(len(dirs) // 128):
        e = dirs[k*128:(k+1)*128]; nl = struct.unpack_from("<H", e, 64)[0]
        if e[:max(0, nl-2)].decode("utf-16le") == name:
            start, size = struct.unpack_from("<II", e, 116)
            return b"".join(sec(i) for i in chain(start))[:size]
    raise KeyError(name)

def cells(path):
    wb = ole_stream(open(path, "rb").read(), "Workbook")
    recs, p = [], 0
    while p + 4 <= len(wb):
        rid, ln = struct.unpack_from("<HH", wb, p); recs.append((rid, wb[p+4:p+4+ln])); p += 4 + ln
    # SST with CONTINUE: build list of chunks
    sst, out, sheet = [], {}, -1
    for idx, (rid, body) in enumerate(recs):
        if rid == 0x00FC:
            chunks = [body]; j = idx + 1
            while recs[j][0] == 0x003C: chunks.append(recs[j][1]); j += 1
            ci, pos = 0, 8; n = struct.unpack_from("<I", body, 4)[0]
            def need(k):
                nonlocal ci, pos
                if pos + k > len(chunks[ci]) and pos >= len(chunks[ci]): ci += 1; pos = 0
            for _ in range(n):
                need(3); ln, flag = struct.unpack_from("<HB", chunks[ci], pos); pos += 3
                rt = ext = 0
                if flag & 8: rt = struct.unpack_from("<H", chunks[ci], pos)[0]; pos += 2
                if flag & 4: ext = struct.unpack_from("<I", chunks[ci], pos)[0]; pos += 4
                s, left, wide = "", ln, flag & 1
                while left:
                    if pos >= len(chunks[ci]): ci += 1; pos = 0; wide = chunks[ci][0] & 1; pos = 1
                    avail = (len(chunks[ci]) - pos) // (2 if wide else 1); k = min(left, avail)
                    raw = chunks[ci][pos:pos + k * (2 if wide else 1)]
                    s += raw.decode("utf-16le" if wide else "latin-1"); pos += len(raw); left -= k
                skip = 4 * rt + ext
                while skip:
                    if pos >= len(chunks[ci]): ci += 1; pos = 0
                    k = min(skip, len(chunks[ci]) - pos); pos += k; skip -= k
                sst.append(s)
        elif rid == 0x0809 and struct.unpack_from("<H", body, 2)[0] == 0x10: sheet += 1
        elif rid == 0x00FD: r, c, _, i = struct.unpack_from("<HHHI", body); out[(sheet, r, c)] = sst[i]
        elif rid == 0x0203: r, c, _, v = struct.unpack_from("<HHHd", body); out[(sheet, r, c)] = v
        elif rid == 0x027E:
            r, c, _, rk = struct.unpack_from("<HHHI", body)
            v = struct.unpack("<d", struct.pack("<Q", (rk & 0xFFFFFFFC) << 32))[0] if not rk & 2 else (rk >> 2)
            out[(sheet, r, c)] = v / 100 if rk & 1 else v
    return out


def rows(path, sheet: int = 0) -> list[list]:
    """The rows of one sheet, each a list of cell values (None where a cell is empty)."""
    c = cells(path)
    keys = [k for k in c if k[0] == sheet]
    if not keys:
        return []
    width = max(k[2] for k in keys) + 1
    return [[c.get((sheet, r, i)) for i in range(width)] for r in range(max(k[1] for k in keys) + 1)]
