from load_django import *
from django.apps import apps

if apps.is_installed("parser_app"):
    print("✅ parser_app зарегистрировано в INSTALLED_APPS")
else:
    print("❌ parser_app не найден в INSTALLED_APPS")

from parser_app.models import *

from django.db import connection

with connection.cursor() as cursor:
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]
    print("Таблицы в базе данных:", tables)