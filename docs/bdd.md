# Desafio 1 — BDD

Os cenários foram escritos em Gherkin, em português (`# language: pt`), e automatizados com **pytest-bdd**. Cada passo faz requisições HTTP reais à API usando o `TestClient` do FastAPI, sobre um banco SQLite em memória recriado a cada cenário.

| Arquivo | Conteúdo |
|---|---|
| [`tests/bdd/features/agendamento.feature`](../tests/bdd/features/agendamento.feature) | Cenários de criação de agendamento |
| [`tests/bdd/features/cancelamento.feature`](../tests/bdd/features/cancelamento.feature) | Cenários de cancelamento |
| [`tests/bdd/conftest.py`](../tests/bdd/conftest.py) | Definições dos passos (Dado/Quando/Então) |
| [`tests/bdd/test_agendamento.py`](../tests/bdd/test_agendamento.py), [`test_cancelamento.py`](../tests/bdd/test_cancelamento.py) | Ligam as features ao pytest |

## Cenários implementados

| # | Cenário | Tipo | Regra / requisito |
|---|---|---|---|
| 1 | Agendamento realizado com sucesso | Sucesso | RF02, RN07 |
| 2 | Agendamento para data passada é rejeitado | Falha | RN03 |
| 3 | Impedir horário conflitante considerando a duração do serviço (2 exemplos) | Regra de negócio | RN04 |
| 4 | Cancelar agendamento libera o horário | Sucesso + regra de negócio | RF04, RN06 |
| 5 | Cancelar agendamento já cancelado | Falha + regra de negócio | RN05 |

As datas são relativas ("amanhã", "ontem") e são calculadas no momento da execução, então os cenários não ficam desatualizados.

### 1. Agendamento realizado com sucesso
```gherkin
Dado que o serviço "Corte de cabelo" está cadastrado
E que o horário de amanhã às 10:00 está disponível para "Corte de cabelo"
Quando o cliente "Maria" solicita "Corte de cabelo" para amanhã às 10:00
Então o sistema deve responder com o status 201
E o agendamento deve estar com o status "ACTIVE"
```

### 2. Agendamento para data passada é rejeitado
```gherkin
Dado que o serviço "Corte de cabelo" está cadastrado
Quando o cliente "Maria" solicita "Corte de cabelo" para ontem às 10:00
Então o sistema deve responder com o status 422
E deve informar o erro "PAST_DATE"
E nenhum agendamento deve ter sido gravado
```

### 3. Impedir horário conflitante considerando a duração do serviço
O corte dura 60 minutos (10:00–11:00). Uma barba às 10:30 se sobrepõe e é rejeitada. Às 11:00 os horários apenas se encostam, então o agendamento é aceito.
```gherkin
Dado que existe um agendamento ativo de "Corte de cabelo" para amanhã às 10:00
Quando o cliente "Pedro" solicita "Barba" para amanhã às <horario>
Então o sistema deve responder com o status <status>

Exemplos:
  | horario | status |
  | 10:30   | 409    |
  | 11:00   | 201    |
```

### 4. Cancelar agendamento libera o horário
```gherkin
Dado que existe um agendamento ativo de "Corte de cabelo" para amanhã às 10:00
Quando o cliente solicita o cancelamento desse agendamento
Então o sistema deve responder com o status 200
E o agendamento deve estar com o status "CANCELLED"
E o horário de amanhã às 10:00 deve voltar a aceitar agendamentos de "Corte de cabelo"
```

### 5. Cancelar agendamento já cancelado
```gherkin
Dado que existe um agendamento ativo de "Corte de cabelo" para amanhã às 10:00
E que esse agendamento já foi cancelado
Quando o cliente solicita o cancelamento desse agendamento
Então o sistema deve responder com o status 409
E deve informar o erro "ALREADY_CANCELLED"
```

## Como executar

```bash
pytest tests/bdd -vv --gherkin-terminal-reporter
```

## Evidências

- [`docs/evidencias/bdd/execucao.txt`](evidencias/bdd/execucao.txt): saída da execução, passo a passo (6 casos aprovados)
- [`docs/evidencias/bdd/cucumber.json`](evidencias/bdd/cucumber.json): relatório no formato Cucumber JSON
