# Fontes de Dados

Este documento resume onde obter os documentos usados pelo AgroTech e onde colocá-los para replicar a ingestão.

## DREs

As DREs das companhias abertas devem ser baixadas manualmente no CVM RAD/ENET:

```text
https://www.rad.cvm.gov.br/ENET/frmConsultaExternaCVM.aspx
```

Processo recomendado:

1. Acessar o sistema CVM RAD/ENET.
2. Preencher o campo “Empresa” com o nome da companhia desejada.
3. Em “Categoria”, selecionar “DFP — Demonstrações Financeiras Padronizadas”.
4. Filtrar o período.
5. Baixar o documento.
6. Colocar os PDFs em `DREs/`.
7. Rodar `python scripts\ingest_dres.py`.
8. Rodar `python scripts\generate_embeddings.py --model BAAI/bge-m3 --version v1`.

Os PDFs brutos são grandes e não precisam ser versionados no GitHub. O repositório documenta as fontes e o processo para replicação.

## CPCs

Os pronunciamentos contábeis podem ser obtidos no site do Comitê de Pronunciamentos Contábeis. No projeto, os arquivos selecionados devem ficar em:

```text
data/accounting_knowledge/raw/cpc_contexto_contabil_selecionado/
```

Após baixar ou atualizar os documentos, rode:

```powershell
python scripts\ingest_accounting_knowledge.py
python scripts\generate_embeddings.py --model BAAI/bge-m3 --version v1
```

## Guias de Gestão

Guias de gestão do agronegócio podem vir de fontes públicas e institucionais, como Sebrae, Embrapa e materiais de gestão rural. Eles devem ser colocados em:

```text
data/business_guides/raw/
```

Depois, rode:

```powershell
python scripts\ingest_context_docs.py
python scripts\generate_embeddings.py --model BAAI/bge-m3 --version v1
```

## Contexto Econômico e Setorial

Textos curados de contexto macroeconômico e setorial podem ser mantidos em:

```text
data/context/
```

Esses documentos ajudam a contextualizar tendências, mas não são prova direta do desempenho financeiro de uma empresa.

## Fluxo Completo

```powershell
docker compose up -d
python scripts\init_db.py
python scripts\ingest_dres.py
python scripts\ingest_context_docs.py
python scripts\ingest_accounting_knowledge.py
python scripts\generate_embeddings.py --model BAAI/bge-m3 --version v1
```

## Papel das Fontes

| Fonte | Papel no projeto | Observação |
|---|---|---|
| DREs | Fonte primária financeira | Usadas para valores, contas, margens e comparações. |
| Guias de gestão | Apoio gerencial | Não são fonte de valores financeiros das empresas. |
| CPCs | Base contábil/metodológica | Não são fonte de números das empresas. |
| Contexto econômico/setorial | Contextualização externa | Não prova desempenho financeiro específico. |
