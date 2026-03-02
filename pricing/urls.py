from django.urls import path
from . import views

app_name = 'pricing'

urlpatterns = [
    path('rules/', views.DiscountRuleListView.as_view(), name='discount_rule_list'),
    path('rules/create/', views.DiscountRuleCreateView.as_view(), name='discount_rule_create'),
    path('rules/<int:pk>/edit/', views.DiscountRuleUpdateView.as_view(), name='discount_rule_update'),
    path('rules/<int:pk>/delete/', views.DiscountRuleDeleteView.as_view(), name='discount_rule_delete'),
    path('rules/<int:pk>/activate/', views.activate_draft_rule, name='discount_rule_activate'),
    path('rules/<int:pk>/toggle/', views.toggle_rule_active, name='discount_rule_toggle'),
    path('agent/', views.AgentChatView.as_view(), name='agent_chat'),
]
