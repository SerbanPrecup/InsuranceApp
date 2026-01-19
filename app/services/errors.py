class ServiceError(Exception):
    """Base service error."""


class NotFoundError(ServiceError):
    pass


class ConflictError(ServiceError):
    """Uniqueness conflict: identifier/email/phone, etc."""

    def __init__(self, field: str, message: str = None):
        self.field = field
        super().__init__(message or f"Conflict on field: {field}")


class ValidationError(ServiceError):
    pass
