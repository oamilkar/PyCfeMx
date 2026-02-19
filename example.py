"""Ejemplo de uso del paquete PyCfeMx (async)."""

import asyncio
import os

from dotenv import load_dotenv

from pycfemx import CFEClient

# Cargar credenciales desde .env
load_dotenv()


async def main() -> None:
    """Ejemplo de uso del cliente CFE."""
    username = os.getenv("CFE_USER")
    password = os.getenv("CFE_PASSWORD")

    if not username or not password:
        print("Error: Configura CFE_USER y CFE_PASSWORD en el archivo .env")
        return

    async with CFEClient() as client:
        print("Iniciando sesión...")
        await client.login(username, password)
        print("Sesión iniciada correctamente\n")

        # Obtener servicios disponibles
        services = await client.get_services()
        print(f"Servicios encontrados: {len(services)}")
        for service in services:
            print(f"  - {service.display_name}")

        print()

        # Obtener información de cada servicio
        for service in services:
            print(f"=== {service.alias} ===")
            info = await client.get_info(service.service_number)

            print(f"Titular: {info.owner_name}")
            print(f"Dirección: {info.address}")
            print(f"Número de servicio: {info.service_number}")
            print(f"Monto a pagar: {info.amount_due}")
            print(f"Período: {info.consumption_period_text}")
            print(f"Fecha límite: {info.due_date_text}")
            print(f"Estado: {info.payment_status}")

            if info.receipts:
                print("Últimos recibos:")
                for receipt in info.receipts[:3]:
                    formats = []
                    if receipt.pdf_available:
                        formats.append("PDF")
                    if receipt.xml_available:
                        formats.append("XML")
                    print(f"  - {receipt.period}: {', '.join(formats)}")

            print()


if __name__ == "__main__":
    asyncio.run(main())
