import logging
import random
import re

from modernrpc.handlers.jsonhandler import JSONRPCHandler
from django.conf import settings

from oracle.exceptions import (OraApplicationError, OraFilterExpectedError,
                               OraFilterNotFoundError, OraIntegrityConstraint,
                               OraLockError, OraRecordNotFoundError,
                               OraUniqueConstraint, OraWrapperNotFoundError)

from .exceptions import (RPCApplicationError, RPCFilterExpectedError,
                         RPCFilterNotFoundError, RpcIntegrityConstraint,
                         RPCLockError, RPCRecordNotFoundError,
                         RPCUniqueConstraint, RPCWrapperNotFoundError)

logger = logging.getLogger('movil-api')


def generar_codigo_error_EMPRESA():
    """
    Genera un número aleatorio de 6 dígitos.

    Returns:
        int: Número aleatorio entre 100000 y 999999
    """
    return random.randint(100000, 999999)


class JSONRPCOracleHandler(JSONRPCHandler):

    def json_error_response(self, exception, override_id=None):
        if not isinstance(exception, RPCApplicationError) and not settings.DEBUG:
            codigo_error_EMPRESA = generar_codigo_error_EMPRESA()
            full_message = exception.message
            exception.message = f'Se ha generado un error inesperado. Código de error {codigo_error_EMPRESA}'
            if self.request.body:
                full_message = f'{full_message}\nCuerpo de la solicitud: {self.request.body}'
            if hasattr(exception, 'data'):
                full_message = f'{full_message}\nData: {exception.data}'
            logger.error(f'{exception.message}\nError original: {full_message}')
            exception.data = None
        return super().json_error_response(exception, override_id)

    def execute_procedure(self, name, args=None, kwargs=None):
        try:
            return super().execute_procedure(name, args=args, kwargs=kwargs)
        except OraApplicationError as e:
            # tupla e.args -> code, message, data,
            # Quito caracteres especiales, por si viene un mensaje con saltos de linea
            mensaje_limpio = re.sub(r'[\r\n]', ' ', e.args[2])
            message = re.search('\<descripcion\>(.*)\<\/descripcion\>', mensaje_limpio)  # noqa: W605
            raise RPCApplicationError(data=message.group(1))
        except OraRecordNotFoundError as e:
            raise RPCRecordNotFoundError(data=e.args[2])
        except OraFilterExpectedError as e:
            raise RPCFilterExpectedError(data=e.args[2])
        except OraFilterNotFoundError as e:
            raise RPCFilterNotFoundError(data=e.args[2])
        except OraWrapperNotFoundError as e:
            raise RPCWrapperNotFoundError(data=e.args[2])
        except OraIntegrityConstraint as e:
            raise RpcIntegrityConstraint(data=e.args[2])
        except OraUniqueConstraint as e:
            raise RPCUniqueConstraint(data=e.args[2])
        except OraLockError as e:
            raise RPCLockError(data=e.args[2])
