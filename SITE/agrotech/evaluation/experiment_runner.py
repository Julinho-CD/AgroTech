from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
import os
from pathlib import Path
from typing import Any

from agrotech.config import settings
from agrotech.evaluation.advanced_metrics import calculate_advanced_metrics
from agrotech.evaluation.evaluation_service import calculate_basic_metrics
from agrotech.rag.pipeline import ask


@dataclass(frozen=True)
class ExperimentConfig:
    name: str
    dataset_path: Path
    output_dir: Path
    embedding_model: str
    embedding_version: str
    response_model: str
    retrieval_strategy: str
    top_k: int
    reranker_enabled: bool
    prompt_version: str = "v1"


def load_experiment_config(path: Path, root: Path) -> ExperimentConfig:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return ExperimentConfig(
        name=raw["name"],
        dataset_path=root / raw.get("dataset_path", "data/evaluation/questions_level3.json"),
        output_dir=root / raw.get("output_dir", "evaluation_runs"),
        embedding_model=raw.get("embedding_model", "BAAI/bge-m3"),
        embedding_version=raw.get("embedding_version", "v1"),
        response_model=raw.get("response_model", "deterministic"),
        retrieval_strategy=raw.get("retrieval_strategy", "hybrid"),
        top_k=int(raw.get("top_k", 5)),
        reranker_enabled=bool(raw.get("reranker_enabled", False)),
        prompt_version=raw.get("prompt_version", "v1"),
    )


def run_experiment(config: ExperimentConfig) -> Path:
    os.environ["AGROTECH_EMBEDDING_MODEL"] = config.embedding_model
    os.environ["AGROTECH_EMBEDDING_VERSION"] = config.embedding_version
    os.environ["AGROTECH_RETRIEVAL_STRATEGY"] = config.retrieval_strategy
    os.environ["AGROTECH_RETRIEVAL_K"] = str(config.top_k)
    os.environ["AGROTECH_RERANKER_ENABLED"] = "1" if config.reranker_enabled else "0"
    if config.response_model == "deterministic":
        os.environ["AGROTECH_LLM_PROVIDER"] = "none"
    else:
        os.environ["AGROTECH_LLM_PROVIDER"] = "ollama"
        os.environ["AGROTECH_LLM_MODEL"] = config.response_model
    object.__setattr__(settings, "embedding_model", config.embedding_model)
    object.__setattr__(settings, "embedding_version", config.embedding_version)
    object.__setattr__(settings, "retrieval_strategy", config.retrieval_strategy)
    object.__setattr__(settings, "retrieval_k", config.top_k)
    object.__setattr__(settings, "reranker_enabled", config.reranker_enabled)
    object.__setattr__(settings, "llm_provider", "none" if config.response_model == "deterministic" else "ollama")
    if config.response_model != "deterministic":
        object.__setattr__(settings, "llm_model", config.response_model)

    dataset = json.loads(config.dataset_path.read_text(encoding="utf-8"))
    run_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{config.name}"
    run_dir = config.output_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    for item in dataset:
        result = ask(item["question"], user_key=f"experiment:{config.name}")
        basic = calculate_basic_metrics(
            question=item["question"],
            answer=result["answer"],
            sources=result["sources"],
            expected_terms=item.get("expected_terms"),
            expected_source_types=item.get("expected_source_types"),
        )
        advanced = calculate_advanced_metrics(item, result)
        rows.append(
            {
                "item": item,
                "answer": result["answer"],
                "route": result["route"],
                "sources": result["sources"],
                "metrics": {**result["metrics"], **basic, **advanced},
            }
        )

    summary = _summarize(rows)
    (run_dir / "config.json").write_text(json.dumps(config.__dict__, default=str, indent=2, ensure_ascii=False), encoding="utf-8")
    (run_dir / "results.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    (run_dir / "summary.md").write_text(_summary_markdown(config, summary, rows), encoding="utf-8")
    return run_dir


def _summarize(rows: list[dict[str, Any]]) -> dict[str, float]:
    keys = [
        "faithfulness",
        "answer_relevancy",
        "context_precision",
        "context_recall",
        "token_context_recall",
        "financial_context_recall",
        "structured_evidence_recall",
        "cpc_recall",
        "business_guide_recall",
        "source_type_recall",
        "numeric_accuracy",
        "calculation_accuracy",
        "source_accuracy",
        "refusal_accuracy",
        "account_mapping_accuracy",
        "period_accuracy",
        "section_completeness",
        "evidence_coverage",
        "citation_coverage",
        "unsupported_claim_rate",
        "accounting_depth_score",
        "cpc_usage_accuracy",
        "cpc_overuse_penalty",
        "cpc_missing_when_needed",
        "descriptive_context_usage",
        "recommendation_grounding",
        "over_conservatism_score",
        "latency_ms",
    ]
    summary: dict[str, float] = {}
    for key in keys:
        values = [
            float(row["metrics"][key])
            for row in rows
            if row["metrics"].get(key) is not None
        ]
        if values:
            summary[key] = round(sum(values) / len(values), 4)
    return summary


def _summary_markdown(config: ExperimentConfig, summary: dict[str, float], rows: list[dict[str, Any]]) -> str:
    error_counts = _error_counts(rows)
    category_summary = _category_summary(rows)
    document_type_summary = _document_type_summary(rows)
    cpc_rows = _cpc_rows(rows)
    lines = [
        f"# Experimento: {config.name}",
        "",
        "## Metodologia",
        "",
        "A avaliacao combina metricas deterministicas com heuristicas leves. Valores financeiros usam gabarito manual quando disponivel. CPCs, guias de gestao e contexto economico sao avaliados como fontes de interpretacao, nao como fonte de valores financeiros.",
        "",
        "## Configuracao",
        "",
        f"- Embedding: `{config.embedding_model}` (`{config.embedding_version}`).",
        f"- Estrategia de busca: `{config.retrieval_strategy}`.",
        f"- Top-k: `{config.top_k}`.",
        f"- Reranking: `{config.reranker_enabled}`.",
        f"- Modelo de resposta: `{config.response_model}`.",
        "",
        "## Metricas Medias",
        "",
        "| Metrica | Valor |",
        "|---|---:|",
    ]
    for key, value in summary.items():
        lines.append(f"| {key} | {value} |")

    lines.extend(["", "## Resultado Por Categoria", "", "| Categoria | Itens | Fonte | Numerica | CPC | Erros |", "|---|---:|---:|---:|---:|---:|"])
    for category, values in sorted(category_summary.items()):
        lines.append(
            f"| {category} | {values['count']} | {values.get('source_accuracy')} | "
            f"{values.get('numeric_accuracy')} | {values.get('cpc_usage_accuracy')} | {values['errors']} |"
        )

    lines.extend(["", "## Resultado Por Tipo Documental", "", "| Tipo documental | Ocorrencias |", "|---|---:|"])
    for document_type, count in sorted(document_type_summary.items()):
        lines.append(f"| {document_type} | {count} |")

    lines.extend(["", "## Uso Dos CPCs", "", "| ID | CPCs esperados | CPCs recuperados | Acuracia CPC | Penalidade de overuse |", "|---|---|---|---:|---:|"])
    if cpc_rows:
        for row in cpc_rows:
            lines.append(
                f"| {row['id']} | {row['expected']} | {row['found']} | "
                f"{row['cpc_usage_accuracy']} | {row['cpc_overuse_penalty']} |"
            )
    else:
        lines.append("| sem_casos_cpc |  |  |  |  |")

    lines.extend(["", "## Matriz De Erros", "", "| Error type | Ocorrencias |", "|---|---:|"])
    if error_counts:
        for error_type, count in sorted(error_counts.items()):
            lines.append(f"| {error_type} | {count} |")
    else:
        lines.append("| sem_erros_detectados | 0 |")

    lines.extend(["", "## Perguntas", "", "| ID | Categoria esperada | Categoria RAG | Latencia | Fonte correta | Numerica | Erros |", "|---|---|---|---:|---:|---:|---|"])
    for row in rows:
        metrics = row["metrics"]
        item = row["item"]
        lines.append(
            f"| {item['id']} | {item.get('category')} | {row['route'].get('category')} | "
            f"{metrics.get('latency_ms')} | {metrics.get('source_accuracy')} | {metrics.get('numeric_accuracy')} | "
            f"{', '.join(metrics.get('error_types') or [])} |"
        )

    lines.extend(
        [
            "",
            "## Limitacoes",
            "",
            "- `faithfulness`, `answer_relevancy`, `context_precision` e `context_recall` ainda sao heuristicas de overlap textual.",
            "- LLM-as-judge, BERTScore, BLEURT e NLI nao sao executados por padrao nesta etapa.",
            "- Respostas longas sao avaliadas por estrutura, evidencia e fontes, nao por quantidade de palavras.",
            "- CPCs sao avaliados como contexto contabil. Eles nunca devem validar valores financeiros de empresas.",
        ]
    )
    return "\n".join(lines) + "\n"


def _error_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        for error_type in row["metrics"].get("error_types") or []:
            counts[str(error_type)] = counts.get(str(error_type), 0) + 1
    return counts


def _category_summary(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(str(row["item"].get("category") or "sem_categoria"), []).append(row)
    summary: dict[str, dict[str, Any]] = {}
    for category, items in grouped.items():
        values: dict[str, Any] = {"count": len(items), "errors": sum(len(row["metrics"].get("error_types") or []) for row in items)}
        for metric in ("source_accuracy", "numeric_accuracy", "cpc_usage_accuracy"):
            metric_values = [
                float(row["metrics"][metric])
                for row in items
                if row["metrics"].get(metric) is not None
            ]
            values[metric] = round(sum(metric_values) / len(metric_values), 4) if metric_values else None
        summary[category] = values
    return summary


def _document_type_summary(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        for source in row.get("sources") or []:
            if not isinstance(source, dict):
                continue
            document_type = str(source.get("document_type") or "desconhecido")
            counts[document_type] = counts.get(document_type, 0) + 1
    return counts


def _cpc_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    items = []
    for row in rows:
        item = row["item"]
        metrics = row["metrics"]
        expected = item.get("expected_cpc_numbers") or []
        found = sorted(
            {
                str(source.get("cpc_number"))
                for source in row.get("sources") or []
                if isinstance(source, dict) and source.get("cpc_number")
            }
        )
        if expected or found or metrics.get("cpc_overuse_penalty") is not None:
            items.append(
                {
                    "id": item.get("id"),
                    "expected": ", ".join(expected) if isinstance(expected, list) else str(expected),
                    "found": ", ".join(found),
                    "cpc_usage_accuracy": metrics.get("cpc_usage_accuracy"),
                    "cpc_overuse_penalty": metrics.get("cpc_overuse_penalty"),
                }
            )
    return items
