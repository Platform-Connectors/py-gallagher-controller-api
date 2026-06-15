"""Constants for FTCAPI Python package."""

from enum import Enum


class CredentialType(Enum):
    """Enumeration for credential types."""

    DECIMAL = 1
    TEXT = 2
    MOBILE = 3


class FacilityCode:
    """Enumeration for region codes used in Gallagher FTCAPI."""

    A = 0x0
    B = 0x1
    C = 0x2
    D = 0x3
    E = 0x4
    F = 0x5
    G = 0x6
    H = 0x7
    I_ = 0x8  # 'I' renamed to 'I_' to avoid ambiguity
    J = 0x9
    K = 0xA
    L = 0xB
    M = 0xC
    N = 0xD
    O_ = 0xE  # 'O' renamed to 'O_' to avoid ambiguity
    P = 0xF

    def __init__(self, region_code_letter: str, facility_code_num: int) -> None:
        """Initialize the RegionCode class."""
        self._region_code = self._get_region_code_int(region_code_letter)
        if not 1 <= facility_code_num <= 50000:
            raise ValueError("Facility code must be in the range 1 to 50000.")
        self._facility_code = facility_code_num

    @property
    def value(self) -> int:
        """
        Encode facility code and region code letter into a single integer as per lFacilityCode rules.
        LOWORD: facility code (1-50000)
        HIWORD: region code (A–P) minus 'A', i.e., 0x0–0xF
        """
        return (self._region_code << 16) | (self._facility_code & 0xFFFF)

    def _get_region_code_int(self, letter: str) -> int:
        """Return the integer value for a region code letter (A–P)."""
        letter = letter.upper()
        if letter == "I":
            return self.I_
        if letter == "O":
            return self.O_
        try:
            value = getattr(self, letter)
        except AttributeError as err:
            raise ValueError(f"Invalid region code letter: {letter}") from err
        return value
