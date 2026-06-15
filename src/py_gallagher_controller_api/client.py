"""Gallagher FTCAPI client."""

import asyncio
import logging
import time
import uuid
from datetime import datetime
from multiprocessing.connection import Connection
from typing import final

from .const import CredentialType, FacilityCode
from .exceptions import ERROR_CODE_MAP, FTCAPIError
from .handler import FTCAPISystem

_LOGGER = logging.getLogger(__name__)


def _datetime_to_com_date(dt: datetime) -> float:
    """Convert a Python datetime to a COM DATE (OLE Automation date as float)."""
    # OLE Automation date: days since 1899-12-30, fractional part is time of day
    OLE_TIME_ZERO = datetime(1899, 12, 30)
    delta = dt - OLE_TIME_ZERO
    return delta.days + (delta.seconds + delta.microseconds / 1e6) / 86400.0


class GallagherFTCAPIClient:
    """Client class for user-facing Gallagher FTCAPI operations and event handling."""

    def __init__(self, logger: logging.Logger | None = None):
        self._logger = logger or logging.getLogger(__name__)
        self._external_systems: dict[str, FTCAPISystem] = {}
        self.event_conn: Connection = None  # type: ignore[assignment]
        self.command_conn: Connection = None  # type: ignore[assignment]
        self._shutdown_requested = False

    @property
    def external_systems(self) -> dict[str, FTCAPISystem]:
        """Return the current external systems."""
        return self._external_systems

    def shutdown(self) -> None:
        """Shutdown the Gallagher FTCAPI client."""
        self.command_conn.send(("shut_down", "shutdown", None))
        if self._parse_reply("shut_down"):
            self._shutdown_requested = True
        self.command_conn.close()
        if not self.event_conn.closed:
            self.event_conn.close()

    async def listen(self):
        """Continuously receive events from the 32-bit process using async polling."""
        while not self._shutdown_requested:
            try:
                # Run blocking poll and recv in a thread to avoid blocking the event loop
                if await asyncio.to_thread(self.event_conn.poll, 0.5):
                    event = await asyncio.to_thread(self.event_conn.recv)
                    event_name, *args = event
                    if handler := getattr(self, event_name, None):
                        await handler(*args)
            except AttributeError as e:
                _LOGGER.warning(
                    "Received unknown event '%s' from 32-bit process: %s",
                    event_name if "event_name" in locals() else None,
                    e,
                )
            except (EOFError, OSError):
                break

    def _parse_reply(self, cmd_id: str) -> bool:
        """Parse the reply from the 32-bit process with a 5-second timeout."""
        start_time = time.time()
        timeout = 5.0

        while time.time() - start_time < timeout:
            try:
                if not self.command_conn.poll(0.1):
                    time.sleep(0.5)
                    continue
                cmd_id_received, result, details = self.command_conn.recv()
                if cmd_id_received != cmd_id:
                    _LOGGER.warning(
                        "Mismatched command ID in reply from 32-bit process: expected %s, got %s",
                        cmd_id,
                        cmd_id_received,
                    )
                    continue
                if result == "success":
                    return details == 0
                if error := ERROR_CODE_MAP.get(result):
                    raise error(details)
                if result == "error":
                    raise FTCAPIError(f"Error from 32-bit process: {details}")
                raise FTCAPIError(
                    f"Unexpected result from 32-bit process: {result}, details: {details}"
                )
            except EOFError as err:
                raise FTCAPIError("Connection to 32-bit process lost") from err

        # Timeout occurred
        raise FTCAPIError("Timeout waiting for reply from 32-bit process (5 seconds)")

    async def _update_external_systems(self, ext_sys: dict[str, FTCAPISystem]) -> None:
        """Update the external systems dictionary."""
        self._external_systems = ext_sys

    def _log_event(
        self,
        *,
        system_id: str,
        item_id: str,
        event_type: int,
        event_time: datetime,
        message: str,
        has_restoral: int = 0,
        details: str = "",
        event_id: int = 0,
    ) -> bool:
        """Send a log_event command to the 32-bit process via the socket connection."""
        cmd_id = str(uuid.uuid4())
        self.command_conn.send(
            (
                cmd_id,
                "log_event",
                {
                    "event_type": event_type,
                    "event_id": event_id,
                    "event_time": _datetime_to_com_date(event_time),
                    "has_restoral": has_restoral,
                    "system_id": system_id,
                    "item_id": item_id,
                    "message": message,
                    "details": details,
                },
            )
        )
        return self._parse_reply(cmd_id)

    async def async_log_event(
        self,
        *,
        system_id: str,
        item_id: str,
        event_type: int,
        message: str,
        event_time: datetime = datetime.now(),
        has_restoral: int = 0,
        details: str = "",
        event_id: int = 0,
    ) -> bool:
        """Asynchronously send a log_event command."""
        return await asyncio.to_thread(
            self._log_event,
            system_id=system_id,
            item_id=item_id,
            event_type=event_type,
            event_time=event_time,
            message=message,
            has_restoral=has_restoral,
            details=details,
            event_id=event_id,
        )

    def _log_card_event(
        self,
        *,
        system_id: str,
        item_id: str,
        event_type: int,
        event_time: datetime,
        credential_type: CredentialType,
        card_number: str,
        facility_code: FacilityCode,
        message: str,
        details: str = "",
        event_id: int = 0,
    ) -> bool:
        """Send a log_card_event command to the 32-bit process via the socket connection."""
        cmd_id = str(uuid.uuid4())
        self.command_conn.send(
            (
                cmd_id,
                "log_card_event",
                {
                    "event_type": event_type,
                    "event_id": event_id,
                    "event_time": _datetime_to_com_date(event_time),
                    "credential_type": credential_type.value,
                    "card_number": card_number,
                    "facility_code": facility_code.value,
                    "system_id": system_id,
                    "item_id": item_id,
                    "message": message,
                    "details": details,
                },
            )
        )
        return self._parse_reply(cmd_id)

    @final
    async def async_log_card_event(
        self,
        *,
        system_id: str,
        item_id: str,
        event_type: int,
        credential_type: CredentialType = CredentialType.DECIMAL,
        card_number: str,
        facility_code: FacilityCode,
        message: str,
        event_time: datetime = datetime.now(),
        details: str = "",
        event_id: int = 0,
    ) -> bool:
        """Asynchronously send a log_card_event command."""
        return await asyncio.to_thread(
            self._log_card_event,
            system_id=system_id,
            item_id=item_id,
            event_type=event_type,
            event_time=event_time,
            credential_type=credential_type,
            card_number=card_number,
            facility_code=facility_code,
            message=message,
            details=details,
            event_id=event_id,
        )

    def _notify_restore(self, system_id: str, item_id: str, event_type: int) -> bool:
        """Send a notify_restore command to the 32-bit process via the socket connection."""
        cmd_id = str(uuid.uuid4())
        self.command_conn.send(
            (
                cmd_id,
                "notify_restore",
                {
                    "system_id": system_id,
                    "item_id": item_id,
                    "event_type": event_type,
                },
            )
        )
        return self._parse_reply(cmd_id)

    @final
    async def async_notify_restore(
        self, system_id: str, item_id: str, event_type: int
    ) -> bool:
        """Asynchronously send a notify_restore command."""
        return await asyncio.to_thread(
            self._notify_restore,
            system_id=system_id,
            item_id=item_id,
            event_type=event_type,
        )

    def _notify_status(
        self,
        system_id: str,
        item_id: str,
        state: int,
        tampered: int,
        offline: int,
        message: str,
    ) -> bool:
        """Send a notify_status command to the 32-bit process via the socket connection."""
        cmd_id = str(uuid.uuid4())
        self.command_conn.send(
            (
                cmd_id,
                "notify_status",
                {
                    "system_id": system_id,
                    "item_id": item_id,
                    "state": state,
                    "tampered": tampered,
                    "offline": offline,
                    "message": message,
                },
            )
        )
        return self._parse_reply(cmd_id)

    @final
    async def async_notify_status(
        self,
        *,
        system_id: str,
        item_id: str,
        state: int,
        tampered: int,
        offline: int,
        message: str,
    ) -> bool:
        """Asynchronously send a notify_status command."""
        return await asyncio.to_thread(
            self._notify_status,
            system_id=system_id,
            item_id=item_id,
            state=state,
            tampered=tampered,
            offline=offline,
            message=message,
        )

    @final
    async def on_log(self, level: str, message: str) -> None:
        """Log a message at the specified level."""
        getattr(self._logger, level, self._logger.info)(message)

    # Event handler methods (from FTCAPIEventsHandler)
    async def on_alarm_acknowledged(self, system_id: str, event_id: str) -> None:
        """Override this method to handle alarm acknowledged events."""

    async def on_output_trigger(
        self, system_id: str, item_id: str, state: int, trigger: str
    ) -> None:
        """Override this method to handle output triggers."""

    async def on_event_trigger(
        self, system_id: str, item_id: str, trigger: str
    ) -> None:
        """Override this method to handle event triggers."""

    async def on_display_message(
        self,
        system_id: str,
        item_id: str,
        message_id: int,
        clear_display: bool,
    ) -> None:
        """Override this method to handle display messages."""
