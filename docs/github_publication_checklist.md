# Checklist de Publicação no GitHub

- [x] README revisado.
- [x] CONTRIBUTORS revisado.
- [x] Métricas atualizadas.
- [x] Desafio PwC/Fatec documentado.
- [x] `.env` fora do Git.
- [x] Arquivos grandes fora do Git.
- [x] Logs removidos ou ignorados.
- [x] Caches removidos ou ignorados.
- [x] Histórico local fora do Git.
- [x] Testes rodando no ambiente atual.
- [x] Avaliação rodada com os caminhos atualizados.
- [x] Dados sensíveis removidos ou mantidos fora do Git.
- [x] Coautoria documentada.
- [ ] Licença definida, se houver.
- [x] Aviso de não recomendação financeira incluído.
- [x] Comandos de avaliação atualizados.
- [x] Nomes antigos da avaliação removidos dos artefatos ativos.

## Conferências Antes do Commit

```powershell
git status --short --ignored
pytest -q
python scripts\run_evaluation.py --dataset data/evaluation/questions_agrotech_v1.json --report docs/evaluation_report_v1.md --results docs/results/agrotech_v1_results.json
```

Não adicionar ao commit:

- `.env`;
- arquivos `*.zip`;
- arquivos `*.log`;
- `.vscode/` ou `.idea/`;
- `DREs/`;
- `evaluation_runs/`;
- `SITE/files/json/*history*.json`;
- `archive/legacy/`.

Observação: em 2026-05-28, a avaliação foi executada com os caminhos atualizados, mas o Docker/PostgreSQL não estava disponível no ambiente local. O comando rodou com fallback local; esse resultado foi arquivado e não substitui a rodada validada com pgvector.
