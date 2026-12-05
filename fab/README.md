# Fab package — ISM Space Station habitat board (#42)

| File | Use |
|------|-----|
| `ism-station-hab-gerbers.zip` | Study Gerber + Excellon upload package |
| `ism-station-hab-cpl.csv` | Centroid / pick-and-place (board-specific) |
| `BOM.csv` | SMT BOM stub (educational) |

## Scope limits (hard)

- Habitat / civil station board only
- Docking = **mass / volume / power** stubs — no weapons, seekers, guidance-to-target, warheads, or fuzing
- **No** ITAR/EAR station or combat designs
- **Not** a production fab release — study Gerbers for CI/fab-diff practice

## Regenerate

Centroid CSV is generated from the PCB (habitat-specific connector values; footprints
marked `exclude_from_pos_files`, including mounting holes, are omitted to match
`kicad-cli pcb export pos`):

```bash
python3 -B .github/generate_cpl.py
```

Gerbers / drill (KiCad 8, with `common/` → pinned `ism-kicad-library`):

```bash
PCB=kicad/ism-station-hab.kicad_pcb
mkdir -p fab/gerbers_tmp
kicad-cli pcb export gerbers -o fab/gerbers_tmp/ \
  -l F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts,F.Paste,B.Paste "$PCB"
kicad-cli pcb export drill -o fab/gerbers_tmp/ --format excellon --excellon-units mm "$PCB"
(cd fab/gerbers_tmp && zip -q ../ism-station-hab-gerbers.zip *)
rm -rf fab/gerbers_tmp
kicad-cli pcb export pos -o fab/ism-station-hab-cpl.csv \
  --format csv --units mm --side both "$PCB"
```
