from django.contrib import admin

from .models import TokenCounter, Visit


@admin.register(Visit)
class VisitAdmin(admin.ModelAdmin):
    list_display = ('token_number', 'hospital', 'patient', 'doctor', 'department', 'visit_date', 'status', 'source')
    list_filter = ('hospital', 'status', 'department', 'visit_date', 'source')
    search_fields = ('token_number', 'patient__full_name')


@admin.register(TokenCounter)
class TokenCounterAdmin(admin.ModelAdmin):
    list_display = ('department', 'date', 'last_number')
