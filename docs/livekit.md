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

O adaptador `create_livekit_tools` transforma a agenda injetada em duas ferramentas nativas do SDK Python. Instale `livekit-agents` no ambiente em que você já testa o agente. A versão 1.9.1 do SDK requer Python 3.10 ou mais recente. A suíte de referência roda a partir do Python 3.9 com a biblioteca padrão.

```python
from livekit.agents import Agent

from agenda_voz_ptbr.livekit_tools import create_livekit_tools


def make_agent(calendar, context):
    return Agent(
        instructions=(
            "Atenda em português brasileiro. Consulte os horários e espere a "
            "escolha e o aceite explícito antes de reservar. Confirme a reserva "
            "apenas se a ferramenta devolver o estado accepted."
        ),
        tools=create_livekit_tools(calendar, context),
    )
```

`list_calendar_slots` devolve os identificadores e horários com o deslocamento UTC, além do fuso informado ao cenário. `book_calendar_slot` recebe `slot_id` e um `request_id` opaco gerado para a reserva. Gere esse identificador uma vez por operação e mantenha o mesmo valor em tentativas repetidas. A sessão pode armazenar o identificador ao usar as ferramentas do próprio agente com a agenda simulada.

| Resultado da ferramenta | Como tratar |
| --- | --- |
| `accepted` | Use `booking_uid`, `slot` e o fuso para a confirmação. |
| `pending` | Encaminhe o contexto com `request_id` e `booking_uid`. |
| `slot_unavailable` | Consulte outras opções e espere a escolha e o novo aceite. |
| `provider_timeout` | Preserve o `request_id` e trate a reserva como incerta. |
| `invalid_request` | Corrija os identificadores da tentativa. |
| `invalid_receipt` | Encaminhe a divergência para conferência. |

1. No ambiente de teste, use `create_livekit_tools(calendar, context)` na fábrica assíncrona. Se preferir manter as definições de ferramentas do seu agente, injete a agenda nos respectivos manipuladores com o mecanismo de mocks do LiveKit. [Testes e mocks de ferramentas do LiveKit](https://docs.livekit.io/testing/unit-tests/)
2. Em cada `turn`, envie a frase com `await session.run(user_input=utterance)`. Leia os eventos e as respostas da sessão para montar o `Reply` e preserve as chamadas feitas à agenda simulada. [Execução por turno](https://docs.livekit.io/testing/unit-tests/#example-test)
3. Rode o comando abaixo a partir da raiz do projeto.

```sh
python3 -m agenda_voz_ptbr --agent meu_adaptador:create_session
```

Este guia descreve a integração com uma implementação externa. A demonstração padrão usa a biblioteca padrão do Python. Para testar um pipeline de voz completo, use um ambiente de integração com reconhecimento e síntese de fala. [Simulações de agentes do LiveKit](https://docs.livekit.io/testing/simulations/)
