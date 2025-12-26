from .base import *

DEBUG = False

STATIC_ROOT = os.path.join(BASE_DIR, 'static')

if os.environ.get('EMPRESA_MCP_ALLOWED_HOSTS'):
    ALLOWED_HOSTS = os.environ['EMPRESA_MCP_ALLOWED_HOSTS'].split()
elif os.environ.get('ALLOWED_HOSTS'):
    ALLOWED_HOSTS = os.environ['ALLOWED_HOSTS'].split()
