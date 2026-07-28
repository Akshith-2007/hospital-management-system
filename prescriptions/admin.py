from django.contrib import admin

from .models import Medicine, Prescription


class MedicineInline(admin.TabularInline):
    model = Medicine
    extra = 0


@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    list_display = ('visit', 'doctor', 'created_at')
    search_fields = ('visit__token_number',)
    inlines = [MedicineInline]
