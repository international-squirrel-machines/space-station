# Migration evidence

Civilian habitat board, teaching ECLSS budget and berthing mass/volume/power placeholders.
The project was extracted from the historical ISM monorepo revision
`1e7f6c93bb9fa88a6060b67d5cb8532861da5914`. Standalone CI no longer checks out that
source tree.

Current study CI (`.github/workflows/space-station.yml`):

- Pins [`ism-kicad-library`](https://github.com/international-squirrel-machines/ism-kicad-library)
  at `03ef1296e7b5082cb1ba091fed146666599f1cbb` as `common/`
- Runs ERC/DRC, Gerber/drill/pos export, OpenSCAD STL, and the ECLSS teaching example
  against this repository only
- Regenerates / checks the habitat-board CPL via `.github/generate_cpl.py`

CAD verify / device-projects CI also pins
[`ism-hardware-build-tools`](https://github.com/international-squirrel-machines/ism-hardware-build-tools)
at `c3c0c61636a2f96c0ee50e68ff98bfe933381b8f` as `scripts/` and
[`ism-cad-verifier`](https://github.com/international-squirrel-machines/ism-cad-verifier)
at `69b12c03051669784ef25d67d9bab177906ffdce` as `tools/`. No private SW checkout.

From the standalone root, with KiCad 8 and OpenSCAD installed and `common/` pointing at
the pinned library checkout:

```sh
python3 -B .github/generate_cpl.py
python3 -B .github/verify_study.py /path/to/empty-output
```
