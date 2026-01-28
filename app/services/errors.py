class ServiceError(Exception):
    """Base service error."""


class NotFoundError(ServiceError):
    def __init__(self, resource: str, resource_id: int):
        self.resource = resource
        self.resource_id = resource_id
        super().__init__(f"{resource} with id {resource_id} not found")


class ConflictError(ServiceError):
    """Uniqueness conflict (e.g. identifier)."""

    def __init__(self, field: str, message: str | None = None):
        self.field = field
        self.message = message or f"Conflict on field: {field}"
        super().__init__(self.message)


class ValidationError(ServiceError):
    def __init__(self, errors: dict | str):
        if isinstance(errors, dict):
            self.errors = errors
            msg = "Validation failed"
        else:
            self.errors = {"message": errors}
            msg = errors
        super().__init__(msg)
