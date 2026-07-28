from django.contrib import admin

from .models import Patient


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'gender', 'phone', 'email', 'is_guest', 'created_at')
    search_fields = ('full_name', 'phone', 'email')
    list_filter = ('gender',)
