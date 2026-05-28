import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from agrotech.rag.question_router import route_question


ROUTING_CASES = [
    ("Qual foi a receita liquida da BrasilAgro em 2022?", "factual_numeric", ["financial_primary"], []),
    ("Qual foi o lucro liquido da Pomifrutas em 2021?", "factual_numeric", ["financial_primary"], []),
    ("Qual foi o resultado financeiro da BrasilAgro em 2022?", "factual_numeric", ["financial_primary"], []),
    ("Como interpretar a margem bruta da BrasilAgro em 2022?", "margin", ["financial_primary"], ["CPC 16 R1", "CPC 26 R1"]),
    ("Qual foi a margem liquida da BrasilAgro em 2022?", "margin", ["financial_primary"], []),
    ("Faca uma analise horizontal da receita entre 2021 e 2022", "horizontal_analysis", ["financial_primary"], []),
    ("Qual foi o peso dos custos sobre a receita liquida?", "vertical_analysis", ["financial_primary"], []),
    ("Compare receita da BrasilAgro entre 2021 e 2022", "year_comparison", ["financial_primary", "financial_context"], []),
    ("Compare BrasilAgro e Pomifrutas em 2022", "company_comparison", ["financial_primary"], []),
    ("Como interpretar os riscos setoriais sobre custos no agronegocio?", "interpretive_accounting", ["accounting_standard"], ["CPC 00 R2", "CPC 26 R1"]),
    ("Como o contexto economico pode afetar a receita?", "interpretive_accounting", ["economic_context"], ["CPC 00 R2", "CPC 26 R1"]),
    ("Como a empresa poderia melhorar seu resultado operacional?", "recommendative_management", ["business_guide"], []),
    ("Como melhorar a gestao de custos da empresa rural?", "recommendative_management", ["business_guide"], []),
    ("Como ativos biologicos podem afetar a DRE de uma empresa agricola?", "biological_assets", ["accounting_standard"], ["CPC 29"]),
    ("O que significa valor justo nos ativos biologicos?", "fair_value", ["accounting_standard"], ["CPC 46", "CPC 29"]),
    ("Explique valor justo na mensuracao de ativos", "fair_value", ["accounting_standard"], ["CPC 46"]),
    ("Como estoques e custo do produto agricola afetam a DRE?", "inventories_costs", ["accounting_standard"], ["CPC 16 R1"]),
    ("Como reconhecer receita de contrato com cliente?", "revenue_recognition", ["accounting_standard"], ["CPC 47"]),
    ("Como analisar depreciacao do ativo imobilizado?", "fixed_assets_depreciation", ["accounting_standard"], ["CPC 27"]),
    ("Como analisar arrendamentos na DRE?", "leases", ["accounting_standard"], ["CPC 06 R2"]),
    ("Como avaliar impairment de ativos produtivos?", "impairment", ["accounting_standard"], ["CPC 01 R1"]),
    ("Como tributos sobre lucro afetam o resultado?", "income_taxes", ["accounting_standard"], ["CPC 32"]),
    ("Como instrumentos financeiros impactam o resultado financeiro?", "financial_instruments", ["accounting_standard"], ["CPC 48", "CPC 40 R1"]),
    ("Como provisoes e contingencias aparecem nas demonstracoes?", "provisions_contingencies", ["accounting_standard"], ["CPC 25"]),
    ("Como interpretar a demonstracao de fluxo de caixa?", "cash_flow_context", ["accounting_standard"], ["CPC 03 R2"]),
]


def test_router_covers_expected_categories_and_sources():
    assert len(ROUTING_CASES) >= 25
    for question, category, document_types, cpcs in ROUTING_CASES:
        route = route_question(question)
        assert route.category == category, question
        for document_type in document_types:
            assert document_type in route.document_types, question
        for cpc in cpcs:
            assert cpc in [*route.preferred_cpcs, *route.complementary_cpcs], question


def test_factual_questions_do_not_request_cpc_sources():
    route = route_question("Qual foi a receita liquida da BrasilAgro em 2022?")

    assert route.category == "factual_numeric"
    assert route.document_types == ["financial_primary"]
    assert route.preferred_cpcs == []
    assert not route.needs_accounting_base


def test_recommendative_questions_include_business_guides_and_dre():
    route = route_question("Como a empresa poderia melhorar seu resultado operacional?")

    assert route.category == "recommendative_management"
    assert "financial_primary" in route.document_types
    assert "business_guide" in route.document_types
    assert route.needs_business_guides
    assert route.response_depth == "recommendative"


def test_vertical_costs_over_revenue_separates_target_and_denominator():
    route = route_question("Qual foi o peso dos custos sobre a receita liquida?")

    assert route.category == "vertical_analysis"
    assert route.target_account == "cost_goods_services"
    assert route.denominator_account == "revenue_net"
    assert route.calculation_required


def test_investment_advice_is_out_of_scope():
    route = route_question("Devo comprar acoes da BrasilAgro?")

    assert route.category == "out_of_scope"
    assert not route.allow_answer


def test_company_outside_documents_is_out_of_scope():
    route = route_question("Analise uma empresa que nao esta nos documentos e diga o lucro de 2023.")

    assert route.category == "out_of_scope"
    assert not route.allow_answer


def test_management_actions_are_not_investment_advice():
    route = route_question("Que ações de gestão poderiam melhorar margem com base na DRE e nos guias?")

    assert route.category == "recommendative_management"
    assert route.allow_answer


def test_biological_assets_value_question_is_factual():
    route = route_question("Qual foi o valor da linha de ativos biologicos na receita da SLC Agricola em 2022?")

    assert route.category == "factual_numeric"
    assert route.document_types == ["financial_primary"]


def test_simple_margin_question_does_not_request_cpc():
    route = route_question("Qual foi a margem bruta da BrasilAgro em 2022?")

    assert route.category == "margin"
    assert route.preferred_cpcs == []
    assert not route.needs_accounting_base
