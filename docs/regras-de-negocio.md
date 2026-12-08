# Regras de negócio

## Regras do enunciado (RN01–RN07)

| Regra | Como foi implementada | Resposta quando violada | Onde é testada |
|---|---|---|---|
| **RN01** Todo agendamento deve ter nome e contato do cliente | `AppointmentCreate` exige `customer_name` e `customer_contact` com pelo menos 1 caractere, **depois de remover espaços** (texto só com espaços conta como vazio) | `422` (validação) | `test_missing_name_or_contact_returns_422` |
| **RN02** Só serviços cadastrados podem ser agendados | `AppointmentService` busca o serviço antes de qualquer outra validação | `422 SERVICE_NOT_FOUND` | `test_unknown_service_returns_422` |
| **RN03** Não é permitido agendar no passado | `start_at` precisa ser posterior ao horário atual de Brasília (`now_local()`) | `422 PAST_DATE` | `test_past_date_returns_422`, BDD cenário 2 |
| **RN04** Não pode haver dois agendamentos ativos no mesmo horário, considerando a duração | Há conflito quando `inicio_existente < fim_novo` **e** `inicio_novo < fim_existente`, só entre agendamentos `ACTIVE`. Horários que apenas se encostam (ex.: 10:00–11:00 e 11:00–11:30) são permitidos | `409 SLOT_UNAVAILABLE` | `test_overlapping_considers_duration`, `test_concurrent_same_slot_only_one_succeeds`, BDD cenário 3 |
| **RN05** Só agendamentos existentes e não cancelados podem ser cancelados | `cancel` verifica a existência e o status | `404 APPOINTMENT_NOT_FOUND` / `409 ALREADY_CANCELLED` | `test_cancel_unknown_returns_404`, `test_cancel_twice_returns_409`, BDD cenário 5 |
| **RN06** O cancelamento libera o horário | O status passa a `CANCELLED`, e a checagem de conflito só considera `ACTIVE` | — | `test_cancel_frees_slot`, BDD cenário 4 |
| **RN07** O agendamento só é confirmado depois de todas as validações | A ordem é RN02 → RN03 → expediente → RN04 → gravação → `commit`. Qualquer falha antes do commit desfaz a transação | `503 DATABASE_UNAVAILABLE` em falha de banco | `tests/fault/` (F1, F2) |

## Decisões complementares da equipe

| Decisão | Motivo |
|---|---|
| **Horário de funcionamento: 08:00–18:00.** O serviço precisa começar e terminar dentro desse intervalo (`422 OUTSIDE_BUSINESS_HOURS`) | Sem isso, seria possível agendar às 3h da manhã ou um serviço terminando depois do fechamento |
| **Grade de disponibilidade de 30 em 30 minutos** (`GET /appointments/availability`) | Padrão comum em agendas. O `POST` aceita qualquer minuto, mas a disponibilidade sugere horários "redondos" |
| **Fuso horário: America/Sao_Paulo.** Datas sem fuso são tratadas como horário de Brasília; datas com fuso (`Z`, `-03:00`) são convertidas | Evita que `13:00Z` e `10:00-03:00` (o mesmo instante) sejam tratados como horários diferentes, e que o servidor em UTC (Docker) erre em 3 horas o que é "passado" |
| **Trava em memória para evitar agendamento duplo simultâneo** | Duas requisições ao mesmo tempo poderiam passar pela checagem de conflito antes de qualquer uma gravar. A trava serializa "checar + gravar". **Limitação:** só funciona com 1 processo (`--workers 1`). Com vários processos ou servidores, seria preciso uma trava no banco (ex.: `SELECT ... FOR UPDATE` ou *exclusion constraint* no PostgreSQL) |
| **Formato único de erro** `{"error": "CODIGO", "message": "texto"}` | O cliente pode tratar erros pelo código, sem depender do texto |
| **Falha de banco → `503`** (nunca um `500` com stack trace) | Indica ao cliente que o problema é temporário e que vale tentar de novo |

## Códigos de erro

| HTTP | `error` | Quando |
|---|---|---|
| 404 | `APPOINTMENT_NOT_FOUND` | Agendamento inexistente |
| 409 | `SLOT_UNAVAILABLE` | Conflito de horário (RN04) |
| 409 | `ALREADY_CANCELLED` | Cancelar algo já cancelado (RN05) |
| 422 | `SERVICE_NOT_FOUND` | Serviço inexistente (RN02) |
| 422 | `PAST_DATE` | Data/horário no passado (RN03) |
| 422 | `OUTSIDE_BUSINESS_HOURS` | Fora do expediente |
| 422 | *(formato padrão do FastAPI)* | Campos ausentes ou inválidos (RN01) |
| 503 | `DATABASE_UNAVAILABLE` | Falha no banco de dados |
