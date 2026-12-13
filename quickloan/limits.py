"""Small in-process request limits for the single-process Streamlit demo."""


def consume_request(
    timestamps: list[float],
    *,
    now: float,
    limit: int,
    window_seconds: float = 60.0,
) -> tuple[bool, list[float]]:
    """Record a request if the rolling per-session limit has not been reached."""
    recent = [
        timestamp
        for timestamp in timestamps
        if 0 <= now - timestamp < window_seconds
    ]
    if len(recent) >= limit:
        return False, recent
    return True, [*recent, now]
