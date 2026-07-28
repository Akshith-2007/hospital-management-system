from django.urls import path

from . import views

app_name = 'visits'

urlpatterns = [
    path('online/', views.online_checkin, name='online_checkin'),
    path('token/<int:visit_id>/', views.token_confirmation, name='token_confirmation'),
    path('walkin/', views.walkin_checkin, name='walkin_checkin'),
    path('walkin/new/', views.walkin_new_patient, name='walkin_new_patient'),
    path('walkin/<int:patient_id>/doctor/', views.walkin_select_doctor, name='walkin_select_doctor'),
]
