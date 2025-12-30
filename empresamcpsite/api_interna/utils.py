from urllib.parse import urljoin

import requests

from parametros.models import Parametro


def api_interna_call(method_name, params):
    # TODO: mejorar para no consultar dos veces la tabla parámetro
    url = urljoin(
        Parametro.valor_param(Parametro.PARAMETRO_RUTA_URL_API), 'api/'
    )
    token_api_interna = Parametro.valor_param(Parametro.PARAMETRO_TOKEN_AUTENTICACION)
    headers = {
        "Content-type": "application/json",
        "Authorization": f"Bearer {token_api_interna}",
    }
    json = {
        "jsonrpc": "2.0",
        "method": method_name,
        "id": "",
        "params": params
    }
    try:
        response = requests.post(
            url=url,
            headers=headers,
            json=json,
        )
        response_json = response.json()
        return response_json['result']
    except Exception as e:
        raise Exception(e)


def api_interna_post(url, data):
    url = urljoin(
        Parametro.valor_param(Parametro.PARAMETRO_RUTA_URL_API), url
    )
    response = requests.post(url, data=data)
    return response
