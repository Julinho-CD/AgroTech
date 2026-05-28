from __future__ import annotations

import json
import re
import unicodedata
import urllib.error
import urllib.request
from typing import Any

from agrotech.config import settings
from agrotech.domain import Chunk
from agrotech.rag.prompt_builder import build_prompt, normalize_response_depth


FINANCIAL_DOCUMENT_TYPES = {"financial_primary", "dre"}
ANALYTICAL_DEPTHS = {"analytical", "technical", "recommendative"}
NUMBER_RE = r"\(?-?\d{1,3}(?:\.\d{3})*(?:,\d+)?\)?"
YEAR_RE = re.compile(r"\b(20\d{2})\b")
INDICATORS = (
    ("Receita líquida", r"Receita\s+L[ií]quida"),
    ("Receita líquida de vendas", r"Receita\s+l[ií]quida\s+de\s+vendas"),
    ("Receita de venda de bens e/ou servicos", r"Receita\s+de\s+Venda\s+de\s+Bens\s+e/ou\s+Servi[cç]os"),
    ("Custo dos bens e/ou servicos vendidos", r"Custo\s+dos\s+Bens\s+e/ou\s+Servi[cç]os\s+Vendidos"),
    ("Resultado bruto", r"Resultado\s+Bruto"),
    ("Resultado operacional", r"Resultado\s+operacional"),
    ("Resultado financeiro", r"Resultado\s+Financeiro"),
    ("Receitas financeiras", r"Receitas\s+Financeiras"),
    ("Despesas financeiras", r"Despesas\s+Financeiras"),
    ("Lucro liquido", r"Lucro\s+\(?preju[ií]zo\)?\s+l[ií]quido|Lucro\s+l[ií]quido"),
    ("EBITDA ajustado", r"EBITDA\s+ajustado"),
)


def build_extractive_answer(
    question: str,
    chunks: list[Chunk],
    category: str = "factual",
    response_depth: str | None = None,
    evidence_package: Any | None = None,
) -> str:
    depth = normalize_response_depth(response_depth)
    financial_chunks = (
        [
            *getattr(evidence_package, "financial_evidence_chunks", []),
            *getattr(evidence_package, "company_narrative_chunks", []),
        ]
        if evidence_package
        else [chunk for chunk in chunks if chunk.document_type in FINANCIAL_DOCUMENT_TYPES]
    )
    context_chunks = (
        [
            *getattr(evidence_package, "accounting_standard_chunks", []),
            *getattr(evidence_package, "accounting_methodology_chunks", []),
            *getattr(evidence_package, "agro_accounting_chunks", []),
            *getattr(evidence_package, "business_guidance_chunks", []),
            *getattr(evidence_package, "economic_context_chunks", []),
            *getattr(evidence_package, "complementary_accounting_chunks", []),
        ]
        if evidence_package
        else [chunk for chunk in chunks if chunk.document_type not in FINANCIAL_DOCUMENT_TYPES]
    )
    data_rows = _extract_financial_rows(question, financial_chunks)
    source_rows = _source_rows_from_package(evidence_package) if evidence_package else _source_rows(financial_chunks, context_chunks)
    context_summary = (
        _context_summary_from_package(evidence_package, category)
        if evidence_package
        else _context_summary(financial_chunks, context_chunks, category)
    )

    if depth in ANALYTICAL_DEPTHS:
        return _build_analytical_extractive_answer(
            question=question,
            category=category,
            data_rows=data_rows,
            source_rows=source_rows,
            context_summary=context_summary,
            response_depth=depth,
        )

    sections = [
        "### Resposta",
        _direct_answer(question, data_rows, category),
    ]

    if data_rows:
        sections.extend(
            [
                "### Dados encontrados",
                _financial_table(data_rows),
            ]
        )
    else:
        sections.extend(
            [
                "### Dados encontrados",
                (
                    "Não identifiquei um valor direto e legível para o indicador solicitado nos trechos "
                    "recuperados. A consulta abaixo mostra quais documentos foram usados para apoiar a resposta."
                ),
            ]
        )

    if category in {"comparative", "year_comparison", "company_comparison", "interpretive", "interpretive_accounting", "interpretive_business", "recommendative", "recommendative_management"}:
        sections.extend(["### Leitura", _category_guidance(category)])

    if source_rows:
        sections.extend(["### Fontes consultadas", _source_table(source_rows)])

    sections.extend(
        [
            "### Limitações",
            (
                "A resposta considera apenas os documentos disponíveis no acervo. "
                "Quando um valor não aparece claramente nos trechos, o sistema deve sinalizar a limitação "
                "em vez de completar a informação por inferência."
            ),
        ]
    )

    return "\n\n".join(sections)


def build_accounting_answer(
    question: str,
    chunks: list[Chunk],
    category: str,
    accounting_analysis: dict[str, object],
    response_depth: str | None = None,
    evidence_package: Any | None = None,
) -> str:
    depth = normalize_response_depth(response_depth)
    source_rows = (
        _source_rows_from_package(evidence_package)
        if evidence_package
        else _source_rows(
            [chunk for chunk in chunks if chunk.document_type in FINANCIAL_DOCUMENT_TYPES],
            [chunk for chunk in chunks if chunk.document_type not in FINANCIAL_DOCUMENT_TYPES],
        )
    )
    data_rows = accounting_analysis.get("data_rows") or []
    calculations = accounting_analysis.get("calculations") or []
    limitations = accounting_analysis.get("limitations") or []

    if depth in ANALYTICAL_DEPTHS:
        return _build_analytical_accounting_answer(
            question=question,
            chunks=chunks,
            category=category,
            accounting_analysis=accounting_analysis,
            source_rows=source_rows,
            response_depth=depth,
            evidence_package=evidence_package,
        )

    sections = [
        "### Resposta direta",
        str(accounting_analysis.get("direct_answer") or _response_intro(category)),
        "### Dados financeiros utilizados",
        _accounting_data_table(data_rows) if data_rows else "Não encontrei linhas estruturadas suficientes para a conta solicitada.",
        "### Cálculos realizados",
        _calculation_table(calculations) if calculations else "Nenhum cálculo foi necessário ou possível com os dados estruturados encontrados.",
        "### Análise contábil",
        _accounting_guidance(category),
    ]

    if category in {"recommendative", "recommendative_management"}:
        sections.extend(["### Recomendacoes", _category_guidance(category)])

    if source_rows:
        sections.extend(["### Fontes", _source_table(source_rows)])

    sections.extend(
        [
            "### Limitações",
            _limitations_text(limitations),
        ]
    )
    return "\n\n".join(sections)


def _build_analytical_extractive_answer(
    *,
    question: str,
    category: str,
    data_rows: list[dict[str, str]],
    source_rows: list[dict[str, str]],
    context_summary: str,
    response_depth: str,
) -> str:
    recommendations = _recommendations_text(category, bool(data_rows), context_summary)
    sections = [
        "### Sintese executiva",
        _direct_answer(question, data_rows, category),
        "### Evidencias financeiras",
        _financial_table(data_rows) if data_rows else (
            "Nao identifiquei um valor direto e legivel para o indicador solicitado nos trechos recuperados."
        ),
        "### Calculos e indicadores",
        "Nenhum calculo adicional foi executado pelo backend para esta resposta.",
        "### Analise contabil",
        _accounting_guidance(category),
        "### Contexto complementar",
        context_summary or "Nao ha trechos descritivos complementares suficientes para ampliar a leitura.",
        "### Pontos de atencao",
        _attention_points(category, bool(data_rows), bool(context_summary)),
    ]
    if recommendations or response_depth == "recommendative":
        sections.extend(["### Recomendacoes exploratorias", recommendations])
    if source_rows:
        sections.extend(["### Fontes utilizadas", _source_table_by_type(source_rows)])
    sections.extend(["### Limitacoes", _limitations_text([])])
    return "\n\n".join(sections)


def _build_analytical_accounting_answer(
    *,
    question: str,
    chunks: list[Chunk],
    category: str,
    accounting_analysis: dict[str, object],
    source_rows: list[dict[str, str]],
    response_depth: str,
    evidence_package: Any | None = None,
) -> str:
    data_rows = accounting_analysis.get("data_rows") or []
    calculations = accounting_analysis.get("calculations") or []
    limitations = accounting_analysis.get("limitations") or []
    financial_chunks = [chunk for chunk in chunks if chunk.document_type in FINANCIAL_DOCUMENT_TYPES]
    context_chunks = [chunk for chunk in chunks if chunk.document_type not in FINANCIAL_DOCUMENT_TYPES]
    context_summary = (
        _context_summary_from_package(evidence_package, category)
        if evidence_package
        else _context_summary(financial_chunks, context_chunks, category)
    )
    recommendations = _recommendations_text(category, bool(data_rows), context_summary)

    sections = [
        "### Sintese executiva",
        str(accounting_analysis.get("direct_answer") or _response_intro(category)),
        "### Evidencias financeiras",
        _accounting_data_table(data_rows) if data_rows else "Nao encontrei linhas estruturadas suficientes para a conta solicitada.",
        "### Calculos e indicadores",
        _calculation_table(calculations) if calculations else "Nenhum calculo foi necessario ou possivel com os dados estruturados encontrados.",
        "### Analise contabil",
        _analytical_accounting_guidance(category, data_rows, calculations, response_depth),
        "### Contexto complementar",
        context_summary or "Nao ha trechos narrativos adicionais suficientes para sustentar uma leitura descritiva alem dos dados estruturados.",
        "### Pontos de atencao",
        _attention_points(category, bool(data_rows), bool(context_summary)),
    ]
    if recommendations or category in {"recommendative", "recommendative_management"} or response_depth == "recommendative":
        sections.extend(["### Recomendacoes exploratorias", recommendations])
    if source_rows:
        sections.extend(["### Fontes utilizadas", _source_table_by_type(source_rows)])
    sections.extend(["### Limitacoes", _limitations_text(limitations)])
    return "\n\n".join(sections)


def _analytical_accounting_guidance(
    category: str,
    data_rows: object,
    calculations: object,
    response_depth: str,
) -> str:
    base = _accounting_guidance(category)
    if category in {"margin", "vertical_analysis"}:
        return (
            f"{base} Interprete a relacao entre receita, custos, despesas e resultado apenas como leitura "
            "contabil dos valores observados; causas operacionais exigem notas, relatorios ou guias recuperados."
        )
    if category in {"horizontal_analysis", "year_comparison"}:
        return (
            f"{base} A leitura deve separar direcao da variacao, magnitude calculada e possiveis fatores a "
            "investigar nos trechos descritivos disponiveis."
        )
    if category == "company_comparison":
        return (
            f"{base} Diferencas de escala nao indicam desempenho superior por si so; compare tambem margem, "
            "base contabil e composicao de custos quando houver dados."
        )
    if response_depth == "technical":
        return f"{base} As tabelas preservam conta, periodo, valor, base contabil e fonte para auditoria."
    return base


def _accounting_data_table(rows: object) -> str:
    if not isinstance(rows, list):
        return "Dados estruturados indisponíveis."
    lines = [
        "| Empresa | Período | Conta | Valor | Base | Fonte |",
        "|---|---:|---|---:|---|---|",
    ]
    for row in rows[:12]:
        if not isinstance(row, dict):
            continue
        lines.append(
            "| {company} | {period} | {account} | {value} | {basis} | {source} |".format(
                company=row.get("company", ""),
                period=row.get("period", ""),
                account=row.get("account", ""),
                value=row.get("value", ""),
                basis=row.get("basis", ""),
                source=row.get("source", ""),
            )
        )
    return "\n".join(lines)


def _calculation_table(rows: object) -> str:
    if not isinstance(rows, list):
        return "Cálculos indisponíveis."
    lines = [
        "| Cálculo | Resultado | Fórmula | Fonte |",
        "|---|---:|---|---|",
    ]
    for row in rows[:8]:
        if not isinstance(row, dict):
            continue
        lines.append(
            "| {label} | {value} | {formula} | {source} |".format(
                label=row.get("label", ""),
                value=row.get("value", ""),
                formula=row.get("formula", ""),
                source=row.get("source", ""),
            )
        )
    return "\n".join(lines)


def _accounting_guidance(category: str) -> str:
    if category == "margin":
        return "Margens foram calculadas no backend a partir das linhas estruturadas da DRE; o modelo não estimou percentuais."
    if category == "horizontal_analysis":
        return "A análise horizontal compara períodos equivalentes e usa a variação percentual calculada em Python."
    if category == "vertical_analysis":
        return "A análise vertical mede a representatividade da conta sobre a receita líquida do mesmo período."
    if category == "company_comparison":
        return "A comparação entre empresas usa a mesma conta contábil e preserva empresa, ano, base, página e documento."
    if category == "year_comparison":
        return "A comparação entre anos usa valores estruturados e aponta variação quando há dois períodos comparáveis."
    return "Os valores foram lidos da tabela estruturada de DRE e rastreados até documento, página e base contábil."


def _limitations_text(limitations: object) -> str:
    default = (
        "A resposta considera apenas dados estruturados extraídos das DREs e os trechos recuperados. "
        "Quando uma conta não está disponível, o sistema não completa valores por inferência."
    )
    if not isinstance(limitations, list) or not limitations:
        return default
    items = "\n".join(f"- {item}" for item in limitations)
    return f"{default}\n{items}"


def _extract_financial_rows(question: str, chunks: list[Chunk]) -> list[dict[str, str]]:
    targets = _target_indicators(question)
    if not targets:
        targets = list(INDICATORS[:4])

    statement_chunks = [chunk for chunk in chunks if _is_primary_statement(chunk.text)]
    rows = _extract_rows_from_chunks(targets, statement_chunks)
    if rows:
        return _prefer_consolidated(rows)[:9]
    rows = _extract_rows_from_chunks(targets, chunks)
    return _prefer_consolidated(rows)[:9]


def _extract_rows_from_chunks(
    targets: list[tuple[str, str]],
    chunks: list[Chunk],
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen: set[tuple[str, str, str, str]] = set()
    for chunk in sorted(chunks, key=lambda item: item.score, reverse=True):
        text = " ".join((chunk.text or "").split())
        for label, pattern in targets:
            values = _extract_values(text, pattern)
            if not values:
                continue
            periods = _periods_for(chunk, text, len(values))
            basis = _basis(text)
            for period, value in zip(periods, values):
                key = (label, period, value, basis)
                if key in seen:
                    continue
                seen.add(key)
                rows.append(
                    {
                        "indicator": label,
                        "period": period,
                        "value": _money(value),
                        "basis": basis,
                        "source": f"{chunk.title}, p. {chunk.page}",
                    }
                )
            if rows:
                break
        if len(rows) >= 9:
            break
    return rows


def _is_primary_statement(text: str) -> bool:
    normalized = _normalize(text)
    return "demonstracao do resultado" in normalized and "codigo da conta" in normalized


def _target_indicators(question: str) -> list[tuple[str, str]]:
    normalized_question = _normalize(question)
    targets = []
    for label, pattern in INDICATORS:
        normalized_label = _normalize(label)
        if all(term in normalized_question for term in normalized_label.split()):
            targets.append((label, pattern))
    if "receita" in normalized_question and not targets:
        targets.append(INDICATORS[0])
    if "lucro" in normalized_question and "liquido" in normalized_question:
        targets.append(INDICATORS[-2])
    return targets


def _extract_values(text: str, indicator_pattern: str) -> list[str]:
    pattern = re.compile(
        rf"(?:\d\.\d{{2}}(?:\.\d{{2}})?\s+)?{indicator_pattern}\s+"
        rf"({NUMBER_RE})(?:\s+({NUMBER_RE}))?(?:\s+({NUMBER_RE}))?",
        re.I,
    )
    match = pattern.search(text)
    if not match:
        return []
    return [value for value in match.groups() if value]


def _periods_for(chunk: Chunk, text: str, count: int) -> list[str]:
    years = []
    for year in YEAR_RE.findall(text[:450]):
        if year not in years:
            years.append(year)
    years = sorted((int(year) for year in years), reverse=True)
    if len(years) >= count:
        return [str(year) for year in years[:count]]
    return [str(chunk.year - offset) for offset in range(count)]


def _basis(text: str) -> str:
    normalized = _normalize(text[:260])
    if "dfs consolidadas" in normalized or "consolidado" in normalized:
        return "Consolidado"
    if "dfs individuais" in normalized or "controladora" in normalized:
        return "Controladora"
    return "Documento"


def _money(value: str) -> str:
    cleaned = value.strip()
    if cleaned.startswith("(") and cleaned.endswith(")"):
        cleaned = "-" + cleaned[1:-1]
    return f"R$ {cleaned} mil"


def _prefer_consolidated(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return sorted(rows, key=lambda row: 0 if row["basis"] == "Consolidado" else 1)


def _direct_answer(question: str, rows: list[dict[str, str]], category: str) -> str:
    if not rows:
        return _response_intro(category)

    target_years = YEAR_RE.findall(question)
    preferred = rows[0]
    if target_years:
        for row in rows:
            if row["period"] in target_years and row["basis"] == "Consolidado":
                preferred = row
                break
        else:
            for row in rows:
                if row["period"] in target_years:
                    preferred = row
                    break

    return (
        f"O dado mais direto encontrado foi **{preferred['indicator']}** de "
        f"**{preferred['value']}** para **{preferred['period']}**, na base "
        f"**{preferred['basis']}**. A fonte usada foi {preferred['source']}."
    )


def _financial_table(rows: list[dict[str, str]]) -> str:
    lines = [
        "| Indicador | Período | Valor | Base | Fonte |",
        "|---|---:|---:|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row['indicator']} | {row['period']} | {row['value']} | {row['basis']} | {row['source']} |"
        )
    return "\n".join(lines)


def _source_rows(
    financial_chunks: list[Chunk],
    context_chunks: list[Chunk],
) -> list[dict[str, str]]:
    rows = []
    ordered_financial = sorted(financial_chunks, key=_source_priority)
    for chunk in [*ordered_financial[:4], *context_chunks[:3]]:
        rows.append(
            {
                "document": chunk.title,
                "page": str(chunk.page),
                "type": _document_type_label(chunk.document_type),
                "use": _source_use(chunk),
            }
        )
    return rows


def _source_rows_from_package(evidence_package: Any | None) -> list[dict[str, str]]:
    if not evidence_package:
        return []
    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    for group, sources in getattr(evidence_package, "sources_by_type", {}).items():
        for source in sources[:4]:
            identity = f"{source.get('document_id')}:{source.get('chunk_id')}:{source.get('page')}"
            if identity in seen:
                continue
            seen.add(identity)
            document_type = str(source.get("document_type") or group)
            rows.append(
                {
                    "document": str(source.get("document_title") or source.get("document_id") or "Fonte"),
                    "page": str(source.get("page") or ""),
                    "type": _source_group_label(group, document_type),
                    "use": _source_group_use(group, document_type),
                }
            )
    return rows[:12]


def _source_group_label(group: str, document_type: str) -> str:
    labels = {
        "structured_financial_data": "DRE estruturada",
        "financial_evidence": "DRE",
        "company_narrative": "Narrativa da companhia",
        "accounting_standard": "Base contabil",
        "accounting_methodology": "Metodologia contabil",
        "agro_accounting": "Contabilidade agro",
        "business_guidance": "Guia de gestao",
        "economic_context": "Contexto economico/setorial",
        "complementary_accounting": "Base contabil complementar",
    }
    return labels.get(group, _document_type_label(document_type))


def _source_group_use(group: str, document_type: str) -> str:
    uses = {
        "structured_financial_data": "Valor financeiro estruturado",
        "financial_evidence": "Evidencia financeira primaria",
        "company_narrative": "Contexto narrativo da companhia",
        "accounting_standard": "Metodo e interpretacao contabil",
        "accounting_methodology": "Metodo e interpretacao contabil",
        "agro_accounting": "Metodo para ativo biologico, valor justo ou estoques",
        "business_guidance": "Apoio para recomendacoes exploratorias",
        "economic_context": "Contexto complementar",
        "complementary_accounting": "Metodo contabil complementar",
    }
    return uses.get(group, _source_use(Chunk(
        id="synthetic",
        document_id="synthetic",
        title="Fonte",
        company="",
        year=0,
        document_type=document_type,
        page=0,
        chunk_index=0,
        text="",
    )))


def _source_priority(chunk: Chunk) -> tuple[int, float]:
    normalized = _normalize(chunk.text)
    if "dfs consolidadas" in normalized or "consolidado" in normalized[:280]:
        basis_priority = 0
    elif "dfs individuais" in normalized or "controladora" in normalized[:280]:
        basis_priority = 1
    else:
        basis_priority = 2
    return (basis_priority, -chunk.score)


def _source_table(rows: list[dict[str, str]]) -> str:
    lines = [
        "| Documento | Página | Tipo | Uso na resposta |",
        "|---|---:|---|---|",
    ]
    for row in rows:
        lines.append(f"| {row['document']} | {row['page']} | {row['type']} | {row['use']} |")
    return "\n".join(lines)


def _source_table_by_type(rows: list[dict[str, str]]) -> str:
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        grouped.setdefault(row["type"], []).append(row)

    sections = []
    for source_type, items in grouped.items():
        sections.append(f"**{source_type}**")
        sections.append(_source_table(items))
    return "\n\n".join(sections)


def _context_summary(
    financial_chunks: list[Chunk],
    context_chunks: list[Chunk],
    category: str,
) -> str:
    candidates = [
        chunk
        for chunk in [*financial_chunks, *context_chunks]
        if not _is_primary_statement(chunk.text) and _has_narrative_value(chunk.text)
    ]
    if not candidates:
        return ""

    lines = []
    for chunk in sorted(candidates, key=lambda item: item.score, reverse=True)[:3]:
        source_type = _document_type_label(chunk.document_type)
        cleaned = _sentence_excerpt(chunk.text)
        lines.append(
            f"- {cleaned} Fonte: {chunk.title}, pagina {chunk.page}, tipo {source_type}."
        )
    if category in {"recommendative", "recommendative_management"}:
        lines.append(
            "Esses trechos apoiam hipoteses de investigacao; eles nao substituem os valores das DREs como evidencia primaria."
        )
    return "\n".join(lines)


def _context_summary_from_package(evidence_package: Any | None, category: str) -> str:
    if not evidence_package:
        return ""
    groups = [
        ("Narrativa da companhia", getattr(evidence_package, "company_narrative_chunks", []) or []),
        ("Base contabil", getattr(evidence_package, "accounting_standard_chunks", []) or []),
        ("Contabilidade agro", getattr(evidence_package, "agro_accounting_chunks", []) or []),
        ("Guias de gestao", getattr(evidence_package, "business_guidance_chunks", []) or []),
        ("Contexto economico/setorial", getattr(evidence_package, "economic_context_chunks", []) or []),
        ("Base contabil complementar", getattr(evidence_package, "complementary_accounting_chunks", []) or []),
    ]
    lines = []
    seen: set[str] = set()
    for label, chunks in groups:
        for chunk in chunks:
            key = str(chunk.storage_id or chunk.id)
            if key in seen or not _has_narrative_value(chunk.text):
                continue
            seen.add(key)
            cleaned = _sentence_excerpt(chunk.text)
            lines.append(f"- {label}: {cleaned} Fonte: {chunk.title}, pagina {chunk.page}.")
            if len(lines) >= 5:
                break
        if len(lines) >= 5:
            break
    warnings = getattr(evidence_package, "warnings", []) or []
    for warning in warnings:
        lines.append(f"- Regra de uso: {warning}")
    if category in {"recommendative", "recommendative_management"}:
        lines.append(
            "- Guias de gestao e contexto economico apoiam hipoteses de melhoria, mas nao substituem fatos financeiros extraidos das DREs."
        )
    return "\n".join(lines)


def _has_narrative_value(text: str) -> bool:
    normalized = _normalize(text)
    signals = (
        "relatorio da administracao",
        "risco",
        "custos",
        "margem",
        "gestao",
        "viabilidade",
        "contexto",
        "resultado",
        "mercado",
        "produtividade",
        "rentabilidade",
    )
    return len((text or "").split()) >= 25 and any(signal in normalized for signal in signals)


def _sentence_excerpt(text: str, limit: int = 260) -> str:
    cleaned = " ".join((text or "").split())
    if len(cleaned) <= limit:
        return cleaned
    end = cleaned.rfind(".", 0, limit)
    if end >= 120:
        return cleaned[: end + 1]
    return cleaned[: limit - 3].rstrip() + "..."


def _attention_points(category: str, has_data: bool, has_context: bool) -> str:
    points = []
    if not has_data:
        points.append("- Priorize a validacao em DREs ou linhas estruturadas antes de concluir sobre valores.")
    if category in {"margin", "vertical_analysis", "horizontal_analysis"}:
        points.append("- Verifique se os periodos, a unidade e a base contabil sao comparaveis.")
    if category in {"interpretive", "interpretive_accounting", "interpretive_business", "recommendative", "recommendative_management"}:
        points.append("- Trate relacoes causais como hipoteses ate haver nota explicativa ou trecho descritivo direto.")
    if has_context:
        points.append("- Use o contexto complementar para orientar investigacao, nao para substituir fatos financeiros.")
    if not points:
        points.append("- Preserve a rastreabilidade entre valor, conta, periodo, documento e pagina.")
    return "\n".join(points)


def _recommendations_text(category: str, has_data: bool, context_summary: str) -> str:
    if category not in {"recommendative", "recommendative_management"}:
        return ""
    lines = [
        "- Investigar a composicao de receita, custos, despesas e resultado financeiro antes de propor acao operacional.",
        "- Usar guias de gestao apenas como apoio metodologico para levantar hipoteses de melhoria.",
    ]
    if has_data:
        lines.append("- Conectar cada acao exploratoria ao indicador financeiro que motivou a investigacao.")
    if context_summary:
        lines.append("- Priorizar pontos que aparecem tanto nas DREs quanto nos guias ou contextos recuperados.")
    lines.append("- Nao interpretar estes pontos como recomendacao de investimento ou consultoria financeira.")
    return "\n".join(lines)


def _source_use(chunk: Chunk) -> str:
    if chunk.document_type in FINANCIAL_DOCUMENT_TYPES:
        return "Evidência primária"
    if chunk.document_type == "accounting_knowledge":
        return "Metodologia contabil"
    if chunk.document_type in {"accounting_standard", "accounting_methodology", "agro_accounting"}:
        return "Metodologia contabil"
    return "Contexto complementar"


def _document_type_label(document_type: str) -> str:
    labels = {
        "financial_primary": "DRE",
        "dre": "DRE",
        "business_guide": "Guia",
        "sector_context": "Contexto setorial",
        "economic_context": "Contexto macro",
        "financial_context": "Contexto financeiro",
        "accounting_knowledge": "Base contabil",
        "accounting_standard": "Base contabil",
        "accounting_methodology": "Metodologia contabil",
        "agro_accounting": "Contabilidade agro",
    }
    return labels.get(document_type, document_type)


def _category_guidance(category: str) -> str:
    if category in {"recommendative", "recommendative_management"}:
        return (
            "Use os dados financeiros como ponto de partida para investigar receita, custos, margem e "
            "resultado financeiro. Contextos setoriais ajudam a formular hipóteses, mas não provam causas."
        )
    if category in {"interpretive", "interpretive_accounting", "interpretive_business"}:
        return (
            "A interpretação separa o fato observado na DRE das hipóteses explicativas. "
            "Causas devem ser validadas nas notas e demonstrações."
        )
    if category in {"comparative", "year_comparison", "company_comparison"}:
        return (
            "Compare períodos equivalentes, a mesma base contábil e a mesma unidade monetária antes de "
            "tirar conclusões."
        )
    return ""


def _response_intro(category: str) -> str:
    if category in {"recommendative", "recommendative_management"}:
        return (
            "Não encontrei um número direto nos trechos recuperados. Ainda assim, as fontes abaixo podem "
            "orientar pontos de investigação, sem caracterizar recomendação de investimento."
        )
    if category in {"interpretive", "interpretive_accounting", "interpretive_business"}:
        return (
            "Não encontrei um número direto nos trechos recuperados. A resposta deve ser lida como uma "
            "interpretação limitada ao acervo consultado."
        )
    if category in {"comparative", "year_comparison", "company_comparison"}:
        return (
            "Não encontrei valores comparáveis claros nos trechos recuperados. Confira as fontes listadas "
            "antes de concluir variações entre períodos ou empresas."
        )
    return (
        "Não encontrei um valor direto e confiável nos trechos recuperados para responder de forma objetiva."
    )


def _normalize(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text or "")
    without_accents = "".join(char for char in normalized if not unicodedata.combining(char))
    return without_accents.lower()


def generate_answer(
    question: str,
    chunks: list[Chunk],
    category: str = "factual",
    accounting_analysis: dict[str, object] | None = None,
    response_depth: str | None = None,
    evidence_package: Any | None = None,
) -> tuple[str, dict[str, object]]:
    depth = normalize_response_depth(response_depth)
    if accounting_analysis:
        return build_accounting_answer(
            question,
            chunks,
            category,
            accounting_analysis,
            depth,
            evidence_package=evidence_package,
        ), {
            "llm_provider": "deterministic",
            "llm_model": "accounting-python",
            "llm_fallback": False,
            "response_depth": depth,
        }

    provider = settings.llm_provider.lower()
    if provider == "ollama":
        try:
            return _generate_with_ollama(question, chunks, category, depth, evidence_package), {
                "llm_provider": "ollama",
                "llm_model": settings.llm_model,
                "llm_fallback": False,
                "response_depth": depth,
            }
        except Exception as exc:
            answer = build_extractive_answer(question, chunks, category, depth, evidence_package)
            return answer, {
                "llm_provider": "extractive",
                "llm_model": "none",
                "llm_fallback": True,
                "llm_error": str(exc)[:200],
                "response_depth": depth,
            }

    return build_extractive_answer(question, chunks, category, depth, evidence_package), {
        "llm_provider": "extractive",
        "llm_model": "none",
        "llm_fallback": False,
        "response_depth": depth,
    }


def _generate_with_ollama(
    question: str,
    chunks: list[Chunk],
    category: str,
    response_depth: str,
    evidence_package: Any | None = None,
) -> str:
    payload = {
        "model": settings.llm_model,
        "prompt": build_prompt(
            question,
            chunks,
            category,
            response_depth,
            evidence_package=evidence_package,
        ),
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0.1,
            "num_ctx": 4096,
            "num_predict": settings.llm_num_predict,
        },
    }
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        settings.ollama_url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=settings.llm_timeout_seconds) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Ollama indisponivel em {settings.ollama_url}") from exc

    answer = str(body.get("response") or "").strip()
    if not answer:
        raise RuntimeError("Ollama retornou resposta vazia")
    return answer
