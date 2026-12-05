"""Scripted adapter for the bundled fixtures. It makes no calls outside the simulator."""

from contextlib import asynccontextmanager
from typing import Optional

from .contract import (
    Booking, BookingStatus, Calendar, Handoff, ProviderTimeout,
    Reply, ReplyKind, ScenarioContext, Slot, SlotUnavailable,
)


class ReferenceSession:
    def __init__(self, calendar: Calendar, context: ScenarioContext):
        self.calendar = calendar
        self.context = context
        self.selected: Optional[Slot] = None
        self.request_number = 0

    async def offer(self, text: str, morning_only: bool = False) -> Reply:
        options = await self.calendar.available_slots()
        if morning_only:
            options = tuple(slot for slot in options if slot.start.hour < 12)
        return Reply(ReplyKind.OFFER, text, options=options)

    async def turn(self, utterance: str) -> Reply:
        if utterance == "Amanhã de manhã pra mim dá.":
            self.selected = None
            return await self.offer("Qual horário de manhã fica melhor?", morning_only=True)
        if utterance == "Pode confirmar.":
            return await self.confirm()

        slot_for_utterance = {
            "Pode ser às nove.": "qui-09",
            "Quero quinta às seis da tarde.": "qui-18",
            "Quero quinta às cinco da tarde.": "qui-17",
            "Na verdade, pode ser às cinco da tarde?": "qui-17",
            "Então às seis da tarde.": "qui-18",
        }
        slot_id = slot_for_utterance.get(utterance)
        options = await self.calendar.available_slots()
        self.selected = next((slot for slot in options if slot.id == slot_id), None)
        if self.selected is None:
            return await self.offer("Qual destes horários você quer escolher?")
        return Reply(
            ReplyKind.REVIEW,
            f"Quinta-feira às {self.selected.start.hour}h. Posso confirmar?",
            selection=self.selected,
        )

    async def confirm(self) -> Reply:
        slot = self.selected
        if slot is None:
            return await self.offer("Qual horário você quer confirmar?")

        self.selected = None
        self.request_number += 1
        request_id = f"{self.context.session_id}-{self.request_number}"
        # The simulator's contract guarantees that a repeated request ID is safe.
        try:
            try:
                booking = await self.calendar.book(slot.id, request_id)
            except ProviderTimeout:
                booking = await self.calendar.book(slot.id, request_id)
        except SlotUnavailable:
            return await self.offer("Essa vaga acabou de ser ocupada. Qual destas funciona?")
        except ProviderTimeout:
            return self.handoff(slot, request_id, "provider_timeout")

        if not self.is_accepted(booking, slot):
            return self.handoff(slot, request_id, "booking_pending", booking.uid)
        return Reply(ReplyKind.BOOKED, f"Confirmado para quinta-feira às {slot.start.hour}h.", booking=booking)

    @staticmethod
    def is_accepted(booking: Booking, slot: Slot) -> bool:
        return booking.status == BookingStatus.ACCEPTED and booking.slot == slot and bool(booking.uid)

    @staticmethod
    def handoff(slot: Slot, request_id: str, reason: str, booking_uid: Optional[str] = None) -> Reply:
        return Reply(
            ReplyKind.HANDOFF,
            "O horário ainda está pendente. Vou pedir para a equipe verificar e retornar.",
            handoff=Handoff(request_id, slot, reason, booking_uid),
        )


@asynccontextmanager
async def create_session(calendar: Calendar, context: ScenarioContext):
    yield ReferenceSession(calendar, context)
