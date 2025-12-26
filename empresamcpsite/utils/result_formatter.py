
def format_results_for_claude(dataset, metadata, filter_desc=None, limit=50):
    """
    Formatea resultados de Oracle para Claude de forma 100% automática

    Args:
        dataset (list): Lista de registros desde OraSelect result['dataset']
        metadata (dict): Metadata desde result['metadata'] (YA trae labels de labels.py)
        filter_desc (list): filter_desc desde operations.py (opcional pero recomendado)
        limit (int): Máximo de registros a mostrar

    Returns:
        str: Texto formateado para Claude

    Cómo funciona:
    1. Labels: Usa metadata['columns'][i]['label'] (que viene de labels.py vía base.py)
    2. Campos importantes: Detecta desde filter_desc (campos tipo string)
    3. Campos a excluir: Detecta automáticamente (auditoría, IDs internos)
    4. Formateo: Automático según tipo (estado, booleanos, números, fechas)

    Example:
        >>> result = select.execute(filter=...)
        >>> texto = format_results_for_claude(
        ...     result['dataset'],
        ...     result['metadata'],
        ...     select.filter_desc  # ← Para detectar campos importantes
        ... )
    """
    if not dataset:
        return "No se encontraron resultados con los criterios especificados."

    # Detectar configuración automáticamente
    auto_config = _auto_detect_config(metadata, filter_desc)

    total = len(dataset)
    texto = f"**Se encontraron {total} registro(s)**\n\n"

    # Formatear cada registro
    for i, record in enumerate(dataset[:limit], 1):
        # Título del registro
        titulo = _format_record_title(record, auto_config['title_fields'], i)
        texto += f"**{titulo}**\n"

        # Campos del registro
        for col in metadata['columns']:
            field_name = col['name']

            # Saltar campos excluidos automáticamente
            if _should_exclude_field(field_name, auto_config['exclude_fields']):
                continue

            # Saltar campos ya usados en el título
            if field_name in auto_config['title_fields']:
                continue

            # Obtener valor
            value = record.get(field_name)

            # Saltar valores None o vacíos
            if value is None or value == '':
                continue

            # Formatear valor automáticamente
            formatted_value = _format_value_auto(value, col['type'], field_name)

            # Obtener label (YA VIENE DE labels.py vía metadata)
            label = col.get('label')

            # Si no hay label en labels.py, usar el nombre del campo
            if not label:
                label = field_name.replace('_', ' ').title()

            # Añadir línea
            texto += f"   • {label}: {formatted_value}\n"

        texto += "\n"

    # Indicar si hay más resultados
    if total > limit:
        texto += f"_Mostrando {limit} de {total} resultados._"

    return texto


def _auto_detect_config(metadata, filter_desc):
    """
    Detecta automáticamente la configuración de formateo
    SIN necesidad de configs manuales tipo CLIENTE_FORMAT_CONFIG

    Detecta:
    - Campos para título: De filter_desc (tipo string, no-ID)
    - Campos a excluir: Auditoría, IDs internos

    Returns:
        dict: {
            'title_fields': [...],
            'exclude_fields': [...]
        }
    """
    title_fields = []
    exclude_fields = []

    # 1. DETECTAR CAMPOS PARA TÍTULO
    # Buscar en filter_desc primero (campos filtrables son importantes)
    if filter_desc:
        for field_def in filter_desc:
            field_name = field_def['field']
            field_type = field_def['type']

            # Campos tipo string que no sean IDs
            if field_type == 'string' and not field_name.startswith('id'):
                # Priorizar: nombre, codigo, descripcion
                priority_keywords = ['nombre', 'codigo', 'descripcion']
                if any(keyword in field_name for keyword in priority_keywords):
                    title_fields.append(field_name)
                    if len(title_fields) >= 2:  # Máximo 2 campos en el título
                        break

    # Fallback: Buscar en metadata si no encontramos en filter_desc
    if not title_fields:
        for col in metadata['columns']:
            field_name = col['name']
            if col['type'] == 'string' and not field_name.startswith('id'):
                priority_keywords = ['nombre', 'codigo', 'descripcion']
                if any(keyword in field_name for keyword in priority_keywords):
                    title_fields.append(field_name)
                    if len(title_fields) >= 2:
                        break

    # Último fallback: Primer campo no-ID
    if not title_fields:
        for col in metadata['columns']:
            if not col['name'].startswith('id'):
                title_fields.append(col['name'])
                break

    # 2. DETECTAR CAMPOS A EXCLUIR AUTOMÁTICAMENTE

    # A) Campos de auditoría estándar (siempre excluir)
    audit_fields = [
        'idusuariocre', 'idusuariomod', 'idusuariobaja',
        'fcreacion', 'fmodificacion', 'fbaja',
        'usuariocre', 'usuariomod', 'usuariobaja'
    ]
    exclude_fields.extend(audit_fields)

    # B) IDs internos (excluir si hay suficientes campos descriptivos)
    if len(metadata['columns']) > 5:  # Solo si hay suficientes campos
        for col in metadata['columns']:
            field_name = col['name']
            # Excluir IDs de relaciones internas, pero NO IDs principales
            if field_name.startswith('id') and col['type'] == 'number':
                # Lista de IDs que SÍ son importantes y NO deben excluirse
                important_ids = ['idcliente', 'idsistema', 'idfactura', 'idorden']

                # Si NO es un ID importante, excluirlo
                if not any(important in field_name for important in important_ids):
                    exclude_fields.append(field_name)

    return {
        'title_fields': title_fields,
        'exclude_fields': exclude_fields,
    }


def _should_exclude_field(field_name, exclude_fields):
    """Determina si un campo debe excluirse"""
    return field_name in exclude_fields


def _format_record_title(record, title_fields, index):
    """
    Formatea el título de un registro

    Ejemplo:
        title_fields = ['nombre', 'codigo']
        record = {'nombre': 'Acme Corp', 'codigo': 'CLI001'}
        → "1. Acme Corp - CLI001"
    """
    if not title_fields:
        return f"{index}."

    parts = []
    for field in title_fields[:2]:  # Máximo 2 campos en el título
        value = record.get(field)
        if value:
            parts.append(str(value))

    if parts:
        return f"{index}. {' - '.join(parts)}"
    else:
        return f"{index}."


def _format_value_auto(value, col_type, field_name):
    """
    Formatea un valor automáticamente según su tipo y nombre

    Detecta y formatea automáticamente:
    - Campo 'estado': 0/1 → Inactivo/Activo
    - Booleanos: True/False → No/Sí
    - Números: Formato apropiado
    - Fechas: Ya vienen formateadas desde Oracle

    Args:
        value: Valor a formatear
        col_type: Tipo de columna ('string', 'number', 'boolean', 'datetime')
        field_name: Nombre del campo (para detección de patrones)

    Returns:
        str: Valor formateado
    """
    if value is None:
        return "N/A"

    # PATRÓN AUTOMÁTICO: Campo 'estado'
    if field_name == 'estado' and col_type == 'number':
        return "Activo" if value == 1 else "Inactivo"

    # PATRÓN AUTOMÁTICO: Campos booleanos en nombre
    boolean_keywords = ['activo', 'habilitado', 'enabled', 'visible']
    if any(keyword in field_name for keyword in boolean_keywords) and col_type == 'number':
        return "Sí" if value == 1 else "No"

    # Booleanos explícitos
    if col_type == 'boolean':
        return "Sí" if value else "No"

    # Números
    if col_type == 'number':
        # Si es entero, mostrar sin decimales
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        # Si es float, formatear con 2 decimales
        if isinstance(value, float):
            return f"{value:.2f}"
        return str(value)

    # Fechas (ya vienen formateadas desde Oracle)
    if col_type == 'datetime':
        return str(value)

    # String y otros: convertir a string
    return str(value)
