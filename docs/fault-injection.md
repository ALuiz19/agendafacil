# Desafio 2 — Fault Injection

## Técnica

As falhas são injetadas **dentro da aplicação**, nos métodos da camada de repositório, com `unittest.mock.patch.object`. A requisição percorre o caminho real (rota → `AppointmentService` → repositório → SQLite) e a falha aparece em um ponto escolhido desse caminho.

O erro simulado é um `sqlalchemy.exc.OperationalError`, o mesmo que o SQLAlchemy lança quando o banco falha de verdade (disco, arquivo travado, conexão perdida).

Nos cenários de escrita (F1 e F2), o método original **é executado antes** da falha (`fail_after` em [`tests/fault/conftest.py`](../tests/fault/conftest.py)). Assim, o `INSERT`/`UPDATE` chega a ser enviado ao banco e a falha acontece **entre a escrita e o commit**. É o caso mais perigoso para a consistência, porque existe um dado parcial na transação.

Cada teste verifica três coisas:
1. **a resposta HTTP** (código e corpo);
2. **o estado dos dados** depois da falha;
3. **a recuperação**: com a falha removida, o sistema volta a funcionar e não ficou "preso".

```bash
pytest tests/fault -v
```

---

## F1 — Falha ao gravar um agendamento (RF02)

| Item | Descrição |
|---|---|
| **Funcionalidade / ponto** | `POST /appointments` → `AppointmentRepository.add`, depois do `INSERT` (flush) e antes do `commit` |
| **Falha introduzida** | `OperationalError("disk I/O error")` |
| **Comportamento esperado** | Responder `503 DATABASE_UNAVAILABLE` com mensagem clara; **não** gravar o agendamento; liberar a trava de concorrência; o mesmo pedido deve ser aceito depois |
| **Testes** | [`test_fault_create.py`](../tests/fault/test_fault_create.py): `test_persist_failure_returns_503_and_saves_nothing`, `test_slot_is_not_left_locked_after_persist_failure` |
| **Verificação dos dados** | `GET /appointments` continua vazio; a nova tentativa → `201` e exatamente 1 agendamento |
| **Resultado** | ✅ Passou. O `AppointmentService` faz `rollback` e converte o erro em `PersistenceUnavailable` (503). |

## F2 — Falha ao cancelar um agendamento (RF04)

| Item | Descrição |
|---|---|
| **Funcionalidade / ponto** | `PATCH /appointments/{id}/cancel` → `AppointmentRepository.save_status`, depois do `UPDATE` do status e antes do `commit` |
| **Falha introduzida** | `OperationalError("disk I/O error")` |
| **Comportamento esperado** | Responder `503`; o agendamento continua `ACTIVE`, com `cancelled_at` nulo; o horário **continua ocupado** (RN04/RN06 coerentes); o cancelamento pode ser repetido depois |
| **Testes** | [`test_fault_cancel.py`](../tests/fault/test_fault_cancel.py): `test_cancel_failure_keeps_appointment_active`, `test_cancel_failure_keeps_slot_occupied` |
| **Verificação dos dados** | `GET /appointments/{id}` → `ACTIVE`; um novo agendamento no mesmo horário → `409`; a nova tentativa de cancelar → `200` |
| **Resultado** | ✅ Passou. Sem o rollback, o objeto ficaria `CANCELLED` na sessão e o horário seria liberado, mesmo sem a gravação ter sido confirmada. |

## F3 — Banco indisponível na consulta de horários (RF05)

| Item | Descrição |
|---|---|
| **Funcionalidade / ponto** | `GET /appointments/availability` → `AppointmentRepository.list_active_on_day` (leitura) |
| **Falha introduzida** | `OperationalError` na própria consulta |
| **Comportamento esperado** | Responder `503 DATABASE_UNAVAILABLE`, e **não** um `500` com stack trace nem uma lista de horários (vazia ou cheia), que daria ao cliente uma informação falsa |
| **Teste** | [`test_fault_availability.py`](../tests/fault/test_fault_availability.py): `test_read_failure_returns_503_not_empty_slots` |
| **Verificação dos dados** | Depois da falha, a consulta volta a responder `200`, ainda sem o horário ocupado, e a quantidade de agendamentos não muda |
| **Resultado** | ✅ Passou, graças ao handler global de `SQLAlchemyError` em [`app/main.py`](../app/main.py). |

---

## Os testes realmente detectam problemas?

Um teste de falha que passa sempre não prova nada. Por isso, removemos de propósito as proteções da aplicação e rodamos os testes de novo (teste de mutação manual):

| Proteção removida | Resultado |
|---|---|
| `rollback` no `AppointmentService` **e** na dependência de sessão | F1 e F2 falham (4 testes): o agendamento parcial é gravado e o cancelamento "pela metade" libera o horário |
| Apenas o `rollback` do `AppointmentService` | Os testes **continuam passando**, porque a dependência que fornece a sessão também faz rollback quando ocorre exceção (defesa em profundidade). Na aplicação essa dependência é o `get_db` ([`app/database.py`](../app/database.py)); nos testes, o `override_get_db` ([`tests/conftest.py`](../tests/conftest.py)) reproduz o mesmo comportamento |
| Handler global de `SQLAlchemyError` | F3 falha: a API devolve `500 Internal Server Error` |

Esse experimento mostrou que a consistência é protegida por **duas camadas** de rollback. Uma só já basta, mas manter as duas protege contra quem esquecer o tratamento em uma rota nova.

## Análise e melhorias propostas

O sistema se comportou de forma adequada nos três cenários: respondeu com um erro claro e padronizado, não deixou dados inconsistentes e se recuperou sem intervenção. Ainda assim, há limitações:

1. **Sem nova tentativa automática (retry).** Falhas momentâneas, como um banco travado por alguns milissegundos, chegam direto ao cliente. *Melhoria:* repetir operações idempotentes 2 ou 3 vezes, com espera crescente entre elas (backoff exponencial).
2. **Sem timeout nas consultas.** Uma consulta lenta prende a thread do servidor indefinidamente. *Melhoria:* definir um timeout de conexão/consulta e responder `504` quando ele for excedido.
3. **Sem circuit breaker.** Com o banco fora do ar, toda requisição ainda tenta acessá-lo. *Melhoria:* um circuit breaker que, depois de N falhas, passa a responder `503` direto por alguns segundos, aliviando o banco.
4. **Pouca observabilidade.** A falha não é registrada em log com contexto. *Melhoria:* log estruturado com um *correlation id* por requisição e métricas de taxa de erro.
5. **Sem cabeçalho `Retry-After`.** *Melhoria:* incluí-lo nas respostas `503` para orientar o cliente sobre quando tentar de novo.

## Evidências

- [`docs/evidencias/fault/execucao.txt`](evidencias/fault/execucao.txt): saída da execução (5 testes aprovados)
