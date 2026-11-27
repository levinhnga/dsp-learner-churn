"""Inject configurable data-quality errors. Probabilities are per error type."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.errors import ERROR_TYPES, inject_errors  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=0)
    for name in ERROR_TYPES:
        parser.add_argument(f"--p-{name.replace('_', '-')}", dest=name, type=float, default=0.0)
    args = parser.parse_args()
    probabilities = {name: getattr(args, name) for name in ERROR_TYPES}
    corrupted = inject_errors(pd.read_csv(args.input), probabilities, seed=args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    corrupted.to_csv(args.output, index=False)
    print(f"Wrote {len(corrupted)} rows to {args.output}")


if __name__ == "__main__":
    main()
