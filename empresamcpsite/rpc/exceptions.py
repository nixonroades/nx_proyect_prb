from modernrpc.exceptions import RPCException, RPCInvalidParams, RPC_CUSTOM_ERROR_BASE

from oracle.exceptions import ORA_INTEGRITY_CONSTRAINT, ORA_UNIQUE_CONSTRAINT
import inspect
import logging

logger = logging.getLogger('movil-api')


RPC_RECORD_NOT_FOUND_ERROR = 10001
RPC_FILTER_EXPECTED = 10003
RPC_FILTER_NOT_FOUND = 10004
RPC_WRAPPER_NOT_FOUND = 10005
RPC_APPLICATION_ERROR = 20001
RPC_LOCK_ERROR = 54


class RPCApplicationError(RPCException):
    """Error interno de base de datos."""

    def __init__(self, data=None):
        super().__init__(RPC_APPLICATION_ERROR, 'Error interno de base de datos.', data)


class RPCRecordNotFoundError(RPCException):
    """La consulta no devuelve ningún registro y debería devolver un único registro."""

    def __init__(self, data=None):
        super().__init__(
            RPC_RECORD_NOT_FOUND_ERROR, 'La consulta no devuelve ningún registro y debería devolver al menos un registro.', data
        )


class RPCFilterExpectedError(RPCException):
    """La consulta espera un filtro y no se ha indicado ninguno."""

    def __init__(self, data=None):
        super().__init__(RPC_FILTER_EXPECTED, 'La consulta espera un filtro y no se ha indicado ninguno.', data)


class RPCFilterNotFoundError(RPCException):
    """El filtro indicado no se encuentra definido."""

    def __init__(self, data=None):
        super().__init__(RPC_FILTER_NOT_FOUND, 'El filtro indicado no se encuentra definido.', data)


class RPCWrapperNotFoundError(RPCException):
    """El wrapper indicado no se encuentra definido."""

    def __init__(self, data=None):
        super().__init__(RPC_WRAPPER_NOT_FOUND, 'El wrapper indicado no se encuentra definido.', data)


class RpcIntegrityConstraint(RPCException):

    def __init__(self, data=None):
        super().__init__(
            ORA_INTEGRITY_CONSTRAINT, 'No se puede eliminar el registro debido a que está relacionado con otro registro o entidad.', data
        )


class RPCUniqueConstraint(RPCException):

    def __init__(self, data=None):
        super().__init__(
            ORA_UNIQUE_CONSTRAINT, 'Error de integridad. No pueden repetirse ciertos datos en distintos registros', data
        )


class RPCLockError(RPCException):

    def __init__(self, data=None):
        super().__init__(
            RPC_LOCK_ERROR, 'Recurso ocupado. Otro proceso tiene ocupado el recurso', data
        )


class RPCPermissionDenied(RPCException):
    def __init__(self, message="Permiso denegado"):
        code = RPC_CUSTOM_ERROR_BASE + 1
        # Obtener información de quién llamó esta excepción
        frame = inspect.currentframe().f_back
        logger.error(f"Excepción levantada desde: {frame.f_code.co_filename}:{frame.f_lineno}")
        logger.error(f"Función: {frame.f_code.co_name}")
        super().__init__(code, message)


class RPCCustomInvalidParams(RPCInvalidParams):
    """Error de parámetros inválidos personalizado."""

    def __init__(self, message, data=None):
        err_msg = 'Parámetros inválidos: {}'.format(message)
        super(RPCCustomInvalidParams, self).__init__(message=err_msg, data=data)
