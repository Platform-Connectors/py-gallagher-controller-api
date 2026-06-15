"""Start the Gallagher FTC API worker in a 32-bit Python process."""

import argparse
import logging
import multiprocessing.connection

from .handler import GallagherFTCAPI

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", required=True)
    parser.add_argument("--authkey", required=True)
    parser.add_argument(
        "--loglevel", type=int, default=30, help="Logging level (default: 30, WARNING)"
    )
    args = parser.parse_args()
    port = int(args.port)
    authkey = bytes.fromhex(args.authkey)
    logging.basicConfig(level=args.loglevel)

    # Connect to the Listener started by the 64-bit process
    command_conn = multiprocessing.connection.Client(
        ("localhost", port), authkey=authkey
    )
    event_conn = multiprocessing.connection.Client(
        ("localhost", port + 1), authkey=authkey
    )

    api = GallagherFTCAPI(command_conn, event_conn)
    api.run()
