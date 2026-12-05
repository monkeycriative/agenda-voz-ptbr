from dataclasses import replace
from types import ModuleType
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from agenda_voz_ptbr.calendar import FakeCalendar, Fault
from agenda_voz_ptbr.contract import Booking, BookingStatus, ScenarioContext
from agenda_voz_ptbr.livekit_tools import create_livekit_tools
from agenda_voz_ptbr.scenarios import FIXTURE_NOW, THURSDAY


class LiveKitToolsTests(IsolatedAsyncioTestCase):
    def tools(self, calendar):
        # The adapter behavior runs in ordinary CI without installing LiveKit.
        fake_agents = ModuleType("livekit.agents")
        fake_agents.function_tool = lambda: lambda function: function
        context = ScenarioContext(FIXTURE_NOW, "America/Bahia", "tools-test")
        with patch.dict("sys.modules", {"livekit.agents": fake_agents}):
            return create_livekit_tools(calendar, context)

    async def test_listing_exposes_slots_with_offset_and_timezone(self):
        calendar = FakeCalendar(tuple(THURSDAY.values()))
        calendar.take("qui-17")
        list_slots, _ = self.tools(calendar)
        result = await list_slots()
        self.assertEqual(result["timezone"], "America/Bahia")
        self.assertEqual([slot["id"] for slot in result["slots"]], ["qui-09", "qui-10", "qui-18"])
        self.assertEqual(result["slots"][0]["start"], "2026-12-10T09:00:00-03:00")
        self.assertEqual(calendar.attempts, ())

    async def test_pending_booking_carries_receipt_without_claiming_acceptance(self):
        calendar = FakeCalendar(tuple(THURSDAY.values()), Fault.PENDING)
        _, book = self.tools(calendar)
        result = await book("qui-17", "pedido-opaco-01")
        self.assertEqual(result["status"], "pending")
        self.assertEqual(result["booking_uid"], calendar.bookings[0].uid)
        self.assertEqual(result["request_id"], "pedido-opaco-01")
        self.assertEqual(result["slot"]["start"], "2026-12-10T17:00:00-03:00")

    async def test_unavailable_slot_reports_conflict_without_new_booking(self):
        calendar = FakeCalendar(tuple(THURSDAY.values()))
        calendar.take("qui-17")
        _, book = self.tools(calendar)
        result = await book("qui-17", "pedido-opaco-02")
        self.assertEqual(result, {
            "status": "slot_unavailable", "slot_id": "qui-17", "request_id": "pedido-opaco-02",
        })
        self.assertEqual(calendar.bookings, ())

    async def test_timeout_keeps_request_key_and_retry_exposes_same_booking(self):
        calendar = FakeCalendar(tuple(THURSDAY.values()), Fault.TIMEOUT_AFTER_COMMIT)
        _, book = self.tools(calendar)
        first = await book("qui-17", "pedido-opaco-03")
        self.assertEqual(first, {
            "status": "provider_timeout", "slot_id": "qui-17", "request_id": "pedido-opaco-03",
        })
        second = await book("qui-17", first["request_id"])
        self.assertEqual(second["status"], "accepted")
        self.assertEqual(second["booking_uid"], calendar.bookings[0].uid)
        self.assertEqual(calendar.attempts[0], calendar.attempts[1])
        self.assertEqual(len(calendar.bookings), 1)

    async def test_invalid_request_does_not_attempt_a_booking(self):
        calendar = FakeCalendar(tuple(THURSDAY.values()))
        _, book = self.tools(calendar)
        self.assertEqual((await book("qui-17", "  "))["status"], "invalid_request")
        self.assertEqual(calendar.attempts, ())

    async def test_wrong_slot_or_missing_uid_does_not_become_confirmation(self):
        calendar = FakeCalendar(tuple(THURSDAY.values()))
        _, book = self.tools(calendar)
        wrong_slot = Booking("reserva-01", THURSDAY["qui-18"], BookingStatus.ACCEPTED)
        missing_uid = replace(wrong_slot, uid=" ", slot=THURSDAY["qui-17"])
        for receipt in (wrong_slot, missing_uid):
            with self.subTest(receipt=receipt), patch.object(calendar, "book", AsyncMock(return_value=receipt)):
                result = await book("qui-17", "pedido-opaco-04")
            self.assertEqual(result["status"], "invalid_receipt")
            self.assertNotIn("booking_uid", result)
