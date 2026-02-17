"""Cliente async para interactuar con el portal de CFE."""

from __future__ import annotations

import re
import ssl
from datetime import date
from typing import Optional, Union

import aiohttp
import certifi
from bs4 import BeautifulSoup

from .constants import (
    ASPNET_EVENT_ARGUMENT,
    ASPNET_EVENT_TARGET,
    ASPNET_EVENT_VALIDATION,
    ASPNET_VIEWSTATE,
    ASPNET_VIEWSTATE_GENERATOR,
    CFE_BASE_URL,
    CFE_HOME_URL,
    CFE_LOGIN_URL,
    DEFAULT_TIMEOUT,
    FORM_FIELD_PASSWORD,
    FORM_FIELD_SERVICES,
    FORM_FIELD_SUBMIT,
    FORM_FIELD_USERNAME,
    SELECTOR_ADDRESS,
    SELECTOR_AMOUNT_DUE,
    SELECTOR_CONSUMPTION_PERIOD,
    SELECTOR_DUE_DATE,
    SELECTOR_LOGIN_ERROR,
    SELECTOR_OWNER_NAME,
    SELECTOR_PAYMENT_STATUS,
    SELECTOR_RECEIPTS_TABLE,
    SELECTOR_SERVICE_NUMBER,
    SELECTOR_SERVICES_DROPDOWN,
    SELECTOR_USER_TYPE,
)
from .exceptions import (
    CFEAuthError,
    CFEConnectionError,
    CFEServiceNotFoundError,
    CFESessionExpiredError,
)
from .models import Receipt, Service, ServiceInfo

# Mapeo de meses en español a número
MONTHS_ES = {
    "ENE": 1, "FEB": 2, "MAR": 3, "ABR": 4,
    "MAY": 5, "JUN": 6, "JUL": 7, "AGO": 8,
    "SEP": 9, "OCT": 10, "NOV": 11, "DIC": 12,
}


def _parse_cfe_date(date_str: str) -> date | None:
    """Parsear fecha en formato 'dd MMM yy' a objeto date.

    Args:
        date_str: Fecha en formato CFE (ej: '22 FEB 26')

    Returns:
        Objeto date o None si no se pudo parsear.
    """
    if not date_str:
        return None

    try:
        parts = date_str.strip().upper().split()
        if len(parts) != 3:
            return None

        day = int(parts[0])
        month = MONTHS_ES.get(parts[1])
        year = int(parts[2])

        if month is None:
            return None

        # Asumir siglo 21 para años de 2 dígitos
        if year < 100:
            year += 2000

        return date(year, month, day)
    except (ValueError, IndexError):
        return None


def _parse_cfe_period(period_str: str) -> tuple[date | None, date | None]:
    """Parsear período en formato 'dd MMM yy al dd MMM yy'.

    Args:
        period_str: Período en formato CFE (ej: '08 DIC 25 al 05 FEB 26')

    Returns:
        Tupla (fecha_inicio, fecha_fin) o (None, None) si no se pudo parsear.
    """
    if not period_str:
        return None, None

    try:
        # Separar por " al " (con espacios)
        parts = period_str.upper().split(" AL ")
        if len(parts) != 2:
            return None, None

        start_date = _parse_cfe_date(parts[0].strip())
        end_date = _parse_cfe_date(parts[1].strip())

        return start_date, end_date
    except (ValueError, IndexError):
        return None, None


class CFEClient:
    """Cliente async para interactuar con el portal de CFE.

    Ejemplo de uso:
        >>> async with CFEClient() as client:
        ...     await client.login("usuario", "password")
        ...     services = await client.get_services()
        ...     info = await client.get_info()  # Servicio actual
        ...     info = await client.get_info("377101100886")  # Servicio específico
    """

    def __init__(
        self,
        timeout: int = DEFAULT_TIMEOUT,
        ssl_context: Union[ssl.SSLContext, bool, None] = None,
    ) -> None:
        """Inicializar el cliente.

        Args:
            timeout: Tiempo máximo de espera para peticiones HTTP (segundos).
            ssl_context: Contexto SSL personalizado. Si es None, usa certifi.
                        Si es False, deshabilita verificación SSL (no recomendado).
        """
        self._timeout = aiohttp.ClientTimeout(total=timeout)
        self._session: Optional[aiohttp.ClientSession] = None
        self._logged_in = False
        self._current_html: Optional[str] = None
        self._current_service: Optional[str] = None

        # Configurar SSL context
        if ssl_context is None:
            # Usar certificados de certifi (Mozilla CA bundle)
            self._ssl_context: Union[ssl.SSLContext, bool] = ssl.create_default_context(
                cafile=certifi.where()
            )
        else:
            self._ssl_context = ssl_context

    async def _ensure_session(self) -> aiohttp.ClientSession:
        """Asegurar que existe una sesión HTTP."""
        if self._session is None or self._session.closed:
            connector = aiohttp.TCPConnector(ssl=self._ssl_context)
            self._session = aiohttp.ClientSession(
                timeout=self._timeout,
                connector=connector,
            )
        return self._session

    def _extract_aspnet_fields(self, html: str) -> dict[str, str]:
        """Extraer campos ocultos de ASP.NET del HTML."""
        soup = BeautifulSoup(html, "html.parser")
        fields = {}

        for field_id in (
            ASPNET_VIEWSTATE,
            ASPNET_VIEWSTATE_GENERATOR,
            ASPNET_EVENT_VALIDATION,
        ):
            element = soup.find("input", {"id": field_id})
            if element:
                fields[field_id] = element.get("value", "")

        return fields

    async def login(self, username: str, password: str) -> None:
        """Iniciar sesión en el portal de CFE.

        Args:
            username: Nombre de usuario de CFE.
            password: Contraseña del usuario.

        Raises:
            CFEAuthError: Si las credenciales son inválidas.
            CFEConnectionError: Si hay error de conexión.
        """
        session = await self._ensure_session()

        try:
            # Paso 1: Obtener página de login para extraer campos ASP.NET
            async with session.get(CFE_LOGIN_URL) as response:
                if response.status != 200:
                    raise CFEConnectionError(
                        f"Error al obtener página de login: {response.status}"
                    )
                html = await response.text()

            aspnet_fields = self._extract_aspnet_fields(html)

            if ASPNET_VIEWSTATE not in aspnet_fields:
                raise CFEConnectionError(
                    "No se pudo obtener __VIEWSTATE del formulario"
                )

            # Paso 2: Preparar datos del formulario
            form_data = {
                **aspnet_fields,
                FORM_FIELD_USERNAME: username,
                FORM_FIELD_PASSWORD: password,
                FORM_FIELD_SUBMIT: "Ingresar",
            }

            # Paso 3: Enviar login (sin seguir redirects)
            async with session.post(
                CFE_LOGIN_URL,
                data=form_data,
                allow_redirects=False,
            ) as response:
                # Verificar redirect (indica login exitoso)
                if response.status in (301, 302, 303, 307, 308):
                    redirect_url = response.headers.get("Location", "")

                    if redirect_url and not redirect_url.startswith("http"):
                        redirect_url = f"{CFE_BASE_URL}{redirect_url}"

                    # Navegar a la página principal
                    async with session.get(redirect_url) as redirect_response:
                        if redirect_response.status != 200:
                            raise CFEConnectionError(
                                f"Error al acceder a página principal: {redirect_response.status}"
                            )
                        self._current_html = await redirect_response.text()

                    self._logged_in = True
                    return

                # Sin redirect, verificar error en la página
                html = await response.text()
                soup = BeautifulSoup(html, "html.parser")
                error_element = soup.select_one(SELECTOR_LOGIN_ERROR)

                if error_element and error_element.text.strip():
                    raise CFEAuthError(error_element.text.strip())

                raise CFEAuthError("Credenciales inválidas")

        except aiohttp.ClientError as err:
            raise CFEConnectionError(f"Error de conexión: {err}") from err

    def _ensure_logged_in(self) -> None:
        """Verificar que hay una sesión activa."""
        if not self._logged_in:
            raise CFESessionExpiredError(
                "No hay sesión activa. Debe llamar a login() primero."
            )

    async def _refresh_page(self) -> str:
        """Refrescar la página actual y devolver el HTML."""
        self._ensure_logged_in()
        session = await self._ensure_session()

        try:
            async with session.get(CFE_HOME_URL) as response:
                # Verificar si la sesión expiró
                if "Login" in str(response.url):
                    self._logged_in = False
                    raise CFESessionExpiredError("Sesión expirada")

                if response.status != 200:
                    raise CFEConnectionError(
                        f"Error al refrescar página: {response.status}"
                    )

                self._current_html = await response.text()
                return self._current_html

        except aiohttp.ClientError as err:
            raise CFEConnectionError(f"Error de conexión: {err}") from err

    async def get_services(self) -> list[Service]:
        """Obtener la lista de servicios disponibles.

        Returns:
            Lista de servicios asociados a la cuenta.

        Raises:
            CFESessionExpiredError: Si no hay sesión activa o expiró.
            CFEConnectionError: Si hay error de conexión.
        """
        self._ensure_logged_in()

        html = self._current_html or await self._refresh_page()
        soup = BeautifulSoup(html, "html.parser")

        services: list[Service] = []
        dropdown = soup.select_one(SELECTOR_SERVICES_DROPDOWN)

        if dropdown:
            for option in dropdown.find_all("option"):
                value = option.get("value", "")
                text = option.get_text(strip=True)

                # El texto tiene formato "ALIAS - NUMERO"
                if " - " in text:
                    alias, service_number = text.rsplit(" - ", 1)
                else:
                    alias = text
                    service_number = value

                services.append(
                    Service(
                        service_number=service_number.strip(),
                        alias=alias.strip(),
                    )
                )

        return services

    async def _select_service(self, service_number: str) -> str:
        """Seleccionar un servicio y devolver el HTML actualizado."""
        self._ensure_logged_in()
        session = await self._ensure_session()

        html = self._current_html or await self._refresh_page()
        aspnet_fields = self._extract_aspnet_fields(html)

        # Preparar datos para cambiar servicio (postback de ASP.NET)
        form_data = {
            **aspnet_fields,
            ASPNET_EVENT_TARGET: FORM_FIELD_SERVICES,
            ASPNET_EVENT_ARGUMENT: "",
            FORM_FIELD_SERVICES: service_number,
        }

        try:
            async with session.post(CFE_HOME_URL, data=form_data) as response:
                if "Login" in str(response.url):
                    self._logged_in = False
                    raise CFESessionExpiredError("Sesión expirada")

                if response.status != 200:
                    raise CFEConnectionError(
                        f"Error al seleccionar servicio: {response.status}"
                    )

                self._current_html = await response.text()
                self._current_service = service_number
                return self._current_html

        except aiohttp.ClientError as err:
            raise CFEConnectionError(f"Error de conexión: {err}") from err

    def _parse_service_info(self, html: str) -> ServiceInfo:
        """Parsear la información del servicio desde el HTML."""
        soup = BeautifulSoup(html, "html.parser")

        # Extraer nombre del titular
        owner_name = ""
        owner_element = soup.select_one(SELECTOR_OWNER_NAME)
        if owner_element:
            # El h3 contiene el nombre y debajo la dirección
            full_text = owner_element.get_text(strip=True)
            # El nombre está antes del span de dirección
            address_el = soup.select_one(SELECTOR_ADDRESS)
            if address_el:
                addr_text = address_el.get_text(strip=True)
                name_parts = full_text.split(addr_text)
                owner_name = name_parts[0].strip() if name_parts else full_text
            else:
                owner_name = full_text

        # Extraer dirección
        address = ""
        address_element = soup.select_one(SELECTOR_ADDRESS)
        if address_element:
            address = address_element.get_text(strip=True)

        # Extraer tipo de usuario
        user_type = None
        user_type_element = soup.select_one(SELECTOR_USER_TYPE)
        if user_type_element:
            user_type = user_type_element.get_text(strip=True)

        # Extraer monto a pagar
        amount_due = ""
        amount_element = soup.select_one(SELECTOR_AMOUNT_DUE)
        if amount_element:
            amount_due = amount_element.get_text(strip=True)

        # Extraer período de consumo
        consumption_period = ""
        period_element = soup.select_one(SELECTOR_CONSUMPTION_PERIOD)
        if period_element:
            consumption_period = period_element.get_text(strip=True)

        # Extraer número de servicio
        service_number = ""
        service_element = soup.select_one(SELECTOR_SERVICE_NUMBER)
        if service_element:
            service_number = service_element.get_text(strip=True)
            # Limpiar espacios extra (ej: "377 101 100 886" -> "377101100886")
            service_number = service_number.replace(" ", "")

        # Extraer fecha límite
        due_date = ""
        due_date_element = soup.select_one(SELECTOR_DUE_DATE)
        if due_date_element:
            due_date = due_date_element.get_text(strip=True)

        # Extraer estado del recibo
        payment_status = ""
        status_element = soup.select_one(SELECTOR_PAYMENT_STATUS)
        if status_element:
            payment_status = status_element.get_text(strip=True)

        # Extraer recibos históricos
        receipts: list[Receipt] = []
        receipts_table = soup.select_one(SELECTOR_RECEIPTS_TABLE)
        if receipts_table:
            for row in receipts_table.find_all("tr")[1:]:  # Saltar header
                period_element = row.select_one(".AnioMes")
                if period_element:
                    period_text = period_element.get_text(strip=True)
                    # Normalizar espacios múltiples
                    period_text = re.sub(r"\s+", " ", period_text)

                    # Verificar disponibilidad de PDF y XML
                    pdf_link = row.select_one("a[title*='Pdf']")
                    xml_link = row.select_one("a[title*='Xml']")

                    receipts.append(
                        Receipt(
                            period=period_text,
                            pdf_available=pdf_link is not None,
                            xml_available=xml_link is not None,
                        )
                    )

        # Parsear fechas
        due_date_parsed = _parse_cfe_date(due_date)
        consumption_start, consumption_end = _parse_cfe_period(consumption_period)

        return ServiceInfo(
            service_number=service_number,
            owner_name=owner_name,
            address=address,
            amount_due=amount_due,
            consumption_period_text=consumption_period,
            due_date_text=due_date,
            payment_status=payment_status,
            receipts=receipts,
            user_type=user_type,
            due_date=due_date_parsed,
            consumption_start=consumption_start,
            consumption_end=consumption_end,
        )

    async def get_info(self, service_number: Optional[str] = None) -> ServiceInfo:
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
        self._ensure_logged_in()

        # Si se especificó un servicio, verificar que existe y seleccionarlo
        if service_number:
            services = await self.get_services()
            service_numbers = [s.service_number for s in services]

            if service_number not in service_numbers:
                raise CFEServiceNotFoundError(
                    f"Servicio '{service_number}' no encontrado. "
                    f"Servicios disponibles: {service_numbers}"
                )

            # Solo cambiar si es diferente al actual
            if service_number != self._current_service:
                html = await self._select_service(service_number)
            else:
                html = self._current_html or await self._refresh_page()
        else:
            html = self._current_html or await self._refresh_page()

        return self._parse_service_info(html)

    async def fetch_data_with_retry(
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
        for attempt in range(max_retries + 1):
            try:
                if not self._logged_in:
                    await self.login(username, password)
                return await self.get_info(service_number)
            except CFESessionExpiredError:
                if attempt < max_retries:
                    self._logged_in = False
                else:
                    raise

        raise CFEConnectionError("Error inesperado en fetch_data_with_retry")

    async def close(self) -> None:
        """Cerrar la sesión."""
        if self._session and not self._session.closed:
            await self._session.close()
        self._session = None
        self._logged_in = False
        self._current_html = None
        self._current_service = None

    async def __aenter__(self) -> "CFEClient":
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit."""
        await self.close()
