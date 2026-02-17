"""Constantes para CFE-MX."""

# URLs del portal de CFE
CFE_BASE_URL = "https://app.cfe.mx"
CFE_LOGIN_URL = f"{CFE_BASE_URL}/Aplicaciones/CCFE/MiEspacio/Login.aspx"
CFE_HOME_URL = f"{CFE_BASE_URL}/Aplicaciones/CCFE/MiEspacio/default.aspx"

# Selectores HTML
SELECTOR_SERVICES_DROPDOWN = "#ctl00_MainContent_ddlServicios"
SELECTOR_OWNER_NAME = "#ctl00_MainContent_dvServicioExitoso h3"
SELECTOR_ADDRESS = "#ctl00_MainContent_lblDireccionCliente"
SELECTOR_USER_TYPE = "#ctl00_MainContent_lblTipoUsuario"
SELECTOR_AMOUNT_DUE = "#ctl00_MainContent_lblMonto"
SELECTOR_CONSUMPTION_PERIOD = "#ctl00_MainContent_lblPeriodoConsumo"
SELECTOR_SERVICE_NUMBER = "#ctl00_MainContent_lblNumeroServicio"
SELECTOR_DUE_DATE = "#ctl00_MainContent_lblFechaLimite"
SELECTOR_PAYMENT_STATUS = "#ctl00_MainContent_lblEstadoRecibo"
SELECTOR_RECEIPTS_TABLE = "#ctl00_MainContent_GVHistorial"
SELECTOR_LOGIN_ERROR = "#ctl00_MainContent_lblMensaje"

# Nombres de campos del formulario ASP.NET
FORM_FIELD_USERNAME = "ctl00$MainContent$txtUsuario"
FORM_FIELD_PASSWORD = "ctl00$MainContent$txtPassword"
FORM_FIELD_SUBMIT = "ctl00$MainContent$btnIngresar"
FORM_FIELD_SERVICES = "ctl00$MainContent$ddlServicios"

# Campos ocultos de ASP.NET
ASPNET_VIEWSTATE = "__VIEWSTATE"
ASPNET_VIEWSTATE_GENERATOR = "__VIEWSTATEGENERATOR"
ASPNET_EVENT_VALIDATION = "__EVENTVALIDATION"
ASPNET_EVENT_TARGET = "__EVENTTARGET"
ASPNET_EVENT_ARGUMENT = "__EVENTARGUMENT"

# Timeout por defecto (segundos)
DEFAULT_TIMEOUT = 30
