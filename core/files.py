"""Write fixed-size batch files for the ingestion DAG."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROWS_PER_FILE = 10


def split_dataset(frame: pd.DataFrame, output_dir: Path, n_files: int) -> list[Path]:
    """Write ``n_files`` CSV files of exactly 10 rows each.

    The argument is the number of files, not the number of rows per file.
    """
    if n_files < 1:
        raise ValueError("n_files must be at least 1")
    needed = n_files * ROWS_PER_FILE
    if len(frame) < needed:
        raise ValueError(
            f"Need {needed} rows to write {n_files} files of {ROWS_PER_FILE}, got {len(frame)}"
        )
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    subset = frame.iloc[:needed].reset_index(drop=True)
    written: list[Path] = []
    for index in range(n_files):
        chunk = subset.iloc[index * ROWS_PER_FILE : (index + 1) * ROWS_PER_FILE]
        if len(chunk) != ROWS_PER_FILE:
            raise RuntimeError(f"File {index} has {len(chunk)} rows")
        path = output_dir / f"batch_{index + 1:04d}.csv"
        chunk.to_csv(path, index=False)
        written.append(path)
    return written
