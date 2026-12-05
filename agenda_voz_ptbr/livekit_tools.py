"""Optional LiveKit tools backed by the kit's injected calendar contract."""

from typing import TYPE_CHECKING

from .contract import Calendar, ProviderTimeout, ScenarioContext, Slot, SlotUnavailable

if TYPE_CHECKING:
    from livekit.agents.llm.tool_context import FunctionTool


def _slot_payload(slot: Slot) -> dict[str, str]:
    return {"id": slot.id, "start": slot.start.isoformat()}


def create_livekit_tools(calendar: Calendar, context: ScenarioContext) -> "list[FunctionTool]":
    """Create session-scoped tools. Install livekit-agents to use this adapter."""
    from livekit.agents import function_tool

    @function_tool()
    async def list_calendar_slots() -> dict[str, object]:
        """Consulte os horários disponíveis e ofereça opções no fuso retornado."""
        return {
            "timezone": context.timezone,
            "slots": [_slot_payload(slot) for slot in await calendar.available_slots()],
        }

    @function_tool()
    async def book_calendar_slot(slot_id: str, request_id: str) -> dict[str, object]:
        """Reserve um horário depois de o usuário escolher e confirmar.

        Args:
            slot_id: Identificador da opção escolhida, devolvido pela consulta.
            request_id: Identificador opaco da solicitação. Preserve o mesmo valor
                em novas tentativas da mesma reserva.

        Confirme a reserva apenas quando a ferramenta devolver accepted.
        Trate pending e provider_timeout como resultados sem confirmação.
        """
        result = {"slot_id": slot_id, "request_id": request_id}
        if not slot_id.strip() or not request_id.strip():
            return {**result, "status": "invalid_request"}
        try:
            booking = await calendar.book(slot_id, request_id)
        except SlotUnavailable:
            return {**result, "status": "slot_unavailable"}
        except ProviderTimeout:
            return {**result, "status": "provider_timeout"}

        if not booking.uid.strip() or booking.slot.id != slot_id:
            return {**result, "status": "invalid_receipt"}
        return {
            **result,
            "status": booking.status.value,
            "booking_uid": booking.uid,
            "slot": _slot_payload(booking.slot),
            "timezone": context.timezone,
        }

    return [list_calendar_slots, book_calendar_slot]
