"""Business errors raised by services and turned into HTTP responses in main.py."""


class AppError(Exception):
    status_code = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotSignedIn(AppError):
    status_code = 401


class NotAllowed(AppError):
    status_code = 403


class NotFound(AppError):
    status_code = 404


class Conflict(AppError):
    """The request is valid, but breaks a rule in the current state."""

    status_code = 409
