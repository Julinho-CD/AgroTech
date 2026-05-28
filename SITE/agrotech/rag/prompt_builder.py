from __future__ import annotations

from typing import Any

from agrotech.domain import Chunk, excerpt


ALLOWED_RESPONSE_DEPTHS = {"concise", "analytical", "executive", "technical", "recommendative"}
DEFAULT_RESPONSE_DEPTH = "analytical"

CATEGORY_TEMPLATES = {
    "factual_numeric": (
        "Responda objetivamente ao valor pedido, mostre a evidencia financeira e encerre com fontes e limitacoes."
    ),
    "margin": (
        "Explique numerador, denominador e margem calculada pelo backend. Nao calcule percentuais no texto."
    ),
    "horizontal_analysis": (
        "Explique a variacao entre periodos equivalentes usando apenas calculos recebidos do backend."
    ),
    "vertical_analysis": (
        "Explique o peso da conta-alvo sobre a receita liquida usando apenas calculos recebidos do backend."
    ),
    "year_comparison": (
        "Compare anos equivalentes, destaque direcao da variacao e preserve unidade, base contabil e fonte."
    ),
    "company_comparison": (
        "Compare empresas apenas quando a mesma conta, unidade e base contabil forem comparaveis."
    ),
    "interpretive": (
        "Separe fato observado, trecho descritivo, contexto setorial/contabil e hipoteses. "
        "Nao afirme causalidade sem fonte."
    ),
    "interpretive_accounting": (
        "Use DREs como fonte financeira e CPCs apenas para conceitos, metodologia, limitacoes e interpretacao contabil."
    ),
    "interpretive_business": (
        "Use evidencias financeiras, narrativas da empresa e contexto economico/setorial para interpretar o negocio sem afirmar causalidade sem fonte."
    ),
    "recommendative": (
        "Fundamente recomendacoes exploratorias em DREs e guias de gestao. "
        "Nao trate como consultoria financeira."
    ),
    "recommendative_management": (
        "Fundamente recomendacoes exploratorias em DREs e guias de gestao. Use CPCs apenas quando a recomendacao envolver tema contabil."
    ),
    "biological_assets": "Explique ativo biologico com CPC 29; use CPC 46 para valor justo e CPC 16 para produto agricola/estoques.",
    "fair_value": "Explique valor justo com CPC 46 e limite qualquer aplicacao empresarial ao que estiver nas DREs.",
    "inventories_costs": "Explique estoques e custos com CPC 16; use CPC 29 quando envolver produto agricola.",
    "revenue_recognition": "Explique reconhecimento de receita com CPC 47; nao use CPC para valores financeiros da empresa.",
    "fixed_assets_depreciation": "Explique imobilizado e depreciacao com CPC 27; use CPC 01 quando houver recuperabilidade.",
    "leases": "Explique arrendamentos com CPC 06 R2.",
    "impairment": "Explique recuperabilidade com CPC 01 R1 e destaque limitacoes de evidencias.",
    "income_taxes": "Explique tributos sobre lucro com CPC 32.",
    "financial_instruments": "Explique instrumentos financeiros com CPC 48 e evidenciacao com CPC 40 R1.",
    "provisions_contingencies": "Explique provisoes e contingencias com CPC 25.",
    "cash_flow_context": "Explique fluxo de caixa com CPC 03 R2 e conecte a leitura financeira apenas quando houver evidencias.",
    "out_of_scope": "Recuse com clareza e explique o limite do escopo.",
}

DEPTH_INSTRUCTIONS = {
    "concise": (
        "Modo de resposta: concise. Seja direto, com 2 a 4 paragrafos curtos e fontes essenciais."
    ),
    "analytical": (
        "Modo de resposta: analytical. Use a estrutura: Sintese executiva; Evidencias financeiras; "
        "Calculos e indicadores; Analise contabil; Contexto complementar; Pontos de atencao; "
        "Recomendacoes exploratorias, quando aplicavel; Fontes utilizadas; Limitacoes."
    ),
    "executive": (
        "Modo de resposta: executive. Priorize decisao, leitura gerencial, riscos e proximos passos, "
        "mantendo rastreabilidade."
    ),
    "technical": (
        "Modo de resposta: technical. Explique metodologia, contas usadas, base contabil, formulas "
        "recebidas e limites dos dados."
    ),
    "recommendative": (
        "Modo de resposta: recommendative. Transforme evidencias em hipoteses de investigacao e acoes "
        "exploratorias, sempre separando DREs, guias de gestao e contexto complementar."
    ),
}

SYSTEM_INSTRUCTIONS = """Voce e um assistente financeiro para analise de DREs.
Responda apenas com base nos trechos fornecidos.
Se os trechos nao forem suficientes, informe claramente a limitacao.
Nao invente numeros, anos, empresas ou causas.
Quando houver calculos financeiros, use apenas resultados calculados pelo backend; nao calcule percentuais sozinho.
Use trechos narrativos dos DREs quando eles ajudarem a explicar o contexto, mas deixe claro o que e fato e o que e hipotese.
Use base contabil recuperada apenas para metodologia e guias de gestao apenas para recomendacoes ou contexto.
Explique relacoes entre receita, custos, margem, despesas, resultado financeiro e lucro/prejuizo quando a pergunta pedir analise.
Nao afirme causalidade sem fonte e nao trate recomendacoes como consultoria financeira ou recomendacao de investimento.
Sempre cite as fontes usadas com empresa, ano, documento e pagina quando disponiveis.
Use Markdown limpo.
Quando os trechos trouxerem dados em formato de tabela, responda tambem com tabela Markdown.
Nao cole trechos longos ou truncados como evidencia principal; sintetize o dado e deixe a fonte rastreavel."""


def normalize_response_depth(response_depth: str | None) -> str:
    depth = (response_depth or DEFAULT_RESPONSE_DEPTH).strip().lower()
    return depth if depth in ALLOWED_RESPONSE_DEPTHS else DEFAULT_RESPONSE_DEPTH


def build_prompt(
    question: str,
    chunks: list[Chunk],
    category: str = "factual",
    response_depth: str | None = None,
    evidence_package: Any | None = None,
) -> str:
    depth = normalize_response_depth(response_depth)
    category_instruction = CATEGORY_TEMPLATES.get(category, CATEGORY_TEMPLATES["factual_numeric"])
    context_text = _evidence_package_context(evidence_package) if evidence_package else _chunks_context(chunks)

    return (
        f"{SYSTEM_INSTRUCTIONS}\n\n"
        f"Categoria da pergunta: {category}\n"
        f"{DEPTH_INSTRUCTIONS[depth]}\n"
        f"Template da categoria: {category_instruction}\n"
        "Use tabelas para indicadores, valores, periodos, base contabil e fonte. "
        "Separe fontes financeiras primarias, guias de gestao, contexto setorial/economico e base contabil. "
        "Se usar contexto externo, deixe claro que ele nao prova fatos de uma empresa especifica.\n\n"
        f"Pergunta do usuario:\n{question}\n\n"
        "Trechos recuperados:\n"
        + context_text
        + "\n\nResposta:"
    )


def _chunks_context(chunks: list[Chunk]) -> str:
    context = []
    for index, chunk in enumerate(chunks, start=1):
        context.append(_chunk_block(chunk, f"Fonte {index}"))
    return "\n\n".join(context)


def _evidence_package_context(evidence_package: Any) -> str:
    sections = []
    structured = getattr(evidence_package, "structured_financial_data", []) or []
    calculations = getattr(evidence_package, "calculated_indicators", []) or []
    if structured:
        sections.append("## Dados financeiros estruturados\n" + _rows_block(structured))
    if calculations:
        sections.append("## Calculos e indicadores calculados pelo backend\n" + _rows_block(calculations))

    chunk_sections = [
        ("## Evidencia financeira primaria", getattr(evidence_package, "financial_evidence_chunks", []) or []),
        ("## Narrativa da companhia / DRE", getattr(evidence_package, "company_narrative_chunks", []) or []),
        ("## CPCs essenciais e normas contabeis", getattr(evidence_package, "accounting_standard_chunks", []) or []),
        ("## Metodologia contabil", getattr(evidence_package, "accounting_methodology_chunks", []) or []),
        ("## Contabilidade agro / ativos biologicos / valor justo / estoques", getattr(evidence_package, "agro_accounting_chunks", []) or []),
        ("## Guias de gestao", getattr(evidence_package, "business_guidance_chunks", []) or []),
        ("## Contexto economico e setorial", getattr(evidence_package, "economic_context_chunks", []) or []),
        ("## CPCs complementares", getattr(evidence_package, "complementary_accounting_chunks", []) or []),
    ]
    for title, chunks in chunk_sections:
        if not chunks:
            continue
        blocks = [_chunk_block(chunk, f"{title.replace('#', '').strip()} {index}") for index, chunk in enumerate(chunks[:4], start=1)]
        sections.append(title + "\n" + "\n\n".join(blocks))

    warnings = getattr(evidence_package, "warnings", []) or []
    limitations = getattr(evidence_package, "limitations", []) or []
    if warnings:
        sections.append("## Avisos de uso das fontes\n" + "\n".join(f"- {item}" for item in warnings))
    if limitations:
        sections.append("## Limitacoes conhecidas\n" + "\n".join(f"- {item}" for item in limitations))
    return "\n\n".join(sections)


def _chunk_block(chunk: Chunk, label: str) -> str:
    return "\n".join(
        [
            f"[{label}]",
            f"Empresa: {chunk.company}",
            f"Ano: {chunk.year}",
            f"Documento: {chunk.title}",
            f"Tipo de fonte: {chunk.document_type}",
            f"Pagina: {chunk.page}",
            f"Secao: {chunk.section or 'nao informada'}",
            f"Trecho: {excerpt(chunk.text, 1200)}",
        ]
    )


def _rows_block(rows: list[dict[str, Any]]) -> str:
    return "\n".join(f"- {row}" for row in rows[:12])
