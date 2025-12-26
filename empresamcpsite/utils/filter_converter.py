def arguments_to_filter(arguments, filter_desc):
    """
    Convierte arguments de MCP al formato que espera OraSelect

    Esta función usa el filter_desc para determinar automáticamente
    qué operador usar para cada campo.

    Args:
        arguments (dict): Argumentos desde MCP (formato plano)
            Ejemplo: {'nombre': 'JOEL', 'estado': 1, 'cif': 'B12345678'}

        filter_desc (list): Lista de filtros con metadata (desde operations.py)
            Ejemplo: [
                {'field': 'nombre', 'type': 'string', 'linguistic': True, ...},
                {'field': 'estado', 'type': 'number', ...},
            ]

    Returns:
        dict: Filtro en formato OraSelect o None si no hay filtros
            Ejemplo: {
                'operator': 'and',
                'clauses': [
                    {'field': 'nombre', 'operator': 'icontainswords', 'value': 'JOEL'},
                    {'field': 'estado', 'operator': '=', 'value': 1}
                ]
            }
    """
    clauses = []

    # Crear un diccionario de búsqueda rápida field → metadata
    field_metadata = {f['field']: f for f in filter_desc}

    # Iterar sobre los arguments proporcionados
    for field_name, field_value in arguments.items():
        # Saltar campos especiales que no son filtros
        if field_name in ('limit', 'page', 'page_size'):
            continue

        # Saltar valores None o vacíos
        if field_value is None or field_value == '':
            continue

        # Buscar metadata del campo en filter_desc
        metadata = field_metadata.get(field_name)

        if not metadata:
            # Campo no existe en filter_desc - ignorar silenciosamente
            continue

        # Determinar operador según el tipo y metadata
        operator = _determine_operator(metadata, field_value)

        # Añadir cláusula
        clauses.append({
            'field': field_name,
            'operator': operator,
            'value': field_value
        })

    # Si no hay filtros, devolver None
    if not clauses:
        return None

    # Formato que espera OraSelect
    return {
        'operator': 'and',  # Todos los filtros con AND
        'clauses': clauses
    }


def _determine_operator(metadata, value):
    """
    Determina el operador apropiado según la metadata del campo

    Args:
        metadata (dict): Metadata del campo desde filter_desc
        value: Valor proporcionado

    Returns:            # (o podrías lanzar warning)
        str: Operador para OraSelect
    """
    field_type = metadata['type']

    # Para números y booleanos: igualdad exacta
    if field_type in ('number', 'boolean'):
        return '='

    # Para strings: depende de si es linguistic
    if field_type == 'string':
        # Si es linguistic, búsqueda por palabras (case-insensitive)
        if metadata.get('linguistic', False):
            return 'icontainswords'
        else:
            # Si no es linguistic, igualdad exacta (case-insensitive)
            return 'iexact'

    # Para datetime: igualdad
    if field_type == 'datetime':
        return '='

    # Default: igualdad
    return '='
