from __future__ import annotations

import re
import unicodedata


ACCOUNT_LABELS = {
    "revenue_total": "Receita de venda de bens e/ou serviços",
    "revenue_products": "Receita operacional dos produtos",
    "revenue_net": "Receita líquida",
    "biological_assets_revenue": "Ativos biológicos na receita",
    "cost_goods_services": "Custos dos bens e/ou serviços vendidos",
    "gross_result": "Resultado bruto",
    "operating_expenses": "Despesas/receitas operacionais",
    "selling_expenses": "Despesas com vendas",
    "administrative_expenses": "Despesas gerais e administrativas",
    "operating_result": "Resultado operacional",
    "financial_result": "Resultado financeiro",
    "financial_revenue": "Receitas financeiras",
    "financial_expenses": "Despesas financeiras",
    "income_before_taxes": "Resultado antes dos tributos",
    "taxes": "IR e contribuição social",
    "net_income": "Lucro/prejuízo do período",
}

ACCOUNT_PRIORITY = {
    "revenue_total": ("3.01",),
    "revenue_products": ("3.01.01",),
    "revenue_net": ("3.01.01", "3.01"),
    "biological_assets_revenue": ("3.01.02",),
    "cost_goods_services": ("3.02",),
    "gross_result": ("3.03",),
    "operating_expenses": ("3.04",),
    "selling_expenses": ("3.04.01",),
    "administrative_expenses": ("3.04.02",),
    "operating_result": ("3.05",),
    "financial_result": ("3.06",),
    "financial_revenue": ("3.06.01",),
    "financial_expenses": ("3.06.02",),
    "income_before_taxes": ("3.07",),
    "taxes": ("3.08",),
    "net_income": ("3.11", "3.09"),
}


def normalize_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value or "")
    without_accents = "".join(char for char in normalized if not unicodedata.combining(char))
    return re.sub(r"\s+", " ", without_accents.lower()).strip()


def normalize_account(description: str, account_code: str | None = None) -> str | None:
    code = account_code or ""
    text = normalize_text(description)

    if code == "3.01.02" or "ativo biologico" in text or "ativos biologicos" in text:
        return "biological_assets_revenue"
    if "receita liquida" in text:
        return "revenue_net"
    if code == "3.01.01" or "receita operacional dos produtos" in text:
        return "revenue_products"
    if code == "3.01" or "receita de venda de bens" in text:
        return "revenue_total"
    if code == "3.02" or "custo dos bens" in text or "custos dos bens" in text:
        return "cost_goods_services"
    if code == "3.03" or "resultado bruto" in text:
        return "gross_result"
    if code == "3.04" or "despesas/receitas operacionais" in text:
        return "operating_expenses"
    if code == "3.04.01" or "despesas com vendas" in text:
        return "selling_expenses"
    if code == "3.04.02" or "despesas gerais e administrativas" in text:
        return "administrative_expenses"
    if code == "3.05" or "resultado antes do resultado financeiro" in text:
        return "operating_result"
    if code == "3.06" or text == "resultado financeiro":
        return "financial_result"
    if code == "3.06.01" or "receitas financeiras" in text:
        return "financial_revenue"
    if code == "3.06.02" or "despesas financeiras" in text:
        return "financial_expenses"
    if code == "3.07" or "resultado antes dos tributos" in text:
        return "income_before_taxes"
    if code == "3.08" or "imposto de renda" in text:
        return "taxes"
    if code == "3.11" or "lucro/prejuizo do periodo" in text:
        return "net_income"
    if code == "3.09" or "resultado liquido das operacoes continuadas" in text:
        return "net_income"
    return None


def account_label(account: str | None) -> str:
    if not account:
        return "Conta contabil"
    return ACCOUNT_LABELS.get(account, account)


def account_priority(account: str | None, account_code: str) -> tuple[int, str]:
    codes = ACCOUNT_PRIORITY.get(account or "", ())
    if account_code in codes:
        return (codes.index(account_code), account_code)
    return (len(codes) + 1, account_code)
