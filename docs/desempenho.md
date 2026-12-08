# Desafio 3 — Teste de Desempenho

## Endpoint escolhido

**`GET /appointments/availability?service_id=1&date=2026-12-14`** (RF05)

Escolhemos esse endpoint por ser o mais representativo da aplicação: ele lê o banco (agendamentos ativos do dia) e executa a regra de conflito (RN04) para cada horário candidato. Além disso, é a consulta que um cliente faria várias vezes antes de agendar.

## Ferramenta e script

- **k6** v2.4.0. Script: [`perf/availability.js`](../perf/availability.js)
- Cada usuário virtual (VU) repete a requisição sem pausa durante 1 minuto e verifica se a resposta é `200` com a lista `slots`.
- Execução: [`perf/run.sh`](../perf/run.sh) / [`perf/run.ps1`](../perf/run.ps1)

## Condições equivalentes

| Item | Valor (igual nos dois experimentos) |
|---|---|
| Dados | Banco recriado antes de **cada** experimento com `python -m app.seed --reset --appointments 200 --start-date 2026-12-14` (semente fixa: sempre os mesmos 86 agendamentos válidos em 10 dias úteis) |
| Servidor | `uvicorn app.main:app --workers 1 --log-level warning` (sem `--reload` e sem log de acesso, que pesaria a ~370 req/s) |
| Requisição | Mesmo endpoint, mesmo serviço e mesma data |
| Máquina | AMD Ryzen 5 5500 (6 núcleos / 12 threads), 16 GB RAM, Windows 11 Pro. API e k6 na mesma máquina |
| Banco | SQLite em arquivo local |

## Resultados

| Métrica | Experimento A — 10 VUs | Experimento B — 30 VUs | Variação |
|---|---|---|---|
| Requisições totais | 22.327 | 21.869 | −2% |
| **Tempo médio de resposta** | **26,79 ms** | **82,29 ms** | **+207% (×3,1)** |
| Mediana | 26,71 ms | 81,07 ms | ×3,0 |
| p90 | 33,05 ms | 102,02 ms | ×3,1 |
| **p95** | **35,77 ms** | **110,64 ms** | **+209% (×3,1)** |
| p99 | 50,44 ms | 129,42 ms | ×2,6 |
| Máximo | 74,99 ms | 203,47 ms | ×2,7 |
| **Requisições por segundo (RPS)** | **372,0** | **364,2** | **−2%** |
| **Taxa de erros** | **0,00%** | **0,00%** | — |
| Checks aprovados | 100% (44.654) | 100% (43.738) | — |

Evidências: [`exp-A.txt`](../perf/results/exp-A.txt) / [`exp-A.json`](../perf/results/exp-A.json) e [`exp-B.txt`](../perf/results/exp-B.txt) / [`exp-B.json`](../perf/results/exp-B.json).

## Análise

### 1. Comparação entre 10 e 30 usuários
Triplicar o número de usuários **não aumentou a vazão**: ela ficou em ~370 req/s, com até uma leve queda de 2%. O **tempo de resposta triplicou**, tanto na média quanto no p95.

### 2. Aumento no tempo de resposta e na taxa de erros
- O tempo de resposta cresceu na mesma proporção que a carga (×3,1 para ×3 de usuários).
- A **taxa de erros ficou em 0%** nos dois casos: a aplicação não falhou, todas as 44 mil requisições receberam `200` com conteúdo correto. Ela ficou **mais lenta, mas correta**.

### 3. A aplicação apresentou limitações? Sim: saturação da vazão
Os números confirmam a **Lei de Little** (usuários simultâneos = vazão × tempo de resposta):

| | VUs ÷ RPS | Tempo médio medido |
|---|---|---|
| A | 10 ÷ 372 = 26,9 ms | 26,8 ms |
| B | 30 ÷ 364 = 82,4 ms | 82,3 ms |

Ou seja, o servidor **já estava no limite com 10 usuários**: processa no máximo ~370 requisições por segundo. Os usuários extras não ganham capacidade, só entram numa **fila** maior. Cada requisição passa a esperar as que chegaram antes, e por isso o tempo cresce de forma linear.

O gargalo é o **processamento no servidor**, não a rede: `http_req_waiting` (tempo esperando a resposta do servidor) responde por 97% do tempo total no Experimento B. Esse limite vem principalmente de:
- **um único processo Python (1 worker)**, limitado pelo GIL a usar efetivamente um núcleo da CPU para o código Python, mesmo com 12 threads disponíveis;
- o custo fixo por requisição do framework (roteamento, validação, serialização JSON) e da abertura de sessão no banco;
- **k6 e API na mesma máquina**, disputando CPU. Isso também limita os números e deve ser considerado na comparação.

Para os padrões de um sistema de agendamento, um p95 de 110 ms com 30 usuários disparando requisições sem pausa ainda é um desempenho aceitável. Mas a tendência mostra que, com 100 usuários nessas condições, o tempo médio passaria de ~270 ms.

## Propostas de melhoria

1. **Mais processos (workers).** `uvicorn --workers N` ou Gunicorn com N ≈ núcleos usaria os 6 núcleos e deve multiplicar a vazão. *Pré-requisito:* trocar a trava em memória do agendamento (ver [`regras-de-negocio.md`](regras-de-negocio.md)) por uma garantia no banco, porque a trava atual só vale dentro de um processo.
2. **Cache da disponibilidade.** O resultado de `(serviço, dia)` muda só quando alguém agenda ou cancela. Um cache em memória ou Redis, invalidado nessas operações, eliminaria a consulta ao banco na maioria das requisições.
3. **Trocar SQLite por PostgreSQL** com pool de conexões. O SQLite serializa as escritas e não foi feito para muitos acessos simultâneos.
4. **Rodar o k6 em outra máquina** (ou limitar a CPU de cada um) para isolar o custo do gerador de carga e medir só a API.
5. **Medir também o `POST /appointments`**, que tem a trava e a escrita no banco, e um cenário com *ramp-up* gradual para encontrar o ponto exato em que a latência começa a crescer.
6. O índice `(status, start_at)` já existe e mantém a consulta do dia rápida. Com volume maior de dados, vale confirmar o plano de execução (`EXPLAIN`).
