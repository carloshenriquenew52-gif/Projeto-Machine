#!/bin/sh
# As entradas devem estar completas antes do disparo e usar o esquema da CLI.
set -eu
umask 077
cd "$(dirname "$0")/.."
dia=$(date -u -d yesterday +%F)
execucao=$(date -u +%Y%m%dT%H%M%SZ)
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
case "${1:-}" in
  prever)
    exec uv run --locked python -m src.operacao.lote "data/external/diario/$dia.csv" \
      "reports/operacao/$execucao" --modelo models/ativo/detector.joblib \
      --referencia models/ativo/auditoria.json ;;
  treinar)
    exec uv run --locked python -m src.operacao.lote "data/external/historico/$dia.csv" \
      "reports/candidatos/$execucao" --candidato ;;
  *) echo "Uso: $0 prever|treinar" >&2; exit 2 ;;
esac
