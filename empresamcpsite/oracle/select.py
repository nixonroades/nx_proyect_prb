import logging
import uuid

import pydash
from django.conf import settings
from django.db import connection
from django.db.utils import DatabaseError
from django.utils.dateparse import parse_datetime

from .base import OraStatement
from .exceptions import (
    OraApplicationError,
    OraFilterExpectedError,
    OraFilterNotFoundError,
    OraRecordNotFoundError,
    OraWrapperNotFoundError,
    OraTableDoesNotExistsError,
)

logger = logging.getLogger('movil-api')


class OraSelect(OraStatement):
    """
    Clase para ejecutar sentencias SELECT que devuelven un conjunto de registros.
    Devuelve metadata + lista de registros (un diccionario por registro).

    Propiedades:

    `sql_text`: texto de la sentencia SQL.

    `page_size`: tamaño de página (por defecto = 50).

    `filter_desc`: lista de campos por los que se permite filtrar.

    ```
    filter_desc = [
        {
            'field': '<field_name>',
            'type': 'string | number | boolean | datetime',
            'db_field': '<database_field_name>'
        }
        ...
    ]
    ```

    En `field` se puede indicar una subconsulta y utilizar el tag
    `{__param__}` para indicar en que lugar se debe sustituir el valor del
    parámetro.

    `sorter_desc`: lista de campos por los que se permite ordenar.

    ```
    sorter_desc = [
        {
            'field': '<field_name>',
            'db_field': '<database_field_name>'
        }
        ...
    ]
    ```

    `default_sorter`: ordenación por defecto.

    ```
    default_sorter = [
        {'field': '<field_name', 'asc': <True/False>}
    ]
    ```
    """
    PARAM_TYPE_PARAM = 'param'
    PARAM_TYPE_ARRAY = 'array'

    sql_text = ''
    page_size = settings.ORACLE['PAGE_SIZE']
    filter_desc = None
    sorter_desc = None
    default_sorter = None
    wrapper_desc = [
        {'name': 'count', 'expression': 'count(*)', 'db_field': 'count'}
    ]

    def _wrap_pagination(self, page):
        offset = self.page_size
        from_record = page * offset
        if connection.oracle_version[0] < 12:
            to_record = (page * offset) + offset
            return """
                SELECT table_outer.*
                FROM (
                    SELECT rownum rownum$, table_inner.*
                    FROM (
                    %s
                    ) table_inner
                ) table_outer
                WHERE table_outer.rownum$ > %s
                    AND table_outer.rownum$ <= %s
            """ % (self.sql_text, from_record, to_record, )
        else:
            return """
                %s
                OFFSET %s ROWS FETCH NEXT %s ROWS ONLY
            """ % (self.sql_text, from_record, self.page_size, )

    def _build_metadata(self, cursor, sorter_used):
        metadata = super()._build_metadata(cursor)
        metadata['page_size'] = self.page_size
        metadata['sorter_desc'] = []
        if self.sorter_desc:
            for field in self.sorter_desc:
                metadata['sorter_desc'].append({
                    'name': field['field'],
                    'label': field['label'] if 'label' in field else field['field'],
                })
        metadata['sorter'] = sorter_used
        return metadata

    def new_param_name(self):
        return 'p_{uuid}'.format(uuid=uuid.uuid4().hex[:28])

    def _build_where_filter_recursive(self, filter, level):
        where = []
        fields = []
        params = []
        for item in filter['clauses']:
            if 'field' in item:
                # buscar field en la descripción del filter
                field_desc = pydash.collections.find(
                    self.filter_desc, lambda f: f['field'] == item['field']
                )
                if field_desc:
                    if (field_desc['type'] == 'boolean') and (item['value']):
                        item_value = 1 if item['value'] else 0
                    elif (field_desc['type'] == 'datetime') and (item['value']):
                        item_value = parse_datetime(item['value'])
                    else:
                        item_value = item['value']
                    where_statement = ''
                    # caso especial parámetro personalizado
                    if '{__param__}' in field_desc['db_field']:
                        param_name = self.new_param_name()
                        where_statement = field_desc['db_field'].format(
                            __param__=':' + param_name
                        )
                        params.append({
                            'name': param_name,
                            'value': item_value,
                            'type': self.PARAM_TYPE_PARAM
                        })
                    # caso especial ilike
                    elif item['operator'] == 'ilike':
                        param_name = self.new_param_name()
                        where_statement = '{db_field} LIKE :{param_name}'.format(
                            db_field=field_desc['db_field'], param_name=param_name
                        )
                        params.append({
                            'name': param_name,
                            'value': item_value,
                            'type': self.PARAM_TYPE_PARAM
                        })
                    # caso especial icontainswords
                    elif item['operator'] == 'icontainswords':
                        where_contains = []
                        for word in item_value.split():
                            param_name = self.new_param_name()
                            where_contains.append('({db_field} LIKE :{param_name})'.format(
                                db_field=field_desc['db_field'], param_name=param_name
                            ))
                            params.append({
                                'name': param_name,
                                'value': '%%{word}%%'.format(word=word),
                                'type': self.PARAM_TYPE_PARAM
                            })
                        where_statement = '({where_contains})'.format(where_contains=' AND '.join(where_contains))
                    # caso especial iexact
                    elif item['operator'] == 'iexact':
                        param_name = self.new_param_name()
                        where_statement = '{db_field} = :{param_name}'.format(
                            db_field=field_desc['db_field'], param_name=param_name
                        )
                        params.append({
                            'name': param_name,
                            'value': item_value,
                            'type': self.PARAM_TYPE_PARAM
                        })
                    # caso especial in (macros con &param_name)
                    elif item['operator'] == 'in':
                        param_name = self.new_param_name()
                        where_statement = '{db_field} IN (&{param_name})'.format(
                            db_field=field_desc['db_field'], param_name=param_name
                        )
                        params.append({
                            'name': param_name,
                            'value': item_value,
                            'type': self.PARAM_TYPE_ARRAY
                        })
                    # caso especial isnull
                    elif item['operator'] == 'isnull':
                        where_statement = '{db_field} IS NULL'.format(
                            db_field=field_desc['db_field']
                        )
                    # caso especial NOP (sin operador)
                    elif item['operator'] == '':
                        where_statement = '{db_field}'.format(
                            db_field=field_desc['db_field']
                        )
                    # caso general
                    else:
                        param_name = self.new_param_name()
                        where_statement = '{db_field} {operator} :{param_name}'.format(
                            db_field=field_desc['db_field'], operator=item['operator'],
                            param_name=param_name
                        )
                        params.append({
                            'name': param_name,
                            'value': item_value,
                            'type': self.PARAM_TYPE_PARAM
                        })
                    if item.get('not', False):
                        where_statement = '(NOT %s)' % where_statement
                    else:
                        where_statement = '(%s)' % where_statement
                    where.append(where_statement)
                    fields.append(field_desc)
                else:
                    raise OraFilterNotFoundError(
                        data='{method} ({field})'.format(
                            method=type(self).__name__, field=item['field']
                        )
                    )
            elif 'operator' in item:
                filter_result = self._build_where_filter_recursive(
                    filter=item, level=level + 1
                )
                where.append('({where})'.format(
                    where=filter_result['where']
                ))
                params.extend(filter_result['params'])
        return {
            'where': '({where})'.format(where=filter['operator'].upper().join(where)),
            'fields': fields,
            'params': params
        }

    def _build_where_filter(self, filter):
        """
        Construye una sentencia WHERE en base al parámetro `filter` y a la
        propiedad `filter_desc`.

        `filter` es diccionario con un operador y una lista cláusulas. La lista
        de cláusulas puede contener otro filtro anidado.

        ```
        {
            'operator': 'and | or',
            'clauses': [
                {
                    'not': True/False,
                    'field': '<field_name>',
                    'operator': '= | > | < | >= | <= | <> | ilike | icontainswords | iexact | isnull | in',
                    'value': '<value>'
                },
                ...
                {
                    'operator': 'and | or',
                    'clauses': [
                        ...
                    ]
                },
                ...
            ]
        }
        ```

        Por ejemplo:

        ```
        filter = {
            'operator': 'and',
            'clauses': [
                {
                    'field': 'nombre',
                    'operator': 'ilike',
                    'value': '%pepe%'
                },
                {
                    'operator': 'or',
                    'clauses': [
                        {
                            'field': 'edad',
                            'operator': '>',
                            'value': 18
                        },
                        {
                            'field': 'edad',
                            'operator': '<',
                            'value': 35
                        }
                    ]
                }
            ]
        }
        ```

        Genera una sentencia WHERE:

        ```
        (
            (nombre like :param_filter_0)
            AND
            (
                (edad > :param_filter_1) OR (edad < :param_filter_2)
            )
        )
        ```

        Con parámetros:

        ```
        [
            {'name': 'param_filter_0', 'value': '%pepe%'},
            {'name': 'param_filter_1', 'value': 18},
            {'name': 'param_filter_2', 'value': 35},
        ]
        ```

        Devuelve un diccionario:

        ```
        {
            'where': '...',
            'params': [
                {
                    'name': '<param_name_1>',
                    'value': '<param_value_1>',
                    'type': PARAM_TYPE_PARAM/PARAM_TYPE_ARRAY
                },
                {
                    'name': '<param_name_2>',
                    'value': '<param_value_2>',
                    'type': PARAM_TYPE_PARAM/PARAM_TYPE_ARRAY
                },
                ...
            ]
        }
        ```
        """
        return self._build_where_filter_recursive(filter, level=0)

    def _validate_filter(self, filter_fields):
        for field_desc in self.filter_desc:
            if 'required' in field_desc and field_desc['required']:
                if not any(f['field'] == field_desc['field'] for f in filter_fields):
                    raise OraFilterExpectedError(data=field_desc['field'])

    def _build_order_by(self, sorter):
        """
        Construye una sentencia ORDER BY en base al parámetro `sorter` y a la
        propiedad `sorter_desc`.

        `sorter` es una lista campos.

        ```
        [
            {
                'field': '<field_name>',
                'asc': True | False
            },
            ...
        ]
        ```

        Por ejemplo:

        ```
        sorter = [
            {
                'field': 'nombre',
                'asc': True
            },
            {
                'field': 'edad',
                'asc': False
            }
        ]
        ```

        Genera una sentencia ORDER BY:

        ```
        nombre ASC, edad DESC
        ```

        Devuelve un string con la sentencia ORDER BY.
        """
        order_by = []
        for item in sorter:
            # buscar field en la descripción del sorter
            field_desc = pydash.collections.find(
                self.sorter_desc, lambda f: f['field'] == item['field']
            )
            if field_desc:
                order_by.append(
                    '{db_field} {asc}'.format(
                        db_field=field_desc['db_field'],
                        asc='ASC' if item['asc'] else 'DESC'
                    )
                )
        if len(order_by) > 0:
            return 'ORDER BY {order_by}'.format(order_by=','.join(order_by))
        else:
            return ''

    def _build_wrapper(self, wrapper):
        if hasattr(self, 'wrapper_desc'):
            wrapper_desc = pydash.collections.find(
                self.wrapper_desc, lambda f: f['name'] == wrapper
            )
            if wrapper_desc:
                return 'select {expression} as {db_field} from ({{_sql_text}})'.format(
                    expression=wrapper_desc['expression'],
                    db_field=wrapper_desc['db_field']
                )
        raise OraWrapperNotFoundError(
            data='{method} ({wrapper})'.format(method=type(self).__name__, wrapper=wrapper)
        )

    def _set_session_params(self, cursor, filter):
        if filter:
            for item in filter['clauses']:
                if 'field' in item:
                    field_desc = pydash.collections.find(
                        self.filter_desc, lambda f: f['field'] == item['field']
                    )
                    if field_desc and field_desc.get('linguistic') and field_desc['linguistic']:
                        cursor.execute('ALTER SESSION SET NLS_COMP=LINGUISTIC')
                        cursor.execute('ALTER SESSION SET NLS_SORT=BINARY_AI')
                        break
                elif 'operator' in item:
                    self._set_session_params(cursor, item)

    def execute(
            self,
            filter=None,
            sorter=None,
            params=None,
            macros={},
            wrapper=None,
            page=None,
            **kwargs
    ):
        """
        Ejecuta la sentencia `sql_text` con los parámetros `params` y aplica
        el filtro `filter`

        Parámetros:

        * filter (diccionario) diccionario con operador y lista cláusulas.

        * params (diccionario): diccionario de parámetros de la sentencia SQL

            {
                'param_1': value_1,
                'param_2': value_2,
                ...
                'param_n': value_n,
            }

        * page (number): si no se pasa el dataset no se pagina

        Devuelve un diccionario:

            {
                metadata: {
                    page_size: <int>,
                    columns: [
                    {
                        'name': <string>,
                        'type': <string>, (datetime/boolean/number/string)
                        'size': <int>,
                        'precision': <int>,
                        'scale': <int>,
                        'nullable': <boolean>
                    },
                    ...
                    ]
                },
                dataset: [
                    {'col_name_1': <valor>, 'col_name_2': <valor>},
                    {'col_name_1': <valor>, 'col_name_2': <valor>},
                    ...
                ]
            }
        """
        if 'page_size' in kwargs and not kwargs['page_size'] is None:
            self.page_size = kwargs['page_size']
        if not params:
            sql_params = {}
        else:
            sql_params = params
        to_return = {}
        cursor = connection.cursor()
        try:
            if (page is not None) and (page >= 0) and (self.page_size > 0):
                _sql_text = self._wrap_pagination(page)
            else:
                _sql_text = self.sql_text
            if filter:
                where_filter = self._build_where_filter(filter)
                self._validate_filter(where_filter['fields'])
                if len(where_filter['params']) > 0:
                    _filter = ' AND %s' % where_filter['where']
                    for param in where_filter['params']:
                        if param['type'] == self.PARAM_TYPE_PARAM:
                            # si es un parámetro, agregar valor del parámetro a sql_params
                            sql_params[param['name']] = param['value']
                        else:
                            # si es una lista (operador in)
                            # reemplazar en la cadena del filtro
                            # el nombre de la macro: &{param_name}
                            # por los valores del array del IN
                            # no esta con parámetros por: ORA-01484: arrays can only be bound to PL/SQL statements
                            if isinstance(param['value'], (list, )) and len(param['value']) > 0:
                                _filter = _filter.replace(
                                    '&%s' % param['name'], ','.join(
                                        'null' if v is None else str(v) for v in param['value']
                                    )
                                )
                            else:
                                _filter = _filter.replace('&%s' % param['name'], 'null')
                else:
                    _filter = ''
            else:
                _filter = ''
            if sorter:
                sorter_used = sorter
            elif self.default_sorter:
                sorter_used = self.default_sorter
            else:
                sorter_used = []
            _sorter = self._build_order_by(sorter_used)
            formatted_macros = {}
            for macro in macros:
                formatted_macros[macro] = '' if macros[macro] is None else str(macros[macro])
            _sql_text = _sql_text.format(
                __filter__=_filter,
                __sorter__=_sorter,
                **formatted_macros,
            )
            if wrapper:
                _sql_text = self._build_wrapper(wrapper).format(_sql_text=_sql_text)
            self._set_session_params(cursor, filter)
            logger.debug(_sql_text)
            logger.debug(sql_params)
            cursor.execute(_sql_text, sql_params)
            data = cursor.fetchall()
            to_return['metadata'] = self._build_metadata(cursor, sorter_used)
            to_return['dataset'] = self._build_dataset(cursor, data)
        except DatabaseError as e:
            error, = e.args
            if error.code == 20001:
                raise OraApplicationError(data=str(e))
            elif error.code == 1403:
                raise OraRecordNotFoundError(data=str(e))
            elif error.code == 942:
                logger.debug(self.sql_text)
                raise OraTableDoesNotExistsError(data=str(self.sql_text))
            else:
                raise e
        finally:
            cursor.close()
        return to_return
