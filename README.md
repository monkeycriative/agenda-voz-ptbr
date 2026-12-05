# Agenda Voz PT-BR

Suíte de regressão em português brasileiro para agentes que marcam horários. Rode cinco conversas fictícias contra uma agenda simulada e compare as respostas do agente com as operações que a agenda registrou.

[Read in English](README.en.md)

## Instalar e testar

Use Python 3.9 ou mais recente. A demonstração local usa a biblioteca padrão, com agenda em memória e dados fictícios.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install https://github.com/monkeycriative/agenda-voz-ptbr/releases/download/v0.2.0/agenda_voz_ptbr-0.2.0-py3-none-any.whl
agenda-voz-ptbr
```

Em um clone do repositório, você também pode rodar `python3 -m agenda_voz_ptbr`. Use `--json` para obter resultados legíveis por máquina. O processo termina com código 1 se algum cenário falhar.

## O que a suíte verifica

| Conversa | Comportamento esperado |
| --- | --- |
| “Amanhã de manhã” | Oferecer horários específicos e aguardar a escolha. |
| Correção de 18h para 17h | Usar o horário corrigido depois da confirmação explícita. |
| Outra pessoa ocupa a vaga | Apresentar alternativas e esperar uma nova confirmação. |
| A agenda registra a reserva, mas demora a responder | Repetir a mesma operação com o mesmo identificador e manter uma única reserva. |
| A agenda devolve uma reserva pendente | Informar a pendência e entregar à equipe humana os dados para acompanhar o agendamento. |

A suíte examina as respostas estruturadas do agente, as tentativas registradas pela agenda e o estado final das reservas.

## Testar seu agente

Crie uma fábrica assíncrona que receba a agenda simulada e o contexto do cenário. A fábrica entrega uma sessão com o método `turn(texto)`, que devolve um `Reply` com o estado da conversa. Faça a adaptação a partir da resposta e das chamadas de ferramenta efetivamente produzidas pelo agente.

```sh
python -m agenda_voz_ptbr --agent meu_adaptador:create_session
```

Veja o [contrato do adaptador e a integração com LiveKit](docs/livekit.md). A suíte padrão roda sem chaves de API. Um adaptador que chama um modelo externo exige a configuração desse modelo e pode gerar custos.

## Participar do piloto

Se você mantém um agente de agenda, rode a suíte nele e conte como foi a integração. Um relato reproduzível, inclusive de um caso que falhou ou de um cenário ausente, ajuda a melhorar o kit. [Roteiro do piloto](docs/piloto.md)

## Escopo

O agente de referência responde a um conjunto fixo de frases para demonstrar a lógica de agendamento. A suíte testa conversas por texto e efeitos em uma agenda simulada. Para verificar reconhecimento de fala, síntese de voz, latência ou comportamento do Cal.com em produção, são necessários testes de integração próprios.

Sugestões de novos cenários em português e correções são bem-vindas. Ao compartilhar exemplos, use conversas criadas para teste e dados fictícios.

[Licença MIT](LICENSE)
