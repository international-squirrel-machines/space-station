# Migration evidence

Civilian habitat board, teaching ECLSS budget and berthing mass/volume/power placeholders. The source projects describe educational study outputs and remaining engineering work. This CI validates the existing design and exports.

The first standalone commit lineage reproduces the exact project subtree at original ISM revision `1e7f6c93bb9fa88a6060b67d5cb8532861da5914`. The workflow compares every original tracked file byte for byte, then runs both source and standalone projects in the same pinned KiCad 8.0.9 container and pinned Ubuntu OpenSCAD package. The published `space-station-study-parity` artifact records tool versions, source and destination SHAs, commands, ERC and DRC reports, documented Gerber/drill and centroid exports, STL, host teaching output and comparisons.

KiCad report and fabrication hashes omit creation-time metadata and the report's checkout path. Gerber archives are compared by normalized member content. The report also records whether the fresh original exports match the checked-in historical exports. Study rule-check violations are compared against the source baseline, and the raw reports retain them. The original BOM stub and checked-in fabrication and mechanical files are preserved byte for byte. Source has no firmware build or separate board generator. The five project-local footprints overlap with the sibling study, while their symbol files differ. Existing project-local paths are retained for reproducible exports.

The historical Gerber comparison treats the recorded Ubuntu package label and upstream container label for KiCad 8.0.9 as equivalent. The STL comparison sorts oriented facets and allows cyclic rotation of each facet's vertices. Coordinates, normals, winding and duplicate facets remain part of the comparison.

From the standalone root, with KiCad 8 and OpenSCAD installed and the original repository at the pinned revision, run:

```sh
python3 -B .github/verify_study.py /path/to/original/space-station /path/to/empty-output
```
