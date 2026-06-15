"""FTCAPI COM Handler."""

import logging
import platform
from multiprocessing.connection import Connection
from typing import TypedDict

import comtypes
from comtypes import COMError, IUnknown
from comtypes.client import CreateObject, GetEvents, PumpEvents
from comtypes.client._events import _AdviseConnection

from .exceptions import FTCAPIError, NotAvailable
from .interfaces import IFTExternalEventInput3, IFTMiddleware2, IFTTrigger2

COM_IDENTIFIER = "CardaxFTEIAPI.CardaxFTEIAPI.1"

_LOGGER = logging.getLogger(__name__)


class FTCAPISystemItem(TypedDict):
    """TypedDict for Gallagher FTCAPI system information."""

    config: str


class FTCAPISystem(TypedDict):
    """TypedDict for Gallagher FTCAPI system information."""

    config: str
    items: dict[str, FTCAPISystemItem]


class _FTCAPIEventSink(comtypes.COMObject):
    """Event sink for Gallagher FTCAPI interfaces."""

    _com_interfaces_ = [IFTMiddleware2, IFTTrigger2]

    def __init__(self, conn: Connection) -> None:
        """
        handler: Either a GallagherFTCAPIClient instance (calls methods directly),
        or a multiprocessing.connection.Connection (sends events through IPC).
        """
        self._conn = conn
        self._external_systems: dict[str, FTCAPISystem] = {}

    def notifyItemRegistered(self, system_id: str, item_id: str, sConfig: str) -> None:
        """Called when an item is registered in the system."""
        if system_id in self._external_systems:
            self._external_systems[system_id]["items"][item_id] = {"config": sConfig}
        log_msg = f"EVENT: Item registered - SystemID: {system_id}, ItemID: {item_id}, Config: {sConfig}"
        self._conn.send(("_update_external_systems", self._external_systems))
        self._conn.send(("on_log", "debug", log_msg))

    def notifyItemDeregistered(self, system_id: str, item_id: str) -> None:
        """Called when an item is deregistered from the system."""
        if system_id in self._external_systems:
            self._external_systems[system_id]["items"].pop(item_id, None)
        log_msg = f"EVENT: Item deregistered - SystemID: {system_id}, ItemID: {item_id}"
        self._conn.send(("_update_external_systems", self._external_systems))
        self._conn.send(("on_log", "debug", log_msg))

    def notifySystemRegistered(
        self, system_id: str, sTypeID: str, sConfig: str
    ) -> None:
        """Called when a system is registered."""
        if system_id not in self._external_systems:
            self._external_systems[system_id] = FTCAPISystem(config=sConfig, items={})
        else:
            self._external_systems[system_id]["config"] = sConfig
        log_msg = f"EVENT: System registered - SystemID: {system_id}, Config: {sConfig}"
        self._conn.send(("_update_external_systems", self._external_systems))
        self._conn.send(("on_log", "debug", log_msg))

    def notifySystemDeregistered(self, system_id: str) -> None:
        """Called when a system is deregistered."""
        self._external_systems.pop(system_id, None)
        log_msg = (
            f"EVENT: IFTMiddleware2.notifySystemDeregistered - SystemID: {system_id}"
        )
        self._conn.send(("_update_external_systems", self._external_systems))
        self._conn.send(("on_log", "debug", log_msg))

    def notifyAlarmAcknowledged(self, system_id: str, event_id: str) -> None:
        """Called when an alarm is acknowledged."""
        self._conn.send(("on_alarm_acknowledged", system_id, event_id))

    def triggerOutput(
        self, system_id: str, item_id: str, state: int, trigger: str
    ) -> None:
        """Called when an output is triggered."""
        log_msg = f"triggerOutput - SystemID: {system_id}, ItemID: {item_id}, State: {state}, Trigger: {trigger}"
        self._conn.send(("on_output_trigger", system_id, item_id, state, trigger))
        self._conn.send(("on_log", "debug", log_msg))

    def triggerEvent(self, system_id: str, item_id: str, trigger: str) -> None:
        """Called when an event is triggered."""
        log_msg = f"triggerEvent - SystemID: {system_id}, ItemID: {item_id}, Trigger: {trigger}"
        self._conn.send(("on_event_trigger", system_id, item_id, trigger))
        self._conn.send(("on_log", "debug", log_msg))


class GallagherFTCAPI:
    """Class for communicating with Gallagher controllers using socket-based IPC."""

    def __init__(self, command_conn: Connection, event_conn: Connection) -> None:
        if platform.architecture()[0] != "32bit":
            raise RuntimeError("GallagherFTCAPI requires a 32-bit Python interpreter.")
        self.event_sink = _FTCAPIEventSink(event_conn)
        self.command_conn = command_conn
        self.event_conn = event_conn
        self._connections: list[_AdviseConnection] = []
        self.ext_evt_interface: IFTExternalEventInput3 | None = None

    @property
    def external_systems(self) -> dict[str, FTCAPISystem]:
        """Read-only property to view registered systems and their items/configs."""
        return self.event_sink._external_systems  # pylint: disable=protected-access

    def _cleanup(self):
        """Disconnects all connection points and releases COM object references."""
        _LOGGER.debug("Cleaning up COM connections and resources...")
        for conn in self._connections:
            conn.disconnect()
        self._connections.clear()
        self.ext_evt_interface = None
        self.command_conn.send(("shut_down", "success", 0))
        _LOGGER.debug("Cleanup complete.")

    def _initialize(self) -> None:
        """Initializes the COM connection points and event handler interfaces."""
        _LOGGER.debug("Initializing Gallagher FTCAPI COM connection...")
        com_object = CreateObject(COM_IDENTIFIER, interface=IUnknown)
        for iface_class in [IFTMiddleware2, IFTTrigger2]:
            connection = GetEvents(com_object, self.event_sink, iface_class)
            self._connections.append(connection)
            _LOGGER.debug("Connected to %s.", iface_class.__name__)
        self.ext_evt_interface = com_object.QueryInterface(IFTExternalEventInput3)
        _LOGGER.debug("All specified event handlers attached. Waiting for events...")

    def run(self) -> None:
        """Main event loop for processing incoming requests."""
        try:
            self._initialize()
        except COMError as e:
            self.event_conn.send(("on_log", "error", f"COM initialization failed: {e}"))
            self._cleanup()
            return
        while True:
            try:
                # Handle incoming commands from 64-bit process
                if self.command_conn.poll(0.1):
                    cmd_id, method, arg_dict = self.command_conn.recv()
                    if method == "shutdown":
                        break
                    try:
                        result = getattr(self, f"_com_{method}")(**arg_dict)
                    except AttributeError:
                        self.command_conn.send(
                            ("on_log", f"Unknown command received: {method}")
                        )
                    except COMError as e:
                        self.command_conn.send((cmd_id, str(e.hresult), e.text))  # pylint: disable=no-member
                    except (FTCAPIError, Exception) as e:  # pylint: disable=broad-except
                        self.command_conn.send((cmd_id, type(e).__name__, str(e)))
                    else:
                        self.command_conn.send((cmd_id, "success", result))
            except (EOFError, OSError):
                _LOGGER.error("Connection closed. Stopping FTCAPI loop.")
                break
            PumpEvents(0.01)
        self._cleanup()

    def _check_system_and_item(self, system_id: str, item_id: str):
        if system_id not in self.external_systems:
            raise NotAvailable(system_id=system_id)
        if item_id not in self.external_systems[system_id]["items"]:
            raise NotAvailable(item_id=item_id, system_id=system_id)

    def _com_log_event(
        self,
        event_type: int,
        event_id: int,
        event_time: float,
        has_restoral: int,
        system_id: str,
        item_id: str,
        message: str,
        details: str,
    ) -> int:
        if self.ext_evt_interface is None:
            raise RuntimeError("IFTExternalEventInput2 interface not initialized.")
        self._check_system_and_item(system_id, item_id)
        return self.ext_evt_interface.logEvent(
            event_type,
            event_id,
            event_time,
            has_restoral,
            system_id,
            item_id,
            message,
            details,
        )

    def _com_log_card_event(
        self,
        event_type: int,
        event_id: int,
        event_time: float,
        credential_type: int,
        card_number: str,
        facility_code: int,
        system_id: str,
        item_id: str,
        message: str,
        details: str,
    ) -> int:
        if self.ext_evt_interface is None:
            raise RuntimeError("IFTExternalEventInput3 interface not initialized.")
        self._check_system_and_item(system_id, item_id)
        return self.ext_evt_interface.logLongCardEvent2(
            event_type,
            event_id,
            event_time,
            0,
            credential_type,
            card_number,
            facility_code,
            system_id,
            item_id,
            message,
            details,
        )

    def _com_notify_restore(self, system_id: str, item_id: str, event_type: int) -> int:
        if self.ext_evt_interface is None:
            raise RuntimeError("IFTExternalEventInput2 interface not initialized.")
        self._check_system_and_item(system_id, item_id)
        return self.ext_evt_interface.notifyRestore(event_type, system_id, item_id)

    def _com_notify_status(
        self,
        system_id: str,
        item_id: str,
        state: int,
        tampered: int,
        offline: int,
        message: str,
    ) -> int:
        if self.ext_evt_interface is None:
            raise RuntimeError("IFTExternalEventInput2 interface not initialized.")
        self._check_system_and_item(system_id, item_id)
        return self.ext_evt_interface.notifyStatus(
            system_id, item_id, state, tampered, offline, message
        )
