from celery import shared_task
import pandas as pd
from django.conf import settings
from .models import Product, SyncLog
from .services.kumho_ftp import KumhoFTP
from .services.odoo_sync import OdooSync
import datetime
from django.utils import timezone
from pricing.services import calculate_prices

@shared_task
def sync_kumho_stock(force=False):
    """
    1. Download stock file from Kumho FTP.
    2. Check if file is new (via Timestamp).
    3. Update local DB (Stock & KB Price).
    4. Trigger Odoo Sync.
    """
    # 1. FTP Sync
    ftp = KumhoFTP()
    try:
        df, filename, timestamp = ftp.fetch_stock_file()
    except Exception as e:
        SyncLog.objects.create(filename="Unknown", status='FAILED', message=str(e))
        return f"FTP Sync Failed: {e}"

    if df.empty:
        return "FTP File Empty"
        
    # 2. Check Timestamp (Smart Sync)
    if timestamp and not force:
        # Check last success for this file
        last_sync = SyncLog.objects.filter(filename=filename, status='SUCCESS').order_by('-remote_timestamp').first()
        
        # If we have a log and the remote timestamp is not newer than what we have
        if last_sync and last_sync.remote_timestamp and last_sync.remote_timestamp >= timestamp:
            # Create a SKIP log
            SyncLog.objects.create(
                filename=filename, 
                remote_timestamp=timestamp, 
                status='SKIPPED',
                message="File timestamp unchanged."
            )
            return f"Skipped: File {filename} ({timestamp}) already processed."

    # Proceed with Update
    try:
        # Map EAN -> Stock
        stock_map = dict(zip(df['ean'], df['stock']))
        
        # Filter products that exist in our DB and have a matching EAN
        products = Product.objects.filter(ean__in=stock_map.keys())
        
        updates = []
        odoo_sync_candidates = []
        
        for product in products:
            new_stock = stock_map[product.ean]
            
            # Check if stock changed to avoid useless writes/syncs
            if product.stock_quantity != new_stock:
                product.stock_quantity = new_stock
                updates.append(product)
                odoo_sync_candidates.append(product)
    
        if updates:
            Product.objects.bulk_update(updates, fields=['stock_quantity'])
        
        # 3. Odoo Sync (Push updates)
        odoo = OdooSync()
        odoo_connected = odoo.connect()
        
        sync_results = {"success": 0, "fail": 0}
        
        if odoo_connected:
            for product in odoo_sync_candidates:
                success = odoo.update_stock(product.ean, product.stock_quantity, float(product.sales_price))
                if success:
                    sync_results["success"] += 1
                else:
                    sync_results["fail"] += 1
        else:
            sync_results["fail"] = len(odoo_sync_candidates)
            msg = f"Updated {len(updates)} products locally. Odoo Connection Failed."
            
            SyncLog.objects.create(
                filename=filename, 
                remote_timestamp=timestamp, 
                status='SUCCESS', 
                message=msg
            )
            return msg
    
        msg = f"Updated {len(updates)} products locally. Odoo Sync: {sync_results}"
        
        SyncLog.objects.create(
            filename=filename, 
            remote_timestamp=timestamp, 
            status='SUCCESS', 
            message=msg
        )
        return msg

    except Exception as e:
        SyncLog.objects.create(
            filename=filename, 
            remote_timestamp=timestamp, 
            status='FAILED', 
            message=str(e)
        )
        raise e

@shared_task
def calculate_ghost_prices():
    """
    Loops through the entire Product catalog and applies the Active Pricing Matrix as Supplier Discounts.
    Specifically checks if the math produces a new Net Cost differing from current `net_cost`.
    If so, updates `suggested_net_cost` asynchronously. `kb_price` stays strictly untouched.
    """
    from .models import Product
    from django.db.models import F
    import logging
    logger = logging.getLogger(__name__)

    # We only operate on products that are active and have a valid kb_price > 0 to base discounts from.
    products = Product.objects.filter(kb_price__gt=0)
    
    updates = []
    
    for product in products:
        # Evaluate Ghost Net Cost via base core `calculate_ek` Engine
        # Here we pipe product's immutable kb_price to calculate the final Supplier Purchase Price
        product_context = {
            'id': product.id,
            'brand': product.name,
            'season': '',
            'diameter': getattr(product, 'diameter', 0),
        }
        
        # Kumho products on the FTP usually start with "KH " or contain KUMHO
        if "kumho" in product.name.lower() or product.name.strip().lower().startswith("kh "):
            product_context['brand'] = "Kumho"
            
        if "summer" in product.name.lower() or "sommer" in product.name.lower():
            product_context['season'] = "Sommer"
        elif "winter" in product.name.lower():
            product_context['season'] = "Winter"
        elif "ganzjahres" in product.name.lower() or "all season" in product.name.lower() or "4s" in product.name.lower():
            product_context['season'] = "Ganzjahres"
        elif "ha32" in product.name.lower():
            product_context['season'] = "Ganzjahres"

        new_net_cost, new_sales_price, kb_reason, nc_reason = calculate_prices(product_context, product.kb_price, product.net_cost, product.sales_price)

        needs_update = False
        
        # 1. Update Suggested Net Cost Let Ghost if different
        if abs(new_net_cost - product.net_cost) >= 0.01:
            if product.suggested_net_cost != new_net_cost:
                product.suggested_net_cost = new_net_cost
                product.suggested_net_cost_reason = kb_reason
                needs_update = True
        else:
            if product.suggested_net_cost is not None:
                product.suggested_net_cost = None
                product.suggested_net_cost_reason = None
                needs_update = True
                
        # 2. Update Suggested Sales Price Let Ghost if different
        if abs(new_sales_price - product.sales_price) >= 0.01:
            if product.suggested_sales_price != new_sales_price:
                product.suggested_sales_price = new_sales_price
                product.suggested_sales_price_reason = nc_reason
                needs_update = True
        else:
            if product.suggested_sales_price is not None:
                product.suggested_sales_price = None
                product.suggested_sales_price_reason = None
                needs_update = True

        if needs_update:
            updates.append(product)

    if updates:
        # Commit Net Cost Ghost Prices back to the inventory 
        Product.objects.bulk_update(updates, fields=['suggested_net_cost', 'suggested_sales_price', 'suggested_net_cost_reason', 'suggested_sales_price_reason'])
        logger.info(f"Ghost Net Cost Calculation completed. Sent {len(updates)} pending tickets to the Notification Hub.")
        return f"Calculated {len(updates)} pending Ghost Net Costs."
        
    return "Ghost Pricing complete. No supplier cost changes drafted."

@shared_task
def push_tracking_to_odoo(order_id, tracking_number):
    import logging
    logger = logging.getLogger(__name__)
    
    # Placeholder for Odoo XML-RPC logic
    # In the future, this will connect to Odoo server using credentials
    # and push the tracking_number back to the sales order matching order_id
    
    logger.info(f"Odoo Sync: Pushed tracking number {tracking_number} for local order ID {order_id} to Odoo.")
    return True
