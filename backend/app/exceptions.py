"""Domain exceptions mapped to HTTP responses in app.main."""


class NotFoundError(Exception):
    """Requested resource does not exist."""


class ConflictStateError(Exception):
    """The conversation is not in a state that allows this action."""


class UpstreamError(Exception):
    """Gemini / Supabase call failed."""
