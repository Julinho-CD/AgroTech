import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from agrotech.evaluation.experiment_runner import load_experiment_config


def test_load_experiment_config(tmp_path):
    config_path = tmp_path / "experiment.json"
    config_path.write_text(
        json.dumps(
            {
                "name": "test",
                "dataset_path": "data/evaluation/questions_level3.json",
                "embedding_model": "BAAI/bge-m3",
                "retrieval_strategy": "hybrid",
                "top_k": 7,
            }
        ),
        encoding="utf-8",
    )

    config = load_experiment_config(config_path, Path("c:/repo"))

    assert config.name == "test"
    assert config.embedding_model == "BAAI/bge-m3"
    assert config.retrieval_strategy == "hybrid"
    assert config.top_k == 7

