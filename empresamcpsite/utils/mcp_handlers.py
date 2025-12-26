import logging
from EMPRESAmcpsite.settings.base import SERVER_INFO
from utils.tool_registry import get_tools
from utils.handlers import execute_generic_select

logger = logging.getLogger('mcp-server')


def handle_initialize(request_id, params):
    """
    Maneja el método 'initialize' del protocolo MCP
    Es el handshake inicial entre cliente y servidor

    Args:
        request_id: ID de la petición JSON-RPC
        params (dict): Parámetros del cliente

    Returns:
        dict: Respuesta con capabilities del servidor
    """
    logger.info("Initialize request recibido")
    logger.debug(f"Client info: {params.get('clientInfo', {})}")

    result = {
        'protocolVersion': SERVER_INFO['protocolo_version'],
        'capabilities': {
            'tools': {}
        },
        'serverInfo': SERVER_INFO
    }

    return result


def handle_tools_list(request_id, params):
    """
    Maneja el método 'tools/list' del protocolo MCP
    Devuelve la lista de herramientas disponibles

    Args:
        request_id: ID de la petición JSON-RPC
        params (dict): Parámetros (vacío para este método)

    Returns:
        dict: Lista de herramientas con sus schemas
    """
    logger.info("Tools list request recibido")

    tools = get_tools()
    logger.debug(f"Devolviendo {len(tools)} herramientas")

    result = {
        'tools': tools
    }

    return result


TOOL_MODULES = {
    'get_clientes': 'mcp.clientes',
}


def handle_tools_call(request_id, params):
    """
    Maneja el método 'tools/call' del protocolo MCP
    Ejecuta una herramienta usando el handler genérico

    MEJORA: No necesita EXECUTORS hardcodeados
    Usa TOOL_MODULES para mapear tool → módulo automáticamente
    """
    tool_name = params.get('name')
    arguments = params.get('arguments', {})

    logger.info(f"Ejecutando tool: {tool_name}")
    logger.debug(f"Argumentos: {arguments}")

    # Buscar módulo del tool
    module_path = TOOL_MODULES.get(tool_name)

    if module_path:
        # Ejecutar con handler genérico
        result = execute_generic_select(module_path, arguments)
        return result
    else:
        return {
            'content': [{
                'type': 'text',
                'text': f'✖ Tool "{tool_name}" no encontrada'
            }],
            'isError': True
        }
