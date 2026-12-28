# Copiloto Olist

Backend em Python 3.12 com uv. Dados da Olist em Postgres (Docker).

## Comandos
- Subir o banco: `docker compose up -d --wait`
- Carregar os dados: `uv run carregar-olist`
- Testes: `uv run pytest`
- Lint e formatação: `uv run ruff check .` e `uv run ruff format .`

## Regras
- Não fazer push nem abrir PR sem a permissão do desenvolvedor.
- Não alterar testes sem a permissão do desenvolvedor. Se um teste falhar, corrija o código ou pergunte.
- Nunca commitar `.env`, senhas ou arquivos de `data/`.
- Nunca editar um `sql/NNN_*.sql` que já foi aplicado: mudança de schema vai num novo arquivo com o próximo número.
- Só dizer que terminou depois de `uv run ruff check .`, `uv run ruff format --check .` e `uv run pytest` passarem.
