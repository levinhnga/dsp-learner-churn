"""Split one ingested file into good and bad rows."""

from __future__ import annotations

import pandas as pd

from core.constants import HELPER_COLUMNS, ROW_ID


def split_frame(
    frame: pd.DataFrame,
    invalid_row_ids: list[int],
    schema_failure: bool,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return ``(good, bad)``.

    A schema failure, or a file where every row failed, puts every row in bad.
    """
    data = frame.copy()
    if ROW_ID not in data.columns:
        data[ROW_ID] = range(len(data))
    if schema_failure or len(data) == 0:
        return data.iloc[0:0].copy(), data
    invalid = {int(row_id) for row_id in invalid_row_ids}
    mask = data[ROW_ID].astype(int).isin(invalid)
    if mask.all():
        return data.iloc[0:0].copy(), data
    if not mask.any():
        return data, data.iloc[0:0].copy()
    return data.loc[~mask].copy(), data.loc[mask].copy()


def without_helpers(frame: pd.DataFrame) -> pd.DataFrame:
    drop = [column for column in HELPER_COLUMNS if column in frame.columns]
    if not drop:
        return frame
    return frame.drop(columns=drop)
