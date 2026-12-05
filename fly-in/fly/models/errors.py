"""Error types for the Fly-in project."""


class NoRouteError(Exception):
    """Raised when the start hub cannot reach the end hub."""

    def __init__(self, start: str, end: str | None = None) -> None:
        """Build the message from two hub names or a ready message.

        Args:
            start: Start hub name, or a full pre-formatted message.
            end: End hub name when building a standard message.
        """
        if end is None:
            super().__init__(start)
            return
        super().__init__(f"No valid route from {start} to {end}")
