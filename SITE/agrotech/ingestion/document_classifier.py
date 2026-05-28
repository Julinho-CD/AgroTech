from __future__ import annotations

from dataclasses import dataclass


DOCUMENT_TYPES = {
    "financial_primary": "Fatos financeiros de DREs e demonstracoes financeiras.",
    "financial_context": "Relatorios da administracao e notas explicativas.",
    "economic_context": "Contexto macroeconomico e setorial amplo.",
    "sector_context": "Contexto do agronegocio, riscos e safra.",
    "policy_context": "Contexto regulatorio e de politicas publicas.",
    "business_guide": "Guias de gestao usados apenas para recomendacoes cautelosas.",
    "accounting_knowledge": "Base metodologica para conceitos contabeis e indicadores.",
    "accounting_standard": "Pronunciamentos contabeis usados apenas para interpretacao contabil.",
    "accounting_methodology": "Metodologias de analise usadas para orientar calculos e leitura contabil.",
    "agro_accounting": "Base contabil especifica para agronegocio, ativos biologicos e produto agricola.",
    "evaluation_only": "Perguntas e gabaritos; nunca deve responder usuarios.",
}

RETRIEVABLE_TYPES = {
    "financial_primary",
    "financial_context",
    "economic_context",
    "sector_context",
    "policy_context",
    "business_guide",
    "accounting_knowledge",
    "accounting_standard",
    "accounting_methodology",
    "agro_accounting",
}


@dataclass(frozen=True)
class DocumentTypeRule:
    document_type: str
    can_answer_user: bool
    usage: str


def validate_document_type(document_type: str) -> str:
    if document_type not in DOCUMENT_TYPES:
        allowed = ", ".join(sorted(DOCUMENT_TYPES))
        raise ValueError(f"Tipo documental invalido: {document_type}. Use: {allowed}")
    return document_type


def classify_document(path_name: str, explicit_type: str | None = None) -> DocumentTypeRule:
    if explicit_type:
        document_type = validate_document_type(explicit_type)
    else:
        name = path_name.lower()
        if "cpc" in name:
            document_type = "accounting_standard"
        elif "metodologia" in name or "metodo" in name:
            document_type = "accounting_methodology"
        elif "ativo_biologico" in name or "produto_agricola" in name or "agro_contabil" in name:
            document_type = "agro_accounting"
        elif "contabil" in name or "contabeis" in name:
            document_type = "accounting_knowledge"
        elif "dre" in name or "brasilagro" in name or "pomifrutas" in name:
            document_type = "financial_primary"
        elif "guia" in name or "gestao" in name:
            document_type = "business_guide"
        elif "setor" in name or "safra" in name or "agro" in name:
            document_type = "sector_context"
        else:
            document_type = "economic_context"

    return DocumentTypeRule(
        document_type=document_type,
        can_answer_user=document_type in RETRIEVABLE_TYPES,
        usage=DOCUMENT_TYPES[document_type],
    )
