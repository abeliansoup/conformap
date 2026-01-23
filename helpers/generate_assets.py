#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import sys
import subprocess
from pathlib import Path


DEFAULT_SCALES = (0.5, 1.5, 2.5)


def _scale_token(scale: float) -> str:
    # Match repo convention like `mobius_15.png` for scale=1.5.
    # We force one decimal place then remove the dot: 0.5 -> "05", 1.5 -> "15", 2.5 -> "25".
    return f"{scale:.1f}".replace(".", "")


def _parse_csv(values: str) -> list[str]:
    return [v.strip() for v in values.split(",") if v.strip()]


def _discover_mappings(conformal_script: Path) -> list[str]:
    """
    Extract available mappings from `conformal_map.py` without importing it.
    This keeps `--dry-run` usable even if heavy deps (numpy/PIL) aren't installed.
    """
    text = conformal_script.read_text(encoding="utf-8")
    lines = text.splitlines()

    in_block = False
    brace_depth = 0
    keys: list[str] = []

    for line in lines:
        if not in_block:
            if re.match(r"^\s*MAPPINGS\s*=\s*\{", line):
                in_block = True
                brace_depth += line.count("{") - line.count("}")
            continue

        brace_depth += line.count("{") - line.count("}")
        m = re.match(r'^\s*["\']([^"\']+)["\']\s*:', line)
        if m:
            keys.append(m.group(1))
        if brace_depth <= 0:
            break

    return sorted(dict.fromkeys(keys))


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    conformal_script = repo_root / "conformal_map.py"

    parser = argparse.ArgumentParser(
        description=(
            "Run conformal_map.py over all mappings and selected scale factors, "
            "writing results to assets/{mapping}_{scaleToken}.png"
        )
    )
    parser.add_argument(
        "--input",
        default=str(repo_root / "assets" / "input.jpeg"),
        help="Input image path (default: assets/input.jpeg)",
    )
    parser.add_argument(
        "--output-dir",
        default=str(repo_root / "assets"),
        help="Directory to write output PNGs (default: assets/)",
    )
    parser.add_argument(
        "--scales",
        default=",".join(str(s) for s in DEFAULT_SCALES),
        help="Comma-separated list of scale factors (default: 0.5,1.5,2.5)",
    )
    parser.add_argument(
        "--mappings",
        default="",
        help="Comma-separated subset of mappings to run (default: all available)",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing output files",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print commands without executing them",
    )
    parser.add_argument(
        "--png-optimize",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Enable Pillow PNG optimize (default: enabled)",
    )
    parser.add_argument(
        "--png-compress-level",
        type=int,
        default=9,
        help="PNG compress_level 0-9 (default: 9, smallest/slower)",
    )
    parser.add_argument(
        "--png-quantize",
        type=int,
        default=256,
        help="Quantize PNG to N colors for much smaller files (0 disables). Default: 256",
    )
    parser.add_argument(
        "--png-dither",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Enable dithering when quantizing (default: disabled, usually smaller)",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    output_dir = Path(args.output_dir)

    if not conformal_script.exists():
        raise FileNotFoundError(f"Missing {conformal_script}")
    if not input_path.exists():
        raise FileNotFoundError(f"Missing input image: {input_path}")
    output_dir.mkdir(parents=True, exist_ok=True)

    all_mappings = _discover_mappings(conformal_script)
    if not all_mappings:
        raise RuntimeError(f"Could not discover mappings from {conformal_script}")
    selected_mappings = _parse_csv(args.mappings) if args.mappings else all_mappings
    unknown = sorted(set(selected_mappings) - set(all_mappings))
    if unknown:
        raise ValueError(f"Unknown mappings: {unknown}. Available: {all_mappings}")

    try:
        scales = [float(s) for s in _parse_csv(args.scales)]
    except ValueError as e:
        raise ValueError(f"Invalid --scales value {args.scales!r}") from e

    jobs: list[tuple[str, float, Path]] = []
    for mapping in selected_mappings:
        for scale in scales:
            out_path = output_dir / f"{mapping}_{_scale_token(scale)}.png"
            jobs.append((mapping, scale, out_path))

    for mapping, scale, out_path in jobs:
        if out_path.exists() and not args.overwrite:
            print(f"Skipping existing: {out_path}")
            continue

        cmd = [
            sys.executable,
            str(conformal_script),
            str(input_path),
            "-m",
            mapping,
            "-s",
            str(scale),
            "-o",
            str(out_path),
        ]

        # Aggressive PNG size reduction (lossy if quantize > 0).
        if str(out_path).lower().endswith(".png"):
            if args.png_optimize:
                cmd.append("--png-optimize")
            if args.png_compress_level is not None:
                cmd.extend(["--png-compress-level", str(args.png_compress_level)])
            if args.png_quantize and args.png_quantize > 0:
                cmd.extend(["--png-quantize", str(args.png_quantize)])
                if not args.png_dither:
                    cmd.append("--png-no-dither")

        if args.dry_run:
            print(" ".join(cmd))
            continue

        print(f"Generating {out_path.name} ...")
        subprocess.run(cmd, check=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

