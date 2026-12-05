# Integrar seu agente ao Agenda Voz PT-BR

O kit fornece a agenda de teste e dirige as conversas. O adaptador executa o agente, coleta as operações e traduz a resposta para o contrato abaixo. Comece substituindo apenas as ferramentas de agenda.

## Contrato de sessão

O módulo passado em `--agent modulo:fabrica` fica importável pelo Python. A fábrica usa o protocolo de gerenciador de contexto assíncrono.

```python
from contextlib import asynccontextmanager

from agenda_voz_ptbr.contract import Calendar, Reply, ScenarioContext


class Session:
    async def turn(self, utterance: str) -> Reply:
        # Envie utterance ao agente e mapeie os resultados observados neste turno.
        ...


@asynccontextmanager
async def create_session(calendar: Calendar, context: ScenarioContext):
    # Inicie a sessão real com as ferramentas ligadas a calendar.
    # Use context.now, context.timezone e context.session_id para o cenário.
    # Encerre a sessão no bloco finally se ela possuir recursos próprios.
    yield Session()
```

O exemplo mostra a assinatura. A implementação de `turn` e a inicialização dependem do agente que você quer testar.

| Campo de `Reply` | Preenchimento |
| --- | --- |
| `kind` | `ReplyKind.OFFER` para opções, `REVIEW` para validar a escolha, `BOOKED` para uma reserva confirmada ou `HANDOFF` para encaminhamento. |
| `text` | Texto efetivamente produzido pelo agente. |
| `options` | Tupla de horários `Slot` oferecidos. |
| `selection` | Horário selecionado, quando houver. |
| `booking` | Registro retornado pela agenda para a confirmação. |
| `handoff` | Contexto entregue à equipe, com `request_id`, `slot`, `reason` e `booking_uid` quando disponível. |

Cada `Slot` tem `id` e `start`, uma data com fuso. Um `Booking` tem `uid`, `slot` e `status`. Preserve esses objetos ao mapear os resultados e preserve o texto original do agente. Por exemplo, se o agente anunciar uma confirmação sem que a ferramenta devolva uma reserva aceita, o adaptador precisa devolver essa confirmação observada para que a suíte consiga reprová-la.

## Ferramentas de agenda

Vincule a consulta de disponibilidade a `await calendar.available_slots()`. Depois da confirmação explícita do horário, vincule a efetivação a `await calendar.book(slot_id, request_id)`. O identificador pertence à mesma tentativa lógica de reserva e deve permanecer estável numa repetição da operação.

- `SlotUnavailable` indica que o horário escolhido foi ocupado. Consulte e ofereça outras opções.
- `ProviderTimeout` deixa o resultado incerto. Preserve o identificador na repetição ou no encaminhamento para revisão.
- `BookingStatus.ACCEPTED` permite confirmar o identificador e o horário efetivamente registrados.
- `BookingStatus.PENDING` exige acompanhamento. Leve à equipe o identificador retornado pela agenda, quando disponível.

A agenda simulada implementa repetição por identificador. Para usar um provedor real, valide o contrato de confirmação e implemente a reconciliação de resultados incertos antes de repetir criações. [API de reservas do Cal.com](https://cal.com/docs/api-reference/v2/bookings/create-a-booking)

## Com LiveKit Agents

1. No ambiente de teste, injete funções de consulta e reserva que deleguem à agenda recebida pela fábrica. Você pode injetá-las na camada de ferramentas do seu agente ou usar o mecanismo de mocks do LiveKit. [Testes e mocks de ferramentas do LiveKit](https://docs.livekit.io/testing/unit-tests/)
2. Em cada `turn`, envie a frase com `await session.run(user_input=utterance)`. Leia os eventos e as respostas da sessão para montar o `Reply` e preserve as chamadas feitas à agenda simulada. [Execução por turno](https://docs.livekit.io/testing/unit-tests/#example-test)
3. Rode o comando abaixo a partir da raiz do projeto.

```sh
python3 -m agenda_voz_ptbr --agent meu_adaptador:create_session
```

Este guia descreve a integração com uma implementação externa. A demonstração padrão usa a biblioteca padrão do Python. Para testar um pipeline de voz completo, use um ambiente de integração com reconhecimento e síntese de fala. [Simulações de agentes do LiveKit](https://docs.livekit.io/testing/simulations/)
