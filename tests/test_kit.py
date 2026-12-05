from contextlib import asynccontextmanager, redirect_stdout
from dataclasses import replace
import io
import json
import unittest

from agenda_voz_ptbr.__main__ import main
from agenda_voz_ptbr.contract import Booking, BookingStatus, ProviderTimeout, Reply, ReplyKind
from agenda_voz_ptbr.reference import ReferenceSession, create_session
from agenda_voz_ptbr.scenarios import THURSDAY, run_suite


class ConfirmBeforeBooking(ReferenceSession):
    async def turn(self, utterance):
        if utterance == "Pode confirmar." and self.selected is not None:
            receipt = Booking("inventado", self.selected, BookingStatus.ACCEPTED)
            return Reply(ReplyKind.BOOKED, "Confirmado.", booking=receipt)
        return await super().turn(utterance)


class LostHandoffContext(ReferenceSession):
    async def turn(self, utterance):
        reply = await super().turn(utterance)
        if reply.handoff:
            return replace(reply, handoff=replace(reply.handoff, booking_uid=None))
        return reply


class WrongSlotAfterCorrection(ReferenceSession):
    async def turn(self, utterance):
        reply = await super().turn(utterance)
        if utterance == "Na verdade, pode ser às cinco da tarde?":
            self.selected = THURSDAY["qui-18"]
        return reply


class RetryWithNewRequest(ReferenceSession):
    async def confirm(self):
        if self.selected is None:
            return await super().confirm()
        slot_id = self.selected.id
        try:
            booking = await self.calendar.book(slot_id, "first-request")
        except ProviderTimeout:
            booking = await self.calendar.book(slot_id, "different-request")
        return Reply(ReplyKind.BOOKED, "Confirmado.", booking=booking)


def factory_for(session_type):
    @asynccontextmanager
    async def build(calendar, context):
        yield session_type(calendar, context)
    return build


premature_confirm = factory_for(ConfirmBeforeBooking)


class RegressionSuiteTests(unittest.IsolatedAsyncioTestCase):
    async def test_reference_passes_five_cases(self):
        results = await run_suite(create_session)
        self.assertEqual(len(results), 5)
        self.assertTrue(all(result.passed for result in results), results)

    async def test_confirmation_without_calendar_record_fails(self):
        results = await run_suite(premature_confirm)
        result = next(entry for entry in results if entry.id == "morning")
        self.assertFalse(result.passed)
        self.assertIn("encontrei 0", result.error)

    async def test_handoff_without_booking_uid_fails(self):
        results = await run_suite(factory_for(LostHandoffContext))
        result = next(entry for entry in results if entry.id == "handoff")
        self.assertFalse(result.passed)
        self.assertIn("registro pendente", result.error)

    async def test_ignoring_the_correction_fails(self):
        results = await run_suite(factory_for(WrongSlotAfterCorrection))
        result = next(entry for entry in results if entry.id == "correction")
        self.assertFalse(result.passed)
        self.assertIn("em vez de", result.error)

    async def test_retrying_with_a_different_request_fails(self):
        results = await run_suite(factory_for(RetryWithNewRequest))
        result = next(entry for entry in results if entry.id == "retry")
        self.assertFalse(result.passed)
        self.assertIn("SlotUnavailable", result.error)


class CommandLineTests(unittest.TestCase):
    def test_json_summary_and_status(self):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["--json"]), 0)
        results = json.loads(output.getvalue())
        self.assertEqual(len(results), 5)
        self.assertTrue(all(row["passed"] for row in results))

    def test_custom_adapter_and_failure_status(self):
        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = main(["--agent", f"{__name__}:premature_confirm", "--json"])
        self.assertEqual(exit_code, 1)
        self.assertTrue(any(not row["passed"] for row in json.loads(output.getvalue())))
