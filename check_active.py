from inventory.models import Product; print('Active local:', Product.objects.filter(stock_quantity__gt=0).count())  
