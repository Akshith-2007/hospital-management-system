from django.urls import path

from . import views

app_name = 'vitals'

urlpatterns = [
    path('', views.search, name='search'),
    path('<int:visit_id>/entry/', views.entry, name='entry'),
]
