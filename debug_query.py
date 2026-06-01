import os
import django
import sys
from decimal import Decimal

# Setup Django
sys.path.append('c:/Users/Yusuf/Desktop/KUMHO DROPSHIPPING')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kumho_core.settings')
django.setup()

from pricing.models import DiscountRule
from django.db.models import Q

# Look at the first Kumho rule
all_rules = list(DiscountRule.objects.all().values())
print(f"ALL RULES IN DB: {all_rules}")

# Test Context Matches what tasks passes for a kumho tyre
brand = "Kumho"
season = "Sommer"
diameter = 15

query = Q(brand__iexact=brand) | Q(brand='')
season_query = Q(season__iexact=season) | Q(season='') | Q(season__isnull=True)
dia_query = (
    Q(diameter_min__isnull=True, diameter_max__isnull=True) |
    Q(diameter_min__lte=diameter, diameter_max__gte=diameter)
)

all_matching = DiscountRule.objects.filter(query & season_query & dia_query & Q(is_active=True)).order_by('-priority')

print(f"\nMATCHING QUERY EVALUATION: {all_matching.query}")
print(f"MATCHED RULES: {list(all_matching.values())}")
