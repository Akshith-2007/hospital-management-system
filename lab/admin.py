from django.contrib import admin

from .models import LabOrder, LabResult, LabTestItem


class LabTestItemInline(admin.TabularInline):
    model = LabTestItem
    extra = 0


@admin.register(LabOrder)
class LabOrderAdmin(admin.ModelAdmin):
    list_display = ('visit', 'ordered_by', 'patient_consent', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('visit__token_number',)
    inlines = [LabTestItemInline]


@admin.register(LabResult)
class LabResultAdmin(admin.ModelAdmin):
    list_display = ('lab_order', 'uploaded_by', 'uploaded_at')
