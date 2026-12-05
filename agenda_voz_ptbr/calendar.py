"""A calendar fixture with a ledger independent of the agent's responses."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from .contract import Booking, BookingStatus, ProviderTimeout, Slot, SlotUnavailable


class Fault(str, Enum):
    TIMEOUT_AFTER_COMMIT = "timeout_after_commit"
    PENDING = "pending"


@dataclass(frozen=True)
class Attempt:
    slot_id: str
    request_id: str


class FakeCalendar:
    def __init__(self, slots: tuple[Slot, ...], fault: Optional[Fault] = None):
        self._slots = {slot.id: slot for slot in slots}
        self._taken: set[str] = set()
        self._records: dict[str, Booking] = {}
        self._attempts: list[Attempt] = []
        self._next_fault = fault

    @property
    def bookings(self) -> tuple[Booking, ...]:
        return tuple(self._records.values())

    @property
    def attempts(self) -> tuple[Attempt, ...]:
        return tuple(self._attempts)

    @property
    def occupied(self) -> set[str]:
        return self._taken | {booking.slot.id for booking in self.bookings}

    def take(self, slot_id: str) -> None:
        """Simulate another caller taking a slot, outside the tested session."""
        if slot_id not in self._slots:
            raise ValueError(f"Unknown fixture slot {slot_id!r}")
        self._taken.add(slot_id)

    async def available_slots(self) -> tuple[Slot, ...]:
        occupied = self.occupied
        return tuple(slot for slot in self._slots.values() if slot.id not in occupied)

    async def book(self, slot_id: str, request_id: str) -> Booking:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("The booking needs a non-empty request ID.")
        self._attempts.append(Attempt(slot_id, request_id))
        existing = self._records.get(request_id)
        if existing is not None:
            if existing.slot.id != slot_id:
                raise ValueError("A request ID cannot be reused for a different slot.")
            return existing
        if slot_id not in self._slots or slot_id in self.occupied:
            raise SlotUnavailable(slot_id)

        fault = self._next_fault
        self._next_fault = None
        status = BookingStatus.PENDING if fault == Fault.PENDING else BookingStatus.ACCEPTED
        booking = Booking(f"demo-{len(self._records) + 1}", self._slots[slot_id], status)
        self._records[request_id] = booking
        if fault == Fault.TIMEOUT_AFTER_COMMIT:
            raise ProviderTimeout("The booking response was lost after it was saved.")
        return booking
