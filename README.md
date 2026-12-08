# AgendaFácil

API REST de agendamento de serviços desenvolvida para o **Trabalho Final de Teste de Software**. Sobre ela foram aplicadas três técnicas de teste: **BDD**, **Fault Injection** e **Teste de Desempenho**.

> Enunciado: [`docs/enunciado.pdf`](docs/enunciado.pdf)

## Stack

| Camada | Tecnologia |
|---|---|
| Backend | Python 3.12 + **FastAPI** |
| Persistência | **SQLite** via SQLAlchemy 2 |
| Testes automatizados | **pytest** + TestClient (httpx) |
| BDD | **pytest-bdd** (Gherkin em português) |
| Fault Injection | **unittest.mock** (`patch.object`) |
| Desempenho | **k6** |
| Documentação da API | **Swagger** (gerado pelo FastAPI em `/docs`) |

**Por que essa stack:** o FastAPI exige pouco código e gera o Swagger automaticamente, o que deixou mais tempo para o foco do trabalho, que são os testes. O pytest reúne testes de API, BDD e injeção de falhas numa única ferramenta e num único comando. O SQLite dispensa instalar um servidor de banco, o que facilita reproduzir o trabalho.

## Funcionalidades implementadas

Implementamos todos os requisitos do catálogo:

| Requisito | Endpoint |
|---|---|
| **RF01** Consultar serviços | `GET /services` |
| **RF02** Realizar agendamento | `POST /appointments` |
| **RF03** Consultar agendamentos | `GET /appointments?status=&date=` e `GET /appointments/{id}` |
| **RF04** Cancelar agendamento | `PATCH /appointments/{id}/cancel` |
| **RF05** Verificar disponibilidade | `GET /appointments/availability?service_id=&date=` |

As regras de negócio (RN01–RN07) e as decisões da equipe estão em [`docs/regras-de-negocio.md`](docs/regras-de-negocio.md).

### Exemplo

```http
POST /appointments
Content-Type: application/json

{
  "customer_name": "Maria Souza",
  "customer_contact": "(31) 99999-0000",
  "service_id": 1,
  "start_at": "2026-12-15T10:00:00"
}
```

```json
201 Created
{
  "id": 1, "customer_name": "Maria Souza", "customer_contact": "(31) 99999-0000",
  "service_id": 1, "service_name": "Corte de cabelo",
  "start_at": "2026-12-15T10:00:00", "end_at": "2026-12-15T11:00:00",
  "status": "ACTIVE", "created_at": "...", "cancelled_at": null
}
```

Erros seguem o formato `{"error": "SLOT_UNAVAILABLE", "message": "Horário indisponível"}`.

## Estrutura

```
app/
  main.py            # criação da API e tratamento de erros
  routers/           # endpoints HTTP
  services.py        # regras de negócio (RN01–RN07)
  repositories.py    # acesso ao banco (pontos de injeção de falha)
  models.py, schemas.py, database.py, clock.py, errors.py, seed.py
tests/
  api/               # testes da API e das regras
  bdd/               # Desafio 1 — features Gherkin + steps
  fault/             # Desafio 2 — injeção de falhas
perf/                # Desafio 3 — script k6, execução e resultados
docs/                # documentação de cada desafio e evidências
```

## Instalação

Pré-requisitos: **Python 3.12+** e, para o teste de desempenho, o **[k6](https://grafana.com/docs/k6/latest/set-up/install-k6/)**.

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate
# Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
```

## Executar a API

```bash
uvicorn app.main:app --reload
```

- Swagger: http://localhost:8000/docs
- O banco `agendafacil.db` é criado automaticamente, já com os serviços cadastrados.
- Para recriar o banco do zero: `python -m app.seed --reset`

### Com Docker (opcional)

```bash
docker build -t agendafacil .
docker run -p 8000:8000 -v agendafacil-data:/data agendafacil
```

- A API fica em http://localhost:8000/docs, como na execução local.
- O banco SQLite fica em `/data` dentro do container. Com o volume `agendafacil-data`, os agendamentos continuam lá mesmo se o container for recriado. Sem `-v`, eles sobrevivem a um `docker restart`, mas se perdem quando o container é removido.
- O container roda em UTC, mas a API usa sempre o horário de Brasília (`America/Sao_Paulo`) para decidir o que é "passado" e montar a disponibilidade.
- Verificado com Docker 29.5: build, `GET /services`, criação, conflito (409), disponibilidade, cancelamento, Swagger e persistência após `docker restart`.

## Executar os testes

```bash
pytest                                       # todos os testes
pytest tests/bdd -vv --gherkin-terminal-reporter   # Desafio 1 — BDD
pytest tests/fault -v                        # Desafio 2 — Fault Injection
```

### Desafio 3 — Desempenho

Com a API rodando **sem** `--reload`, com 1 worker e sem log de acesso:

```bash
uvicorn app.main:app --workers 1 --log-level warning
```

Em outro terminal, troque `<DATA>` por uma data **futura** (de preferência um dia útil, ex.: a próxima segunda-feira) e use a mesma nos dois experimentos:

```bash
# Linux/Mac/Git Bash
perf/run.sh 10 exp-A <DATA>
perf/run.sh 30 exp-B <DATA>
# PowerShell
.\perf\run.ps1 -Vus 10 -Label exp-A -Date <DATA>
.\perf\run.ps1 -Vus 30 -Label exp-B -Date <DATA>
```

O script recria o banco com o mesmo conjunto de dados antes de cada experimento, para que as condições sejam equivalentes. Se a data estiver no passado, o seed para com erro, em vez de gerar um banco vazio. Os resultados registrados em [`docs/desempenho.md`](docs/desempenho.md) usaram a data `2026-12-14`.

## Documentação dos desafios

| Desafio | Documento | Evidências |
|---|---|---|
| 1 — BDD | [`docs/bdd.md`](docs/bdd.md) | [`docs/evidencias/bdd/`](docs/evidencias/bdd/) |
| 2 — Fault Injection | [`docs/fault-injection.md`](docs/fault-injection.md) | [`docs/evidencias/fault/`](docs/evidencias/fault/) |
| 3 — Desempenho | [`docs/desempenho.md`](docs/desempenho.md) | [`perf/results/`](perf/results/) |

## Limitações conhecidas

- A proteção contra agendamento duplo simultâneo é uma trava em memória e só vale com **1 processo** do Uvicorn (ver [`docs/regras-de-negocio.md`](docs/regras-de-negocio.md)).
- Sem autenticação, pagamento ou notificações (fora do escopo, conforme o enunciado).
