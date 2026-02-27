import json
import logging
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib import messages
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from inventory.models import Order, Shipment

logger = logging.getLogger(__name__)

class SupplierRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        user = self.request.user
        if not user.is_authenticated:
            return False
        return user.is_superuser or user.groups.filter(name='Suppliers').exists()
    
    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return redirect('admin:login')
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden("You do not have permission to access the supplier portal.")

class SupplierDashboardView(SupplierRequiredMixin, View):
    def get(self, request):
        # List all Orders with status 'NEW' or 'PENDING_SHIPMENT'
        # We'll use 'NEW' for pending based on existing choices.
        orders = Order.objects.filter(status='NEW').order_by('-created_at')
        return render(request, 'portal/supplier_dashboard.html', {'orders': orders})

    def post(self, request):
        order_id = request.POST.get('order_id')
        tracking_number = request.POST.get('tracking_number')
        
        if not order_id or not tracking_number:
            messages.error(request, "Order ID and Tracking Number are required.")
            return redirect('portal:dashboard')
            
        order = get_object_or_404(Order, id=order_id, status='NEW')
        
        # Mark order as shipped
        order.status = 'SHIPPED'
        order.save()
        
        # Create or update shipment
        Shipment.objects.update_or_create(
            order=order,
            defaults={'tracking_number': tracking_number}
        )
        
        # Trigger Celery task to push tracking to Odoo
        try:
            from inventory.tasks import push_tracking_to_odoo
            push_tracking_to_odoo.delay(order.id, tracking_number)
        except ImportError:
            logger.warning("Celery task push_tracking_to_odoo not found yet.")
            
        messages.success(request, f"Order {order.order_id_tyre24} marked as shipped with tracking {tracking_number}.")
        return redirect('portal:dashboard')

@method_decorator(csrf_exempt, name='dispatch')
class OdooWebhookView(View):
    def post(self, request):
        try:
            data = json.loads(request.body)
            # Parse Odoo order JSON. Assuming basic structure for now:
            # { "order_id": "SO123", "customer_name": "Test Customer", "total_amount": 100.0, ... }
            order_id = data.get('order_id')
            customer_name = data.get('customer_name', 'Unknown')
            total = data.get('total_amount', 0.0)
            
            if not order_id:
                return JsonResponse({'error': 'order_id is required'}, status=400)
                
            order, created = Order.objects.get_or_create(
                order_id_tyre24=order_id,
                defaults={
                    'customer_name': customer_name,
                    'total_amount': total,
                    'status': 'NEW'
                }
            )
            
            return JsonResponse({'status': 'success', 'created': created, 'order_id': order.id})
            
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
