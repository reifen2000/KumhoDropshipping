from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('django.contrib.auth.urls')),
    path('portal/', include('portal.urls')),
    path('', include('inventory.urls')),
]
