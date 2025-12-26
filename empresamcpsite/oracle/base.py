import cx_Oracle
from django.db import connection
from django.utils.dateparse import parse_datetime

from utils.dates import is_iso_date

from .exceptions import (ORA_APPLICATION_ERROR, ORA_CHILD_RECORD_FOUND,
                         ORA_INTEGRITY_CONSTRAINT, ORA_LOCK_ERROR,
                         ORA_NO_DATA_FOUND, ORA_UNIQUE_CONSTRAINT,
                         OraApplicationError, OraChildRecordFound,
                         OraIntegrityConstraint, OraLockError,
                         OraRecordNotFoundError, OraUniqueConstraint)
from .labels import FIELD_LABELS


class OraStatement:
    ORACLE_DATETIME = [cx_Oracle.DATETIME]
    ORACLE_NUMBER = [cx_Oracle.NATIVE_FLOAT, cx_Oracle.NATIVE_INT, cx_Oracle.NUMBER]
    ORACLE_STRING = [
        cx_Oracle.FIXED_CHAR, cx_Oracle.FIXED_NCHAR,
        cx_Oracle.LONG_STRING, cx_Oracle.NCHAR, cx_Oracle.STRING
    ]

    COLUMN_DATATYPE_DATETIME = 'datetime'
    COLUMN_DATATYPE_BOOLEAN = 'boolean'
    COLUMN_DATATYPE_NUMBER = 'number'
    COLUMN_DATATYPE_STRING = 'string'

    def _build_metadata(self, cursor):
        metadata = {
            'columns': []
        }
        for desc in cursor.description:
            col_info = {
                'name': desc[0],
                'type': desc[1],
                'size': desc[2],
                'precision': desc[4],
                'scale': desc[5],
                'nullable': desc[6]
            }
            col_metadata = {
                'name': col_info['name'].lower(),
                'label': FIELD_LABELS.get(col_info['name'].lower()),
                'size': col_info['size'],
                'precision': col_info['precision'],
                'scale': col_info['scale'],
                'nullable': True if col_info['nullable'] == 1 else False
            }
            if col_info['type'] in self.ORACLE_DATETIME:
                col_metadata['type'] = self.COLUMN_DATATYPE_DATETIME
            elif col_info['type'] in self.ORACLE_NUMBER:
                if col_info['precision'] == 1 and col_info['scale'] == 0:
                    col_metadata['type'] = self.COLUMN_DATATYPE_BOOLEAN
                else:
                    col_metadata['type'] = self.COLUMN_DATATYPE_NUMBER
            elif col_info['type'] in self.ORACLE_STRING:
                col_metadata['type'] = self.COLUMN_DATATYPE_STRING
            else:
                col_metadata['type'] = self.COLUMN_DATATYPE_STRING
            metadata['columns'].append(col_metadata)
        return metadata

    def _build_dataset(self, cursor, data):
        columns = [i[0].lower() for i in cursor.description]
        return [dict(zip(columns, row)) for row in data]

    def prefijar_parmetros(self, params, stored_proc_name, **kwargs):
        """Prefijo del parámetro (Oracle "p_")."""
        sql_params = {}
        if '__idsync__' in kwargs and '__idsync_upload__' in kwargs:
            sql_params['p_idsync_local'] = kwargs['__idsync__']
            sql_params['p_idsync_upload'] = kwargs['__idsync_upload__']
        for key, param in params.items():
            sql_params[f'p_{key}'] = param
        # booleans y dates
        for key, param in sql_params.items():
            if type(param) == bool:
                sql_params[key] = 1 if param else 0
            elif type(param) == str and is_iso_date(param):
                sql_params[key] = parse_datetime(param)
        return sql_params

    def raise_oracle_error(self, error_code, exception):
        """Levanta exepción de oracle dependiendo el codigo de error."""
        if error_code == ORA_APPLICATION_ERROR:
            raise OraApplicationError(data=str(exception))
        elif error_code == ORA_NO_DATA_FOUND:
            raise OraRecordNotFoundError(data=str(exception))
        elif error_code == ORA_INTEGRITY_CONSTRAINT:
            raise OraIntegrityConstraint(data=str(exception))
        elif error_code == ORA_CHILD_RECORD_FOUND:
            raise OraChildRecordFound(data=str(exception))
        elif error_code == ORA_UNIQUE_CONSTRAINT:
            raise OraUniqueConstraint(data=str(exception))
        elif error_code == ORA_LOCK_ERROR:
            raise OraLockError(data=str(exception))
        else:
            raise exception

    def get_return_cursor_result(self, return_cursor, result):
        """Devuelve el resultado de la consulta `return_cursor` reemplazando el parámetro `result`."""
        to_return = None
        cursor_result = connection.cursor()
        try:
            if '{__result__}' in return_cursor:
                sql_text = return_cursor.format(__result__=':result')
            else:
                sql_text = return_cursor
            cursor_result.execute(sql_text, {'result': result})
            data = cursor_result.fetchall()
            to_return = {
                'metadata': self._build_metadata(cursor_result),
                'dataset': self._build_dataset(cursor_result, data)
            }
        finally:
            cursor_result.close()
        return to_return

    def get_return_raw_cursor_result(self, result):
        """Devuelve el resultado de un cursor, por ejemplo cuando la función de Oracle devuelve un sys_refcursor."""
        try:
            data = result.fetchall()
            to_return = {
                'metadata': self._build_metadata(result),
                'dataset': self._build_dataset(result, data)
            }
        finally:
            result.close()
        return to_return

    def get_return_object_result(self, obj):
        """
        Convierte un objeto de base de datos de Oracle en un diccionario.

        :param obj: Objeto de base de datos de Oracle.
        :return: Un diccionario que representa el objeto.
        """
        # https://cx-oracle.readthedocs.io/en/latest/user_guide/sql_execution.html?highlight=objecttype#fetching-oracle-database-objects-and-collections
        if obj.type.iscollection:
            # Si es una colección, convertir a una lista de valores
            # TODO: no tengo claro cuándo devuelve el iscollection a true, habría que probar devolver Object.aslist() o Object.asdict()
            # https://cx-oracle.readthedocs.io/en/latest/api_manual/object_type.html#Object.aslist
            return [
                self.get_return_object_result(value) if isinstance(value, cx_Oracle.Object) else value
                for value in obj.aslist()
            ]
        else:
            # Si no es una colección, construir un diccionario con sus atributos
            result = {}
            for attr in obj.type.attributes:
                value = getattr(obj, attr.name)
                if isinstance(value, cx_Oracle.Object):
                    # Si el atributo es otro objeto, procesarlo recursivamente
                    result[attr.name] = self.get_return_object_result(value)
                else:
                    # De lo contrario, guardar el valor directamente
                    result[attr.name] = value
            return result
