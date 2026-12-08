// Teste de desempenho do endpoint GET /appointments/availability (RF05).
//
// Uso:
//   k6 run -e VUS=10 -e DATE=2026-12-14 -e LABEL=exp-A perf/availability.js
//
// Variáveis:
//   VUS       usuários virtuais simultâneos (padrão 10)
//   DURATION  duração do teste (padrão 1m)
//   DATE      dia consultado (obrigatório; o mesmo usado no --start-date do seed)
//   BASE_URL  endereço da API (padrão http://localhost:8000)
//   LABEL     nome do arquivo de resultado em perf/results/ (padrão "resultado")
import http from 'k6/http';
import { check } from 'k6';
import { textSummary } from 'https://jslib.k6.io/k6-summary/0.0.2/index.js';

const VUS = parseInt(__ENV.VUS || '10', 10);
const DURATION = __ENV.DURATION || '1m';
const DATE = __ENV.DATE;
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const LABEL = __ENV.LABEL || 'resultado';

if (!DATE) {
  throw new Error('Informe o dia consultado: -e DATE=AAAA-MM-DD');
}

export const options = {
  vus: VUS,
  duration: DURATION,
  summaryTrendStats: ['avg', 'min', 'med', 'max', 'p(90)', 'p(95)', 'p(99)'],
};

export default function () {
  const res = http.get(`${BASE_URL}/appointments/availability?service_id=1&date=${DATE}`);
  check(res, {
    'status é 200': (r) => r.status === 200,
    'retornou a lista de horários': (r) => Array.isArray(r.json('slots')),
  });
}

export function handleSummary(data) {
  return {
    stdout: textSummary(data, { indent: ' ', enableColors: true }),
    [`perf/results/${LABEL}.json`]: JSON.stringify(data, null, 2),
  };
}
