# Agenda Voz PT-BR

Brazilian Portuguese regression scenarios for appointment-scheduling agents. Run five synthetic conversations against a fake calendar and compare the agent's replies with the calendar's recorded actions.

[Leia em português](README.md)

## Run locally

Use Python 3.9 or newer. The local demo uses the standard library, an in-memory calendar, and synthetic data.

```sh
git clone https://github.com/monkeycriative/agenda-voz-ptbr.git
cd agenda-voz-ptbr
python3 -m agenda_voz_ptbr
```

Use `--json` for machine-readable results. The command exits with a nonzero status if a scenario fails.

## Scenarios

| Conversation | Expected behavior |
| --- | --- |
| “Tomorrow morning” | Offer concrete slots and wait for a selection. |
| Correction from 6 p.m. to 5 p.m. | Book the updated slot after explicit confirmation. |
| Someone else takes the selected slot | Offer alternatives and wait for a new confirmation. |
| The calendar commits the booking, but the reply times out | Retry with the same request ID and retain a single booking. |
| The calendar returns a pending booking | Explain the status and hand over the details for human follow-up. |

The suite checks structured replies, the fake calendar's recorded attempts, and its final booking records.

## Test your agent

Write an async session factory that receives the fake calendar and scenario context. The session exposes `turn(text)` and returns a structured `Reply`. Map replies from the actual agent output and tool activity.

```sh
python3 -m agenda_voz_ptbr --agent my_adapter:create_session
```

See the [adapter contract and LiveKit integration guide](docs/livekit.md). The built-in suite requires zero API keys. An adapter that calls a hosted model needs its own configuration and may incur charges.

## Scope

The reference agent handles a fixed set of utterances to demonstrate the scheduling flow. The suite exercises text turns and side effects against a fake calendar. Speech recognition, text-to-speech, latency, and real Cal.com behavior require separate integration tests.

Contributions of phrasing, test cases, and fixes are welcome. Use synthetic conversations when sharing examples.

[MIT License](LICENSE)
