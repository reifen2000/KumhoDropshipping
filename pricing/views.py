from django.shortcuts import render, redirect
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, View
from django.urls import reverse_lazy
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST, require_GET
import json
from .models import DiscountRule
from .forms import DiscountRuleForm
from .agent import parse_pricing_command_llm, create_rule_from_intent

class StaffRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        user = self.request.user
        return user.is_authenticated and (user.is_staff or user.is_superuser)
        
    def handle_no_permission(self):
        return redirect('home')

@method_decorator(csrf_exempt, name='dispatch')
class AgentChatView(StaffRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        try:
            data = json.loads(request.body)
            user_msg = data.get('message', '')
            if not user_msg:
                return JsonResponse({'status': 'error', 'message': 'No message provided'}, status=400)
                
            intent = parse_pricing_command_llm(user_msg)
            if intent:
                rule = create_rule_from_intent(intent)
                op_sign = "-" if rule.operation_direction == "DISCOUNT" else "+"
                amt_str = f"{rule.discount_percentage}%" if rule.operation_type == "PERCENTAGE" else f"{rule.discount_percentage}€"
                sz_str = f"{rule.diameter_min}\"" if rule.diameter_min else "All Sizes"
                season_str = rule.season if rule.season else "All Seasons"
                
                msg = f"Drafted Rule: {op_sign}{amt_str} for {rule.brand} | {season_str} | {sz_str}. Please review and activate."
                
                return JsonResponse({
                    'status': 'success', 
                    'message': msg,
                    'rule_id': rule.id
                })
            else:
                return JsonResponse({'status': 'error', 'message': "I couldn't understand the pricing instruction. Please be more specific."}, status=400)
        except Exception as e:
            import traceback
            traceback.print_exc()
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)

class DiscountRuleListView(StaffRequiredMixin, ListView):
    model = DiscountRule
    template_name = 'pricing/discountrule_list.html'
    context_object_name = 'rules'

    def get_queryset(self):
        return DiscountRule.objects.filter(is_deleted=False)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from inventory.models import Product
        from django.db.models import Q
        
        rules_list = list(context['rules'])
        for rule in rules_list:
            rule_tag = f"Rule #{rule.id}"
            rule.pending_count = Product.objects.filter(
                Q(suggested_net_cost_reason=rule_tag) |
                Q(suggested_sales_price_reason=rule_tag)
            ).count()
            
        context['rules'] = rules_list
        context['form'] = DiscountRuleForm()
        return context

class ArchivedRuleListView(StaffRequiredMixin, ListView):
    model = DiscountRule
    template_name = 'pricing/archived_discountrule_list.html'
    context_object_name = 'rules'

    def get_queryset(self):
        return DiscountRule.objects.filter(is_deleted=True)

class DiscountRuleCreateView(StaffRequiredMixin, CreateView):
    model = DiscountRule
    form_class = DiscountRuleForm
    template_name = 'pricing/discountrule_form.html'
    success_url = reverse_lazy('pricing:discount_rule_list')
    
    def form_valid(self, form):
        from inventory.tasks import calculate_ghost_prices
        messages.success(self.request, "Pricing rule created successfully. Recalculating ghost prices...")
        response = super().form_valid(form)
        calculate_ghost_prices.delay()
        return response

class DiscountRuleUpdateView(StaffRequiredMixin, UpdateView):
    model = DiscountRule
    form_class = DiscountRuleForm
    template_name = 'pricing/discountrule_form.html'
    success_url = reverse_lazy('pricing:discount_rule_list')
    
    def form_valid(self, form):
        from inventory.tasks import calculate_ghost_prices
        messages.success(self.request, "Pricing rule updated successfully. Recalculating ghost prices...")
        response = super().form_valid(form)
        calculate_ghost_prices.delay()
        return response

class DiscountRuleDeleteView(StaffRequiredMixin, DeleteView):
    model = DiscountRule
    template_name = 'pricing/discountrule_confirm_delete.html'
    success_url = reverse_lazy('pricing:discount_rule_list')
    
    def delete(self, request, *args, **kwargs):
        from inventory.tasks import calculate_ghost_prices
        from django.http import HttpResponseRedirect
        self.object = self.get_object()
        self.object.is_deleted = True
        self.object.is_active = False # Deactivate upon archiving
        self.object.save()
        messages.success(self.request, "Pricing rule archived successfully. Recalculating ghost prices...")
        calculate_ghost_prices.delay()
        return HttpResponseRedirect(self.get_success_url())

@login_required
@require_POST
def restore_rule(request, pk):
    from django.shortcuts import get_object_or_404, redirect
    from django.http import HttpResponse
    from .models import DiscountRule
    from inventory.tasks import calculate_ghost_prices
    
    if not request.user.is_staff and not request.user.is_superuser:
        return HttpResponse("Unauthorized", status=403)
        
    rule = get_object_or_404(DiscountRule, pk=pk)
    rule.is_deleted = False
    rule.save()
    
    messages.success(request, f"Pricing Rule successfully {'toggled'}.")
    calculate_ghost_prices.delay()
    
    return redirect('pricing:discount_rule_list')

@login_required
@require_GET
def api_product_details(request, pk):
    from django.http import JsonResponse
    from inventory.models import Product
    from django.shortcuts import get_object_or_404
    
    product = get_object_or_404(Product, pk=pk)
    
    brand = product.specs.get('brand', '') if product.specs else ''
    if not brand:
        if "kumho" in product.name.lower() or product.name.lower().startswith("kh "):
            brand = "Kumho"
            
    season = product.get_season_display()
    if season == '-':
        season = ''
        
    diameter = product.diameter or ''
    
    return JsonResponse({
        'status': 'success',
        'brand': brand,
        'season': season,
        'diameter': diameter
    })

@login_required
@require_POST
def activate_draft_rule(request, pk):
    from django.shortcuts import get_object_or_404
    from .models import DiscountRule
    from django.http import HttpResponse
    from inventory.tasks import calculate_ghost_prices
    
    if not request.user.is_staff and not request.user.is_superuser:
        return HttpResponse("Unauthorized", status=403)
        
    rule = get_object_or_404(DiscountRule, pk=pk)
    if rule.priority == -1:
        rule.priority = 0
        rule.save()
        
        # Dispatch Ghost Price Calculation Asynchronously immediately!
        calculate_ghost_prices.delay()
        
    # Return empty response to let HTMX know it succeeded, or a simple span.
    return HttpResponse("")

@login_required
@require_POST
def toggle_rule_active(request, pk):
    from django.shortcuts import get_object_or_404, redirect
    from .models import DiscountRule
    from inventory.tasks import calculate_ghost_prices
    from django.contrib import messages
    
    if not request.user.is_staff and not request.user.is_superuser:
        return HttpResponse("Unauthorized", status=403)
        
    rule = get_object_or_404(DiscountRule, pk=pk)
    rule.is_active = not rule.is_active
    rule.save()
    
    status = "activated" if rule.is_active else "deactivated"
    messages.success(request, f"Pricing rule {status} successfully. Recalculating ghost prices...")
    
    # Recalculate affected prices
    calculate_ghost_prices.delay()
    
    return redirect('pricing:discount_rule_list')
    # We return the new Active badge so the user has immediate visual feedback.
    return HttpResponse('<span class="badge bg-primary text-white me-2 shadow-sm"><i class="fas fa-play-circle me-1"></i> Active</span>')
