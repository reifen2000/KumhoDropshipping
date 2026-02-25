from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('products/', views.product_list, name='product_list'),
    path('products/<str:sku>/', views.product_detail, name='product_detail'),
    path('orders/', views.order_list, name='order_list'),
    path('shipments/', views.shipment_list, name='shipment_list'),
    path('ftp-live/', views.ftp_stock_list, name='ftp_stock_list'),
]
