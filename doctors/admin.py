from django.contrib import admin

from .models import Department, Doctor, DoctorSlot


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'hospital', 'description')
    list_filter = ('hospital',)
    search_fields = ('name',)


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ('user', 'department', 'specialization', 'phone')
    list_filter = ('department__hospital', 'department')
    search_fields = ('user__first_name', 'user__last_name', 'user__username')


@admin.register(DoctorSlot)
class DoctorSlotAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'date', 'start_time', 'end_time', 'is_booked')
    list_filter = ('doctor', 'date', 'is_booked')
