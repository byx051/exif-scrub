import argparse
import struct
import sys
from pathlib import Path

from . import __version__

TAGS = {0x010F: "make", 0x0110: "model", 0x0131: "software", 0x0132: "datetime", 0x013B: "artist", 0x8298: "copyright"}
TYPE_SIZE = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8}
STRIP_MARKERS = {0xE1, 0xED, 0xFE}
STRIP_CHUNKS = {b"tEXt", b"iTXt", b"zTXt", b"eXIf", b"tIME"}


def read_ifd(tiff, offset, endian):
    out = {}
    if offset + 2 > len(tiff):
        return out
    (count,) = struct.unpack_from(endian + "H", tiff, offset)
    for i in range(count):
        base = offset + 2 + i * 12
        if base + 12 > len(tiff):
            break
        tag, typ, n = struct.unpack_from(endian + "HHI", tiff, base)
        size = TYPE_SIZE.get(typ, 1) * n
        data_off = base + 8 if size <= 4 else struct.unpack_from(endian + "I", tiff, base + 8)[0]
        raw = tiff[data_off:data_off + size]
        if typ == 2:
            val = raw.rstrip(b"\0").decode("latin-1", "replace")
        elif typ == 3:
            val = struct.unpack_from(endian + "H" * n, raw) if len(raw) >= 2 * n else ()
        elif typ == 4:
            val = struct.unpack_from(endian + "I" * n, raw) if len(raw) >= 4 * n else ()
        elif typ == 5:
            nums = struct.unpack_from(endian + "I" * (2 * n), raw) if len(raw) >= 8 * n else ()
            val = tuple(nums[j] / nums[j + 1] if nums[j + 1] else 0 for j in range(0, len(nums), 2))
        else:
            val = raw
        out[tag] = val
    return out


def gps_to_decimal(dms, ref):
    if len(dms) != 3:
        return None
    d = dms[0] + dms[1] / 60 + dms[2] / 3600
    return round(-d if ref in ("S", "W") else d, 6)


def parse_exif(app1):
    if not app1.startswith(b"Exif\0\0"):
        return {}
    tiff = app1[6:]
    endian = "<" if tiff[:2] == b"II" else ">"
    (ifd0,) = struct.unpack_from(endian + "I", tiff, 4)
    tags = read_ifd(tiff, ifd0, endian)
    info = {name: tags[t] for t, name in TAGS.items() if t in tags and isinstance(tags[t], str) and tags[t]}
    if 0x8825 in tags and tags[0x8825]:
        g = read_ifd(tiff, tags[0x8825][0], endian)
        lat = gps_to_decimal(g.get(2, ()), g.get(1, "N"))
        lon = gps_to_decimal(g.get(4, ()), g.get(3, "E"))
        if lat is not None and lon is not None:
            info["gps"] = f"{lat}, {lon}"
    return info


def jpeg_segments(data):
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a jpeg")
    i = 2
    while i < len(data) - 1:
        if data[i] != 0xFF:
            raise ValueError("corrupt jpeg")
        marker = data[i + 1]
        if marker == 0xDA:
            yield marker, i, len(data)
            return
        (length,) = struct.unpack(">H", data[i + 2:i + 4])
        yield marker, i, i + 2 + length
        i += 2 + length


def scan_jpeg(data):
    found, info = [], {}
    for marker, start, end in jpeg_segments(data):
        if marker == 0xE1:
            body = data[start + 4:end]
            kind = "exif" if body.startswith(b"Exif") else "xmp" if b"adobe" in body[:40] else "app1"
            found.append((kind, end - start))
            if kind == "exif":
                info.update(parse_exif(body))
        elif marker == 0xED:
            found.append(("iptc", end - start))
        elif marker == 0xFE:
            found.append(("comment", end - start))
    return found, info


def strip_jpeg(data):
    out = bytearray(b"\xff\xd8")
    for marker, start, end in jpeg_segments(data):
        if marker not in STRIP_MARKERS:
            out += data[start:end]
    return bytes(out)


def png_chunks(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a png")
    i = 8
    while i < len(data):
        (length,) = struct.unpack(">I", data[i:i + 4])
        kind = data[i + 4:i + 8]
        yield kind, i, i + 12 + length
        i += 12 + length


def scan_png(data):
    found = [(k.decode(), e - s) for k, s, e in png_chunks(data) if k in STRIP_CHUNKS]
    return found, {}


def strip_png(data):
    out = bytearray(data[:8])
    for kind, s, e in png_chunks(data):
        if kind not in STRIP_CHUNKS:
            out += data[s:e]
    return bytes(out)


def handle(path, write, suffix):
    data = path.read_bytes()
    is_png = data[:4] == b"\x89PNG"
    found, info = (scan_png if is_png else scan_jpeg)(data)
    total = sum(n for _, n in found)
    print(f"\n{path}")
    if not found:
        print("  clean, no metadata found")
        return 0
    for kind, n in found:
        print(f"  {kind:<8} {n:>7} bytes")
    for k, v in info.items():
        flag = "  <- location!" if k == "gps" else ""
        print(f"  {k:<8} {v}{flag}")
    if write:
        clean = (strip_png if is_png else strip_jpeg)(data)
        target = path if suffix == "" else path.with_name(path.stem + suffix + path.suffix)
        target.write_bytes(clean)
        print(f"  stripped {total} bytes -> {target}")
    return 1


def main():
    p = argparse.ArgumentParser(prog="exif-scrub", description="find and remove hidden metadata (gps, camera, timestamps) from jpeg and png files")
    p.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("paths", nargs="+", type=Path)
    p.add_argument("--strip", action="store_true", help="write cleaned copies")
    p.add_argument("--in-place", action="store_true", help="overwrite the originals (with --strip)")
    a = p.parse_args()
    files = []
    for target in a.paths:
        files += [f for f in target.rglob("*") if f.suffix.lower() in {".jpg", ".jpeg", ".png"}] if target.is_dir() else [target]
    dirty = 0
    for f in files:
        try:
            dirty += handle(f, a.strip, "" if a.in_place else "_clean")
        except (ValueError, struct.error) as e:
            print(f"\n{f}\n  skipped: {e}")
    print(f"\n{dirty}/{len(files)} file(s) had metadata")
    sys.exit(0)


if __name__ == "__main__":
    main()
