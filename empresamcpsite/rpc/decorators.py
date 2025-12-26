import json

from modernrpc.conf import settings
from modernrpc.core import ALL, JSONRPC_PROTOCOL, REQUEST_KEY
from functools import wraps

from tokens.authentication import token_auth
from two_fa.utils import validate_two_fa
from responses.utils import respuesta_error, respuesta_invalid_otp


def jsonrpc_method(func=None, name=None):

    def decorated(_func):
        _func.modernrpc_auth_predicates = [token_auth]
        _func.modernrpc_auth_predicates_params = [()]
        _func.modernrpc_enabled = True
        _func.modernrpc_name = name or _func.__name__
        _func.modernrpc_entry_point = ALL
        _func.modernrpc_protocol = JSONRPC_PROTOCOL
        _func.str_standardization = settings.MODERNRPC_PY2_STR_TYPE
        _func.str_standardization_encoding = settings.MODERNRPC_PY2_STR_ENCODING
        return _func

    if func is None:
        return decorated

    return decorated(func)


def require_two_fa(method_name=None):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            request = kwargs.get(REQUEST_KEY)
            user = request.user

            if user.solicitar_2fa:
                try:
                    body = json.loads(request.body)
                    params = body.get('params', {})
                except Exception:
                    return respuesta_error('Formato JSON inválido')

                code = params.get('codigo')
                method = params.get('idempleado_integracion')
                if not code or not method:
                    return respuesta_error('Autenticación en dos pasos requerida.')

                if not validate_two_fa(method, code, user.id):
                    return respuesta_invalid_otp('Código OTP inválido')
            return func(*args, **kwargs)
        return wrapper
    return decorator
