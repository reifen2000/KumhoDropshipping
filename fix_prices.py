from inventory.models import Product  
Product.objects.all().update(kb_price=65.50, sales_price=78.60, net_cost=67.00)  
