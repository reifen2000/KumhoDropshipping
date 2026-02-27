from decimal import Decimal
import logging
from .models import DiscountRule

logger = logging.getLogger(__name__)

def calculate_ek(product_data, list_price):
    """
    Calculates the EK (Einkaufspreis / Net Cost) by applying the best matching DiscountRule
    to the given list_price based on the product's attributes.
    
    product_data should basically be a dictionary holding:
    - brand (e.g., 'Kumho')
    - season (e.g., 'Sommer', 'Winter', 'Ganzjahres')
    - diameter (int)
    list_price should be a Decimal or float.
    """
    if not list_price:
        return Decimal('0.00')

    list_price = Decimal(str(list_price))
    
    brand = product_data.get('brand', '')
    season = product_data.get('season', '')
    try:
        diameter = int(product_data.get('diameter', 0))
    except (ValueError, TypeError):
        diameter = 0

    # Find rules that match the brand.
    # We will do filtering in Python or DB. Let's do DB.
    # The rule matches if:
    # 1. brand exactly matches (case-insensitive) OR is empty (meaning all brands)
    # 2. season exactly matches OR is empty
    # 3. diameter is between diameter_min and diameter_max OR they are null

    from django.db.models import Q

    query = Q(brand__iexact=brand) | Q(brand='')
    
    season_query = Q(season__iexact=season) | Q(season='') | Q(season__isnull=True)
    
    # If a rule has min/max, the product diameter must fall within it
    dia_query = (
        Q(diameter_min__isnull=True, diameter_max__isnull=True) |
        Q(diameter_min__lte=diameter, diameter_max__gte=diameter)
    )

    matching_rules = DiscountRule.objects.filter(query & season_query & dia_query).order_by('-priority')
    
    best_rule = matching_rules.first()

    if best_rule:
        discount = best_rule.discount_percentage / Decimal('100.0')
        ek_price = list_price * (Decimal('1.0') - discount)
        logger.debug(f"Applied rule {best_rule} to get EK {ek_price} from {list_price}")
        return ek_price.quantize(Decimal('0.01'))
    
    # Defaults to list price if no rule matches
    return list_price.quantize(Decimal('0.01'))
