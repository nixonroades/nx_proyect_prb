import decimal

import cx_Oracle
from django.core.serializers.json import DjangoJSONEncoder


class OracleJSONEncoder(DjangoJSONEncoder):

    def default(self, obj):
        if isinstance(obj, cx_Oracle.LOB):
            return ''.join(str(obj).splitlines(True))
        elif isinstance(obj, decimal.Decimal):
            return float(obj)
        else:
            return super().default(obj)
