from datetime import datetime
import logging

import cx_Oracle
from django.db import connection
from django.db.utils import IntegrityError

from .base import OraStatement

logger = logging.getLogger('movil-api')


class OraProcedure(OraStatement):
    """
    Clase para ejecutar procedimientos.

    Propiedades:

    `procedure_name`: Nombre del procedimiento a ejecutar (`package_name.procedure_name`)
    """

    procedure_name = ''

    def __init__(self, procedure_name: str):
        self.procedure_name = procedure_name

    def execute(self, params=None, **kwargs):
        """Ejecuta el procedimiento `procedure_name` con los parámetros `params`.

        Parámetros:
        * params (diccionario): diccionario de parámetros del procedimiento

            {
                'param_1': value_1,
                'param_2': value_2,
                ...
                'param_n': value_n,
            }
        """
        if params:
            sql_params = self.prefijar_parmetros(params=params, stored_proc_name=self.procedure_name, **kwargs)
        cursor = connection.cursor()
        # TODO: mejorar contol de excepciones, se repite un poco en funciones y en procedure
        try:
            logger.debug(self.procedure_name)
            logger.debug(sql_params)
            cursor.callproc(self.procedure_name, kparams=sql_params)
        except (cx_Oracle.DatabaseError, IntegrityError) as e:
            error_code = None
            if hasattr(e, 'args') and e.args:
                error_code = getattr(e.args[0], 'code', None)
            self.raise_oracle_error(error_code, e)
        finally:
            cursor.close()


class OraUpdProcedure(OraProcedure):
    """Clase para llamar a métodos update de paquetes MAN."""

    return_cursor = None
    result_fieldname = None

    def add_audit_fields(self, values: dict, idusuario: int):
        """Añade los campos de auditoría al hacer un update."""
        now = datetime.now()
        values.setdefault('idusuariomod', idusuario)
        values.setdefault('fmodificacion', now)
        return values

    def __init__(
        self,
        procedure_name: str,
        params: dict,
        idusuario: int,
        result_fieldname: str = None,
        return_cursor: str = None,
    ):
        super().__init__(procedure_name)
        self.return_cursor = return_cursor
        self.result_fieldname = result_fieldname
        self.add_audit_fields(params, idusuario)

    def execute(self, params: dict = None, **kwargs):  # noqa: D102
        super().execute(params, **kwargs)
        if self.return_cursor and self.result_fieldname:
            return self.get_return_cursor_result(self.return_cursor, params[self.result_fieldname])
        else:
            return None


class OraDelProcedure(OraProcedure):
    """Clase para llamar a métodos delete de paquetes MAN."""

    pass
