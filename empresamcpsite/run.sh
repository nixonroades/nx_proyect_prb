#!/bin/bash

# IMPORTANTE: Los mensajes echo deben ir a stderr (>&2) porque
# Claude Desktop espera SOLO JSON en stdout (el protocolo MCP)

# Cargar configuración del entorno
source ./set_env.sh >&2

# Obtener el directorio donde está este script
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Cambiar al directorio del script
cd "$SCRIPT_DIR" || exit 1

# Mostrar mensaje de inicio (a stderr para no interferir con MCP)
echo "==========================================" >&2
echo "Iniciando Servidor MCP" >&2
echo "==========================================" >&2
echo "Host: ${SERVER_HOST}" >&2
echo "Puerto: ${PORT}" >&2
echo "Threads: ${THREADS}" >&2
echo "Log Level: ${LOG_LEVEL}" >&2
echo "Directorio: ${SCRIPT_DIR}" >&2
echo "==========================================" >&2

# Ejecutar el servidor MCP
# NO usar echo aquí - python debe escribir directamente a stdout
exec python3 "$SCRIPT_DIR/main.py"
