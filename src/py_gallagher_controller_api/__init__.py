"""Gallagher controller FTCAPI Python package."""

import asyncio
import logging
import multiprocessing
import multiprocessing.connection
import os
import secrets

from .client import GallagherFTCAPIClient
from .exceptions import FTCAPIError


async def start_gallagher_ftcapi_subprocess(
    client: GallagherFTCAPIClient,
    python32_path: str,
    port: int = 6000,
    log_level: int = logging.WARNING,
) -> None:
    """Starts the GallagherFTCAPI in a 32-bit Python subprocess using a socket-based connection."""
    secret = secrets.token_hex(16)
    authkey = secret.encode("utf-8")
    if not os.path.exists(python32_path):
        raise FileNotFoundError(
            f"32-bit Python executable not found at {python32_path}"
        )
    # Start two Listeners: one for commands, one for events
    listener_cmd = multiprocessing.connection.Listener(
        ("localhost", port), authkey=authkey
    )
    listener_evt = multiprocessing.connection.Listener(
        ("localhost", port + 1), authkey=authkey
    )

    # Start the 32-bit Python process, passing only the base port
    try:
        await asyncio.create_subprocess_exec(
            python32_path,
            "-m",
            "py_gallagher_controller_api",
            "--port",
            str(port),
            "--authkey",
            authkey.hex(),
            "--loglevel",
            str(log_level),
        )
    except Exception as e:
        # listener_cmd.close()
        # listener_evt.close()
        raise FTCAPIError(str(e)) from e
    else:
        # Wait for the 32-bit process to connect to both listeners
        client.command_conn = listener_cmd.accept()
        client.event_conn = listener_evt.accept()
        asyncio.create_task(client.listen())
    finally:
        # Close listeners after accepting connections
        listener_cmd.close()
        listener_evt.close()


__all__ = ["GallagherFTCAPIClient", "start_gallagher_ftcapi_subprocess"]
