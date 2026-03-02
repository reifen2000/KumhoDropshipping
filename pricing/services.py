from decimal import Decimal
import logging
from .models import DiscountRule

logger = logging.getLogger(__name__)

def calculate_prices(product_data, kb_price, current_net_cost, current_sales_price):
    """
    Calculates the new Net Cost and Sales Price by applying the active DiscountRules
    in a cascading pipeline (KB_PRICE -> Net Cost, then NET_COST -> Sales Price).
    """
    if not kb_price:
        kb_price = Decimal('0.00')
    if not current_net_cost:
        current_net_cost = Decimal('0.00')
    if not current_sales_price:
        current_sales_price = Decimal('0.00')

    kb_price = Decimal(str(kb_price))
    current_net_cost = Decimal(str(current_net_cost))
    current_sales_price = Decimal(str(current_sales_price))
    
    brand = product_data.get('brand', '')
    season = product_data.get('season', '')
    try:
        diameter = int(product_data.get('diameter', 0))
    except (ValueError, TypeError):
        diameter = 0

    product_id = product_data.get('id')
    
    from django.db.models import Q
    from django.utils import timezone
    now = timezone.now()
    
    query = Q(brand__iexact=brand) | Q(brand='')
    season_query = Q(season__iexact=season) | Q(season='') | Q(season__isnull=True)
    dia_query = (
        Q(diameter_min__isnull=True, diameter_max__isnull=True) |
        Q(diameter_min__lte=diameter, diameter_max__gte=diameter)
    )
    
    # Active & Not Soft Deleted
    base_filter = Q(is_active=True, is_deleted=False)
    
    # Valid Dates
    date_filter = (
        (Q(valid_from__isnull=True) | Q(valid_from__lte=now)) &
        (Q(valid_until__isnull=True) | Q(valid_until__gte=now))
    )
    
    # Specific Tire Target
    if product_id:
        product_filter = Q(specific_product__isnull=True) | Q(specific_product_id=product_id)
    else:
        product_filter = Q(specific_product__isnull=True)

    all_matching = DiscountRule.objects.filter(
        query & season_query & dia_query & base_filter & date_filter & product_filter
    ).order_by('-priority')
    
    # 1. Pipeline Stage: KB_PRICE -> Net Cost
    kb_rule = all_matching.filter(application_target='KB_PRICE').first()
    kb_rule_name = None
    if kb_rule:
        kb_rule_name = f"Rule #{kb_rule.id}"
        ek_price = kb_price
        modifier = kb_rule.discount_percentage / Decimal('100.0') if kb_rule.operation_type == 'PERCENTAGE' else kb_rule.discount_percentage
        if kb_rule.operation_type == 'PERCENTAGE':
            if kb_rule.operation_direction == 'DISCOUNT':
                ek_price = kb_price * (Decimal('1.0') - modifier)
            else:
                ek_price = kb_price * (Decimal('1.0') + modifier)
        else:
            if kb_rule.operation_direction == 'DISCOUNT':
                ek_price = kb_price - modifier
            else:
                ek_price = kb_price + modifier
        new_net_cost = max(Decimal('0.00'), ek_price.quantize(Decimal('0.01')))
    else:
        new_net_cost = kb_price.quantize(Decimal('0.01'))

    # 2. Pipeline Stage: NET_COST -> Sales Price
    nc_rule = all_matching.filter(application_target='NET_COST').first()
    nc_rule_name = None
    if nc_rule:
        nc_rule_name = f"Rule #{nc_rule.id}"
        sp_price = new_net_cost
        modifier = nc_rule.discount_percentage / Decimal('100.0') if nc_rule.operation_type == 'PERCENTAGE' else nc_rule.discount_percentage
        if nc_rule.operation_type == 'PERCENTAGE':
            if nc_rule.operation_direction == 'DISCOUNT':
                sp_price = new_net_cost * (Decimal('1.0') - modifier)
            else:
                sp_price = new_net_cost * (Decimal('1.0') + modifier)
        else:
            if nc_rule.operation_direction == 'DISCOUNT':
                sp_price = new_net_cost - modifier
            else:
                sp_price = new_net_cost + modifier
        new_sales_price = max(Decimal('0.00'), sp_price.quantize(Decimal('0.01')))
    else:
        # Fallback to 25% Markup on Net Cost if no Sales Price rules exist
        new_sales_price = (new_net_cost * Decimal('1.25')).quantize(Decimal('0.01'))
        nc_rule_name = "Default 25% Margin"

    return new_net_cost, new_sales_price, kb_rule_name, nc_rule_name
