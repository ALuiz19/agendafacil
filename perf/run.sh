#!/usr/bin/env bash
# Executa um experimento de desempenho em condições equivalentes.
# Uso: perf/run.sh <VUS> <LABEL> <DATA futura>   ex.: perf/run.sh 10 exp-A 2027-03-01
# Pré-requisito: a API rodando com `uvicorn app.main:app --workers 1 --log-level warning` (sem --reload)
#                e o banco recriado com o seed (o script faz isso antes do teste).
set -euo pipefail
VUS="$1"; LABEL="$2"; DATE="$3"
python -m app.seed --reset --appointments 200 --start-date "$DATE"
k6 run -e VUS="$VUS" -e DATE="$DATE" -e LABEL="$LABEL" perf/availability.js | tee "perf/results/$LABEL.txt"
