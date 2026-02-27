import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from django.contrib.auth.models import Group
Group.objects.get_or_create(name='Suppliers')
print("Group 'Suppliers' created.")
