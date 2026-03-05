from django.urls import path
from . import views, api_views

urlpatterns = [
    # ── MarginOps Bridge API (server-to-server, X-API-Key protected) ──────
    path('api/marginops/products/',   api_views.export_products, name='api_marginops_products'),
    path('api/marginops/push-price/', api_views.push_price,      name='api_marginops_push_price'),

    path('', views.home, name='home'),
    path('products/', views.product_list, name='product_list'),
    path('products/add/', views.ProductCreateView.as_view(), name='product_add'),
    path('products/approve-prices/', views.bulk_approve_prices, name='bulk_approve_prices'),
    path('products/reject-prices/', views.bulk_reject_prices, name='bulk_reject_prices'),
    path('products/<str:sku>/approve/<str:price_type>/', views.approve_price, name='approve_price'),
    path('products/<str:sku>/reject/<str:price_type>/', views.reject_price, name='reject_price'),
    path('products/<str:sku>/', views.product_detail, name='product_detail'),
    path('orders/', views.order_list, name='order_list'),
    path('shipments/', views.shipment_list, name='shipment_list'),
    path('ftp-live/', views.ftp_stock_list, name='ftp_stock_list'),
    path('history/', views.price_history_dashboard, name='price_history_dashboard'),
    path('history/revert/<int:history_id>/', views.revert_price_action, name='revert_price_action'),
]
