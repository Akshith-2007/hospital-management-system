from django.urls import path

from . import views

app_name = 'consultations'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('queue.json', views.queue_json, name='queue_json'),
    path('lookup/', views.token_lookup, name='token_lookup'),
    path('<int:visit_id>/', views.token_detail, name='token_detail'),
]
