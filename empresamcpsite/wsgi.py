"""
Aplicación WSGI para el servidor MCP
Similar a como Django crea su aplicación WSGI
"""
import json
import logging
from utils.jsonrpc import process_request

logger = logging.getLogger('mcp-server')


def application(environ, start_response):
    """
    Aplicación WSGI para Waitress
    Esta es la función que Waitress llama por cada petición HTTP

    Args:
        environ (dict): Diccionario de entorno WSGI
        start_response: Callable para iniciar la respuesta HTTP

    Returns:
        list: Respuesta en bytes
    """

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
    except Exception as e:
        start_response('400 Bad Request', [
            ('Content-Type', 'application/json')
        ])
        error = {
            'jsonrpc': '2.0',
            'id': None,
            'error': {
                'code': -32700,
                'message': f'Error leyendo body: {str(e)}'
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
