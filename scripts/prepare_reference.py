"""Download the UCI learner file and freeze the train/test split."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.dataset import SOURCE_NAME, download_source, write_reference_split  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference-dir", type=Path, default=Path("data/reference"))
    args = parser.parse_args()
    source = download_source(args.reference_dir / SOURCE_NAME)
    train, test = write_reference_split(
        source,
        args.reference_dir / "train.csv",
        args.reference_dir / "test.csv",
    )
    print(f"train={len(train)} test={len(test)}")


if __name__ == "__main__":
    main()
