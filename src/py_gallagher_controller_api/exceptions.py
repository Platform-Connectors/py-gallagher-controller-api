"""Exceptions raised by the FTCAPI Python package."""


class FTCAPIError(Exception):
    """Base exception for FTCAPI errors."""


class NotAvailable(FTCAPIError):
    """Raised when the FTCAPI is not available or not running."""

    def __init__(self, system_id=None, item_id=None):
        self.system_id = system_id
        self.item_id = item_id
        super().__init__(f"Not available: system_id={system_id}, item_id={item_id}")


class OutOfMemoryError(FTCAPIError):
    """Raised when out of memory."""


class UnexpectedError(FTCAPIError):
    """Raised for unexpected COM errors."""


class InvalidArgError(FTCAPIError):
    """Raised for invalid argument COM errors."""


class PendingError(FTCAPIError):
    """Raised for pending COM errors."""


class LicenseError(FTCAPIError):
    """Raised for license COM errors."""


class NetworkError(FTCAPIError):
    """Raised for network COM errors."""


ERROR_CODE_MAP: dict[str, type[FTCAPIError]] = {
    "-2147483646": OutOfMemoryError,
    "-2147418113": UnexpectedError,
    "-2147024809": InvalidArgError,
    "-2147483638": PendingError,
    "-1053949951": LicenseError,
    "-1053949950": NetworkError,
    "NotAvailable": NotAvailable,
}
