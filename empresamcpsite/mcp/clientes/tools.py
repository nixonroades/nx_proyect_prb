"""
Definición de tools relacionadas con clientes
"""
from utils.tool_registry import register_tool, generate_tool_schema
from .operations import Select

select = Select()

# Ejemplo extra params
extra_params = {
    'limit': {
        'type': 'integer',
        'description': 'Número máximo de resultados a devolver',
        'default': 50,
        'minimum': 1,
        'maximum': 200
    }
}

input_schema = generate_tool_schema(select.filter_desc, extra_params)

register_tool(
    name='get_clientes',
    description='Obtiene la lista de clientes de la base de datos con filtros opcionales.',
    input_schema=input_schema
)
