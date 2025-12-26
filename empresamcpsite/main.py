"""
Servidor MCP con Waitress y Django
"""
import os
import sys
import logging

# Agregar el directorio actual al path (donde está main.py)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

# ========== Configurar Django ==========
# Settings de Django (desarrollo o producción desde variable de entorno)
ENVIRONMENT = os.environ.get('ENVIRONMENT', 'desarrollo')
os.environ.setdefault(
    'DJANGO_SETTINGS_MODULE',
    f'EMPRESAmcpsite.settings.{ENVIRONMENT}'
)

# Inicializar Django
import django
django.setup()
logger_setup = logging.getLogger('mcp-server')
logger_setup.info(f"✓ Django inicializado con settings: EMPRESAmcpsite.settings.{ENVIRONMENT}")
# ========== FIN Configurar Django ==========

# Ahora sí, importar el resto (DESPUÉS de django.setup())
from utils.jsonrpc import process_request

# Configurar logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('mcp-server')


def application(environ, start_response):
    """
    Aplicación WSGI para Waitress
    """
    import json

    # Solo aceptar método POST
    if environ['REQUEST_METHOD'] != 'POST':
        start_response('405 Method Not Allowed', [
            ('Content-Type', 'application/json')
        ])
        error = {
            'jsonrpc': '2.0',
            'id': None,
            'error': {
                'code': -32600,
                'message': 'Invalid Request: solo se acepta método POST'
            }
        }
        return [json.dumps(error).encode('utf-8')]

    # Leer Content-Length
    try:
        content_length = int(environ.get('CONTENT_LENGTH', 0))
    except ValueError:
        content_length = 0

    if content_length == 0:
        start_response('400 Bad Request', [
            ('Content-Type', 'application/json')
        ])
        error = {
            'jsonrpc': '2.0',
            'id': None,
            'error': {
                'code': -32600,
                'message': 'Invalid Request: body vacío'
            }
        }
        return [json.dumps(error).encode('utf-8')]

    # Leer y parsear body
    try:
        request_body = environ['wsgi.input'].read(content_length)
        request_data = json.loads(request_body.decode('utf-8'))
        logger.debug(f"Request recibido: {json.dumps(request_data, ensure_ascii=False)}")
    except json.JSONDecodeError as e:
        start_response('400 Bad Request', [
            ('Content-Type', 'application/json')
        ])
        error = {
            'jsonrpc': '2.0',
            'id': None,
            'error': {
                'code': -32700,
                'message': f'Parse error: {str(e)}'
            }
        }
        return [json.dumps(error).encode('utf-8')]

    # Procesar la petición JSON-RPC
    response_data = process_request(request_data)

    logger.debug(f"Response: {json.dumps(response_data, ensure_ascii=False)}")

    # Enviar respuesta
    start_response('200 OK', [
        ('Content-Type', 'application/json; charset=utf-8'),
        ('Access-Control-Allow-Origin', '*'),
        ('Access-Control-Allow-Methods', 'POST, OPTIONS'),
        ('Access-Control-Allow-Headers', 'Content-Type')
    ])

    return [json.dumps(response_data, ensure_ascii=False).encode('utf-8')]


if __name__ == '__main__':
    # Importar mcp (registra las tools)
    import mcp.clientes.tools

    logger.info("✓ Tools importadas y registradas")
    logger.info("Servidor MCP con Django iniciado")

    # Configuración del servidor
    SERVER_CONFIG = {
        'host': os.getenv('SERVER_HOST', '0.0.0.0'),
        'port': int(os.getenv('PORT', 8080)),
        'threads': int(os.getenv('THREADS', 4)),
    }

    logger.info(f"Iniciando Waitress en {SERVER_CONFIG['host']}:{SERVER_CONFIG['port']}")

    # Iniciar servidor Waitress
    from waitress import serve
    try:
        serve(application, **SERVER_CONFIG)
    except KeyboardInterrupt:
        logger.info("\nServidor detenido por el usuario")
    except Exception as e:
        logger.error(f"Error fatal: {e}", exc_info=True)
        sys.exit(1)