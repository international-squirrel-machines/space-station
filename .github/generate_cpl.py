#!/usr/bin/env python3
"""Generate the space-station habitat board centroid CSV from the PCB."""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

BOARD = "ism-station-hab"
DEFAULT_PCB = Path(__file__).resolve().parent.parent / "kicad" / f"{BOARD}.kicad_pcb"
DEFAULT_OUT = Path(__file__).resolve().parent.parent / "fab" / f"{BOARD}-cpl.csv"

FOOTPRINT_RE = re.compile(
    r'\(footprint "(?P<lib>[^"]+)"\s*\(layer "[^"]+"\)\s*\(uuid "[^"]+"\)\s*'
    r"\(at (?P<x>-?[0-9.]+) (?P<y>-?[0-9.]+)(?: (?P<rot>-?[0-9.]+))?\)"
    r"(?P<body>.*?)\n  \)",
    re.S,
)
PROP_RE = re.compile(r'\(property "(?P<key>Reference|Value)" "(?P<val>[^"]*)"')


def footprints(pcb_text: str) -> list[dict[str, str | float]]:
    rows: list[dict[str, str | float]] = []
    for match in FOOTPRINT_RE.finditer(pcb_text):
        body = match.group("body")
        if re.search(r"\(attr [^)]*exclude_from_pos_files", body):
            continue
        props = {m.group("key"): m.group("val") for m in PROP_RE.finditer(body)}
        ref = props.get("Reference")
        if not ref or ref.startswith("#"):
            continue
        package = match.group("lib").split(":", 1)[-1]
        rows.append(
            {
                "Ref": ref,
                "Val": props.get("Value", ref),
                "Package": package,
                "PosX": float(match.group("x")),
                # KiCad pos export uses a board-centric Y flip for pick-and-place.
                "PosY": -float(match.group("y")),
                "Rot": float(match.group("rot") or 0.0),
                "Side": "top",
            }
        )
    rows.sort(key=lambda row: (str(row["Ref"][0]), str(row["Ref"])))
    return rows


def write_cpl(rows: list[dict[str, str | float]], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["Ref", "Val", "Package", "PosX", "PosY", "Rot", "Side"])
        for row in rows:
            writer.writerow(
                [
                    row["Ref"],
                    row["Val"],
                    row["Package"],
                    f'{row["PosX"]:.6f}',
                    f'{row["PosY"]:.6f}',
                    f'{row["Rot"]:.6f}',
                    row["Side"],
                ]
            )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", type=Path, default=DEFAULT_PCB)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit non-zero if the existing CPL does not match the regenerated file",
    )
    args = parser.parse_args(argv)

    rows = footprints(args.pcb.read_text(encoding="utf-8"))
    if not rows:
        print(f"no footprints parsed from {args.pcb}", file=sys.stderr)
        return 1

    if args.check:
        expected = args.output.read_text(encoding="utf-8")
        from io import StringIO

        buffer = StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(["Ref", "Val", "Package", "PosX", "PosY", "Rot", "Side"])
        for row in rows:
            writer.writerow(
                [
                    row["Ref"],
                    row["Val"],
                    row["Package"],
                    f'{row["PosX"]:.6f}',
                    f'{row["PosY"]:.6f}',
                    f'{row["Rot"]:.6f}',
                    row["Side"],
                ]
            )
        generated = buffer.getvalue()
        if generated != expected:
            print(f"CPL drift: {args.output} is stale; regenerate with generate_cpl.py", file=sys.stderr)
            return 1
        print(f"CPL matches {args.output} ({len(rows)} parts)")
        return 0

    write_cpl(rows, args.output)
    print(f"wrote {args.output} ({len(rows)} parts)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
