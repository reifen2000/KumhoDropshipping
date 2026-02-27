from django.shortcuts import render, redirect
from django.views.generic import ListView, CreateView, UpdateView
from django.contrib.auth.models import User
from django.urls import reverse_lazy
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib import messages
from .forms import UserAdminForm

class SuperUserRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_superuser
        
    def handle_no_permission(self):
        return redirect('home')

class UserListView(SuperUserRequiredMixin, ListView):
    model = User
    template_name = 'system/user_list.html'
    context_object_name = 'users'
    
    def get_queryset(self):
        return User.objects.all().order_by('-date_joined')

class UserCreateView(SuperUserRequiredMixin, CreateView):
    model = User
    form_class = UserAdminForm
    template_name = 'system/user_form.html'
    success_url = reverse_lazy('system:user_list')
    
    def form_valid(self, form):
        messages.success(self.request, "User created successfully.")
        return super().form_valid(form)

class UserUpdateView(SuperUserRequiredMixin, UpdateView):
    model = User
    form_class = UserAdminForm
    template_name = 'system/user_form.html'
    success_url = reverse_lazy('system:user_list')
    
    def form_valid(self, form):
        messages.success(self.request, "User updated successfully.")
        return super().form_valid(form)
