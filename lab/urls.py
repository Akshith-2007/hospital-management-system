from django.urls import path

from . import views

app_name = 'lab'

urlpatterns = [
    path('order/<int:visit_id>/', views.order_tests, name='order_tests'),
    path('consent/<int:visit_id>/', views.consent, name='consent'),
    path('', views.dashboard, name='dashboard'),
    path('result/<int:visit_id>/entry/', views.result_entry, name='result_entry'),
    path('result/<int:visit_id>/', views.view_result, name='view_result'),
    path('result/<int:visit_id>/file/', views.download_result_file, name='download_result_file'),
]
