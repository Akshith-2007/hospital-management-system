from django.contrib import admin

from .models import Hospital, StaffProfile


@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'email', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name',)


@admin.register(StaffProfile)
class StaffProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'hospital')
    list_filter = ('hospital',)
    search_fields = ('user__username', 'user__first_name', 'user__last_name')
