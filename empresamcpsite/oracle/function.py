from datetime import datetime
import logging

import cx_Oracle
from django.db import connection
from django.template import Context, Template

from .base import OraStatement
from .exceptions import (
    OraIntegrityConstraint,
    OraChildRecordFound,
    OraUniqueConstraint,
    OraLockError,
    ORA_INTEGRITY_CONSTRAINT,
    ORA_CHILD_RECORD_FOUND,
    ORA_UNIQUE_CONSTRAINT,
    ORA_LOCK_ERROR,
)

logger = logging.getLogger('movil-api')


ORA_CALL_ERROR_TEMPLATE = '''{% load ora %}declare
  v_result varchar2(4000);
begin
  v_result := {{ function_name }}(
    {% for key, value in sql_params.items %}
      {{ key }} => {% with param_type=param_types|get_item:key %}
      {% if param_type == 'str' %}
        '{{ value }}'
      {% elif param_type == 'datetime' %}
        to_date('{{ value|date:"Y-m-d" }}', 'YYYY-MM-DD')
      {% elif param_type == 'NoneType' %}
        null
      {% else %}
        {{ value }}
      {% endif %}
      {% if not forloop.last %},{% endif %}
      {% endwith %}
    {% endfor %});
end;
'''


class OraFunction(OraStatement):
    """
    Clase para ejecutar funciones.

    Propiedades:

    `function_name`: Nombre de la función a ejecutar (`package_name.function_name`)

    `return_datatype`: Tipo de datos de resultado de la llamada a la función:

    * 'datetime'
    * 'float'
    * 'integer'
    * 'string'
    * 'boolean'
    * 'cursor'
    * 'raw_cursor'
    * 'clob'
    * 'object'

    `return_cursor`: Cuando `return_datatype` es igual a 'cursor'
    debe indicar el select a devolver. El select puede utilizar
    un parámetro {__result__} que se completa el resultado devuelto
    por la llamada a la función de Oracle.
    `return_object_name`: Cuando `return_datatype` es igual a 'object'
    debe indicar el tipo de objeto que se devuelve. Por ejemplo para
    llamar a PKG_TOTALES_EXT.TotalesOrden_Trabajo que devuelve un tipo
    `tipo_registro_totales_agrup`
    """

    RETURN_DATATYPE_DATETIME = 'datetime'
    RETURN_DATATYPE_FLOAT = 'float'
    RETURN_DATATYPE_INTEGER = 'integer'
    RETURN_DATATYPE_STRING = 'string'
    RETURN_DATATYPE_BOOLEAN = 'boolean'
    RETURN_DATATYPE_CURSOR = 'cursor'
    RETURN_DATATYPE_RAW_CURSOR = 'raw_cursor'
    RETURN_DATATYPE_CLOB = 'clob'
    RETURN_DATATYPE_OBJECT = 'object'

    function_name = ''
    return_datatype = None
    return_cursor = None
    return_object_name = None

    def _log_sync_error(self, function_name, sql_params, e, idsync, idsync_upload):
        cursor = connection.cursor()
        try:
            param_types = {}
            for param_name, param_value in sql_params.items():
                param_types[param_name] = type(param_value).__name__
            oracall_template = Template(ORA_CALL_ERROR_TEMPLATE)
            oracall = oracall_template.render(
                Context({
                    'function_name': function_name,
                    'sql_params': sql_params,
                    'param_types': param_types
                })
            )
            cursor.callfunc(
                'pkg_sync_mov.ins_sync_error',
                cx_Oracle.NUMBER,
                keywordParameters={
                    'p_oracall': oracall,
                    'p_error_message': str(e),
                    'p_idsync': idsync,
                    'p_idsync_upload': idsync_upload,
                }
            )
        finally:
            cursor.close()

    def execute(self, params=None, **kwargs):
        """
        Ejecuta la función `function_name` con los parámetros `params`.

        Parámetros:
        * params (diccionario): diccionario de parámetros de la función

            {
                'param_1': value_1,
                'param_2': value_2,
                ...
                'param_n': value_n,
            }

        Devuelve resultado de la función según `return_datatype`.
        """
        if params:
            sql_params = self.prefijar_parmetros(params=params, stored_proc_name=self.function_name, **kwargs)
        to_return = None
        cursor = connection.cursor()
        try:
            if self.return_datatype == self.RETURN_DATATYPE_DATETIME:
                return_param = cx_Oracle.DATETIME
            elif self.return_datatype in (
                    self.RETURN_DATATYPE_FLOAT, self.RETURN_DATATYPE_INTEGER,
                    self.RETURN_DATATYPE_BOOLEAN
            ):
                return_param = cx_Oracle.NUMBER
            elif self.return_datatype == self.RETURN_DATATYPE_RAW_CURSOR:
                return_param = cx_Oracle.CURSOR
            elif self.return_datatype == self.RETURN_DATATYPE_OBJECT:
                if not self.return_object_name:
                    raise Exception(f'Se debe indicar el `return_object_name` cuando el tipo de dato es {self.RETURN_DATATYPE_OBJECT}')
                else:
                    # connection a secas es un wrapper de django, por eso utilizo el de cx_Oracle
                    cx_Oracle_connection = connection.cursor().connection
                    return_param = cx_Oracle_connection.gettype(self.return_object_name)
            else:
                return_param = cx_Oracle.STRING
            logger.debug(self.function_name)
            logger.debug(sql_params)
            to_return = cursor.callfunc(
                self.function_name, return_param, keywordParameters=sql_params
            )
            # casting del resultado
            if to_return is not None:
                if self.return_datatype == self.RETURN_DATATYPE_INTEGER:
                    to_return = int(to_return)
                elif self.return_datatype == self.RETURN_DATATYPE_FLOAT:
                    to_return = float(to_return)
                elif self.return_datatype == self.RETURN_DATATYPE_BOOLEAN:
                    to_return = True if int(to_return) == 1 else False
                elif self.return_datatype == self.RETURN_DATATYPE_CURSOR and self.return_cursor:
                    to_return = self.get_return_cursor_result(self.return_cursor, to_return)
                elif self.return_datatype == self.RETURN_DATATYPE_RAW_CURSOR:
                    to_return = self.get_return_raw_cursor_result(to_return)
                elif self.return_datatype == self.RETURN_DATATYPE_OBJECT:
                    to_return = self.get_return_object_result(to_return)
                else:
                    return to_return
                logger.debug(to_return)
        except cx_Oracle.DatabaseError as e:
            error, = e.args
            if '__idsync__' in kwargs and '__idsync_upload__' in kwargs:
                self._log_sync_error(self.function_name, sql_params, e, kwargs['__idsync__'], kwargs['__idsync_upload__'])
                self.raise_oracle_error(error.code, e)
            elif error.code == ORA_INTEGRITY_CONSTRAINT:
                raise OraIntegrityConstraint(data=str(e))
            elif error.code == ORA_CHILD_RECORD_FOUND:
                raise OraChildRecordFound(data=str(e))
            elif error.code == ORA_UNIQUE_CONSTRAINT:
                raise OraUniqueConstraint(data=str(e))
            elif error.code == ORA_LOCK_ERROR:
                raise OraLockError(data=str(e))
            else:
                self.raise_oracle_error(error.code, e)

        finally:
            cursor.close()
        return to_return


class OraInsertFunction(OraFunction):
    """Clase para llamar a métodos insert de paquetes MMV (obsoleta)."""

    return_datatype = OraFunction.RETURN_DATATYPE_CURSOR


class OraUpdateFunction(OraFunction):
    """Clase para llamar a métodos update de paquetes MMV (obsoleta)."""

    return_datatype = OraFunction.RETURN_DATATYPE_CURSOR


class OraDeleteFunction(OraFunction):
    """Clase para llamar a métodos delete de paquetes MMV (obsoleta)."""

    pass


class OraInsFunction(OraFunction):
    """Clase para llamar a métodos insert de paquetes MAN."""

    return_datatype = OraFunction.RETURN_DATATYPE_CURSOR

    def add_audit_fields(self, values: dict, idusuario: int):
        """Añade los campos de auditoría al hacer un insert."""
        now = datetime.now()
        values.setdefault('estado', 1)
        values.setdefault('idusuariocre', idusuario)
        values.setdefault('fcreacion', now)
        values.setdefault('idusuariomod', idusuario)
        values.setdefault('fmodificacion', now)
        return values

    def __init__(
        self,
        function_name: str,
        params: dict,
        idusuario: int,
        return_datatype: str = OraFunction.RETURN_DATATYPE_CURSOR,
        return_cursor: str = None,
    ):
        self.function_name = function_name
        self.return_datatype = return_datatype
        self.return_cursor = return_cursor
        self.add_audit_fields(params, idusuario)
