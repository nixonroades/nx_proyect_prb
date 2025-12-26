
from utils.filter_converter import arguments_to_filter
from utils.result_formatter import format_results_for_claude


def execute_generic_select(module_path, arguments):
    """
    Handler genérico que funciona para CUALQUIER tabla

    Args:
        module_path (str): Ruta del módulo, ej: 'mcp.clientes'
        arguments (dict): Arguments desde MCP

    Returns:
        dict: Respuesta MCP formateada
    """
    try:
        # Importar dinámicamente el módulo
        import importlib
        module = importlib.import_module(f'{module_path}.operations')
        Select = module.Select

        limit = arguments.get('limit', 50)

        select = Select()

        # Convertir arguments → filter (genérico)
        filter_config = arguments_to_filter(arguments, select.filter_desc)
        # Ejecutar
        if filter_config:
            result = select.execute(filter=filter_config)
        else:
            result = select.execute()

        # Formatear resultado (100% automático)
        texto = format_results_for_claude(
            dataset=result['dataset'],
            metadata=result['metadata'],
            filter_desc=select.filter_desc,
            limit=limit
        )

        return {
            'content': [{
                'type': 'text',
                'text': texto
            }]
        }

    except Exception as e:
        return {
            'content': [{
                'type': 'text',
                'text': f"Error: {str(e)}\n\nDetalles: {type(e).__name__}"
            }],
            'isError': True
        }
