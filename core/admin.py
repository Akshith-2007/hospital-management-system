from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'user', 'action', 'model_name', 'object_id')
    list_filter = ('model_name',)
    search_fields = ('action', 'user__username')
    readonly_fields = ('user', 'action', 'model_name', 'object_id', 'timestamp')

    def has_add_permission(self, request):
        return False
