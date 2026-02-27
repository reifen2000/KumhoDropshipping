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

    from django.db.models import Q

    query = Q(brand__iexact=brand) | Q(brand='')
    season_query = Q(season__iexact=season) | Q(season='') | Q(season__isnull=True)
    dia_query = (
        Q(diameter_min__isnull=True, diameter_max__isnull=True) |
        Q(diameter_min__lte=diameter, diameter_max__gte=diameter)
    )

    matching_rules = DiscountRule.objects.filter(query & season_query & dia_query).order_by('-priority')
    best_rule = matching_rules.first()

    if best_rule:
        ek_price = list_price
        
        if best_rule.operation_type == 'PERCENTAGE':
            modifier = best_rule.discount_percentage / Decimal('100.0')
            if best_rule.operation_direction == 'DISCOUNT':
                ek_price = list_price * (Decimal('1.0') - modifier)
            else: # MARKUP
                ek_price = list_price * (Decimal('1.0') + modifier)
        else: # FIXED_AMOUNT
            if best_rule.operation_direction == 'DISCOUNT':
                ek_price = list_price - best_rule.discount_percentage
            else: # MARKUP
                ek_price = list_price + best_rule.discount_percentage
                
        # Ensure price never drops below 0
        if ek_price < Decimal('0.00'):
            ek_price = Decimal('0.00')

        logger.debug(f"Applied rule {best_rule} to get Net Cost {ek_price} from KB Price {list_price}")
        return ek_price.quantize(Decimal('0.01'))
    
    # Defaults to list price if no rule matches
    return list_price.quantize(Decimal('0.01'))
