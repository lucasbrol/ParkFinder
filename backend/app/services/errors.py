"""Erros de domínio. As rotas não conhecem detalhes de HTTP nos serviços:
o main.py converte cada erro no status HTTP correspondente."""


class DomainError(Exception):
    status_code = 400

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class NotFoundError(DomainError):
    status_code = 404


class ConflictError(DomainError):
    status_code = 409


class AuthenticationError(DomainError):
    status_code = 401


class ForbiddenError(DomainError):
    status_code = 403


class ConsentRequiredError(DomainError):
    status_code = 422
