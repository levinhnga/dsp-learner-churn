"""Register the first champion from the frozen training split."""

from __future__ import annotations

import os

import pandas as pd

from core.modeling import fit_model, training_feature_stats
from core.registry import champion_version, register_model, set_champion
from core.repository import connect, insert_training_stats, promote_baseline


def main() -> None:
    existing = champion_version()
    if existing is not None:
        print(f"Champion already registered: version {existing}")
        return
    train = pd.read_csv(os.environ["REFERENCE_TRAIN"])
    version, _run_id = register_model(fit_model(train), run_name="bootstrap")
    set_champion(version)
    with connect() as connection:
        insert_training_stats(connection, version, training_feature_stats(train), baseline=False)
        promote_baseline(connection, version)
    print(f"Registered champion version {version}")


if __name__ == "__main__":
    main()
