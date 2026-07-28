from django.contrib import admin

from .models import Vitals


@admin.register(Vitals)
class VitalsAdmin(admin.ModelAdmin):
    list_display = ('visit', 'bp_systolic', 'bp_diastolic', 'pulse', 'spo2', 'recorded_by', 'recorded_at')
    search_fields = ('visit__token_number',)
