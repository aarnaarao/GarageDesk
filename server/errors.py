class AppError(Exception):
    """A rule or lookup failure that becomes a JSON error with a status code."""

    def __init__(self, status: int, message: str, fields: dict | None = None):
        self.status, self.message, self.fields = status, message, fields or {}
