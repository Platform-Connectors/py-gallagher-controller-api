"""Test FTCAPI Python package."""

import asyncio
import logging
from datetime import datetime

from py_gallagher_controller_api import (
    GallagherFTCAPIClient,
    start_gallagher_ftcapi_subprocess,
)

# from py_gallagher_controller_api.const import FacilityCode
from py_gallagher_controller_api.exceptions import FTCAPIError, NotAvailable

logging.basicConfig(
    level=logging.DEBUG, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

_LOGGER = logging.getLogger(__name__)


class MyClient(GallagherFTCAPIClient):
    """Custom client to handle Gallagher FTC API events."""

    def on_alarm_acknowledged(self, system_id, event_id):
        print(f"Alarm acknowledged: {system_id}, {event_id}")

    async def on_output_trigger(self, system_id, item_id, state, trigger):
        print(f"Output trigger: {system_id}, {item_id}, {state}, {trigger}")

    def on_event_trigger(self, system_id, item_id, trigger):
        print(f"Event trigger: {system_id}, {item_id}, {trigger}")

    def on_display_message(self, system_id, item_id, message_id, clear_display):
        print(f"Display message: {system_id}, {item_id}, {message_id}, {clear_display}")


async def main():
    client = MyClient()
    python32_path = r".venv\python32\python.exe"  # <-- UPDATE THIS PATH
    # loop = asyncio.get_running_loop()
    try:
        # Start the subprocess and set up connections in a thread to avoid blocking
        await start_gallagher_ftcapi_subprocess(
            client,
            python32_path,
            log_level=logging.DEBUG,
        )
    except FTCAPIError as e:
        _LOGGER.error("Failed to start Gallagher FTCAPI subprocess: %s", e)
        return
    # Wait for system to be ready (in real use, poll client state or wait for event)
    await asyncio.sleep(10)
    while True:
        try:
            result = await client.async_log_event(
                system_id="100",  # system_id
                item_id="200",  # item_id
                event_type=2,  # event_type
                event_time=datetime.now(),  # event_time
                # card_number="2",  # card_number
                # facility_code=FacilityCode("A", 49999),  # facility_code
                message="%2 Badged at %1",  # message
            )
            print(result)
            await asyncio.sleep(5)
            continue
        except NotAvailable as e:
            print(f"NotAvailable: {e.system_id}, {e.item_id}")
            await asyncio.sleep(10)
            continue
        except FTCAPIError as e:
            print(f"FTCAPIError: {type(e).__name__} - {e}")
        client.shutdown()
        break


if __name__ == "__main__":
    asyncio.run(main())
