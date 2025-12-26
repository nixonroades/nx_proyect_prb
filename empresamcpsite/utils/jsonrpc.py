"""
Procesamiento de protocolo JSON-RPC 2.0
"""
import logging
from utils.mcp_handlers import handle_initialize, handle_tools_list, handle_tools_call

logger = logging.getLogger('mcp-server')


def create_response(request_id, result=None, error=None):
    """
    Crea una respuesta JSON-RPC 2.0

    Args:
        request_id: ID de la petición
        result: Resultado exitoso (opcional)
        error: Error (opcional)

    Returns:
        dict: Respuesta en formato JSON-RPC 2.0
    """
    response = {
        'jsonrpc': '2.0',
        'id': request_id
    }

    if error:
        response['error'] = error
    else:
        response['result'] = result

    return response


def process_request(request_data):
    """
    Procesa una petición JSON-RPC 2.0

    Args:
        request_data (dict): Petición parseada desde JSON

    Returns:
        dict: Respuesta JSON-RPC 2.0
    """
    try:
        # Validar estructura básica
        if not isinstance(request_data, dict):
            return create_response(
                None,
                error={
                    'code': -32600,
                    'message': 'Invalid Request: debe ser un objeto JSON'
                }
            )

        # Validar versión JSON-RPC
        if request_data.get('jsonrpc') != '2.0':
            return create_response(
                request_data.get('id'),
                error={
                    'code': -32600,
                    'message': 'Invalid Request: jsonrpc debe ser "2.0"'
                }
            )

        # Validar método
        method = request_data.get('method')
        if not method:
            return create_response(
                request_data.get('id'),
                error={
                    'code': -32600,
                    'message': 'Invalid Request: falta el campo "method"'
                }
            )

        request_id = request_data.get('id')
        params = request_data.get('params', {})

        logger.debug(f"Procesando método: {method}")

        # Enrutar según el método
        if method == 'initialize':
            result = handle_initialize(request_id, params)
            return create_response(request_id, result=result)

        elif method == 'tools/list':
            result = handle_tools_list(request_id, params)
            return create_response(request_id, result=result)

        elif method == 'tools/call':
            result = handle_tools_call(request_id, params)
            return create_response(request_id, result=result)

        else:
            return create_response(
                request_id,
                error={
                    'code': -32601,
                    'message': f'Method not found: {method}'
                }
            )

    except Exception as e:
        logger.error(f"Error procesando request: {e}", exc_info=True)
        return create_response(
            request_data.get('id') if isinstance(request_data, dict) else None,
            error={
                'code': -32603,
                'message': f'Internal error: {str(e)}'
            }
        )
