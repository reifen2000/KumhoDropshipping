from celery import shared_task
import pandas as pd
from django.conf import settings
from .models import Product, SyncLog
from .services.kumho_ftp import KumhoFTP
from .services.odoo_sync import OdooSync
import datetime
from django.utils import timezone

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
            if product.stock_quantity != new_stock:
                product.stock_quantity = new_stock
                # Logic: Calculate Sales Price (Cost + Margin)
                if product.kb_price > 0:
                    product.sales_price = product.kb_price * 1.20 # Example 20% margin
                    product.price_net = product.sales_price
                
                updates.append(product)
                odoo_sync_candidates.append(product)
    
        if updates:
            Product.objects.bulk_update(updates, fields=['stock_quantity', 'sales_price', 'price_net'])
        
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
