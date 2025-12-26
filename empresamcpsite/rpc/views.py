import logging

from django.conf import settings
from django.db import connection
from django.http import HttpResponse
from jwt.exceptions import (DecodeError, ExpiredSignatureError,
                            InvalidSignatureError, InvalidTokenError)
from modernrpc.views import RPCEntryPoint

from tokens.models import TokenUsuarioSistema

logger = logging.getLogger(__name__)


class RPCAPIEntryPoint(RPCEntryPoint):

    def post(self, request, *args, **kwargs):
        try:
            payload = TokenUsuarioSistema.payload_from_request(request)
            request.user = payload['user_data']

            cursor = connection.cursor()
            cursor.callproc('pkg_session.set_usuario', [request.user.pk])
            response = super().post(request, *args, **kwargs)
            response['Access-Control-Expose-Headers'] = 'API-Version'
            response['API-Version'] = settings.VERSION
            return response

        except (ExpiredSignatureError,
                InvalidSignatureError,
                DecodeError,
                InvalidTokenError,
                KeyError) as e:
            logger.warning(f"Autenticación fallida - token inválido: {str(e)}")
            return HttpResponse(status=401)
        except Exception as e:
            logger.error(f"Error procesando request: {str(e)}")
            return HttpResponse(status=500)
