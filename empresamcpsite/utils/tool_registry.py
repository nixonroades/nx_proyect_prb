"""
Sistema de registro de herramientas MCP
"""
import logging

logger = logging.getLogger('mcp-server')

# Registro global de herramientas
TOOLS = []


def register_tool(name, description, input_schema):
    """
    Registra una nueva herramienta en el servidor MCP

    Args:
        name (str): Nombre único de la herramienta
        description (str): Descripción de lo que hace
        input_schema (dict): Schema JSON de los parámetros de entrada
    """
    TOOLS.append({
        'name': name,
        'description': description,
        'inputSchema': input_schema
    })
    logger.info(f"Tool registrado: {name}")


def get_tools():
    """
    Obtiene la lista de todas las herramientas registradas

    Returns:
        list: Lista de herramientas
    """
    return TOOLS


def generate_tool_schema(filter_desc, extra_params=None):
    """
    Convierte filter_desc a input_schema para MCP tools

    Args:
        filter_desc (list): Lista de filtros con metadata
        extra_params (dict): Parámetros adicionales como:
        extra_params={
            'limit': {
                'type': 'integer',
                'description': 'Número máximo de resultados',
                'default': 50,
                'minimum': 1,
                'maximum': 200
            }

    Returns:
        dict: Schema en formato JSON Schema para MCP
    """
    properties = {}

    # Convertir cada filtro a una property del schema
    for filter_item in filter_desc:
        field_name = filter_item['field']
        field_type = filter_item['type']
        description = filter_item.get('description', f"Filtro por {field_name}")

        # Mapeo de tipos Oracle a tipos JSON Schema
        type_mapping = {
            'number': 'integer',
            'string': 'string',
            'datetime': 'string',  # ISO 8601 format
            'boolean': 'boolean'
        }

        property_def = {
            'type': type_mapping.get(field_type, 'string'),
            'description': description
        }

        # Añadir enum si existe
        if 'enum' in filter_item:
            property_def['enum'] = filter_item['enum']

        # Añadir formato para datetime
        if field_type == 'datetime':
            property_def['format'] = 'date-time'

        properties[field_name] = property_def

    # Añadir parámetros extra (como limit, page, etc.)
    if extra_params:
        properties.update(extra_params)

    return {
        'type': 'object',
        'properties': properties,
        'additionalProperties': False
    }
