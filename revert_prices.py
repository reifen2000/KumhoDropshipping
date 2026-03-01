from inventory.models import Product, PriceRejectionLog, ProductPriceHistory

p = Product.objects.filter(stock_quantity__gt=0).first()
if p.suggested_net_cost is None and not PriceRejectionLog.objects.filter(product=p, price_type='net_cost').exists():
    p.net_cost = p.net_cost - 5
    p.save()
if getattr(p, 'suggested_sales_price', None) is None and not PriceRejectionLog.objects.filter(product=p, price_type='sales_price').exists():
    p.sales_price = p.sales_price + 2
    p.save()
else:
    p.suggested_net_cost = None
    p.suggested_sales_price = None
    p.save()

p2 = Product.objects.filter(stock_quantity__gt=0).last()
if getattr(p2, 'suggested_net_cost', None) is None and not PriceRejectionLog.objects.filter(product=p2, price_type='net_cost').exists():
    p2.net_cost = p2.net_cost + 3
    p2.save()
else:
    p2.suggested_net_cost = None
    p2.save()

PriceRejectionLog.objects.all().delete()
