# common/exceptions.py
class DomainError(Exception):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status

# Some common codes (expand later when needed)
E_NOT_IMPLEMENTED = "NOT_IMPLEMENTED"
E_NOT_FOUND = "NOT_FOUND"
E_AUTH_REQUIRED = "AUTH_REQUIRED"
E_FORBIDDEN = "FORBIDDEN"
E_VALIDATION = "VALIDATION_ERROR"
E_CONFLICT = "CONFLICT" # e.g. duplicate resource
