# exif-scrub

photos carry more than pixels. a picture straight off a phone usually has the exact gps spot it was taken, the phone model and a timestamp baked in. exif-scrub shows you what is hiding in a file and strips it out.

pure python, zero dependencies.

```
$ python exifscrub.py IMG_2041.jpg

IMG_2041.jpg
  exif        2210 bytes
  make     Apple
  model    iPhone 15
  datetime 2026:11:28 14:02:11
  gps      52.370216, 4.895168  <- location!

1/1 file(s) had metadata
```

```
$ python exifscrub.py IMG_2041.jpg --strip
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
python exifscrub.py photo.jpg                 # scan
python exifscrub.py ./uploads --strip         # clean a folder into *_clean copies
python exifscrub.py photo.jpg --strip --in-place
```

## why
most social apps strip metadata on upload, but plenty of places do not: email, discord attachments, file hosts, your own website. scrub before you share.
