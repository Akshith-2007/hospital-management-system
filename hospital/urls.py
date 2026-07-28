from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
    path('hospitals/', include('hospitals.urls')),
    path('accounts/', include('accounts.urls')),
    path('checkin/', include('visits.urls')),
    path('vitals/', include('vitals.urls')),
    path('consult/', include('consultations.urls')),
    path('prescriptions/', include('prescriptions.urls')),
    path('lab/', include('lab.urls')),
    path('pharmacy/', include('pharmacy.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
