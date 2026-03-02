from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.models import User

class Supplier(models.Model):
    name = models.CharField(max_length=100)
    api_endpoint = models.URLField(blank=True, null=True)
    contact_email = models.EmailField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name

class Product(models.Model):
    # Core Identifiers
    sku = models.CharField(max_length=50, unique=True, help_text="Kumho SKU", db_index=True)
    ean = models.CharField(max_length=13, blank=True, null=True, db_index=True, verbose_name="EAN")
    name = models.CharField(max_length=255)
    
    # Inventory Data
    stock_quantity = models.IntegerField(default=0)
    kb_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="Raw Kumho PRICAT List Price")
    net_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="Purchase Price (KB Price - Discounts)")
    sales_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="Selling Price synced to Odoo/Tyre24")
    currency = models.CharField(max_length=3, default='EUR')
    
    # Ghost Pricing Caches
    suggested_net_cost = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, help_text="Pending Internal Rule Calculation")
    suggested_net_cost_reason = models.CharField(max_length=255, blank=True, null=True)
    suggested_sales_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, help_text="Pending MarginOps Suggestion")
    suggested_sales_price_reason = models.CharField(max_length=255, blank=True, null=True)
    
    # Integration
    odoo_product_id = models.IntegerField(blank=True, null=True, help_text="ID in Odoo")

    # Tire Specifics (Structured)
    width = models.IntegerField(blank=True, null=True)
    ratio = models.IntegerField(blank=True, null=True)
    diameter = models.IntegerField(blank=True, null=True)
    load_index = models.CharField(max_length=10, blank=True, null=True)
    speed_index = models.CharField(max_length=5, blank=True, null=True)
    dot_year = models.IntegerField(help_text="Year of manufacture", blank=True, null=True)
    
    # Extended Data
    specs = models.JSONField(default=dict, blank=True, help_text="Extra specs like Fuel Efficiency, Noise Level")
    
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['width', 'ratio', 'diameter']),
        ]

    def __str__(self):
        return f"{self.sku} - {self.name} (Stock: {self.stock_quantity})"

    def get_dimension_display(self):
        specs = self.specs or {}
        # Template: WIDTH_MM/ASPECT_RATIO CONSTRUCTIONRIM_INCH LI1SP1 TL/TT RFD
        
        width = specs.get('width_mm', '')
        ratio = specs.get('aspect_ratio', '')
        # Construction usually R, Rim usually integer.
        const = specs.get('construction_1', '') 
        rim = specs.get('rim_inch', '')
        comm_mark = specs.get('comm_mark', '')
        
        li1 = specs.get('li1', '')
        sp1 = specs.get('sp1', '')
        
        tltt = specs.get('tl/tt', '')
        rfd = specs.get('rfd', '')
        
        # Build the parts
        # 1. 215/65 OR 215 if ratio missing
        if width and ratio:
            part1 = f"{width}/{ratio}"
        elif width:
            part1 = f"{width}"
        else:
            part1 = ""
        
        # 2. R17C (CONSTRUCTION + RIM_INCH + COMM_MARK)
        part2_components = [str(const) if const else '', str(rim) if rim else '', str(comm_mark) if comm_mark else '']
        part2 = "".join([c for c in part2_components if c])
        
        # 3. 99T (LI1SP1)
        part3 = f"{li1}{sp1}" if li1 or sp1 else ""
        
        # Join with spaces: 215/65 R17 99T TL XL
        parts = [p for p in [part1, part2, part3, tltt, rfd] if p]
        return " ".join(parts)

    def get_model_display(self):
        specs = self.specs or {}
        # Template: DESIGN_1 DESIGN_2
        d1 = specs.get('design_1', '')
        d2 = specs.get('design_2', '')
        
        parts = [p for p in [d1, d2] if p]
        return " ".join(parts)

    def get_season_display(self):
        specs = self.specs or {}
        pt = str(specs.get('product_type', ''))
        
        if pt in ['110', '11m']:
            return 'Sommer'
        if pt in ['210', '21m']:
            return 'Winter'
        if pt == '310':
            return 'Ganzjahres'
        return '-'

    @property
    def gurtmass_details(self):
        import math
        
        width_mm = self.width
        ratio_pct = self.ratio if self.ratio else 80
        diameter_in = self.diameter
        
        if not width_mm or not diameter_in:
            return None
            
        width_cm = width_mm / 10.0
        sidewall_cm = width_cm * (ratio_pct / 100.0)
        rim_cm = diameter_in * 2.54
        tire_diameter_cm = rim_cm + (2 * sidewall_cm)
        
        tire_circumference_cm = tire_diameter_cm * math.pi
        rolling_circumference_cm = tire_circumference_cm * 0.97
        
        # Standard Girth for single tire parcel without box:
        # Length (Dia) + 2*Width + 2*Height (Dia)
        courier_girth_cm = int(round(tire_diameter_cm + (2 * width_cm) + (2 * tire_diameter_cm)))
        
        return {
            'width_cm': round(width_cm, 1),
            'sidewall_cm': round(sidewall_cm, 1),
            'rim_cm': round(rim_cm, 1),
            'tire_diameter_cm': round(tire_diameter_cm, 1),
            'tire_circumference_cm': round(tire_circumference_cm, 1),
            'rolling_circumference_cm': round(rolling_circumference_cm, 1),
            'courier_girth_cm': courier_girth_cm,
        }

class Order(models.Model):
    class Status(models.TextChoices):
        NEW = 'NEW', _('New')
        PROCESSING = 'PROCESSING', _('Processing')
        SHIPPED = 'SHIPPED', _('Shipped')
        CANCELLED = 'CANCELLED', _('Cancelled')
        ERROR = 'ERROR', _('Error')

    order_id_tyre24 = models.CharField(max_length=50, unique=True, db_index=True)
    customer_name = models.CharField(max_length=255)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW, db_index=True)
    
    # LangGraph State Tracking
    workflow_state = models.JSONField(default=dict, help_text="Current state of logic flow", blank=True)
    workflow_history = models.JSONField(default=list, blank=True, help_text="History of state transitions")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Order {self.order_id_tyre24} - {self.status}"

class Shipment(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='shipment')
    tracking_number = models.CharField(max_length=100, db_index=True)
    carrier = models.CharField(max_length=50, default='DPD')
    shipped_at = models.DateTimeField(auto_now_add=True)
    packet_number_kumho = models.CharField(max_length=100, blank=True, null=True)
    
    label_url = models.URLField(blank=True, null=True)

    def __str__(self):
        return f"Shipment {self.tracking_number} for {self.order.order_id_tyre24}"

class SyncLog(models.Model):
    filename = models.CharField(max_length=255)
    remote_timestamp = models.DateTimeField(null=True, blank=True, help_text="Timestamp of the file on FTP server")
    status = models.CharField(max_length=50, choices=[
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
        ('SKIPPED', 'Skipped (No Change)')
    ], default='SUCCESS')
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.created_at.strftime('%Y-%m-%d %H:%M')} - {self.status} ({self.filename})"

class ProductPriceHistory(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='price_history')
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='price_approvals')
    price_type = models.CharField(max_length=20, choices=[('net_cost', 'Net Cost'), ('sales_price', 'Sales Price')], default='net_cost')
    old_kb_price = models.DecimalField(max_digits=10, decimal_places=2)
    new_kb_price = models.DecimalField(max_digits=10, decimal_places=2)
    is_reverted = models.BooleanField(default=False)
    changed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-changed_at']
        
    def __str__(self):
        return f"{self.product.sku}: {self.old_kb_price} -> {self.new_kb_price}"

class PriceRejectionLog(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='rejections')
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='price_rejections')
    price_type = models.CharField(max_length=20, choices=[('net_cost', 'Net Cost'), ('sales_price', 'Sales Price')])
    rejected_price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product.sku} rejected {self.price_type} {self.rejected_price}"
