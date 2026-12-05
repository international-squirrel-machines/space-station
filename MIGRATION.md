# Migration evidence

Civilian habitat board, teaching ECLSS budget and berthing mass/volume/power placeholders.
The project was extracted from the historical ISM monorepo revision
`1e7f6c93bb9fa88a6060b67d5cb8532861da5914`. Standalone CI no longer checks out that
source tree.

Current study CI (`.github/workflows/space-station.yml`):

- Pins [`ism-kicad-library`](https://github.com/international-squirrel-machines/ism-kicad-library)
  at `75ca79338607d014f96ca0aa0fdbeac130050ae1` as `common/`
- Runs ERC/DRC, Gerber/drill/pos export, OpenSCAD STL, and the ECLSS teaching example
  against this repository only
- Regenerates / checks the habitat-board CPL via `.github/generate_cpl.py`

From the standalone root, with KiCad 8 and OpenSCAD installed and `common/` pointing at
the pinned library checkout:

```sh
python3 -B .github/generate_cpl.py
python3 -B .github/verify_study.py /path/to/empty-output
```
