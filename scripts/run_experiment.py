from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "SITE"
sys.path.insert(0, str(SITE))

from agrotech.evaluation.experiment_runner import load_experiment_config, run_experiment


def main() -> None:
    parser = argparse.ArgumentParser(description="Executa experimento reproduzivel do AgroTech.")
    parser.add_argument(
        "--config",
        default="configs/experiments/bge_m3_hybrid_baseline.json",
        help="Arquivo JSON de configuracao do experimento.",
    )
    args = parser.parse_args()
    config = load_experiment_config(ROOT / args.config, ROOT)
    run_dir = run_experiment(config)
    print(f"Experimento salvo em {run_dir}")


if __name__ == "__main__":
    main()

