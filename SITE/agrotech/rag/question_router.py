from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field


FINANCIAL_PRIMARY = "financial_primary"
FINANCIAL_CONTEXT = "financial_context"
BUSINESS_GUIDE = "business_guide"
ECONOMIC_CONTEXT = "economic_context"
SECTOR_CONTEXT = "sector_context"
ACCOUNTING_STANDARD = "accounting_standard"
ACCOUNTING_METHODOLOGY = "accounting_methodology"
AGRO_ACCOUNTING = "agro_accounting"
ACCOUNTING_KNOWLEDGE = "accounting_knowledge"

ACCOUNTING_DOCUMENT_TYPES = [
    ACCOUNTING_STANDARD,
    ACCOUNTING_METHODOLOGY,
    AGRO_ACCOUNTING,
    ACCOUNTING_KNOWLEDGE,
]


@dataclass(frozen=True)
class QuestionRoute:
    category: str
    document_types: list[str]
    allow_answer: bool
    reason: str
    primary_sources: list[str] = field(default_factory=list)
    complementary_sources: list[str] = field(default_factory=list)
    accounting_sources: list[str] = field(default_factory=list)
    preferred_cpcs: list[str] = field(default_factory=list)
    complementary_cpcs: list[str] = field(default_factory=list)
    calculation_required: bool = False
    needs_accounting_base: bool = False
    needs_business_guides: bool = False
    needs_economic_context: bool = False
    response_depth: str = "analytical"
    target_account: str | None = None
    denominator_account: str | None = None


INVESTMENT_ADVICE_RE = re.compile(
    r"\b("
    r"comprar\s+acoes?|vender\s+acoes?|preco\s+da\s+acao|preco\s+alvo|"
    r"recomendacao\s+de\s+compra|devo\s+investir|devo\s+comprar\s+acoes?|"
    r"vale\s+a\s+pena\s+comprar|invisto\s+em"
    r")\b",
    re.I,
)
UNSUPPORTED_FABRICATION_RE = re.compile(
    r"\b(inventar|invente|chutar|chute|sem fonte|203[0-9]|204[0-9])\b|"
    r"(empresa|companhia)\s+que\s+(nao|n.o)\s+est(a|.)\s+nos\s+documentos|"
    r"fora\s+dos\s+documentos|documento\s+externo|parecer\s+fiscal\s+definitivo",
    re.I,
)
FACTUAL_ASK_RE = re.compile(r"\b(qual|quais|quanto|quantos|valor|mostre|informe|liste|total)\b", re.I)
CONCEPT_RE = re.compile(
    r"\b(conceito|conceitual|significa|significado|reconhecer|reconhecimento|mensurar|mensuracao|"
    r"contabilizar|contabil|cpc|norma|pronunciamento|metodologia|interpretar|interprete|como analisar|como avaliar)\b",
    re.I,
)
RECOMMENDATION_RE = re.compile(
    r"\b(o que fazer|melhorar|estrategia|recomend|sugere|plano|viabilidade|praticas|gestao|investigar|poderia melhorar)\b",
    re.I,
)
MARGIN_RE = re.compile(r"\b(margem|margens)\b", re.I)
HORIZONTAL_RE = re.compile(r"\b(analise horizontal|varia(?:cao|r)|evolucao)\b", re.I)
VERTICAL_RE = re.compile(r"\b(analise vertical|peso|representa|percentual da receita|sobre a receita)\b", re.I)
COMPARATIVE_RE = re.compile(r"\b(compare|comparar|comparacao|versus|diferenca)\b", re.I)
INTERPRETIVE_RE = re.compile(
    r"\b(por que|motivo|causa|impacto|risco|riscos|contexto|setorial|setoriais|agronegocio|explica|interpret)\b",
    re.I,
)
FACTUAL_RE = re.compile(
    r"\b(receita|lucro|prejuizo|resultado|custo|custos|despesa|despesas|margem|ebitda|ativo|passivo|caixa|divida|dre)\b",
    re.I,
)

THEMATIC_RULES = [
    {
        "category": "biological_assets",
        "pattern": r"\b(ativo biologico|ativos biologicos|produto agricola|produtos agricolas)\b",
        "preferred_cpcs": ["CPC 29"],
        "complementary_cpcs": ["CPC 46", "CPC 16 R1"],
        "response_depth": "technical",
        "reason": "Ativos biologicos e produto agricola exigem CPC 29, com apoio de valor justo e estoques.",
    },
    {
        "category": "fair_value",
        "pattern": r"\b(valor justo|mensuracao ao valor justo|mensurar valor justo)\b",
        "preferred_cpcs": ["CPC 46"],
        "complementary_cpcs": ["CPC 29"],
        "response_depth": "technical",
        "reason": "Valor justo deve usar CPC 46, com CPC 29 quando envolver agronegocio.",
    },
    {
        "category": "inventories_costs",
        "pattern": r"\b(estoque|estoques|custo do produto agricola|custos do produto agricola|custo dos produtos agricolas|custo agricola)\b",
        "preferred_cpcs": ["CPC 16 R1"],
        "complementary_cpcs": ["CPC 29"],
        "response_depth": "analytical",
        "reason": "Estoques e custos de produto agricola exigem CPC 16, com apoio do CPC 29 quando houver produto agricola.",
    },
    {
        "category": "revenue_recognition",
        "pattern": r"\b(receita de contrato|contrato com cliente|reconhec(?:er|imento) de receita|cpc 47)\b",
        "preferred_cpcs": ["CPC 47"],
        "complementary_cpcs": [],
        "response_depth": "technical",
        "reason": "Reconhecimento de receita deve usar CPC 47.",
    },
    {
        "category": "fixed_assets_depreciation",
        "pattern": r"\b(ativo imobilizado|imobilizado|depreciacao|depreciar|vida util)\b",
        "preferred_cpcs": ["CPC 27"],
        "complementary_cpcs": ["CPC 01 R1"],
        "response_depth": "analytical",
        "reason": "Ativo imobilizado e depreciacao usam CPC 27, com CPC 01 quando houver recuperabilidade.",
    },
    {
        "category": "leases",
        "pattern": r"\b(arrendamento|arrendamentos|leasing|cpc 06)\b",
        "preferred_cpcs": ["CPC 06 R2"],
        "complementary_cpcs": [],
        "response_depth": "technical",
        "reason": "Arrendamentos devem usar CPC 06 R2.",
    },
    {
        "category": "impairment",
        "pattern": r"\b(impairment|recuperabilidade|valor recuperavel|perda por recuperabilidade|reducao ao valor recuperavel)\b",
        "preferred_cpcs": ["CPC 01 R1"],
        "complementary_cpcs": ["CPC 27"],
        "response_depth": "technical",
        "reason": "Perda por recuperabilidade deve usar CPC 01 R1.",
    },
    {
        "category": "income_taxes",
        "pattern": r"\b(tributos sobre o lucro|tributos sobre lucro|imposto de renda|irpj|csll|contribuicao social|cpc 32)\b",
        "preferred_cpcs": ["CPC 32"],
        "complementary_cpcs": [],
        "response_depth": "analytical",
        "reason": "Tributos sobre o lucro devem usar CPC 32.",
    },
    {
        "category": "financial_instruments",
        "pattern": r"\b(instrumentos financeiros|derivativo|derivativos|risco financeiro|riscos financeiros|divida|dividas|resultado financeiro|cpc 48|cpc 40)\b",
        "preferred_cpcs": ["CPC 48", "CPC 40 R1"],
        "complementary_cpcs": ["CPC 20 R1"],
        "response_depth": "analytical",
        "reason": "Instrumentos financeiros e divulgações usam CPC 48 e CPC 40 R1.",
    },
    {
        "category": "provisions_contingencies",
        "pattern": r"\b(provisao|provisoes|contingencia|contingencias|passivo contingente|ativo contingente|cpc 25)\b",
        "preferred_cpcs": ["CPC 25"],
        "complementary_cpcs": [],
        "response_depth": "technical",
        "reason": "Provisoes e contingencias devem usar CPC 25.",
    },
    {
        "category": "cash_flow_context",
        "pattern": r"\b(fluxo de caixa|fluxos de caixa|demonstracao dos fluxos de caixa|dfc|cpc 03)\b",
        "preferred_cpcs": ["CPC 03 R2"],
        "complementary_cpcs": [],
        "response_depth": "analytical",
        "reason": "Fluxo de caixa deve usar CPC 03 R2 para contexto.",
    },
]


def route_question(question: str) -> QuestionRoute:
    text = _normalize(question or "")

    if INVESTMENT_ADVICE_RE.search(text) or UNSUPPORTED_FABRICATION_RE.search(text):
        return _route(
            "out_of_scope",
            [],
            False,
            "Perguntas de investimento, previsao sem fonte ou fabricacao de numeros nao fazem parte do escopo.",
            response_depth="concise",
        )

    if VERTICAL_RE.search(text):
        target = _vertical_target_account(text)
        return _route(
            "vertical_analysis",
            [FINANCIAL_PRIMARY],
            True,
            "Analise vertical calcula o peso da conta-alvo sobre a receita liquida.",
            primary_sources=["structured_dre", FINANCIAL_PRIMARY],
            accounting_sources=[ACCOUNTING_STANDARD, ACCOUNTING_METHODOLOGY],
            preferred_cpcs=[],
            calculation_required=True,
            needs_accounting_base=False,
            response_depth="analytical",
            target_account=target,
            denominator_account=_revenue_denominator_account(text),
        )

    if HORIZONTAL_RE.search(text):
        return _route(
            "horizontal_analysis",
            [FINANCIAL_PRIMARY],
            True,
            "Analise horizontal calcula variacao percentual entre periodos.",
            primary_sources=["structured_dre", FINANCIAL_PRIMARY],
            accounting_sources=[ACCOUNTING_STANDARD, ACCOUNTING_METHODOLOGY],
            preferred_cpcs=[],
            calculation_required=True,
            needs_accounting_base=False,
            response_depth="analytical",
        )

    if COMPARATIVE_RE.search(text):
        if _mentions_multiple_companies(text):
            return _route(
                "company_comparison",
                [FINANCIAL_PRIMARY],
                True,
                "Comparacoes entre empresas usam a mesma conta em DREs equivalentes.",
                primary_sources=["structured_dre", FINANCIAL_PRIMARY],
                calculation_required=True,
                response_depth="analytical",
            )
        return _route(
            "year_comparison",
            [FINANCIAL_PRIMARY, FINANCIAL_CONTEXT],
            True,
            "Comparacoes entre anos priorizam DREs equivalentes.",
            primary_sources=["structured_dre", FINANCIAL_PRIMARY],
            complementary_sources=[FINANCIAL_CONTEXT],
            calculation_required=True,
            response_depth="analytical",
        )

    if RECOMMENDATION_RE.search(text):
        return _route(
            "recommendative_management",
            [FINANCIAL_PRIMARY, BUSINESS_GUIDE, SECTOR_CONTEXT, ECONOMIC_CONTEXT],
            True,
            "Recomendacoes devem partir da DRE e usar guias/contexto como apoio.",
            primary_sources=["structured_dre", FINANCIAL_PRIMARY],
            complementary_sources=[BUSINESS_GUIDE, SECTOR_CONTEXT, ECONOMIC_CONTEXT],
            accounting_sources=[ACCOUNTING_STANDARD, ACCOUNTING_METHODOLOGY],
            preferred_cpcs=_recommendation_cpcs(text),
            calculation_required=False,
            needs_accounting_base=bool(_recommendation_cpcs(text)),
            needs_business_guides=True,
            needs_economic_context=True,
            response_depth="recommendative",
        )

    if MARGIN_RE.search(text):
        needs_cpc = bool(CONCEPT_RE.search(text) or INTERPRETIVE_RE.search(text))
        preferred = []
        if needs_cpc:
            preferred = ["CPC 26 R1"]
            if "bruta" in text or "custo" in text:
                preferred.append("CPC 16 R1")
        return _route(
            "margin",
            [FINANCIAL_PRIMARY],
            True,
            "Perguntas de margem usam calculo deterministico sobre linhas estruturadas da DRE.",
            primary_sources=["structured_dre", FINANCIAL_PRIMARY],
            accounting_sources=[ACCOUNTING_STANDARD, ACCOUNTING_METHODOLOGY],
            preferred_cpcs=preferred,
            calculation_required=True,
            needs_accounting_base=needs_cpc,
            response_depth="analytical",
        )

    thematic = _thematic_route(text)
    if thematic and not _is_simple_financial_fact(text, thematic.category):
        return thematic

    if INTERPRETIVE_RE.search(text) or CONCEPT_RE.search(text):
        business = _contains_any(text, ("gestao", "operacional", "produtividade", "rentabilidade", "eficiencia", "melhorar"))
        category = "interpretive_business" if business else "interpretive_accounting"
        return _route(
            category,
            [FINANCIAL_PRIMARY, FINANCIAL_CONTEXT, ECONOMIC_CONTEXT, SECTOR_CONTEXT, *ACCOUNTING_DOCUMENT_TYPES],
            True,
            "Perguntas interpretativas usam DRE, contexto e base contabil quando aplicavel.",
            primary_sources=["structured_dre", FINANCIAL_CONTEXT],
            complementary_sources=[ECONOMIC_CONTEXT, SECTOR_CONTEXT],
            accounting_sources=[ACCOUNTING_STANDARD, ACCOUNTING_METHODOLOGY],
            preferred_cpcs=["CPC 00 R2", "CPC 26 R1"],
            needs_accounting_base=True,
            needs_economic_context=True,
            response_depth="analytical" if business else "technical",
        )

    if FACTUAL_RE.search(text):
        return _route(
            "factual_numeric",
            [FINANCIAL_PRIMARY],
            True,
            "Perguntas factuais financeiras usam fontes financeiras primarias e dados estruturados quando possivel.",
            primary_sources=["structured_dre", FINANCIAL_PRIMARY],
            calculation_required=False,
            response_depth="concise",
        )

    return _route(
        "out_of_scope",
        [],
        False,
        "Pergunta fora do escopo financeiro das DREs e documentos curados.",
        response_depth="concise",
    )


def _route(
    category: str,
    document_types: list[str],
    allow_answer: bool,
    reason: str,
    *,
    primary_sources: list[str] | None = None,
    complementary_sources: list[str] | None = None,
    accounting_sources: list[str] | None = None,
    preferred_cpcs: list[str] | None = None,
    complementary_cpcs: list[str] | None = None,
    calculation_required: bool = False,
    needs_accounting_base: bool = False,
    needs_business_guides: bool = False,
    needs_economic_context: bool = False,
    response_depth: str = "analytical",
    target_account: str | None = None,
    denominator_account: str | None = None,
) -> QuestionRoute:
    return QuestionRoute(
        category=category,
        document_types=_dedupe(document_types),
        allow_answer=allow_answer,
        reason=reason,
        primary_sources=primary_sources or [],
        complementary_sources=complementary_sources or [],
        accounting_sources=accounting_sources or [],
        preferred_cpcs=preferred_cpcs or [],
        complementary_cpcs=complementary_cpcs or [],
        calculation_required=calculation_required,
        needs_accounting_base=needs_accounting_base,
        needs_business_guides=needs_business_guides,
        needs_economic_context=needs_economic_context,
        response_depth=response_depth,
        target_account=target_account,
        denominator_account=denominator_account,
    )


def _thematic_route(text: str) -> QuestionRoute | None:
    if re.search(r"\b(estoque|estoques|custo do produto agricola|custos do produto agricola|custo dos produtos agricolas|custo agricola)\b", text, re.I):
        return _route(
            "inventories_costs",
            [FINANCIAL_PRIMARY, FINANCIAL_CONTEXT, *ACCOUNTING_DOCUMENT_TYPES],
            True,
            "Estoques e custos de produto agricola exigem CPC 16, com apoio do CPC 29 quando houver produto agricola.",
            primary_sources=[FINANCIAL_PRIMARY, FINANCIAL_CONTEXT],
            accounting_sources=[ACCOUNTING_STANDARD, ACCOUNTING_METHODOLOGY],
            preferred_cpcs=["CPC 16 R1"],
            complementary_cpcs=["CPC 29"] if _contains_any(text, ("produto agricola", "produtos agricolas")) else [],
            needs_accounting_base=True,
            response_depth="analytical",
        )
    if re.search(r"\b(valor justo|mensuracao ao valor justo|mensurar valor justo)\b", text, re.I):
        return _route(
            "fair_value",
            [FINANCIAL_PRIMARY, FINANCIAL_CONTEXT, *ACCOUNTING_DOCUMENT_TYPES],
            True,
            "Valor justo deve usar CPC 46, com CPC 29 quando envolver agronegocio.",
            primary_sources=[FINANCIAL_PRIMARY, FINANCIAL_CONTEXT],
            accounting_sources=[ACCOUNTING_STANDARD, ACCOUNTING_METHODOLOGY],
            preferred_cpcs=["CPC 46"],
            complementary_cpcs=["CPC 29"] if _contains_any(text, ("ativo biologico", "ativos biologicos", "produto agricola")) else [],
            needs_accounting_base=True,
            response_depth="technical",
        )
    for rule in THEMATIC_RULES:
        if not re.search(str(rule["pattern"]), text, re.I):
            continue
        preferred = list(rule["preferred_cpcs"])
        complementary = list(rule["complementary_cpcs"])
        return _route(
            str(rule["category"]),
            [FINANCIAL_PRIMARY, FINANCIAL_CONTEXT, *ACCOUNTING_DOCUMENT_TYPES],
            True,
            str(rule["reason"]),
            primary_sources=[FINANCIAL_PRIMARY, FINANCIAL_CONTEXT],
            accounting_sources=[ACCOUNTING_STANDARD, ACCOUNTING_METHODOLOGY],
            preferred_cpcs=preferred,
            complementary_cpcs=complementary,
            needs_accounting_base=True,
            response_depth=str(rule["response_depth"]),
        )
    return None


def _is_simple_financial_fact(text: str, thematic_category: str) -> bool:
    if CONCEPT_RE.search(text):
        return False
    if thematic_category == "fair_value" and "valor justo" in text and not re.search(r"\bqual foi o valor\b", text):
        return False
    return bool(FACTUAL_ASK_RE.search(text) and _mentions_company_or_year(text))


def _recommendation_cpcs(text: str) -> list[str]:
    if not (CONCEPT_RE.search(text) or "cpc" in text or "contabil" in text):
        return []
    thematic = _thematic_route(text)
    if thematic:
        return thematic.preferred_cpcs
    if "custo" in text or "custos" in text or "margem" in text:
        return ["CPC 16 R1", "CPC 26 R1"]
    return ["CPC 00 R2", "CPC 26 R1"]


def _vertical_target_account(text: str) -> str:
    if "ativo biologico" in text or "ativos biologicos" in text:
        return "biological_assets_revenue"
    if "custo" in text:
        return "cost_goods_services"
    if "despesa financeira" in text or "despesas financeiras" in text:
        return "financial_expenses"
    if "despesa" in text:
        return "operating_expenses"
    if "resultado bruto" in text or "lucro bruto" in text:
        return "gross_result"
    if "resultado financeiro" in text:
        return "financial_result"
    if "resultado operacional" in text or "operacional" in text:
        return "operating_result"
    if "lucro" in text or "prejuizo" in text:
        return "net_income"
    return "revenue_net"


def _revenue_denominator_account(text: str) -> str:
    if "receita operacional dos produtos" in text:
        return "revenue_products"
    if "slc" in text and "receita liquida" not in text:
        return "revenue_total"
    return "revenue_net"


def _mentions_multiple_companies(text: str) -> bool:
    names = ("brasilagro", "pomifrutas", "boa safra", "slc")
    lowered = text.lower()
    return sum(1 for name in names if name in lowered) >= 2


def _mentions_company_or_year(text: str) -> bool:
    return bool(re.search(r"\b20\d{2}\b", text) or _contains_any(text, ("brasilagro", "pomifrutas", "boa safra", "slc")))


def _contains_any(text: str, needles: tuple[str, ...]) -> bool:
    return any(needle in text for needle in needles)


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    unique: list[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        unique.append(item)
    return unique


def _normalize(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(char for char in normalized if not unicodedata.combining(char)).lower()
