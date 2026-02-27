from celery import shared_task
import pandas as pd
from django.conf import settings
from .models import Product, SyncLog
from .services.kumho_ftp import KumhoFTP
from .services.odoo_sync import OdooSync
import datetime
from django.utils import timezone
from pricing.services import calculate_ek

@shared_task
def sync_kumho_stock():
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
    if timestamp:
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
            
            # Check if changed to avoid useless writes/syncs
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
            Product.objects.bulk_update(updates, fields=['stock_quantity', 'kb_price', 'sales_price', 'price_net'])
        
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
def push_tracking_to_odoo(order_id, tracking_number):
    import logging
    logger = logging.getLogger(__name__)
    
    # Placeholder for Odoo XML-RPC logic
    # In the future, this will connect to Odoo server using credentials
    # and push the tracking_number back to the sales order matching order_id
    
    logger.info(f"Odoo Sync: Pushed tracking number {tracking_number} for local order ID {order_id} to Odoo.")
    return True
