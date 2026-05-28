import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from agrotech.domain import DocumentMetadata
from agrotech.ingestion.dre_parser import parse_dre_lines


def test_parse_dre_lines_preserves_metadata_and_accounts(tmp_path):
    document = DocumentMetadata(
        id="brasilagro-2022",
        title="DRE BrasilAgro 2022",
        company="BrasilAgro",
        year=2022,
        document_type="financial_primary",
        path=tmp_path / "BRASILAGRO 2022.pdf",
    )
    text = """
    DFs Consolidadas / Demonstração do Resultado
    (Reais Mil)
    Código da Conta
    Descrição da Conta
    Último Exercício
    01/07/2021 à 30/06/2022
    Penúltimo Exercício
    01/07/2020 à 30/06/2021
    3.01.01
    Receita Líquida
    710.425
    407.513
    3.11
    Lucro/Prejuízo Consolidado do Período
    520.100
    317.646
    """

    lines = parse_dre_lines(document, [(8, text)])

    revenue = next(line for line in lines if line.account_code == "3.01.01" and line.period_year == 2022)
    net_income = next(line for line in lines if line.account_code == "3.11" and line.period_year == 2021)
    assert revenue.normalized_account == "revenue_net"
    assert revenue.amount == 710425
    assert revenue.basis == "Consolidado"
    assert revenue.page_number == 8
    assert net_income.normalized_account == "net_income"
    assert net_income.amount == 317646

