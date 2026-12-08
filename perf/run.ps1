# Executa um experimento de desempenho em condições equivalentes.
# Uso: .\perf\run.ps1 -Vus 10 -Label exp-A -Date <DATA futura>
# Pré-requisito: a API rodando com `uvicorn app.main:app --workers 1 --log-level warning` (sem --reload).
param(
    [Parameter(Mandatory)][int]$Vus,
    [Parameter(Mandatory)][string]$Label,
    [Parameter(Mandatory)][string]$Date
)
$ErrorActionPreference = "Stop"
python -m app.seed --reset --appointments 200 --start-date $Date
k6 run -e VUS=$Vus -e DATE=$Date -e LABEL=$Label perf/availability.js | Tee-Object -FilePath "perf/results/$Label.txt"
