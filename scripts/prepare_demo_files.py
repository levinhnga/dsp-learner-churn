"""Write the five defense files outside raw_data.

1. all errors (high criticality, every row bad)
2-4. clean files
5. a mix of good and bad rows
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.errors import inject_errors  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", type=Path, default=Path("data/reference/train.csv"))
    parser.add_argument("--output-dir", type=Path, default=Path("demo_files"))
    args = parser.parse_args()
    train = pd.read_csv(args.train)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    _write(args.output_dir / "01_all_errors.csv", _all_errors(train.iloc[0:10]))
    _write(args.output_dir / "02_clean.csv", train.iloc[10:20])
    _write(args.output_dir / "03_clean.csv", train.iloc[20:30])
    _write(args.output_dir / "04_clean.csv", train.iloc[30:40])
    _write(args.output_dir / "05_mixed.csv", _mixed(train.iloc[40:50]))
    print(f"Wrote 5 demo files to {args.output_dir}")


def _all_errors(frame: pd.DataFrame) -> pd.DataFrame:
    return inject_errors(
        frame,
        {
            "invalid_scholarship": 1,
            "null_learner_id": 1,
            "outlier_admission_grade": 1,
        },
        seed=7,
    )


def _mixed(frame: pd.DataFrame) -> pd.DataFrame:
    clean = frame.iloc[:5].copy()
    bad = inject_errors(frame.iloc[5:].copy(), {"null_learner_id": 1}, seed=8)
    return pd.concat([clean, bad], ignore_index=True)


def _write(path: Path, frame: pd.DataFrame) -> None:
    if len(frame) != 10:
        raise RuntimeError(f"{path.name} has {len(frame)} rows")
    frame.to_csv(path, index=False)


if __name__ == "__main__":
    main()
