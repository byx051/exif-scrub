import struct

from exif_scrub import cli


def rational(*vals):
    return b"".join(struct.pack("<II", int(v * 100), 100) for v in vals)


def make_jpeg():
    make = b"Apple\x00"
    entries0 = 2
    ifd0 = 8
    gps_ifd = ifd0 + 2 + entries0 * 12 + 4
    gps_entries = 4
    data = gps_ifd + 2 + gps_entries * 12 + 4
    make_off, lat_off, lon_off = data, data + 6, data + 30
    tiff = b"II*\x00" + struct.pack("<I", ifd0)
    tiff += struct.pack("<H", entries0)
    tiff += struct.pack("<HHII", 0x010F, 2, len(make), make_off)
    tiff += struct.pack("<HHII", 0x8825, 4, 1, gps_ifd)
    tiff += struct.pack("<I", 0)
    tiff += struct.pack("<H", gps_entries)
    tiff += struct.pack("<HHI", 1, 2, 2) + b"N\x00\x00\x00"
    tiff += struct.pack("<HHII", 2, 5, 3, lat_off)
    tiff += struct.pack("<HHI", 3, 2, 2) + b"E\x00\x00\x00"
    tiff += struct.pack("<HHII", 4, 5, 3, lon_off)
    tiff += struct.pack("<I", 0)
    tiff += make + rational(52, 22, 12.78) + rational(4, 53, 42.6)
    app1 = b"Exif\x00\x00" + tiff
    seg = b"\xff\xe1" + struct.pack(">H", len(app1) + 2) + app1
    sos = b"\xff\xda\x00\x08\x01\x01\x00\x00\x3f\x00" + b"\x12\x34" + b"\xff\xd9"
    return b"\xff\xd8" + seg + sos


def test_reads_camera_and_gps():
    found, info = cli.scan_jpeg(make_jpeg())
    assert found[0][0] == "exif"
    assert info["make"] == "Apple"
    lat, lon = (float(x) for x in info["gps"].split(","))
    assert round(lat, 2) == 52.37 and round(lon, 2) == 4.9


def test_strip_removes_metadata_and_keeps_image():
    data = make_jpeg()
    clean = cli.strip_jpeg(data)
    assert clean.startswith(b"\xff\xd8") and clean.endswith(b"\xff\xd9")
    assert cli.scan_jpeg(clean) == ([], {})
    assert len(clean) < len(data)


def test_png_text_chunks_are_removed():
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + b"\x00\x00\x00\x00"
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", b"\x00" * 13) + chunk(b"tEXt", b"Author\x00me") + chunk(b"IEND", b"")
    assert cli.scan_png(png)[0] == [("tEXt", 21)]
    assert cli.scan_png(cli.strip_png(png))[0] == []
