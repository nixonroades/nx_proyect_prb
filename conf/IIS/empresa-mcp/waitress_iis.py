import os
import site
import sys

from utils import configuracion

file_path = os.path.dirname(__file__)
relative = os.path.join(file_path, '..', '..', 'EMPRESA-mcp')
ruta_base = os.path.normpath(relative)

site.addsitedir(os.path.join(ruta_base, 'Python', 'Lib', 'site-packages'))
site.addsitedir(os.path.join(ruta_base, 'app'))
site.addsitedir(os.path.join(ruta_base, 'app', 'EMPRESAmcpsite'))
sys.path.insert(0, os.path.join(ruta_base, 'instantclient_11g'))
os.environ['PATH'] = os.pathsep.join(sys.path)

ini_vars = configuracion.get_config('EMPRESA_MCP')
for section in ini_vars:
    for var, val in ini_vars[section].items():
        os.environ[var] = val


from django.core.wsgi import get_wsgi_application  # noqa
from waitress import serve  # noqa

 # noqa
application = get_wsgi_application()
serve(application, host='0.0.0.0', port=os.environ["PORT"], url_scheme='https')
