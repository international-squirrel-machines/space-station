#!/usr/bin/env python3
"""Self-contained study checks for the space-station habitat board (no SW checkout)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

BOARD = "ism-station-hab"
MODEL = "module_study"
EXAMPLE = "eclss_budget_examples.py"
LAYERS = "F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts,F.Paste,B.Paste"
LIBRARY_REF = "75ca79338607d014f96ca0aa0fdbeac130050ae1"


def digest(contents: bytes) -> str:
    return hashlib.sha256(contents).hexdigest()


def normalized_stl(contents: bytes) -> bytes:
    lines = contents.decode("ascii").splitlines()
    if not lines or not lines[0].startswith("solid ") or not lines[-1].startswith("endsolid "):
        raise ValueError("expected an ASCII STL solid")
    facets = lines[1:-1]
    if not facets or len(facets) % 7:
        raise ValueError("incomplete STL facets")

    def vector(line: str, prefix: str):
        tokens = line.split()
        if tokens[:-3] != prefix.split():
            raise ValueError(f"invalid STL vector: {line}")
        return tuple(float(value) or 0.0 for value in tokens[-3:])

    triangles = []
    for index in range(0, len(facets), 7):
        normal, loop, a, b, c, endloop, endfacet = facets[index : index + 7]
        if (loop.strip(), endloop.strip(), endfacet.strip()) != ("outer loop", "endloop", "endfacet"):
            raise ValueError("invalid STL facet structure")
        points = [vector(line, "vertex") for line in (a, b, c)]
        ordered = min(tuple(points[i:] + points[:i]) for i in range(3))
        triangles.append((vector(normal, "facet normal"), ordered))
    return json.dumps(sorted(triangles), allow_nan=False, separators=(",", ":")).encode()


def normalized(path: Path, contents: bytes) -> bytes:
    if path.suffix == ".stl":
        return normalized_stl(contents)
    if path.suffix in {".json", ".gbrjob"}:
        data = json.loads(contents)
        data.pop("date", None)
        if path.suffix == ".gbrjob":
            data["Header"].pop("CreationDate", None)
        elif isinstance(data.get("source"), str):
            data["source"] = Path(data["source"]).name
        return json.dumps(data, sort_keys=True).encode()
    if path.suffix in {
        ".gbr",
        ".gbl",
        ".gbs",
        ".gbp",
        ".gbo",
        ".gm1",
        ".gtl",
        ".gts",
        ".gtp",
        ".gto",
        ".drl",
    }:
        return b"\n".join(
            re.sub(
                rb"^(G04 Created by KiCad \(PCBNEW [^)]+\)) date \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\*$",
                rb"\1*",
                re.sub(rb"^(; DRILL file \{[^}]+\}) date \S+$", rb"\1", line),
            )
            for line in contents.splitlines()
            if not re.match(
                rb"^(%TF\.CreationDate,|G04 #@! TF\.CreationDate,|; #@! TF\.CreationDate,)",
                line,
            )
        )
    return contents


def require_common(root: Path) -> None:
    common = root / "common" / "kicad"
    if not (common / "ISM.kicad_sym").is_file() or not (common / "ISM.pretty").is_dir():
        raise AssertionError(
            "pinned ism-kicad-library missing at common/kicad "
            f"(expected ref {LIBRARY_REF})"
        )


def run_outputs(study: Path, output: Path) -> dict:
    (output / "fab").mkdir(parents=True)
    pcb = f"kicad/{BOARD}.kicad_pcb"
    schematic = f"kicad/{BOARD}.kicad_sch"
    commands = [
        (
            [
                "kicad-cli",
                "sch",
                "erc",
                "--format",
                "json",
                "--severity-all",
                "--exit-code-violations",
                "-o",
                str(output / "erc.json"),
                schematic,
            ],
            {0, 5},
        ),
        (
            [
                "kicad-cli",
                "pcb",
                "drc",
                "--format",
                "json",
                "--severity-all",
                "--exit-code-violations",
                "-o",
                str(output / "drc.json"),
                pcb,
            ],
            {0, 5},
        ),
        (
            [
                "kicad-cli",
                "pcb",
                "export",
                "gerbers",
                "-o",
                str(output / "fab") + "/",
                "-l",
                LAYERS,
                pcb,
            ],
            {0},
        ),
        (
            [
                "kicad-cli",
                "pcb",
                "export",
                "drill",
                "-o",
                str(output / "fab") + "/",
                "--format",
                "excellon",
                "--excellon-units",
                "mm",
                pcb,
            ],
            {0},
        ),
        (
            [
                "kicad-cli",
                "pcb",
                "export",
                "pos",
                "-o",
                str(output / "centroid.csv"),
                "--format",
                "csv",
                "--units",
                "mm",
                "--side",
                "both",
                pcb,
            ],
            {0},
        ),
        (["openscad", "-o", str(output / f"{MODEL}.stl"), f"shell/{MODEL}.scad"], {0}),
        ([sys.executable, "-B", f"docs/{EXAMPLE}"], {0}),
        ([sys.executable, "-B", ".github/generate_cpl.py", "--check"], {0}),
    ]
    failures = []
    exit_codes = {}
    with (output / "commands.log").open("w", encoding="utf-8") as log:
        for command, allowed in commands:
            result = subprocess.run(
                command,
                cwd=study,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
                env={**os.environ, "LC_ALL": "C.UTF-8", "TZ": "UTC"},
            )
            display = shlex.join(command)
            log.write(f"$ {display}\n{result.stdout}\nExit: {result.returncode}\n")
            display_name = Path(command[0]).name
            if command[0] == "kicad-cli":
                display_name = " ".join(command[:4] if command[2] == "export" else command[:3])
            elif command[0] == sys.executable:
                display_name = Path(command[-1] if command[-1] != "--check" else command[-2]).name
                if "--check" in command:
                    display_name = "generate_cpl.py --check"
            exit_codes[display_name] = result.returncode
            if result.returncode not in allowed:
                failures.append([display, result.returncode])
            if command[0] == sys.executable and command[-1].endswith(EXAMPLE):
                (output / "teaching-example.txt").write_text(result.stdout, encoding="utf-8")

    fab_files = sorted((output / "fab").iterdir())
    with ZipFile(output / f"{BOARD}-gerbers.zip", "w", compression=ZIP_DEFLATED) as archive:
        for path in fab_files:
            archive.write(path, path.name)

    expected = [
        output / "erc.json",
        output / "drc.json",
        output / "centroid.csv",
        output / f"{MODEL}.stl",
        output / "teaching-example.txt",
    ]
    missing = [path.name for path in expected if not path.is_file() or path.stat().st_size == 0]
    if len(fab_files) < 11 or not any(path.suffix == ".drl" for path in fab_files):
        missing.append("nine Gerber layers, Gerber job, and drill data")

    hashes = {
        str(path.relative_to(output)): digest(normalized(path, path.read_bytes()))
        for path in sorted(output.rglob("*"))
        if path.is_file() and path.name != "commands.log" and path.suffix != ".zip"
    }
    return {"failures": failures, "exit_codes": exit_codes, "missing": missing, "hashes": hashes}


def normalize_cpl(text: str) -> list[tuple]:
    import csv
    from io import StringIO

    rows = list(csv.DictReader(StringIO(text)))
    return sorted(
        (
            row["Ref"],
            row["Val"],
            row["Package"],
            f'{float(row["PosX"]):.6f}',
            f'{float(row["PosY"]):.6f}',
            f'{float(row["Rot"]):.6f}',
            row["Side"].lower(),
        )
        for row in rows
    )


def main() -> None:
    destination = Path(__file__).resolve().parent.parent
    output = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path("study-check").resolve()
    output.mkdir(parents=True, exist_ok=True)
    require_common(destination)

    results = run_outputs(destination, output / "destination")
    checked_cpl = (destination / "fab" / f"{BOARD}-cpl.csv").read_text(encoding="utf-8")
    cli_cpl = (output / "destination" / "centroid.csv").read_text(encoding="utf-8")
    cpl_match = normalize_cpl(checked_cpl) == normalize_cpl(cli_cpl)

    stl_match = digest(normalized_stl((destination / "mechanical" / f"{MODEL}.stl").read_bytes())) == results[
        "hashes"
    ].get(f"{MODEL}.stl")

    passed = (
        not results["failures"]
        and not results["missing"]
        and cpl_match
        and stl_match
    )
    summary = {
        "library_ref": LIBRARY_REF,
        "destination_revision": subprocess.check_output(
            ["git", "-C", str(destination), "rev-parse", "HEAD"], text=True
        ).strip(),
        "toolchain": {
            tool: subprocess.check_output(command, stderr=subprocess.STDOUT, text=True).strip()
            for tool, command in {
                "kicad-cli": ["kicad-cli", "version"],
                "openscad": ["openscad", "--version"],
                "python": [sys.executable, "--version"],
            }.items()
        },
        "destination": results,
        "checked_in_cpl_matches_kicad_cli": cpl_match,
        "checked_in_stl_matches_openscad": stl_match,
        "passed": passed,
    }
    (output / "study.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Space-station study check: {'passed' if passed else 'failed'}")
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
