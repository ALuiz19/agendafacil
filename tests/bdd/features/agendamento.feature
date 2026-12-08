# language: pt
Funcionalidade: Realizar agendamento
  Como cliente do AgendaFácil
  Quero agendar um serviço em um horário livre
  Para garantir meu atendimento

  Contexto:
    Dado que o serviço "Corte de cabelo" está cadastrado

  Cenário: Agendamento realizado com sucesso
    Dado que o horário de amanhã às 10:00 está disponível para "Corte de cabelo"
    Quando o cliente "Maria" solicita "Corte de cabelo" para amanhã às 10:00
    Então o sistema deve responder com o status 201
    E o agendamento deve estar com o status "ACTIVE"

  Cenário: Agendamento para data passada é rejeitado
    Quando o cliente "Maria" solicita "Corte de cabelo" para ontem às 10:00
    Então o sistema deve responder com o status 422
    E deve informar o erro "PAST_DATE"
    E nenhum agendamento deve ter sido gravado

  Esquema do Cenário: Impedir horário conflitante considerando a duração do serviço
    Dado que existe um agendamento ativo de "Corte de cabelo" para amanhã às 10:00
    Quando o cliente "Pedro" solicita "Barba" para amanhã às <horario>
    Então o sistema deve responder com o status <status>

    Exemplos:
      | horario | status |
      | 10:30   | 409    |
      | 11:00   | 201    |
