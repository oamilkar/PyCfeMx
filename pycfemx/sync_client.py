"""Cliente síncrono para interactuar con el portal de CFE."""

from __future__ import annotations

import asyncio
import ssl
from typing import Optional, Union

from .client import CFEClient
from .constants import DEFAULT_TIMEOUT
from .models import Service, ServiceInfo


class CFESyncClient:
    """Cliente síncrono para interactuar con el portal de CFE.

    Wrapper síncrono sobre CFEClient que maneja internamente
    un event loop dedicado.

    Ejemplo de uso:
        >>> with CFESyncClient() as client:
        ...     client.login("usuario", "password")
        ...     services = client.get_services()
        ...     info = client.get_info()
        ...     print(f"Monto a pagar: {info.amount_due}")
    """

    def __init__(
        self,
        timeout: int = DEFAULT_TIMEOUT,
        ssl_context: Union[ssl.SSLContext, bool, None] = None,
    ) -> None:
        """Inicializar el cliente síncrono.

        Args:
            timeout: Tiempo máximo de espera para peticiones HTTP (segundos).
            ssl_context: Contexto SSL personalizado. Si es None, usa certifi.
                        Si es False, deshabilita verificación SSL (no recomendado).
        """
        self._loop = asyncio.new_event_loop()
        self._client = CFEClient(timeout=timeout, ssl_context=ssl_context)

    def _run(self, coro):
        """Ejecutar una corrutina en el event loop dedicado."""
        return self._loop.run_until_complete(coro)

    def login(self, username: str, password: str) -> None:
        """Iniciar sesión en el portal de CFE.

        Args:
            username: Nombre de usuario de CFE.
            password: Contraseña del usuario.

        Raises:
            CFEAuthError: Si las credenciales son inválidas.
            CFEConnectionError: Si hay error de conexión.
        """
        self._run(self._client.login(username, password))

    def get_services(self) -> list[Service]:
        """Obtener la lista de servicios disponibles.

        Returns:
            Lista de servicios asociados a la cuenta.

        Raises:
            CFESessionExpiredError: Si no hay sesión activa o expiró.
            CFEConnectionError: Si hay error de conexión.
        """
        return self._run(self._client.get_services())

    def get_info(self, service_number: Optional[str] = None) -> ServiceInfo:
        """Obtener información de un servicio.

        Args:
            service_number: Número del servicio. Si no se especifica,
                se usa el servicio actualmente seleccionado.

        Returns:
            Información completa del servicio.

        Raises:
            CFESessionExpiredError: Si no hay sesión activa o expiró.
            CFEConnectionError: Si hay error de conexión.
            CFEServiceNotFoundError: Si el servicio no existe.
        """
        return self._run(self._client.get_info(service_number))

    def fetch_data_with_retry(
        self,
        username: str,
        password: str,
        service_number: Optional[str] = None,
        max_retries: int = 1,
    ) -> ServiceInfo:
        """Obtener datos con reintento automático en caso de sesión expirada.

        Args:
            username: Usuario para re-login si es necesario.
            password: Contraseña para re-login si es necesario.
            service_number: Número del servicio (opcional).
            max_retries: Número máximo de reintentos.

        Returns:
            Información del servicio.
        """
        return self._run(
            self._client.fetch_data_with_retry(
                username, password, service_number, max_retries
            )
        )

    def close(self) -> None:
        """Cerrar la sesión y liberar recursos."""
        self._run(self._client.close())
        self._loop.close()

    def __enter__(self) -> CFESyncClient:
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit."""
        self.close()
