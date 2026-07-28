from django.urls import path

from . import views

app_name = 'hospitals'

urlpatterns = [
    path('register/', views.register_hospital, name='register'),
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/departments/', views.department_list, name='department_list'),
    path('admin/departments/new/', views.department_create, name='department_create'),
    path('admin/departments/<int:department_id>/edit/', views.department_edit, name='department_edit'),
    path('admin/staff/', views.staff_list, name='staff_list'),
    path('admin/staff/new/', views.staff_create, name='staff_create'),
    path('admin/doctors/<int:doctor_id>/generate-slots/', views.doctor_generate_slots, name='doctor_generate_slots'),
]
