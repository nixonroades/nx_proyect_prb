from django.contrib.auth.backends import ModelBackend

from api_interna.utils import api_interna_post
from utils.configuracion import hash_password

from .models import ProveedorAuth, TokenUsuarioSistema, UsuarioSistema


class UsuarioSistemaBackend(ModelBackend):

    def authenticate(self, request, username=None, password=None, **kwargs):
        try:
            # DRF envía `get_user_model().USERNAME_FIELD` -> `login`
            # la autenticación desde la página de login envía `username`
            return UsuarioSistema.objects.filter(
                login__iexact=kwargs.get('login', username),
                password__iexact=hash_password(password),
                estado__gt=0,
                password__isnull=False,
                proveedor_auth__clasificacion=ProveedorAuth.CLASIFICACION_EMPRESA,
            ).select_related(
                'proveedor_auth'
            ).get()
        except UsuarioSistema.DoesNotExist:
            return None


class LDAPAuthBackend():

    def get_user(self, idusuariosistema):
        try:
            return UsuarioSistema.objects.get(
                pk=idusuariosistema,
                estado__gt=0,
            )
        except UsuarioSistema.DoesNotExist:
            return None

    def get_user_by_token(self, token):
        try:
            token_usuario_sistema = TokenUsuarioSistema.objects.filter(
                token=token,
            ).select_related(
                'usuario'
            ).get()
            return token_usuario_sistema.usuario
        except TokenUsuarioSistema.DoesNotExist:
            return None

    def authenticate(self, request, username=None, password=None, **kwargs):
        HTTP_200_OK = 200
        try:
            auth_result = api_interna_post(
                '/auth/',
                {
                    'username': username,
                    'password': password,
                },
            )
        except Exception as e:
            print(f'Ha ocurrido un error {e}')
            return None
        json_response = auth_result.json()
        if auth_result.status_code == HTTP_200_OK and 'token' in json_response:
            return self.get_user_by_token(json_response['token'])
        return None
