from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('secret-maintenance-panel/', admin.site.urls),
    path('', include('django.contrib.auth.urls')),
    path('system/', include('system.urls')),
    path('pricing/', include('pricing.urls')),
    path('portal/', include('portal.urls')),
    path('', include('inventory.urls')),
]
