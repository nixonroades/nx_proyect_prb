import base64
import configparser
import hashlib
import os
import json
import logging
import sys
import xml.etree.ElementTree as ET

from Crypto.Cipher import AES
from Crypto.Util import Padding

KEY = 'EMPRESA$88'
FILE_PATH = os.path.dirname(__file__)
RUTA_BASE_EMPRESA = os.path.join(FILE_PATH, '..', '..', '..', '..', '..')

logger = logging.getLogger('mcp')


def _password_to_key_material(password):
    iv = bytes(16)
    digest = hashlib.sha256(password.encode()).digest()
    key = digest[:32]
    return key, iv


def _decrypt(texto, key, iv):
    # Si no está encriptada devuelvo el texto
    try:
        cipher = AES.new(key, AES.MODE_CBC, iv)
        decoded_b64 = base64.b64decode(texto)
        padded_plaintext = cipher.decrypt(decoded_b64)
        plaintext = Padding.unpad(padded_plaintext, AES.block_size, style='pkcs7')
        return plaintext.decode()
    except ValueError:
        return texto


def can_read_file(file_path):
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"El archivo {file_path} no existe")
    if not os.access(file_path, os.R_OK):
        raise PermissionError(f"No se tienen permisos de lectura para el archivo {file_path}")

    return True


def get_config(nombre_app=None):
    """Obtiene la confgiguración del cargador.cfg."""
    config_sections = [nombre_app, 'ENVIRONMENT_VARS']
    cargador_cfg = os.path.normpath(os.path.join(RUTA_BASE_EMPRESA, 'Instalacion', 'cargador.cfg'))
    if can_read_file(cargador_cfg):
        config = configparser.ConfigParser()
        try:
            config.read(cargador_cfg)
        except configparser.DuplicateOptionError as e:
            logger.error(
                f"Error en el archivo de configuración '{cargador_cfg}':\n"
                f"La clave '{e.option}' está duplicada en la sección '{e.section}'.\n"
            )
            sys.exit(1)
        except configparser.DuplicateSectionError as e:
            logger.error(
                f"Error en el archivo de configuración '{cargador_cfg}':\n"
                f"La sección'{e.section}' está duplicada.\n"
            )
            sys.exit(1)

        if nombre_app not in config.sections():
            logger.error(
                f"Error en el archivo de configuración '{cargador_cfg}':\n"
                f"La sección '{nombre_app}' no está definida."
            )
            sys.exit(1)

        required_options = ['allowed_hosts']
        for option in required_options:
            if not config.has_option(nombre_app, option):
                logger.error(
                    f"Error en el archivo de configuración '{cargador_cfg}':\n"
                    f"La opción '{option}' no está definida en la sección '{nombre_app}'."
                )
                sys.exit(1)

        config_dict = {}
        key_pass, iv = _password_to_key_material(KEY)
        for section in config.sections():
            if section in config_sections:
                config_dict[section] = {}
                for key, value in config.items(section):
                    if key == 'db_password':
                        value = _decrypt(value, key_pass, iv)
                    config_dict[section][key] = value
        return config_dict


def validar_json(json_str):
    try:
        return json.loads(json_str)
    except (json.JSONDecodeError, KeyError, IndexError) as e:
        logger.error(f'{type(e).__name__},{str(e)}')
        return None


def hash_password(password):
    return hashlib.sha1(str(password).encode('utf-8')).hexdigest()


def extract_credentials(environ):
    """
    Extrae usuario y contraseña del header Authorization

    Args:
        environ: Diccionario WSGI environ

    Returns:
        tuple: (username, password) o (None, None)
    """
    auth_header = environ.get('HTTP_AUTHORIZATION', '')

    if not auth_header:
        return None, None

    # Basic Authentication: "Basic base64(usuario:contraseña)"
    if auth_header.startswith('Basic '):
        try:
            # Decodificar base64
            encoded = auth_header[6:]  # Quitar "Basic "
            decoded = base64.b64decode(encoded).decode('utf-8')

            # Formato: "usuario:contraseña"
            if ':' in decoded:
                username, password = decoded.split(':', 1)
                return username.strip(), password.strip()
        except Exception as e:
            logger.error(f"Error decodificando Basic Auth: {e}")
            return None, None

    return None, None

def authenticate_request(environ):
    """
    Autentica la petición usando las credenciales del header

    Args:
        environ: Diccionario WSGI environ

    Returns:
        tuple: (user, error_response)
            user: Usuario autenticado o None
            error_response: Tupla (status, headers, body) en caso de error, o None si OK
    """
    # Extraer credenciales
    username, password = extract_credentials(environ)

    if not username or not password:
        error = {
            'jsonrpc': '2.0',
            'id': None,
            'error': {
                'code': -32000,
                'message': 'Authentication required. Provide credentials in Authorization header (Basic Auth)'
            }
        }
        return None, ('401 Unauthorized', [('Content-Type', 'application/json')], json.dumps(error).encode('utf-8'))

    # Autenticar con Django
    user = authenticate(username=username, password=password)

    if not user:
        logger.warning(f"Credenciales inválidas para usuario: {username}")
        error = {
            'jsonrpc': '2.0',
            'id': None,
            'error': {
                'code': -32001,
                'message': 'Invalid credentials'
            }
        }
        return None, ('401 Unauthorized', [('Content-Type', 'application/json')], json.dumps(error).encode('utf-8'))

    logger.info(f"Usuario autenticado: {username} ({getattr(user, 'nombre', 'N/A')})")
    return user, None