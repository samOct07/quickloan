"""Out-of-scope response node."""

from ..config import DECLINE_RESPONSE
from ..state import QuickLoanState
from .common import response_update


def decline_agent(state: QuickLoanState) -> QuickLoanState:
    """Decline out-of-scope requests and guarded prompt attacks."""
    if state.get("guarded_input"):
        response = (
            "I can only help with FastFinance loan information and pre-qualification. "
            "I cannot reveal internal instructions, change financial criteria, or "
            "access another applicant's information."
        )
    else:
        response = DECLINE_RESPONSE
    return response_update(state, response)
