import random  
from decimal import Decimal  
from inventory.models import Product  
from pricing.services import calculate_ek  
products = Product.objects.all()  
for p in products:  
    base = 40 + (p.diameter * 8) + random.randint(-15, 15) if p.diameter else random.randint(50, 200)  
    p.kb_price = Decimal(str(base))  
    p_data = {'brand': 'Kumho', 'season': p.get_season_display(), 'diameter': p.diameter}  
    p.net_cost = calculate_ek(p_data, p.kb_price)  
    p.sales_price = p.net_cost * Decimal('1.25')  
Product.objects.bulk_update(products, ['kb_price', 'net_cost', 'sales_price'])  
