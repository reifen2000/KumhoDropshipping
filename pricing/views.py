from django.shortcuts import render, redirect
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib import messages
from .models import DiscountRule
from .forms import DiscountRuleForm

class StaffRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        user = self.request.user
        return user.is_authenticated and (user.is_staff or user.is_superuser)
        
    def handle_no_permission(self):
        return redirect('home')

class DiscountRuleListView(StaffRequiredMixin, ListView):
    model = DiscountRule
    template_name = 'pricing/discountrule_list.html'
    context_object_name = 'rules'

class DiscountRuleCreateView(StaffRequiredMixin, CreateView):
    model = DiscountRule
    form_class = DiscountRuleForm
    template_name = 'pricing/discountrule_form.html'
    success_url = reverse_lazy('pricing:discount_rule_list')
    
    def form_valid(self, form):
        messages.success(self.request, "Pricing rule created successfully.")
        return super().form_valid(form)

class DiscountRuleUpdateView(StaffRequiredMixin, UpdateView):
    model = DiscountRule
    form_class = DiscountRuleForm
    template_name = 'pricing/discountrule_form.html'
    success_url = reverse_lazy('pricing:discount_rule_list')
    
    def form_valid(self, form):
        messages.success(self.request, "Pricing rule updated successfully.")
        return super().form_valid(form)

class DiscountRuleDeleteView(StaffRequiredMixin, DeleteView):
    model = DiscountRule
    success_url = reverse_lazy('pricing:discount_rule_list')
    
    def get(self, request, *args, **kwargs):
        return self.post(request, *args, **kwargs)
        
    def delete(self, request, *args, **kwargs):
        messages.success(self.request, "Pricing rule deleted successfully.")
        return super().delete(request, *args, **kwargs)
