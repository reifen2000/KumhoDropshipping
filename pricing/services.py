from decimal import Decimal
import logging
from .models import DiscountRule

logger = logging.getLogger(__name__)

def calculate_ek(product_data, kb_price, current_net_cost):
    """
    Calculates the EK (Einkaufspreis / Net Cost) by applying the best matching DiscountRule
    to the appropriate base price based on the rule's application_target.
    
    product_data should basically be a dictionary holding:
    - brand (e.g., 'Kumho')
    - season (e.g., 'Sommer', 'Winter', 'Ganzjahres')
    - diameter (int)
    """
    if not kb_price:
        kb_price = Decimal('0.00')
    if not current_net_cost:
        current_net_cost = Decimal('0.00')

    kb_price = Decimal(str(kb_price))
    current_net_cost = Decimal(str(current_net_cost))
    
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
        base_price = current_net_cost if best_rule.application_target == 'NET_COST' else kb_price
        ek_price = base_price
        
        if best_rule.operation_type == 'PERCENTAGE':
            modifier = best_rule.discount_percentage / Decimal('100.0')
            if best_rule.operation_direction == 'DISCOUNT':
                ek_price = base_price * (Decimal('1.0') - modifier)
            else: # MARKUP
                ek_price = base_price * (Decimal('1.0') + modifier)
        else: # FIXED_AMOUNT
            if best_rule.operation_direction == 'DISCOUNT':
                ek_price = base_price - best_rule.discount_percentage
            else: # MARKUP
                ek_price = base_price + best_rule.discount_percentage
                
        # Ensure price never drops below 0
        if ek_price < Decimal('0.00'):
            ek_price = Decimal('0.00')

        logger.debug(f"Applied rule {best_rule} to get Net Cost {ek_price} from KB Price {base_price}")
        return ek_price.quantize(Decimal('0.01'))
        
    # Defaults to kb_price if no rule matches
    return kb_price.quantize(Decimal('0.01'))
