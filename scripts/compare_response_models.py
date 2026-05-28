from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "SITE"
sys.path.insert(0, str(SITE))

from agrotech.evaluation.experiment_runner import ExperimentConfig, run_experiment


MODELS = ["deterministic", "qwen3:4b", "gemma3:4b", "qwen3:8b"]


def _ollama_has_model(model: str) -> bool:
    if model == "deterministic":
        return True
    try:
        result = subprocess.run(
            ["ollama", "list"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except Exception:
        return False
    return model.split(":")[0] in result.stdout and model in result.stdout


def main() -> None:
    runs = []
    for model in MODELS:
        if not _ollama_has_model(model):
            runs.append({"model": model, "status": "skipped", "reason": "Modelo não disponível no Ollama local."})
            continue
        config = ExperimentConfig(
            name=f"response_{model.replace(':', '_').replace('/', '_')}",
            dataset_path=ROOT / "data" / "evaluation" / "questions_level3.json",
            output_dir=ROOT / "evaluation_runs",
            embedding_model="BAAI/bge-m3",
            embedding_version="v1",
            response_model=model,
            retrieval_strategy="hybrid",
            top_k=5,
            reranker_enabled=False,
            prompt_version="v1",
        )
        run_dir = run_experiment(config)
        runs.append({"model": model, "status": "completed", "run_dir": str(run_dir)})

    output = ROOT / "docs" / "model_comparison.md"
    lines = [
        "# Comparação controlada de modelos de resposta",
        "",
        "Condições fixas: dataset `questions_level3.json`, embedding `BAAI/bge-m3`, busca híbrida, top-k 5, prompt v1 e temperatura definida pelo backend local.",
        "",
        "| Modelo | Status | Observação |",
        "|---|---|---|",
    ]
    for run in runs:
        lines.append(f"| {run['model']} | {run['status']} | {run.get('run_dir') or run.get('reason')} |")
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(runs, indent=2, ensure_ascii=False))
    print(f"Relatório salvo em {output}")


if __name__ == "__main__":
    main()
