#!/bin/bash
# Habilitar exportación automática de variables
set -a

# Cargar archivos de entorno solo si existen, y advertir si alguno falta
for file in .env .secrets; do
  if [ -f "$file" ]; then
    source "$file"
  else
    echo "Advertencia: El archivo $file no se encontró."
  fi
done

# Deshabilitar exportación automática de variables
set +a

# Activar el entorno virtual
if [ -f "${WORKON_HOME}/${APP_NAME}/bin/activate" ]; then
  source "${WORKON_HOME}/${APP_NAME}/bin/activate"
else
  echo "Error: No se pudo encontrar el entorno virtual en ${WORKON_HOME}/${APP_NAME}/bin/activate"
  exit 1
fi