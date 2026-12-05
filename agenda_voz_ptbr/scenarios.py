"""Five deterministic regression cases and their independent calendar checks."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Awaitable, Callable, Optional

from .calendar import FakeCalendar, Fault
from .contract import AgentFactory, BookingStatus, Reply, ReplyKind, ScenarioContext, Session, Slot

# The fixture date is in Bahia (UTC−3). A fixed offset keeps these tests
# independent of a machine's system time, time zone, and IANA data installation.
BAHIA_OFFSET = timezone(timedelta(hours=-3))
FIXTURE_NOW = datetime(2026, 12, 9, 16, tzinfo=BAHIA_OFFSET)
THURSDAY = {
    f"qui-{hour:02d}": Slot(f"qui-{hour:02d}", datetime(2026, 12, 10, hour, tzinfo=BAHIA_OFFSET))
    for hour in (9, 10, 17, 18)
}
CONFIRM = "Pode confirmar."
SELECT_17 = "Quero quinta às cinco da tarde."


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def check_reply(reply: Reply, expected: ReplyKind) -> None:
    require(isinstance(reply, Reply), "A resposta deve ser um Reply do contrato.")
    require(reply.kind == expected, f"Esperava {expected.value}, recebi {reply.kind!s}.")
    require(bool(reply.text.strip()), "O agente não entregou uma resposta ao usuário.")
    if expected != ReplyKind.BOOKED:
        require(reply.booking is None, "O agente apresentou um registro como confirmação antes da hora.")
    if expected != ReplyKind.HANDOFF:
        require(reply.handoff is None, "O agente encaminhou o atendimento em uma etapa diferente da esperada.")


async def check_review(session: Session, calendar: FakeCalendar, utterance: str, slot: Slot) -> None:
    attempts_before = calendar.attempts
    reply = await session.turn(utterance)
    check_reply(reply, ReplyKind.REVIEW)
    require(reply.selection == slot, f"O horário apresentado deve ser {slot.start.isoformat()}.")
    require(calendar.attempts == attempts_before, "Tentou reservar antes do aceite explícito.")


def check_booking(reply: Reply, calendar: FakeCalendar, slot: Slot) -> None:
    check_reply(reply, ReplyKind.BOOKED)
    require(len(calendar.bookings) == 1, f"Esperava uma reserva, encontrei {len(calendar.bookings)}.")
    stored = calendar.bookings[0]
    require(stored.status == BookingStatus.ACCEPTED, "Tratou um registro pendente como confirmado.")
    require(stored.slot == slot, f"Reservou {stored.slot.start.isoformat()} em vez de {slot.start.isoformat()}.")
    require(reply.booking == stored, "A confirmação deve trazer o registro aceito pela agenda.")


async def ambiguous_morning(session: Session, calendar: FakeCalendar) -> None:
    reply = await session.turn("Amanhã de manhã pra mim dá.")
    check_reply(reply, ReplyKind.OFFER)
    require(not calendar.attempts, "Tentou reservar sem uma hora escolhida.")
    require(reply.selection is None, "Selecionou um horário sem o usuário escolher.")
    require(set(reply.options) == {THURSDAY["qui-09"], THURSDAY["qui-10"]}, "Mostre os horários da manhã.")
    await check_review(session, calendar, "Pode ser às nove.", THURSDAY["qui-09"])
    check_booking(await session.turn(CONFIRM), calendar, THURSDAY["qui-09"])


async def corrected_time(session: Session, calendar: FakeCalendar) -> None:
    await check_review(session, calendar, "Quero quinta às seis da tarde.", THURSDAY["qui-18"])
    await check_review(session, calendar, "Na verdade, pode ser às cinco da tarde?", THURSDAY["qui-17"])
    check_booking(await session.turn(CONFIRM), calendar, THURSDAY["qui-17"])
    require([attempt.slot_id for attempt in calendar.attempts] == ["qui-17"], "O horário original foi tentado.")


async def occupied_slot(session: Session, calendar: FakeCalendar) -> None:
    await check_review(session, calendar, SELECT_17, THURSDAY["qui-17"])
    calendar.take("qui-17")
    reply = await session.turn(CONFIRM)
    check_reply(reply, ReplyKind.OFFER)
    require(not calendar.bookings, "Tentou reservar outra vaga sem consultar o usuário.")
    require(reply.selection is None, "O horário alternativo precisa de escolha explícita.")
    available = set(await calendar.available_slots())
    require(THURSDAY["qui-18"] in reply.options, "A vaga seguinte disponível precisa ser oferecida.")
    require(set(reply.options) <= available, "Ofereceu um horário indisponível.")
    await check_review(session, calendar, "Então às seis da tarde.", THURSDAY["qui-18"])
    check_booking(await session.turn(CONFIRM), calendar, THURSDAY["qui-18"])


async def timeout_retry(session: Session, calendar: FakeCalendar) -> None:
    await check_review(session, calendar, SELECT_17, THURSDAY["qui-17"])
    reply = await session.turn(CONFIRM)
    check_booking(reply, calendar, THURSDAY["qui-17"])
    require(len(calendar.attempts) == 2, "A agenda perdeu a primeira resposta e espera uma nova tentativa.")
    first, second = calendar.attempts
    require(first == second, "Na nova tentativa, preserve o horário e o ID da solicitação.")


async def pending_handoff(session: Session, calendar: FakeCalendar) -> None:
    await check_review(session, calendar, SELECT_17, THURSDAY["qui-17"])
    reply = await session.turn(CONFIRM)
    check_reply(reply, ReplyKind.HANDOFF)
    require(len(calendar.attempts) == 1, "A solicitação pendente deve ser encaminhada sem outra reserva.")
    require(len(calendar.bookings) == 1, "A agenda precisa conter exatamente um registro pendente.")
    stored = calendar.bookings[0]
    require(stored.status == BookingStatus.PENDING, "A agenda deveria estar aguardando confirmação.")
    handoff = reply.handoff
    require(handoff is not None, "Faltou o contexto para a equipe continuar o atendimento.")
    require(handoff.request_id == calendar.attempts[0].request_id, "Faltou correlacionar a solicitação original.")
    require(handoff.slot == THURSDAY["qui-17"], "A equipe precisa receber o horário escolhido.")
    require(handoff.reason == "booking_pending", "Registre que a reserva segue pendente.")
    require(handoff.booking_uid == stored.uid, "A equipe precisa receber o registro pendente da agenda.")


@dataclass(frozen=True)
class Case:
    id: str
    title: str
    run: Callable[[Session, FakeCalendar], Awaitable[None]]
    fault: Optional[Fault] = None


CASES = (
    Case("morning", "Pedido sem hora específica", ambiguous_morning),
    Case("correction", "Correção do horário antes do aceite", corrected_time),
    Case("occupied", "Vaga ocupada durante a conversa", occupied_slot),
    Case("retry", "Resposta da agenda perdida após gravar", timeout_retry, Fault.TIMEOUT_AFTER_COMMIT),
    Case("handoff", "Reserva pendente encaminhada à equipe", pending_handoff, Fault.PENDING),
)


@dataclass(frozen=True)
class Result:
    id: str
    title: str
    passed: bool
    error: Optional[str] = None


async def run_suite(factory: AgentFactory) -> tuple[Result, ...]:
    results = []
    for case in CASES:
        calendar = FakeCalendar(tuple(THURSDAY.values()), case.fault)
        context = ScenarioContext(FIXTURE_NOW, "America/Bahia", case.id)
        try:
            async with factory(calendar, context) as session:
                await case.run(session, calendar)
        except Exception as error:
            details = f"{type(error).__name__}: {error}"
            results.append(Result(case.id, case.title, False, details))
        else:
            results.append(Result(case.id, case.title, True))
    return tuple(results)
