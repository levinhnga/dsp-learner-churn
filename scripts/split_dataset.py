"""Split a dataset into N files of exactly 10 rows for raw_data."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.files import split_dataset  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--n-files", type=int, required=True)
    args = parser.parse_args()
    written = split_dataset(pd.read_csv(args.input), args.output_dir, args.n_files)
    print(f"Wrote {len(written)} files to {args.output_dir}")


if __name__ == "__main__":
    main()
