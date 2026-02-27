from django.urls import path
from . import views

app_name = 'portal'

urlpatterns = [
    path('', views.SupplierDashboardView.as_view(), name='dashboard'),
    path('webhook/odoo/order/', views.OdooWebhookView.as_view(), name='odoo_webhook'),
]
