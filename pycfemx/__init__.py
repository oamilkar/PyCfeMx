"""PyCfeMx: Cliente Python para el portal de CFE (Comisión Federal de Electricidad).

Este paquete permite consultar información de servicios de electricidad
del portal Mi Espacio de CFE México.

Ejemplo de uso (async):
    >>> from pycfemx import CFEClient
    >>>
    >>> async with CFEClient() as client:
    ...     await client.login("usuario", "password")
    ...     services = await client.get_services()
    ...     info = await client.get_info()
    ...     print(f"Monto a pagar: {info.amount_due}")

Ejemplo de uso (sync):
    >>> from pycfemx import CFESyncClient
    >>>
    >>> with CFESyncClient() as client:
    ...     client.login("usuario", "password")
    ...     services = client.get_services()
    ...     info = client.get_info()
    ...     print(f"Monto a pagar: {info.amount_due}")
"""

from .client import CFEClient
from .sync_client import CFESyncClient
from .exceptions import (
    CFEAuthError,
    CFEConnectionError,
    CFEError,
    CFEServiceNotFoundError,
    CFESessionExpiredError,
)
from .models import Receipt, Service, ServiceInfo

__version__ = "0.1.0"

__all__ = [
    # Clientes
    "CFEClient",
    "CFESyncClient",
    # Modelos
    "Service",
    "ServiceInfo",
    "Receipt",
    # Excepciones
    "CFEError",
    "CFEAuthError",
    "CFEConnectionError",
    "CFESessionExpiredError",
    "CFEServiceNotFoundError",
    # Versión
    "__version__",
]
