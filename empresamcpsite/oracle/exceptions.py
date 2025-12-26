ORA_RECORD_NOT_FOUND_ERROR = 10001
ORA_FILTER_EXPECTED_ERROR = 10003
ORA_FILTER_NOT_FOUND_ERROR = 10003
ORA_WRAPPER_NOT_FOUND_ERROR = 10004
ORA_APPLICATION_ERROR = 20001
ORA_NO_DATA_FOUND = 1403
ORA_TABLE_DOES_NOT_EXISTS = 942
ORA_INTEGRITY_CONSTRAINT = 2292
ORA_CHILD_RECORD_FOUND = 6512
ORA_UNIQUE_CONSTRAINT = 1
ORA_LOCK_ERROR = 54


class OraApplicationError(Exception):
    """Excepción de usuario levantada desde base de datos."""

    def __init__(self, data=None):
        super().__init__(ORA_APPLICATION_ERROR, 'Database application error', data)


class OraRecordNotFoundError(Exception):
    """La consulta no devuelve ningún registro y debería devolver un único registro."""

    def __init__(self, data=None):
        super().__init__(ORA_RECORD_NOT_FOUND_ERROR, 'Record not found', data)


class OraFilterExpectedError(Exception):
    """La consulta espera un filtro y no se ha indicado ninguno."""

    def __init__(self, data=None):
        super().__init__(ORA_FILTER_EXPECTED_ERROR, 'Filter expected', data)


class OraFilterNotFoundError(Exception):
    """El filtro indicado no se encuentra definido."""

    def __init__(self, data=None):
        super().__init__(ORA_FILTER_NOT_FOUND_ERROR, 'Filter not found', data)


class OraWrapperNotFoundError(Exception):
    """El wrapper indicado no se encuentra definido."""

    def __init__(self, data=None):
        super().__init__(ORA_WRAPPER_NOT_FOUND_ERROR, 'Wrapper not found', data)


class OraTableDoesNotExistsError(Exception):
    """No existe la tabla o vista."""

    def __init__(self, data=None):
        super().__init__(ORA_TABLE_DOES_NOT_EXISTS, 'Table or view does not exist', data)


class OraIntegrityConstraint(Exception):

    def __init__(self, data=None):
        super().__init__(ORA_INTEGRITY_CONSTRAINT, 'Error de integridad, no se puede borrar el registro', data)


class OraChildRecordFound(Exception):

    def __init__(self, data=None):
        super().__init__(ORA_CHILD_RECORD_FOUND, 'Error de integridad, registro secundario encontrado.', data)


class OraUniqueConstraint(Exception):

    def __init__(self, data=None):
        super().__init__(ORA_UNIQUE_CONSTRAINT, 'Error de integridad, registro duplicado.', data)


class OraLockError(Exception):

    def __init__(self, data=None):
        super().__init__(ORA_LOCK_ERROR, 'Error de bloqueo, el recurso está ocupado por otro proceso.', data)
