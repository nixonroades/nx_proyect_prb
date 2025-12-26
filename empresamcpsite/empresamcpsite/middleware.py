from django.conf import settings
from django.db import connection


class TimeZoneMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        with connection.cursor() as cursor:
            cursor.execute(f"alter session set time_zone = '{settings.TIME_ZONE}'")
        return self.get_response(request)
