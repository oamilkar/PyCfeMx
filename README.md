# PyCfeMx

Cliente async Python para el portal de CFE (Comisión Federal de Electricidad) México.

Permite consultar información de servicios de electricidad desde el portal "Mi Espacio" de CFE.

## Instalación

```bash
pip install pycfemx
```

## Uso

### Uso básico

```python
import asyncio
from pycfemx import CFEClient

async def main():
    # Crear cliente e iniciar sesión
    client = CFEClient()
    await client.login("tu_usuario", "tu_password")

    # Obtener lista de servicios
    services = await client.get_services()
    for service in services:
        print(f"{service.alias}: {service.service_number}")

    # Obtener información del servicio actual
    info = await client.get_info()
    print(f"Titular: {info.owner_name}")
    print(f"Dirección: {info.address}")
    print(f"Monto a pagar: {info.amount_due}")
    print(f"Fecha límite: {info.due_date}")
    print(f"Estado: {info.payment_status}")

    # Cerrar sesión
    await client.close()

asyncio.run(main())
```

### Uso con async context manager

```python
import asyncio
from pycfemx import CFEClient

async def main():
    async with CFEClient() as client:
        await client.login("tu_usuario", "tu_password")

        # Obtener información de un servicio específico
        info = await client.get_info("377101100886")
        print(f"Monto: {info.amount_due}")

asyncio.run(main())
```

### Múltiples servicios

Un usuario de CFE puede tener varios servicios (domicilios) asociados a su cuenta:

```python
import asyncio
from pycfemx import CFEClient

async def main():
    async with CFEClient() as client:
        await client.login("tu_usuario", "tu_password")

        # Listar todos los servicios
        services = await client.get_services()

        # Obtener información de cada servicio
        for service in services:
            info = await client.get_info(service.service_number)
            print(f"\n{service.alias}:")
            print(f"  Monto: {info.amount_due}")
            print(f"  Vence: {info.due_date}")
            print(f"  Estado: {info.payment_status}")

asyncio.run(main())
```

### Historial de recibos

```python
import asyncio
from pycfemx import CFEClient

async def main():
    async with CFEClient() as client:
        await client.login("tu_usuario", "tu_password")

        info = await client.get_info()

        print("Últimos recibos:")
        for receipt in info.receipts:
            pdf = "PDF" if receipt.pdf_available else ""
            xml = "XML" if receipt.xml_available else ""
            print(f"  {receipt.period}: {pdf} {xml}")

asyncio.run(main())
```

## API

### CFEClient

#### Métodos (todos async)

| Método | Descripción |
|--------|-------------|
| `await login(username, password)` | Inicia sesión en el portal de CFE |
| `await get_services()` | Devuelve la lista de servicios disponibles |
| `await get_info(service_number=None)` | Devuelve información del servicio especificado (o el actual) |
| `await close()` | Cierra la sesión |

### Modelos

#### Service

| Atributo | Tipo | Descripción |
|----------|------|-------------|
| `service_number` | `str` | Número de servicio (12 dígitos) |
| `alias` | `str` | Nombre corto del servicio |
| `display_name` | `str` | Nombre completo (alias - número) |

#### ServiceInfo

| Atributo | Tipo | Descripción |
|----------|------|-------------|
| `service_number` | `str` | Número de servicio |
| `owner_name` | `str` | Nombre del titular |
| `address` | `str` | Dirección del servicio |
| `amount_due` | `str` | Monto a pagar (ej: "$65") |
| `consumption_period` | `str` | Período de consumo |
| `due_date` | `str` | Fecha límite de pago |
| `payment_status` | `str` | Estado: VIGENTE, PAGADO o VENCIDO |
| `receipts` | `list[Receipt]` | Historial de recibos |
| `user_type` | `str \| None` | Tipo de usuario (ej: "CFECONTIGO") |

#### Receipt

| Atributo | Tipo | Descripción |
|----------|------|-------------|
| `period` | `str` | Período del recibo (ej: "FEB 2026") |
| `pdf_available` | `bool` | Si el PDF está disponible |
| `xml_available` | `bool` | Si el XML (CFDI) está disponible |

### Excepciones

| Excepción | Descripción |
|-----------|-------------|
| `CFEError` | Excepción base |
| `CFEAuthError` | Error de autenticación |
| `CFEConnectionError` | Error de conexión |
| `CFESessionExpiredError` | Sesión expirada |
| `CFEServiceNotFoundError` | Servicio no encontrado |

## Requisitos

- Python 3.10+
- aiohttp
- beautifulsoup4

## Licencia

MIT
