# Demo local AgroTech Nivel 2

## Preparacao

```powershell
docker compose up -d
python scripts\init_db.py
python scripts\ingest_dres.py
python scripts\ingest_context_docs.py
$env:AGROTECH_RAG_BACKEND="pgvector"
python run_agrotech.py
```

Acesse `http://127.0.0.1:5000/agrotech`.

## Roteiro sugerido

1. Abra `/guia` e mostre o catalogo: DREs, contexto setorial, contexto macro e guia de gestao.
2. No chat, filtre `BrasilAgro`, ano `2022`, fontes `Apenas DREs`.
3. Pergunte: `Quais trechos falam de receita liquida da BrasilAgro em 2022?`
4. Abra as fontes expansivas e mostre documento, tipo, pagina, trecho e score.
5. Troque fontes para `DREs + guias`.
6. Pergunte: `O que a Pomifrutas deveria investigar para melhorar resultado?`
7. Mostre que a resposta separa evidencias financeiras, contexto usado, hipoteses e limitacoes.
8. Registre feedback com `Util` ou `Revisar`.
9. Abra `/perfil` para ver historico.
10. Abra `/sobre` para explicar arquitetura e limites.

## Pontos fortes para portfolio

- PostgreSQL + pgvector validado.
- Roteamento por tipo de pergunta.
- Recuperacao por tipo de fonte.
- Metricas por resposta.
- Historico e feedback persistidos.
- Respostas com limitacao explicita.
