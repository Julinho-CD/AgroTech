from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "SITE"
sys.path.insert(0, str(SITE))
os.environ.setdefault("AGROTECH_RAG_BACKEND", "auto")
os.environ.setdefault("AGROTECH_LLM_PROVIDER", "none")

from agrotech.evaluation.advanced_metrics import calculate_advanced_metrics
from agrotech.evaluation.evaluation_service import calculate_basic_metrics
from agrotech.rag.pipeline import ask


METRIC_KEYS = [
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Executa avaliação determinística do AgroTech.")
    parser.add_argument("--dataset", default="data/evaluation/questions_seed.json")
    parser.add_argument("--report", default="docs/evaluation_report.md")
    parser.add_argument("--results", default=None, help="Caminho opcional para salvar resultados JSON detalhados.")
    args = parser.parse_args()

    dataset_path = ROOT / args.dataset
    report_path = ROOT / args.report
    results_path = ROOT / args.results if args.results else None
    dataset = json.loads(dataset_path.read_text(encoding="utf-8-sig"))

    rows: list[dict[str, Any]] = []
    for item in dataset:
        result = ask(item["question"], user_key=f"evaluation:{dataset_path.stem}")
        metrics = calculate_basic_metrics(
            question=item["question"],
            answer=result["answer"],
            sources=result["sources"],
            expected_terms=item.get("expected_terms"),
            expected_source_types=item.get("expected_source_types"),
        )
        advanced_metrics = calculate_advanced_metrics(item, result)
        merged_metrics = {**result["metrics"], **metrics, **advanced_metrics}
        row = {
            "item": item,
            "answer": result["answer"],
            "route": result["route"],
            "sources": result["sources"],
            "metrics": merged_metrics,
        }
        rows.append(row)
        print(
            f"{item['id']}: expected={item.get('category')} "
            f"route={result['route']['category']} "
            f"contexts={result['metrics']['retrieved_contexts']} "
            f"errors={','.join(merged_metrics.get('error_types') or []) or '-'}"
        )

    if results_path:
        results_path.parent.mkdir(parents=True, exist_ok=True)
        results_path.write_text(json.dumps(rows, indent=2, ensure_ascii=False, default=str), encoding="utf-8")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(_build_report(dataset_path, rows), encoding="utf-8")
    print(f"Relatório salvo em {report_path}")
    if results_path:
        print(f"Resultados detalhados salvos em {results_path}")


def _build_report(dataset_path: Path, rows: list[dict[str, Any]]) -> str:
    distribution = Counter(str(row["item"].get("category") or "sem_categoria") for row in rows)
    overall = _metric_summary(rows)
    by_category = _category_summary(rows)
    errors = _error_counts(rows)
    successes = _examples(rows, success=True)
    failures = _examples(rows, success=False)

    lines = [
        "# Relatório de Avaliação v1 - AgroTech",
        "",
        f"Gerado em: {datetime.now().isoformat(timespec='seconds')}",
        f"Dataset: `{dataset_path.as_posix()}`",
        "",
        "## Tamanho do dataset",
        "",
        f"- Total de perguntas: {len(rows)}",
        "",
        "## Distribuição por categoria",
        "",
        "| Categoria | Perguntas |",
        "|---|---:|",
    ]
    for category, count in sorted(distribution.items()):
        lines.append(f"| {category} | {count} |")

    metric_groups = {
        "Métricas de precisão financeira": ["numeric_accuracy", "calculation_accuracy", "source_accuracy", "period_accuracy", "account_mapping_accuracy"],
        "Métricas de recuperação e fontes": ["context_precision", "context_recall", "financial_context_recall", "structured_evidence_recall", "cpc_recall", "business_guide_recall", "source_type_recall", "token_context_recall", "citation_coverage"],
        "Métricas de resposta": ["answer_relevancy", "unsupported_claim_rate", "section_completeness", "refusal_accuracy"],
        "Métricas de uso de fontes": ["cpc_usage_accuracy", "cpc_overuse_penalty", "recommendation_grounding", "cpc_missing_when_needed"],
        "Métricas operacionais": ["latency_ms"],
    }
    for title, keys in metric_groups.items():
        lines.extend(["", f"## {title}", "", "| Métrica | Média |", "|---|---:|"])
        for key in keys:
            if key in overall:
                lines.append(f"| {key} | {overall[key]} |")

    lines.extend(
        [
            "",
            "## Métricas por categoria",
            "",
            "| Categoria | Itens | Source accuracy | Numeric accuracy | Calculation accuracy | Refusal accuracy | Section completeness | Erros |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for category, values in sorted(by_category.items()):
        lines.append(
            f"| {category} | {values['count']} | {values.get('source_accuracy')} | "
            f"{values.get('numeric_accuracy')} | {values.get('calculation_accuracy')} | "
            f"{values.get('refusal_accuracy')} | {values.get('section_completeness')} | {values['errors']} |"
        )

    lines.extend(["", "## Matriz de erros", "", "| Erro | Ocorrencias |", "|---|---:|"])
    if errors:
        for error, count in sorted(errors.items()):
            lines.append(f"| {error} | {count} |")
    else:
        lines.append("| sem_erros_detectados | 0 |")

    lines.extend(["", "## Exemplos de acertos", ""])
    if successes:
        for row in successes:
            lines.append(_example_line(row))
    else:
        lines.append("- Nenhum exemplo sem erro heuristico foi encontrado nesta rodada.")

    lines.extend(["", "## Exemplos de falhas", ""])
    if failures:
        for row in failures:
            lines.append(_example_line(row))
    else:
        lines.append("- Nenhuma falha heuristica foi detectada nesta rodada.")

    lines.extend(
        [
            "",
            "## Interpretação dos resultados",
            "",
            "- O desafio original pedia cuidados para reduzir alucinações do modelo. Nesta versão, isso foi tratado por cálculo determinístico em Python, recuperação de fontes rastreáveis e avaliação em dataset curado.",
            "- `source_accuracy` e `citation_coverage` indicam que o sistema tende a citar documentos corretos quando encontra evidências.",
            "- O `context_recall` antigo, baseado em tokens e termos compostos, era limitado. Esta rodada separa recall financeiro, estruturado, CPC, guias e tipos de fonte.",
            "- As métricas não garantem ausência total de alucinação, mas reduzem significativamente o risco de respostas inventadas dentro do escopo avaliado.",
            "- As principais falhas restantes devem ser lidas por tipo: conta errada, overuse/missing de CPC e recomendação sem guia suficiente.",
            "- Os próximos ajustes focam em roteamento, normalização fina de contas e recall por evidência estruturada.",
            "",
            "## Limitacoes",
            "",
            "- As métricas são determinísticas e heurísticas; elas ajudam a comparar rodadas, mas não substituem revisão contábil.",
            "- Gabaritos numéricos dependem da DRE estruturada e devem passar por revisão manual amostral antes de divulgação externa.",
            "- CPCs e guias de gestão são avaliados como contexto metodológico, não como fonte de valores financeiros.",
            "- Não foram usados LLM-as-judge, BERTScore, BLEURT ou NLI nesta versão.",
            "",
            "## Proximos passos",
            "",
            "- Revisar manualmente os casos com `wrong_account`, `wrong_company` ou `missing_source`.",
            "- Corrigir casos de roteamento quando perguntas combinarem comparação, margem e múltiplas contas.",
            "- Congelar uma tag `v1.0` somente após a revisão manual dos gabaritos críticos.",
        ]
    )
    return "\n".join(lines) + "\n"


def _metric_summary(rows: list[dict[str, Any]]) -> dict[str, float]:
    summary: dict[str, float] = {}
    for key in METRIC_KEYS:
        values = [float(row["metrics"][key]) for row in rows if row["metrics"].get(key) is not None]
        if values:
            summary[key] = round(mean(values), 4)
    return summary


def _category_summary(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[str(row["item"].get("category") or "sem_categoria")].append(row)

    summary: dict[str, dict[str, Any]] = {}
    for category, items in grouped.items():
        values: dict[str, Any] = {
            "count": len(items),
            "errors": sum(len(item["metrics"].get("error_types") or []) for item in items),
        }
        for metric in (
            "source_accuracy",
            "numeric_accuracy",
            "calculation_accuracy",
            "refusal_accuracy",
            "section_completeness",
        ):
            metric_values = [float(item["metrics"][metric]) for item in items if item["metrics"].get(metric) is not None]
            values[metric] = round(mean(metric_values), 4) if metric_values else None
        summary[category] = values
    return summary


def _error_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        for error in row["metrics"].get("error_types") or []:
            counts[str(error)] = counts.get(str(error), 0) + 1
    return counts


def _examples(rows: list[dict[str, Any]], *, success: bool) -> list[dict[str, Any]]:
    selected = []
    for row in rows:
        errors = row["metrics"].get("error_types") or []
        if success and not errors:
            selected.append(row)
        if not success and errors:
            selected.append(row)
        if len(selected) == 3:
            break
    return selected


def _example_line(row: dict[str, Any]) -> str:
    item = row["item"]
    metrics = row["metrics"]
    errors = ", ".join(metrics.get("error_types") or []) or "sem erro heuristico"
    answer_preview = " ".join(str(row.get("answer") or "").split())[:220]
    return (
        f"- `{item['id']}` ({item.get('category')} -> {row['route'].get('category')}): "
        f"{errors}. Resposta: {answer_preview}"
    )


if __name__ == "__main__":
    main()
