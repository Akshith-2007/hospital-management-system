from django.contrib import admin

from .models import DispenseRecord, Inventory


@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ('medicine_name', 'hospital', 'stock_count')
    list_filter = ('hospital',)
    search_fields = ('medicine_name',)


@admin.register(DispenseRecord)
class DispenseRecordAdmin(admin.ModelAdmin):
    list_display = ('visit', 'dispensed_by', 'dispensed_at')
    search_fields = ('visit__token_number',)
