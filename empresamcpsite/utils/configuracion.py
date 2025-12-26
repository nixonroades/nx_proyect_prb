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
