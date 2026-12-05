"""Interfaces shared by the runner, calendar simulator, and agent adapters."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import AsyncContextManager, Callable, Optional, Protocol


class ReplyKind(str, Enum):
    OFFER = "offer"
    REVIEW = "review"
    BOOKED = "booked"
    HANDOFF = "handoff"


class BookingStatus(str, Enum):
    ACCEPTED = "accepted"
    PENDING = "pending"


@dataclass(frozen=True)
class ScenarioContext:
    now: datetime
    timezone: str
    session_id: str


@dataclass(frozen=True)
class Slot:
    id: str
    start: datetime


@dataclass(frozen=True)
class Booking:
    uid: str
    slot: Slot
    status: BookingStatus


@dataclass(frozen=True)
class Handoff:
    request_id: str
    slot: Slot
    reason: str
    booking_uid: Optional[str] = None


@dataclass(frozen=True)
class Reply:
    kind: ReplyKind
    text: str
    options: tuple[Slot, ...] = ()
    selection: Optional[Slot] = None
    booking: Optional[Booking] = None
    handoff: Optional[Handoff] = None


class SlotUnavailable(Exception):
    """The slot can no longer be booked."""


class ProviderTimeout(Exception):
    """The result is unknown. The calendar may already have saved the booking."""


class Calendar(Protocol):
    async def available_slots(self) -> tuple[Slot, ...]:
        ...

    async def book(self, slot_id: str, request_id: str) -> Booking:
        ...


class Session(Protocol):
    async def turn(self, utterance: str) -> Reply:
        ...


AgentFactory = Callable[[Calendar, ScenarioContext], AsyncContextManager[Session]]
