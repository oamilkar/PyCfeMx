"""Excepciones personalizadas para CFE-MX."""


class CFEError(Exception):
    """Excepción base para errores de CFE."""


class CFEAuthError(CFEError):
    """Error de autenticación con CFE."""


class CFEConnectionError(CFEError):
    """Error de conexión con el portal de CFE."""


class CFESessionExpiredError(CFEError):
    """La sesión de CFE ha expirado."""


class CFEServiceNotFoundError(CFEError):
    """El servicio solicitado no fue encontrado."""
