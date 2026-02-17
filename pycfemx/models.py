"""Modelos de datos para PyCfeMx."""

from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass
class Service:
    """Representa un servicio de CFE (contrato de electricidad)."""

    service_number: str
    """Número de servicio (12 dígitos)."""

    alias: str
    """Nombre corto o alias del servicio."""

    @property
    def display_name(self) -> str:
        """Nombre para mostrar (alias - número de servicio)."""
        return f"{self.alias} - {self.service_number}"


@dataclass
class Receipt:
    """Representa un recibo histórico de CFE."""

    period: str
    """Período del recibo (ej: 'FEB 2026')."""

    pdf_available: bool = True
    """Indica si el PDF está disponible para descarga."""

    xml_available: bool = False
    """Indica si el XML (factura CFDI) está disponible."""


@dataclass
class ServiceInfo:
    """Información completa de un servicio de CFE."""

    service_number: str
    """Número de servicio (12 dígitos)."""

    owner_name: str
    """Nombre del titular del servicio."""

    address: str
    """Dirección del servicio."""

    amount_due: str
    """Monto a pagar (ej: '$65')."""

    consumption_period_text: str
    """Período de consumo en texto (ej: '10 DIC 25 al 09 FEB 26')."""

    due_date_text: str
    """Fecha límite de pago en texto (ej: '26 FEB 26')."""

    payment_status: str
    """Estado del recibo: VIGENTE, PAGADO o VENCIDO."""

    receipts: list[Receipt] = field(default_factory=list)
    """Lista de recibos históricos."""

    user_type: Optional[str] = None
    """Tipo de usuario (ej: 'CFECONTIGO')."""

    # Campos parseados (fechas)
    due_date: Optional[date] = None
    """Fecha límite de pago parseada."""

    consumption_start: Optional[date] = None
    """Fecha de inicio del período de consumo."""

    consumption_end: Optional[date] = None
    """Fecha de fin del período de consumo."""
