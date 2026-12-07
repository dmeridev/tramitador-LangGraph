#!/usr/bin/env bash
# Crea el commit de la rama `deploy`: lo mismo que `main`, pero con los archivos de consorcio-RAG
# dentro en lugar del submódulo, porque Streamlit Community Cloud no descarga los submódulos.
# Se ejecuta en el CI, sobre una copia recién clonada, y deja el commit en $RUNNER_TEMP/commit.
set -euo pipefail

RAG=vendor/consorcio-RAG
test -f "$RAG/pyproject.toml"

git rm -q --cached "$RAG" .gitmodules
rm "$RAG/.git"
git add -f "$RAG"

# Sus padres son el `deploy` anterior y `main`: así la rama avanza sin reescribir su historia.
export GIT_AUTHOR_NAME="github-actions[bot]" GIT_COMMITTER_NAME="github-actions[bot]"
export GIT_AUTHOR_EMAIL="41898282+github-actions[bot]@users.noreply.github.com"
export GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
git commit-tree "$(git write-tree)" -p origin/deploy -p HEAD \
  -m "Publicar $(git rev-parse --short HEAD) con consorcio-RAG incluido" > "$RUNNER_TEMP/commit"
