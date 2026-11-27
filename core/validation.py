"""Great Expectations 1.x suite, checkpoint, and Data Docs for one file."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

from core.constants import (
    AGE_TEXT,
    AGE_TYPE_PATTERN,
    CATEGORICAL_VALUES,
    LABEL,
    LEARNER_ID,
    LEARNER_ID_PATTERN,
    REQUIRED_COLUMNS,
    ROW_ID,
)
from core.criticality import criticality, invalid_ratio
from core.reports import publish_report
from core.stats import aggregate_error_counts

os.environ.setdefault("GX_ANALYTICS_ENABLED", "false")


def prepare_validation_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Add the row id and a text copy of age used by the type expectation."""
    data = frame.copy()
    data[ROW_ID] = range(len(data))
    if "age_at_enrollment" in data.columns:
        data[AGE_TEXT] = data["age_at_enrollment"].map(_age_text)
    else:
        data[AGE_TEXT] = ""
    return data


def validate_frame(frame: pd.DataFrame, data_docs_dir: Path, base_url: str = "") -> dict:
    """Run the expectation suite and return a JSON-serializable summary."""
    import great_expectations as gx
    import great_expectations.expectations as gxe

    prepared = prepare_validation_frame(frame)
    context = gx.get_context(mode="ephemeral")
    site_dir = Path(data_docs_dir)
    site_dir.mkdir(parents=True, exist_ok=True)
    context.update_data_docs_site(
        site_name="local_site",
        site_config={
            "class_name": "SiteBuilder",
            "site_index_builder": {"class_name": "DefaultSiteIndexBuilder"},
            "store_backend": {
                "class_name": "TupleFilesystemStoreBackend",
                "base_directory": str(site_dir),
            },
        },
    )
    data_source = context.data_sources.add_pandas(name="learner_pandas")
    asset = data_source.add_dataframe_asset(name="ingested_file")
    batch_definition = asset.add_batch_definition_whole_dataframe("whole")
    suite = context.suites.add(gx.ExpectationSuite(name="learner_ingestion"))
    for expectation in _expectations(gxe):
        suite.add_expectation(expectation)
    validation_definition = context.validation_definitions.add(
        gx.ValidationDefinition(
            name="learner_ingestion",
            data=batch_definition,
            suite=suite,
        )
    )
    result_format = {
        "result_format": "COMPLETE",
        "unexpected_index_column_names": [ROW_ID],
    }
    validation = validation_definition.run(
        batch_parameters={"dataframe": prepared},
        result_format=result_format,
    )
    checkpoint = context.checkpoints.add(
        gx.Checkpoint(
            name="learner_ingestion",
            validation_definitions=[validation_definition],
            actions=[
                gx.checkpoint.actions.UpdateDataDocsAction(
                    name="update_data_docs",
                    site_names=["local_site"],
                )
            ],
        )
    )
    checkpoint.run(batch_parameters={"dataframe": prepared})
    summary = summarize_validation(validation, total_rows=len(prepared))
    report_name = publish_report(site_dir)
    summary["report_filename"] = report_name
    root = base_url.rstrip("/")
    summary["report_url"] = f"{root}/{report_name}" if root else report_name
    return summary


def summarize_validation(validation, total_rows: int) -> dict:
    invalid_ids: set[int] = set()
    raw_counts: list[dict] = []
    schema_failure = False
    for result in validation.results:
        meta = dict(result.expectation_config.meta or {})
        category = str(meta.get("category", "other"))
        error_type = str(meta.get("error_type", result.expectation_config.type))
        if category == "schema" and not result.success:
            schema_failure = True
            raw_counts.append({"category": category, "error_type": error_type, "count": 1})
            continue
        if _raised(result):
            continue
        if result.success:
            continue
        details = result.result or {}
        count = int(details.get("unexpected_count") or 0)
        row_ids = _row_ids(details.get("unexpected_index_list"))
        if count <= 0:
            count = len(row_ids) or 1
        raw_counts.append({"category": category, "error_type": error_type, "count": count})
        invalid_ids.update(row_ids)
    if schema_failure:
        invalid_rows = total_rows
    else:
        invalid_rows = len(invalid_ids)
    level = criticality(total_rows, invalid_rows, schema_failure)
    return {
        "criticality": level,
        "total_rows": total_rows,
        "invalid_rows": invalid_rows,
        "valid_rows": max(total_rows - invalid_rows, 0),
        "invalid_ratio": invalid_ratio(total_rows, invalid_rows),
        "schema_failure": schema_failure,
        "invalid_row_ids": sorted(invalid_ids),
        "error_counts": aggregate_error_counts(raw_counts),
    }


def _expectations(gxe):
    expectations = []
    for column in REQUIRED_COLUMNS:
        expectations.append(
            gxe.ExpectColumnToExist(
                column=column,
                meta={"category": "schema", "error_type": f"missing_{column}"},
            )
        )
    expectations.extend(
        [
            gxe.ExpectColumnValuesToNotBeNull(
                column=LEARNER_ID,
                meta={"category": "completeness", "error_type": "null_learner_id"},
            ),
            gxe.ExpectColumnValuesToBeBetween(
                column="age_at_enrollment",
                min_value=17,
                max_value=70,
                meta={"category": "validity", "error_type": "age_out_of_range"},
            ),
            gxe.ExpectColumnValuesToMatchRegex(
                column=AGE_TEXT,
                regex=AGE_TYPE_PATTERN,
                meta={"category": "type", "error_type": "bad_age_type"},
            ),
            gxe.ExpectColumnValuesToBeUnique(
                column=LEARNER_ID,
                meta={"category": "duplicate", "error_type": "duplicate_learner_id"},
            ),
            gxe.ExpectColumnValuesToMatchRegex(
                column=LEARNER_ID,
                regex=LEARNER_ID_PATTERN,
                meta={"category": "format", "error_type": "bad_learner_id_format"},
            ),
            gxe.ExpectColumnValuesToBeBetween(
                column="admission_grade",
                min_value=0,
                max_value=200,
                meta={"category": "outlier", "error_type": "admission_grade_outlier"},
            ),
            gxe.ExpectColumnPairValuesAToBeGreaterThanB(
                column_A="sem2_enrolled",
                column_B="sem2_approved",
                or_equal=True,
                meta={"category": "cross_field", "error_type": "progress_inconsistent"},
            ),
            gxe.ExpectColumnValuesToBeInSet(
                column=LABEL,
                value_set=CATEGORICAL_VALUES[LABEL],
                meta={"category": "consistency", "error_type": "invalid_churn"},
            ),
        ]
    )
    for column, values in CATEGORICAL_VALUES.items():
        if column == LABEL:
            continue
        expectations.append(
            gxe.ExpectColumnValuesToBeInSet(
                column=column,
                value_set=values,
                meta={"category": "consistency", "error_type": f"invalid_{column}"},
            )
        )
    return expectations


def _row_ids(unexpected: list | None) -> list[int]:
    found = []
    for item in unexpected or []:
        if isinstance(item, dict) and ROW_ID in item:
            found.append(int(item[ROW_ID]))
        elif not isinstance(item, dict):
            found.append(int(item))
    return found


def _raised(result) -> bool:
    info = result.exception_info or {}
    if not isinstance(info, dict):
        return False
    if info.get("raised_exception"):
        return True
    return any(
        isinstance(value, dict) and value.get("raised_exception") for value in info.values()
    )


def _age_text(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    try:
        if pd.isna(value):
            return ""
    except TypeError:
        pass
    text = str(value).strip()
    if text.endswith(".0"):
        head = text[:-2]
        if head.lstrip("-").isdigit():
            return head
    return text
