"""Error terstruktur sesuai schema `Error` di educast-openapi.yaml
(`{code, message, details?}`), dilempar sebagai exception dan diubah jadi
response JSON oleh exception_handler di app/main.py."""


class ApiError(Exception):
    def __init__(self, status_code: int, code: str, message: str, details: dict | None = None):
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details
        super().__init__(message)


def unauthorized() -> ApiError:
    return ApiError(401, "unauthorized", "Silakan masuk terlebih dahulu.")


def forbidden() -> ApiError:
    return ApiError(403, "forbidden", "Peran Anda tidak dapat membuka halaman ini.")


def not_found(message: str = "Data tidak ditemukan.") -> ApiError:
    return ApiError(404, "not_found", message)


def validation_error(message: str, details: dict | None = None) -> ApiError:
    return ApiError(422, "validation_error", message, details)
