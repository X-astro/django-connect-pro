from django.contrib import admin
from .models import Connection, DailyConnectionUsage

admin.site.register(Connection)
admin.site.register(DailyConnectionUsage)
