"""FTCAPI Interfaces."""

from comtypes import (
    BSTR,
    COMMETHOD,
    GUID,
    HRESULT,
    IUnknown,
    c_double,
    c_long,
    c_void_p,
)  # type: ignore[import-untyped]


class IFTMiddleware2(IUnknown):
    """Interface for FT Middleware 2.0."""

    _iid_ = GUID("{ED5CDD41-4393-4B88-BF30-F250905D57C8}")
    _methods_ = [
        COMMETHOD(
            [],
            HRESULT,
            "notifyItemRegistered",
            (["in"], BSTR, "sSystemID"),
            (["in"], BSTR, "sItemID"),
            (["in"], BSTR, "sConfig"),
        ),
        COMMETHOD(
            [],
            HRESULT,
            "notifyItemDeregistered",
            (["in"], BSTR, "sSystemID"),
            (["in"], BSTR, "sItemID"),
        ),
        COMMETHOD(
            [],
            HRESULT,
            "notifySystemRegistered",
            (["in"], BSTR, "sSystemID"),
            (["in"], BSTR, "sTypeID"),
            (["in"], BSTR, "sConfig"),
        ),
        COMMETHOD([], HRESULT, "notifySystemDeregistered", (["in"], BSTR, "sSystemID")),
        COMMETHOD(
            [],
            HRESULT,
            "notifyAlarmAcknowledged",
            (["in"], BSTR, "sSystemID"),
            (["in"], c_long, "lEventID"),
        ),
    ]


class IFTTrigger2(IUnknown):
    """Interface for FT Trigger 2.0."""

    _iid_ = GUID("{C6BDE0BA-B4B1-495E-BE28-0D68A5C9AFFA}")
    _methods_ = [
        COMMETHOD(
            [],
            HRESULT,
            "triggerOutput",
            (["in"], BSTR, "sSystemID"),
            (["in"], BSTR, "sItemID"),
            (["in"], c_long, "lState"),
            (["in"], BSTR, "sTrigger"),
        ),
        COMMETHOD(
            [],
            HRESULT,
            "triggerEvent",
            (["in"], BSTR, "sSystemID"),
            (["in"], BSTR, "sItemID"),
            (["in"], BSTR, "sTrigger"),
        ),
    ]


class IFTExternalEventInput3(IUnknown):
    """Interface for FT External Event Input 3.0 (supersedes Input2)."""

    _iid_ = GUID("{9FFF658F-2736-4CD2-ACDD-8622C969EFD0}")
    _methods_ = [
        COMMETHOD(
            [],
            HRESULT,
            "logEvent",
            (["in"], c_long, "lEventType"),
            (["in"], c_long, "lEventID"),
            (["in"], c_double, "dEventTime"),
            (["in"], c_long, "bHasRestoral"),
            (["in"], BSTR, "sSystemID"),
            (["in"], BSTR, "sItemID"),
            (["in"], BSTR, "sMessage"),
            (["in"], BSTR, "sDetails"),
        ),
        COMMETHOD(
            [],
            HRESULT,
            "logCardEvent",
            (["in"], c_long, "lEventType"),
            (["in"], c_long, "lEventID"),
            (["in"], c_double, "dEventTime"),
            (["in"], c_long, "bHasRestoral"),
            (["in"], c_long, "lCardNumber"),
            (["in"], c_long, "lFacilityCode"),
            (["in"], BSTR, "sSystemID"),
            (["in"], BSTR, "sItemID"),
            (["in"], BSTR, "sMessage"),
            (["in"], BSTR, "sDetails"),
        ),
        COMMETHOD(
            [],
            HRESULT,
            "notifyRestore",
            (["in"], c_long, "lEventType"),
            (["in"], BSTR, "sSystemID"),
            (["in"], BSTR, "sItemID"),
        ),
        COMMETHOD(
            [],
            HRESULT,
            "notifyStatus",
            (["in"], BSTR, "sSystemID"),
            (["in"], BSTR, "sItemID"),
            (["in"], c_long, "lState"),
            (["in"], c_long, "bTampered"),
            (["in"], c_long, "bOffline"),
            (["in"], BSTR, "sMessage"),
        ),
        COMMETHOD(
            [],
            HRESULT,
            "logLongCardEvent",
            (["in"], c_long, "lEventType"),
            (["in"], c_long, "lEventID"),
            (["in"], c_double, "dEventTime"),
            (["in"], c_long, "bHasRestoral"),
            (["in"], c_long, "lCardIDSize"),
            (["in"], c_void_p, "pCardID"),
            (["in"], c_long, "lFacilityCode"),
            (["in"], BSTR, "sSystemID"),
            (["in"], BSTR, "sItemID"),
            (["in"], BSTR, "sMessage"),
            (["in"], BSTR, "sDetails"),
        ),
        COMMETHOD(
            [],
            HRESULT,
            "logLongCardEvent2",
            (["in"], c_long, "lEventType"),
            (["in"], c_long, "lEventID"),
            (["in"], c_double, "dEventTime"),
            (["in"], c_long, "bHasRestoral"),
            (["in"], c_long, "lCardNumberFormatType"),
            (["in"], BSTR, "sCardNumber"),
            (["in"], c_long, "lFacilityCode"),
            (["in"], BSTR, "sSystemID"),
            (["in"], BSTR, "sItemID"),
            (["in"], BSTR, "sMessage"),
            (["in"], BSTR, "sDetails"),
        ),
    ]
