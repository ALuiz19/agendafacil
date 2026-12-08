# language: pt
Funcionalidade: Cancelar agendamento
  Como cliente do AgendaFácil
  Quero cancelar um agendamento
  Para liberar o horário quando não puder comparecer

  Contexto:
    Dado que o serviço "Corte de cabelo" está cadastrado
    E que existe um agendamento ativo de "Corte de cabelo" para amanhã às 10:00

  Cenário: Cancelar agendamento libera o horário
    Quando o cliente solicita o cancelamento desse agendamento
    Então o sistema deve responder com o status 200
    E o agendamento deve estar com o status "CANCELLED"
    E o horário de amanhã às 10:00 deve voltar a aceitar agendamentos de "Corte de cabelo"

  Cenário: Cancelar agendamento já cancelado
    Dado que esse agendamento já foi cancelado
    Quando o cliente solicita o cancelamento desse agendamento
    Então o sistema deve responder com o status 409
    E deve informar o erro "ALREADY_CANCELLED"
