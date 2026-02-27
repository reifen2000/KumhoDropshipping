import sys

with open('inventory/tasks.py', 'r', encoding='utf-8') as f:
    content = f.read()

old_block = """            # Check if changed to avoid useless writes/syncs
            if product.stock_quantity != new_stock:
                product.stock_quantity = new_stock
                # Logic: Calculate Sales Price (Cost + Margin)
                if product.kb_price > 0:
                    product.sales_price = product.kb_price * 1.20 # Example 20% margin
                    product.price_net = product.sales_price
                
                updates.append(product)
                odoo_sync_candidates.append(product)
    
        if updates:
            Product.objects.bulk_update(updates, fields=['stock_quantity', 'sales_price', 'price_net'])"""

new_block = """            # Check if changed to avoid useless writes/syncs
            product_data = {
                'brand': product.specs.get('brand', 'Kumho') if product.specs else 'Kumho',
                'season': product.get_season_display(),
                'diameter': product.diameter
            }
            from decimal import Decimal
            new_ek = calculate_ek(product_data, product.price_net)
            new_sales_price = new_ek * Decimal('1.20') if new_ek else Decimal('0.00')

            if product.stock_quantity != new_stock or product.kb_price != new_ek or product.sales_price != new_sales_price:
                product.stock_quantity = new_stock
                product.kb_price = new_ek
                product.sales_price = new_sales_price
                product.price_net = product.sales_price
                
                updates.append(product)
                odoo_sync_candidates.append(product)
    
        if updates:
            Product.objects.bulk_update(updates, fields=['stock_quantity', 'kb_price', 'sales_price', 'price_net'])"""

# Let's try replacing line by line to bypass strict block match issues
import re
new_content = re.sub(
    r"            # Check if changed to avoid useless writes/syncs\s+if product\.stock_quantity \!\= new_stock:\s+product\.stock_quantity \= new_stock\s+# Logic: Calculate Sales Price \(Cost \+ Margin\)\s+if product\.kb_price \> 0:\s+product\.sales_price \= product\.kb_price \* 1\.20 # Example 20% margin\s+product\.price_net \= product\.sales_price\s+updates\.append\(product\)\s+odoo_sync_candidates\.append\(product\)\s+if updates:\s+Product\.objects\.bulk_update\(updates, fields=\['stock_quantity', 'sales_price', 'price_net'\]\)",
    new_block,
    content,
    flags=re.MULTILINE
)

if new_content != content:
    with open('inventory/tasks.py', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("Patched successfully via regex!")
else:
    print("Regex failed to match. Finding lines manually.")
    lines = content.split('\n')
    start_idx = -1
    for i, line in enumerate(lines):
        if 'if product.stock_quantity != new_stock:' in line:
            start_idx = i - 1
            break
            
    if start_idx != -1:
        end_idx = -1
        for i in range(start_idx, len(lines)):
            if "Product.objects.bulk_update(updates, fields=['stock_quantity', 'sales_price', 'price_net'])" in lines[i]:
                end_idx = i
                break
        
        if end_idx != -1:
            del lines[start_idx:end_idx+1]
            lines.insert(start_idx, new_block)
            with open('inventory/tasks.py', 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines))
            print("Patched successfully via manual line replacement!")

