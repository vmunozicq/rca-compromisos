#!/usr/bin/env bash
# Corre la extracción real de las RCA listadas en data/raw/fuentes.json.
# Uso:  ANTHROPIC_API_KEY=sk-ant-... ./correr_extraccion.sh
set -euo pipefail
cd "$(dirname "$0")"
if [ -z "${ANTHROPIC_API_KEY:-}" ]; then
  echo "Falta ANTHROPIC_API_KEY. Créala en https://console.anthropic.com y corre:"
  echo "  export ANTHROPIC_API_KEY=sk-ant-...   (no la guardes en el repo)"
  exit 1
fi
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install -q -r requirements.txt -r requirements-dev.txt && pip install -q -e .
pytest -q
python -m rca_extractor descargar
python -m rca_extractor extraer --todas
echo "Listo. Resultados en data/processed/. Para ver la app: streamlit run app/streamlit_app.py"
