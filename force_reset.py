from django.contrib.auth import get_user_model
import os

User = get_user_model()
try:
    u = User.objects.get(username='admin')
    u.set_password('admin123')
    u.is_staff = True
    u.is_superuser = True
    u.is_active = True
    u.save()
    with open('debug_reset.txt', 'w') as f:
        f.write(f"Password reset for admin to: admin123\n")
        f.write(f"Status: Staff={u.is_staff}, Superuser={u.is_superuser}, Active={u.is_active}\n")
except Exception as e:
    with open('debug_reset.txt', 'w') as f:
        f.write(f"Error: {str(e)}\n")
