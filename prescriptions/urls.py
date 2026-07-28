from django.urls import path

from . import views

app_name = 'prescriptions'

urlpatterns = [
    path('<int:visit_id>/edit/', views.create_or_edit, name='create'),
    path('<int:visit_id>/pdf/', views.pdf_view, name='pdf'),
]
