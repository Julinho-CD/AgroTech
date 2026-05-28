from __future__ import annotations

from decimal import Decimal
import re
from typing import Any

from agrotech.accounting.calculations import (
    format_money,
    format_percent,
    horizontal_variation,
    safe_ratio,
)
from agrotech.accounting.normalization import account_label, account_priority, normalize_text
from agrotech.db.postgres import connect
from agrotech.db.repositories import fetch_dre_lines
from agrotech.documents import list_companies


STRUCTURED_CATEGORIES = {
    "factual_numeric",
    "margin",
    "horizontal_analysis",
    "vertical_analysis",
    "year_comparison",
    "company_comparison",
}


def build_accounting_analysis(
    question: str,
    filters: dict[str, Any],
    category: str,
) -> dict[str, Any] | None:
    if category not in STRUCTURED_CATEGORIES:
        return None

    try:
        with connect() as conn:
            needed_accounts = _needed_accounts(question, category, filters)
            lines = fetch_dre_lines(
                conn,
                company=filters.get("company") if category != "company_comparison" else None,
                companies=_companies_from_question(question) if category == "company_comparison" else None,
                year_start=filters.get("year_start"),
                year_end=filters.get("year_end"),
                normalized_accounts=_query_accounts(needed_accounts),
                limit=900,
            )
    except Exception as exc:
        return {
            "status": "unavailable",
            "category": category,
            "direct_answer": "A base estruturada de DRE não está disponível para calcular esta resposta agora.",
            "data_rows": [],
            "calculations": [],
            "limitations": [str(exc)[:180]],
        }

    if not lines:
        return None

    if category == "margin":
        return _margin_analysis(question, lines)
    if category == "horizontal_analysis":
        return _horizontal_analysis(question, lines)
    if category == "vertical_analysis":
        return _vertical_analysis(question, lines, filters)
    if category == "company_comparison":
        return _company_comparison(question, lines)
    if category == "year_comparison":
        return _year_comparison(question, lines)
    return _factual_numeric(question, lines)


def _needed_accounts(question: str, category: str, filters: dict[str, Any] | None = None) -> list[str]:
    filters = filters or {}
    indicator = _indicator_from_question(question)
    if category == "margin":
        return [_revenue_denominator(question), _margin_numerator(question)]
    if category == "vertical_analysis":
        target = str(filters.get("target_account") or indicator)
        denominator = str(filters.get("denominator_account") or "revenue_net")
        return list(dict.fromkeys([denominator, target]))
    return [indicator]


def _indicator_from_question(question: str) -> str:
    text = normalize_text(question)
    if "ativo biologico" in text or "ativos biologicos" in text:
        return "biological_assets_revenue"
    if "receita de venda de bens" in text:
        return "revenue_total"
    if "receita operacional dos produtos" in text:
        return "revenue_products"
    if "receita" in text and "financeira" not in text:
        return _revenue_denominator(question)
    if "custo" in text:
        return "cost_goods_services"
    if "despesa financeira" in text or "despesas financeiras" in text:
        return "financial_expenses"
    if "receita financeira" in text:
        return "financial_revenue"
    if "resultado financeiro" in text:
        return "financial_result"
    if "resultado bruto" in text or "lucro bruto" in text:
        return "gross_result"
    if "operacional" in text:
        return "operating_result"
    if "lucro" in text or "prejuizo" in text or "resultado liquido" in text or "margem liquida" in text:
        return "net_income"
    return "revenue_net"


def _revenue_denominator(question: str) -> str:
    text = normalize_text(question)
    if "receita operacional dos produtos" in text:
        return "revenue_products"
    if "slc" in text and "receita liquida" not in text:
        return "revenue_total"
    return "revenue_net"


def _query_accounts(accounts: list[str]) -> list[str] | None:
    if any(account == "biological_assets_revenue" for account in accounts):
        return None
    expanded = []
    for account in accounts:
        expanded.append(account)
        if account in {"revenue_total", "revenue_products", "biological_assets_revenue"}:
            expanded.append("revenue_net")
    return list(dict.fromkeys(expanded))


def _margin_numerator(question: str) -> str:
    text = normalize_text(question)
    if "bruta" in text:
        return "gross_result"
    if "operacional" in text:
        return "operating_result"
    return "net_income"


def _companies_from_question(question: str) -> list[str] | None:
    normalized = normalize_text(question)
    names = []
    for item in list_companies():
        name = str(item["name"])
        if normalize_text(name) in normalized:
            names.append(name)
    return names or None


def _line_source(line: dict[str, Any]) -> str:
    return f"{line['title']}, p. {line['page_number']}, {line['basis']}"


def _best_lines(lines: list[dict[str, Any]], account: str) -> list[dict[str, Any]]:
    selected = [line for line in lines if _line_matches_account(line, account)]
    selected.sort(
        key=lambda line: (
            0 if line.get("basis") == "Consolidado" else 1,
            line.get("company") or "",
            -(int(line.get("period_year") or 0)),
            account_priority(account, str(line.get("account_code") or "")),
        )
    )
    by_key: dict[tuple[str, int], dict[str, Any]] = {}
    for line in selected:
        key = (str(line["company"]), int(line["period_year"]))
        current = by_key.get(key)
        if current is None:
            by_key[key] = line
            continue
        if _line_rank(account, line) < _line_rank(account, current):
            by_key[key] = line
    return sorted(by_key.values(), key=lambda item: (str(item["company"]), int(item["period_year"])))


def _line_rank(account: str, line: dict[str, Any]) -> tuple[int, tuple[int, str]]:
    basis_rank = 0 if line.get("basis") == "Consolidado" else 1
    document_rank = 0 if int(line.get("document_year") or 0) == int(line.get("period_year") or 0) else 1
    return (basis_rank + document_rank, account_priority(account, str(line.get("account_code") or "")))


def _line_matches_account(line: dict[str, Any], account: str) -> bool:
    normalized = str(line.get("normalized_account") or "")
    code = str(line.get("account_code") or "")
    description = normalize_text(str(line.get("account_description") or ""))
    if normalized == account:
        return True
    if account == "revenue_total":
        return code == "3.01" or "receita de venda de bens" in description
    if account == "revenue_products":
        return code == "3.01.01" or "receita operacional dos produtos" in description
    if account == "biological_assets_revenue":
        return code == "3.01.02" or "ativo biologico" in description or "ativos biologicos" in description
    return False


def _amount(line: dict[str, Any] | None) -> Decimal | None:
    value = line.get("amount") if line else None
    return value if isinstance(value, Decimal) else Decimal(value) if value is not None else None


def _factual_numeric(question: str, lines: list[dict[str, Any]]) -> dict[str, Any]:
    account = _indicator_from_question(question)
    values = _best_lines(lines, account)
    data_rows = [_data_row(line) for line in values]
    first = values[-1] if values else None
    direct = (
        f"O valor estruturado de {account_label(account)} foi {format_money(_amount(first), first.get('unit', 'R$ mil'))} "
        f"em {first['period_year']} para {first['company']}."
        if first
        else "Não encontrei valor estruturado para a conta solicitada."
    )
    return _analysis("factual_numeric", direct, data_rows, [], [])


def _year_comparison(question: str, lines: list[dict[str, Any]]) -> dict[str, Any]:
    account = _indicator_from_question(question)
    values = _best_lines(lines, account)
    calculations = []
    if len(values) >= 2:
        previous, current = values[0], values[-1]
        variation = horizontal_variation(_amount(current), _amount(previous))
        calculations.append(
            {
                "label": f"Variacao de {account_label(account)}",
                "value": format_percent(variation),
                "formula": "(valor final - valor inicial) / |valor inicial| x 100",
                "source": f"{_line_source(previous)}; {_line_source(current)}",
            }
        )
    direct = (
        f"A comparação estruturada de {account_label(account)} encontrou {len(values)} período(s)."
    )
    return _analysis("year_comparison", direct, [_data_row(line) for line in values], calculations, [])


def _horizontal_analysis(question: str, lines: list[dict[str, Any]]) -> dict[str, Any]:
    analysis = _year_comparison(question, lines)
    analysis["category"] = "horizontal_analysis"
    analysis["direct_answer"] = "A análise horizontal mede a variação percentual da conta entre períodos comparáveis."
    return analysis


def _margin_analysis(question: str, lines: list[dict[str, Any]]) -> dict[str, Any]:
    numerator_account = _margin_numerator(question)
    denominator_account = _revenue_denominator(question)
    revenue_lines = {int(line["period_year"]): line for line in _best_lines(lines, denominator_account)}
    numerator_lines = {int(line["period_year"]): line for line in _best_lines(lines, numerator_account)}
    calculations = []
    data_rows = []
    for year in sorted(set(revenue_lines) & set(numerator_lines)):
        revenue = revenue_lines[year]
        numerator = numerator_lines[year]
        margin = safe_ratio(_amount(numerator), _amount(revenue))
        data_rows.extend([_data_row(revenue), _data_row(numerator)])
        calculations.append(
            {
                "label": f"{account_label(numerator_account)} / {account_label(denominator_account)} ({year})",
                "value": format_percent(margin),
                "formula": f"{format_money(_amount(numerator), numerator.get('unit', 'R$ mil'))} / "
                f"{format_money(_amount(revenue), revenue.get('unit', 'R$ mil'))} x 100",
                "source": f"{_line_source(numerator)}; {_line_source(revenue)}",
                "numerator_account": numerator_account,
                "denominator_account": denominator_account,
            }
        )
    direct = (
        f"A margem calculada usa {account_label(numerator_account)} dividido por Receita líquida. "
        f"Foram calculado(s) {len(calculations)} período(s)."
    )
    limitations = [] if calculations else ["Não havia receita e numerador da margem no mesmo período."]
    return _analysis("margin", direct, data_rows, calculations, limitations)


def _vertical_analysis(
    question: str,
    lines: list[dict[str, Any]],
    filters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    filters = filters or {}
    account = str(filters.get("target_account") or _indicator_from_question(question))
    denominator_account = str(filters.get("denominator_account") or "revenue_net")
    revenue_lines = {int(line["period_year"]): line for line in _best_lines(lines, denominator_account)}
    target_lines = {int(line["period_year"]): line for line in _best_lines(lines, account)}
    calculations = []
    data_rows = []
    for year in sorted(set(revenue_lines) & set(target_lines)):
        revenue = revenue_lines[year]
        target = target_lines[year]
        weight = safe_ratio(_amount(target), _amount(revenue))
        data_rows.extend([_data_row(revenue), _data_row(target)])
        calculations.append(
            {
                "label": f"Peso de {account_label(account)} sobre {account_label(denominator_account)} ({year})",
                "value": format_percent(weight),
                "formula": f"{format_money(_amount(target), target.get('unit', 'R$ mil'))} / "
                f"{format_money(_amount(revenue), revenue.get('unit', 'R$ mil'))} x 100",
                "source": f"{_line_source(target)}; {_line_source(revenue)}",
                "target_account": account,
                "denominator_account": denominator_account,
            }
        )
    return _analysis(
        "vertical_analysis",
        "A análise vertical mede a representatividade da conta sobre a Receita líquida.",
        data_rows,
        calculations,
        [] if calculations else ["Não havia as duas contas no mesmo período."],
    )


def _company_comparison(question: str, lines: list[dict[str, Any]]) -> dict[str, Any]:
    account = _indicator_from_question(question)
    values = _best_lines(lines, account)
    target_years = [int(year) for year in re.findall(r"\b(20\d{2})\b", question)]
    if target_years:
        values = [line for line in values if int(line["period_year"]) in target_years]
    direct = f"A comparação entre empresas usa a mesma conta: {account_label(account)}."
    return _analysis("company_comparison", direct, [_data_row(line) for line in values], [], [])


def _data_row(line: dict[str, Any]) -> dict[str, Any]:
    return {
        "document_id": line.get("document_id"),
        "document_title": line.get("title"),
        "company": line["company"],
        "period": int(line["period_year"]),
        "account": line["account_description"],
        "normalized_account": line["normalized_account"],
        "value": format_money(_amount(line), line.get("unit", "R$ mil")),
        "basis": line["basis"],
        "page": line.get("page_number"),
        "source": _line_source(line),
    }


def _analysis(
    category: str,
    direct_answer: str,
    data_rows: list[dict[str, Any]],
    calculations: list[dict[str, Any]],
    limitations: list[str],
) -> dict[str, Any]:
    return {
        "status": "ok" if data_rows or calculations else "insufficient",
        "category": category,
        "direct_answer": direct_answer,
        "data_rows": data_rows,
        "calculations": calculations,
        "limitations": limitations,
    }
