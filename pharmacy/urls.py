from django.urls import path

from . import views

app_name = 'pharmacy'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('<int:visit_id>/dispense/', views.dispense, name='dispense'),
    path('inventory/', views.inventory_list, name='inventory_list'),
    path('inventory/new/', views.inventory_create, name='inventory_create'),
    path('inventory/<int:item_id>/edit/', views.inventory_edit, name='inventory_edit'),
]
