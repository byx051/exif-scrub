# exif-scrub

<p>
  <a href="https://pypi.org/project/exif-scrub/"><img src="https://img.shields.io/pypi/v/exif-scrub?style=flat-square&labelColor=000&color=222&label=pypi" alt="pypi"></a>
  <a href="https://pypi.org/project/exif-scrub/"><img src="https://img.shields.io/pypi/pyversions/exif-scrub?style=flat-square&labelColor=000&color=222" alt="python"></a>
  <a href="https://github.com/byx051/exif-scrub/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/byx051/exif-scrub/ci.yml?style=flat-square&labelColor=000&label=tests" alt="tests"></a>
  <img src="https://img.shields.io/badge/dependencies-0-222?style=flat-square&labelColor=000" alt="zero dependencies">
  <img src="https://img.shields.io/github/license/byx051/exif-scrub?style=flat-square&labelColor=000&color=222" alt="license">
</p>

photos carry more than pixels. a picture straight off a phone usually has the exact gps spot it was taken, the phone model and a timestamp baked in. exif-scrub shows you what is hiding in a file and strips it out.

pure python, zero dependencies.

```bash
pip install exif-scrub
```

```
$ exif-scrub IMG_2041.jpg

IMG_2041.jpg
  exif        2210 bytes
  make     Apple
  model    iPhone 15
  datetime 2026:11:28 14:02:11
  gps      52.370216, 4.895168  <- location!

1/1 file(s) had metadata
```

```
$ exif-scrub IMG_2041.jpg --strip
  stripped 2210 bytes -> IMG_2041_clean.jpg
```

## features
- reads exif straight from the jpeg bytes: camera, software, timestamps, gps
- strips exif, xmp, iptc and comment segments from jpeg without re-encoding (no quality loss)
- strips text, exif and time chunks from png
- works on single files or whole folders
- `--in-place` to overwrite originals

## usage
```bash
exif-scrub photo.jpg                 # scan
exif-scrub ./uploads --strip         # clean a folder into *_clean copies
exif-scrub photo.jpg --strip --in-place
```

## why
most social apps strip metadata on upload, but plenty of places do not: email, discord attachments, file hosts, your own website. scrub before you share.
