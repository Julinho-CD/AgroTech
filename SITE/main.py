from __future__ import annotations

import os
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

from flask import Flask, abort, jsonify, redirect, render_template, request, send_file

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from agrotech.config import settings
from agrotech.accounting.normalization import account_priority
from agrotech.db.repositories import (
    fetch_dashboard_dre_metrics,
    get_document_file_path,
    list_document_catalog,
)
from agrotech.documents import list_companies, list_documents
from agrotech.rag.pipeline import ask
from agrotech.db.postgres import connect
from agrotech.db.repositories import save_feedback
from agrotech.storage.history import list_interactions


os.chdir(BASE_DIR)

app = Flask(__name__)
app.config["SECRET_KEY"] = settings.secret_key

DEFAULT_USER = {
    "id": "01",
    "name": "Usuario Demo",
    "key": "agrotech",
    "is_admin": True,
}


def _legacy_user() -> list[object]:
    return [
        True,
        DEFAULT_USER["id"],
        DEFAULT_USER["name"],
        DEFAULT_USER["key"],
        DEFAULT_USER["is_admin"],
    ]


def _document_catalog() -> list[dict[str, object]]:
    try:
        with connect() as conn:
            catalog = list_document_catalog(conn)
            if catalog:
                return catalog
    except Exception:
        pass
    return [document.to_dict() for document in list_documents()]


def _decimal_to_float(value: object) -> float | None:
    if value is None:
        return None
    if isinstance(value, Decimal):
        return float(value)
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _dashboard_line_rank(line: dict[str, Any]) -> tuple[int, int, tuple[int, str]]:
    basis_rank = 0 if line.get("basis") == "Consolidado" else 1
    document_rank = 0 if int(line.get("document_year") or 0) == int(line.get("period_year") or 0) else 1
    return (
        basis_rank,
        document_rank,
        account_priority(
            str(line.get("normalized_account") or ""),
            str(line.get("account_code") or ""),
        ),
    )


def _select_dashboard_lines(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    selected: dict[tuple[str, int, str], dict[str, Any]] = {}
    for row in rows:
        account = row.get("normalized_account")
        if not account:
            continue
        key = (str(row.get("company") or ""), int(row.get("period_year") or 0), str(account))
        current = selected.get(key)
        if current is None or _dashboard_line_rank(row) < _dashboard_line_rank(current):
            selected[key] = row
    return list(selected.values())


def _build_dashboard_payload(rows: list[dict[str, Any]], filters: dict[str, Any]) -> dict[str, Any]:
    selected = _select_dashboard_lines(rows)
    years = sorted({int(row["period_year"]) for row in selected if row.get("period_year")})
    by_year: dict[int, dict[str, float]] = {
        year: {"revenue": 0.0, "profit": 0.0, "costs": 0.0, "expenses": 0.0}
        for year in years
    }

    sources = []
    for row in selected:
        year = int(row["period_year"])
        account = str(row.get("normalized_account") or "")
        amount = _decimal_to_float(row.get("amount"))
        if amount is None:
            continue
        if account == "revenue_net":
            by_year[year]["revenue"] += amount
        elif account == "net_income":
            by_year[year]["profit"] += amount
        elif account == "cost_goods_services":
            by_year[year]["costs"] += abs(amount)
        elif account in {"operating_expenses", "selling_expenses", "administrative_expenses"}:
            by_year[year]["expenses"] += abs(amount)
        sources.append(
            {
                "document_id": row.get("document_id"),
                "document_title": row.get("title"),
                "company": row.get("company"),
                "year": row.get("document_year"),
                "period": row.get("period_year"),
                "page": row.get("page_number"),
                "account": row.get("account_description"),
                "normalized_account": row.get("normalized_account"),
                "basis": row.get("basis"),
            }
        )

    series = {
        "revenue": [],
        "profit": [],
        "margin": [],
        "costs": [],
        "expenses": [],
    }
    for year in years:
        revenue = by_year[year]["revenue"]
        profit = by_year[year]["profit"]
        series["revenue"].append(round(revenue, 2))
        series["profit"].append(round(profit, 2))
        series["costs"].append(round(by_year[year]["costs"], 2))
        series["expenses"].append(round(by_year[year]["expenses"], 2))
        series["margin"].append(round((profit / revenue) * 100, 2) if revenue else None)

    return {
        "status": "ok" if years else "empty",
        "filters": filters,
        "years": years,
        "series": series,
        "summary": {
            "documents": len({row.get("document_id") for row in selected if row.get("document_id")}),
            "companies": len({row.get("company") for row in selected if row.get("company")}),
            "lines": len(selected),
            "unit": selected[0].get("unit") if selected else "R$ mil",
        },
        "sources": sources[:80],
    }


def _history_items() -> list[dict[str, Any]]:
    items = list_interactions()
    return sorted(
        items,
        key=lambda item: str(item.get("created_at") or item.get("ts") or ""),
        reverse=True,
    )


def _history_item_id(item: dict[str, Any], index: int) -> str:
    return str(item.get("answer_id") or item.get("question_id") or item.get("id") or item.get("ts") or f"local-{index}")


@app.get("/")
def index():
    return redirect("/agrotech")


@app.get("/health")
def health():
    payload = {
        "status": "ok",
        "app": settings.app_name,
        "local_documents": len(list_documents()),
    }
    try:
        catalog = _document_catalog()
        payload["db_documents"] = len(catalog)
        payload["db_chunks"] = sum(int(item.get("chunks") or 0) for item in catalog)
    except Exception:
        payload["db_documents"] = None
        payload["db_chunks"] = None
    return payload


@app.get("/agrotech")
def agrotech():
    return render_template(
        "agt-adm.html",
        logado=_legacy_user(),
        companies=list_companies(),
        documents=_document_catalog(),
    )


@app.get("/perfil")
def perfil():
    return render_template(
        "user-adm.html",
        historico=list_interactions(),
        logado=_legacy_user(),
    )


@app.get("/guia")
def guia():
    documents = _document_catalog()
    dre_documents = [doc for doc in documents if doc.get("document_type") == "financial_primary"]
    guide_documents = [doc for doc in documents if doc.get("document_type") == "business_guide"]
    context_documents = [
        doc
        for doc in documents
        if doc.get("document_type") not in {"financial_primary", "business_guide"}
    ]
    return render_template(
        "acervo.html",
        logado=_legacy_user(),
        documents=documents,
        dre_documents=dre_documents,
        guide_documents=guide_documents,
        context_documents=context_documents,
        nomes=[document["title"] for document in documents],
        range_nomes=len(documents),
    )


@app.post("/file_acervo")
def file_acervo():
    document_id = request.form.get("document_id")
    document = next((item for item in list_documents() if item.id == document_id), None)
    if document is not None:
        return send_file(document.path, mimetype="application/pdf", as_attachment=False)

    try:
        numeric_id = int(document_id or "")
        with connect() as conn:
            file_path = get_document_file_path(conn, numeric_id)
        if not file_path:
            abort(404)
        path = Path(file_path)
        if not path.exists():
            abort(404)
        mimetype = "application/pdf" if path.suffix.lower() == ".pdf" else "text/plain"
        return send_file(path, mimetype=mimetype, as_attachment=False)
    except ValueError:
        abort(404)


@app.get("/documents/<int:document_id>/file")
def document_file(document_id: int):
    try:
        with connect() as conn:
            file_path = get_document_file_path(conn, document_id)
    except Exception:
        file_path = None
    if not file_path:
        abort(404)
    path = Path(file_path)
    if not path.exists():
        abort(404)
    mimetype = "application/pdf" if path.suffix.lower() == ".pdf" else "text/plain"
    return send_file(path, mimetype=mimetype, as_attachment=False)


@app.get("/companies")
def companies():
    return jsonify({"companies": list_companies()})


@app.get("/documents")
def documents():
    return jsonify({"documents": _document_catalog()})


@app.get("/api/dashboard-dre")
def dashboard_dre_api():
    company = (request.args.get("company") or "").strip()
    company = None if company in {"", "all"} else company
    document_raw = (request.args.get("document_id") or "").strip()
    document_id = int(document_raw) if document_raw.isdigit() and document_raw != "0" else None

    try:
        year_start = int(request.args.get("year_start") or 2020)
        year_end = int(request.args.get("year_end") or 2025)
    except ValueError:
        return jsonify({"error": "Periodo invalido."}), 400

    if year_start > year_end:
        year_start, year_end = year_end, year_start

    filters = {
        "company": company or "all",
        "document_id": document_id or "all",
        "year_start": year_start,
        "year_end": year_end,
    }
    try:
        with connect() as conn:
            rows = fetch_dashboard_dre_metrics(
                conn,
                company=company,
                document_id=document_id,
                year_start=year_start,
                year_end=year_end,
            )
        return jsonify(_build_dashboard_payload(rows, filters))
    except Exception as exc:
        return jsonify({"error": str(exc), "status": "error"}), 503


@app.get("/sobre")
def sobre():
    return render_template("sobre.html")


@app.get("/interactions")
def interactions():
    return jsonify({"interactions": _history_items()})


@app.get("/api/history")
def history_api():
    return jsonify({"interactions": _history_items()})


@app.get("/api/history/<interaction_id>")
def history_detail_api(interaction_id: str):
    for index, item in enumerate(_history_items()):
        if _history_item_id(item, index) == interaction_id:
            return jsonify(item)
    return jsonify({"error": "Interacao nao encontrada."}), 404


@app.post("/ask")
def ask_api():
    payload = request.get_json(silent=True) or {}
    question = (payload.get("question") or payload.get("message") or "").strip()
    if not question:
        return jsonify({"error": "Informe uma pergunta no campo 'question'."}), 400
    return jsonify(ask(question, payload, user_key=DEFAULT_USER["key"]))


@app.post("/feedback")
def feedback_api():
    payload = request.get_json(silent=True) or {}
    answer_id = payload.get("answer_id")
    rating = payload.get("rating")
    comment = payload.get("comment")
    if rating not in {"up", "down"}:
        return jsonify({"error": "Feedback deve ser 'up' ou 'down'."}), 400
    if not isinstance(answer_id, int):
        return jsonify({"error": "Informe answer_id numerico."}), 400
    try:
        with connect() as conn:
            feedback_id = save_feedback(
                conn,
                answer_id=answer_id,
                user_key=DEFAULT_USER["key"],
                rating=rating,
                comment=comment,
            )
            conn.commit()
        return jsonify({"status": "ok", "feedback_id": feedback_id})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 503


@app.post("/api")
def api_compat():
    """Endpoint legado mantido para o JavaScript antigo do chat."""
    payload = request.get_json(silent=True) or {}
    question = (payload.get("message") or "").strip()
    if not question:
        return {"role": "assistant", "content": "", "sources": []}

    result = ask(question, payload, user_key=DEFAULT_USER["key"])
    return {
        "role": "assistant",
        "content": result["answer"],
        "sources": result["sources"],
        "metrics": result["metrics"],
        "route": result.get("route", {}),
        "answer_id": result.get("answer_id"),
    }


if __name__ == "__main__":
    app.run(debug=True)
