from django.shortcuts import render
from .models import Product, Order
from django.db.models import Sum
from django.contrib.auth.decorators import login_required

@login_required
def home(request):
    """
    Dashboard Home View
    """
    # Calculate stats based on Active Stock (simulating FTP availability)
    active_products = Product.objects.filter(stock_quantity__gt=0)
    
    total_products_count = active_products.count() # Active references (EANs)
    total_stock_quantity = active_products.aggregate(Sum('stock_quantity'))['stock_quantity__sum'] or 0
    
    # Low stock: Items with < 10 but > 0
    low_stock_products = active_products.filter(stock_quantity__lt=10).count()
    
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='NEW').count()
    
    context = {
        'total_products': total_products_count,
        'total_stock': total_stock_quantity,
        'low_stock_products': low_stock_products,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
    }
    return render(request, 'inventory/home.html', context)

@login_required
def product_list(request):
    from django.core.paginator import Paginator
    from django.db.models import Q
    
    query = request.GET.get('q', '')
    products = Product.objects.all().order_by('-stock_quantity')
    
    if query:
        # Check for Matchcode (e.g., G2155516 or 2155516)
        import re
        
        # Pattern 1: With Season (e.g. G2155516)
        match_full = re.match(r'^([GWSgws])(\d{3})(\d{2})(\d{1,2})$', query.strip())
        
        # Pattern 2: Without Season (e.g. 2155516)
        match_digits = re.match(r'^(\d{3})(\d{2})(\d{1,2})$', query.strip())
        
        if match_full:
            season_char, width, ratio, diameter = match_full.groups()
            
            # Map Season
            season_char = season_char.upper()
            season_codes = []
            if season_char == 'S': # Summer
                season_codes = ['110', '11m']
            elif season_char == 'W': # Winter
                season_codes = ['210', '21m']
            elif season_char == 'G': # Ganzjahres
                season_codes = ['310']
            
            # Filter by specs + season
            products = products.filter(
                width=int(width),
                ratio=int(ratio),
                diameter=int(diameter)
            )
            if season_codes:
                products = products.filter(specs__product_type__in=season_codes)

        elif match_digits:
            width, ratio, diameter = match_digits.groups()
            # Filter by specs only OR exact SKU if 7 digits
            products = products.filter(
                Q(width=int(width), ratio=int(ratio), diameter=int(diameter)) |
                Q(sku__icontains=query)
            )
            
        else:
            # Standard Search
            products = products.filter(
                Q(sku__icontains=query) |
                Q(name__icontains=query) |
                Q(ean__icontains=query)
            )
        
    
    # 2. Filters
    saison_filter = request.GET.get('saison')
    marke_filter = request.GET.get('marke')
    modell_filter = request.GET.get('modell')
    
    if saison_filter:
        saison_map = {
            'Sommer': ['110', '11m'],
            'Winter': ['210', '21m'],
            'Ganzjahres': ['310']
        }
        if saison_filter in saison_map:
             products = products.filter(specs__product_type__in=saison_map[saison_filter])
            
    if marke_filter:
        if marke_filter.lower() == 'kumho':
             # Kumho often appears as 'KH' in name prefix, or 'Kumho' in brand text
             products = products.filter(Q(specs__brand__icontains='Kumho') | Q(name__startswith='KH '))
        else:
             products = products.filter(Q(specs__brand__icontains=marke_filter) | Q(name__icontains=marke_filter))
        
    if modell_filter:
        # Modell filter value is composite "Design1 Design2" (e.g. "WinterCraft WP52")
        # JSONField filtering is limited, so we split the term and ensure all parts match *either* field
        parts = modell_filter.split()
        if parts:
            query_obj = Q()
            for p in parts:
                # each part must exist in d1 OR d2
                query_obj &= (Q(specs__design_1__icontains=p) | Q(specs__design_2__icontains=p))
            products = products.filter(query_obj)
            
    if request.GET.get('has_suggestion') == 'true':
        products = products.filter(Q(suggested_net_cost__isnull=False) | Q(suggested_sales_price__isnull=False))
        
    # Get options for filters
    # We need to iterate to extract 'calculated' fields like the Admin does
    all_values = Product.objects.all().values('specs', 'name')
    
    brands_set = set()
    patterns_set = set()
    
    for item in all_values:
        specs = item.get('specs') or {}
        name = item.get('name') or ""
        
        # 1. Brand (Marke)
        brand = specs.get('brand_text') or specs.get('brand')
        if not brand and name:
            # Fallback parsing like Admin
            parts = name.strip().split(' ', 1)
            if parts:
                code = parts[0].upper()
                if code == 'KH':
                    brand = "Kumho"
                else:
                    brand = code
        if brand:
            brands_set.add(brand.title()) # Title case for consistency
            
        # 2. Pattern (Modell)
        d1 = specs.get('design_1', '')
        d2 = specs.get('design_2', '')
        pattern = f"{d1} {d2}".strip()
        if pattern:
             patterns_set.add(pattern)

    brands = sorted(brands_set)
    patterns = sorted(patterns_set)
        
    paginator = Paginator(products, 50) # 50 per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    pending_updates_count = Product.objects.filter(Q(suggested_net_cost__isnull=False) | Q(suggested_sales_price__isnull=False)).count()
    
    context = {
        'page_obj': page_obj,
        'query': query,
        'brands': brands,
        'patterns': patterns,
        'current_saison': saison_filter,
        'current_marke': marke_filter,
        'current_modell': modell_filter,
        'pending_updates_count': pending_updates_count,
    }
    return render(request, 'inventory/product_list_final_v3.html', context)

@login_required
def order_list(request):
    from .models import Order
    orders = Order.objects.all().order_by('-created_at')
    return render(request, 'inventory/order_list.html', {'orders': orders})

@login_required
def shipment_list(request):
    from .models import Shipment
    shipments = Shipment.objects.all().order_by('-shipped_at')
    return render(request, 'inventory/shipment_list.html', {'shipments': shipments})

@login_required
def ftp_stock_list(request):
    from .services.kumho_ftp import KumhoFTP
    import datetime
    
    ftp = KumhoFTP()
    stock_data = []
    filename = "Unknown"
    timestamp = "-"

    try:
        ftp.connect()
        filename, timestamp_dt = ftp._get_latest_stock_file()
        
        # Determine actual file modification time remotely
        ftp_mod_time = None
        try:
            mdtm = ftp.ftp.sendcmd(f"MDTM {filename}")
            if mdtm.startswith('213 '):
                ftp_mod_time = datetime.datetime.strptime(mdtm[4:].strip(), "%Y%m%d%H%M%S")
        except:
            pass
            
        if ftp_mod_time:
            timestamp = ftp_mod_time.strftime("%Y-%m-%d %H:%M:%S")
        elif timestamp_dt:
            timestamp = timestamp_dt.strftime("%Y-%m-%d %H:%M:%S")
        else:
            timestamp = "Unknown"
        
        # We want MORE columns than just EAN/Stock for the live view if possible.
        # But `fetch_stock_file` is optimized for sync (only 2 cols).
        # Let's do a raw read here for the "Live View" to show Name/SKU too.
        # Re-using logic from debug scripts
        import io
        import pandas as pd
        
        bio = io.BytesIO()
        ftp.ftp.retrbinary(f'RETR {filename}', bio.write)
        bio.seek(0)
        
        # Parse Raw for Display
        # The HTML template expects list indices: `row.1` (SKU), `row.3`, `row.5` (EAN), `row.7` (Stock), `row.8` (EK Price)
        df_raw = pd.read_csv(
            bio, 
            sep=';', 
            header=None, 
            dtype=str,
            on_bad_lines='skip',
            encoding='ISO-8859-1'
        )
        
        # Clean the stock column (index 4) for safe string comparison in HTML
        if 4 in df_raw.columns:
            # Output "49" instead of "49.000 "
            df_raw[4] = df_raw[4].fillna("0").str.replace(',', '.').str.split('.').str[0].str.strip()
            
        stock_data = df_raw.fillna("").values.tolist()
        
    except Exception as e:
        stock_data = []
        filename = f"Error: {str(e)}"

    from .models import SyncLog
    last_sync = SyncLog.objects.filter(status='SUCCESS').order_by('-created_at').first()
    fetch_time = last_sync.created_at.strftime("%Y-%m-%d %H:%M:%S") if last_sync else "Never"

    context = {
        'stock_data': stock_data,
        'filename': filename,
        'timestamp': timestamp,
        'fetch_time': fetch_time,
        'ftp_host': ftp.host,
    }
    return render(request, 'inventory/ftp_stock_list.html', context)

from django.shortcuts import get_object_or_404

@login_required
def product_detail(request, sku):
    product = get_object_or_404(Product, sku=sku)
    return render(request, 'inventory/product_detail.html', {'product': product})

from django.http import HttpResponse
from django.views.decorators.http import require_POST
from django.views.generic import CreateView
from django.contrib.auth.mixins import UserPassesTestMixin
from django.urls import reverse_lazy
from .forms import ProductForm

@login_required
@require_POST
def approve_price(request, sku, price_type):
    from .models import ProductPriceHistory
    product = get_object_or_404(Product, sku=sku)
    if price_type == 'net_cost' and product.suggested_net_cost:
        old_price = product.net_cost
        product.net_cost = product.suggested_net_cost
        product.suggested_net_cost = None
        product.save()
        ProductPriceHistory.objects.create(
            product=product,
            user=request.user,
            price_type='net_cost',
            old_kb_price=old_price,
            new_kb_price=product.net_cost
        )
        return HttpResponse(f'<span class="fw-bold text-dark">{product.net_cost} €</span>')
    elif price_type == 'sales_price' and product.suggested_sales_price:
        old_price = product.sales_price
        product.sales_price = product.suggested_sales_price
        product.suggested_sales_price = None
        product.save()
        ProductPriceHistory.objects.create(
            product=product,
            user=request.user,
            price_type='sales_price',
            old_kb_price=old_price,
            new_kb_price=product.sales_price
        )
        return HttpResponse(f'<span class="fw-bold text-dark">{product.sales_price} €</span>')
    return HttpResponse('')

@login_required
@require_POST
def reject_price(request, sku, price_type):
    from .models import PriceRejectionLog
    product = get_object_or_404(Product, sku=sku)
    
    if price_type == 'net_cost' and product.suggested_net_cost:
        PriceRejectionLog.objects.create(
            product=product,
            user=request.user,
            price_type='net_cost',
            rejected_price=product.suggested_net_cost
        )
        product.suggested_net_cost = None
        product.save()
        return HttpResponse(f'<span class="fw-bold text-dark">{product.net_cost} €</span>')
        
    elif price_type == 'sales_price' and product.suggested_sales_price:
        PriceRejectionLog.objects.create(
            product=product,
            user=request.user,
            price_type='sales_price',
            rejected_price=product.suggested_sales_price
        )
        product.suggested_sales_price = None
        product.save()
        return HttpResponse(f'<span class="fw-bold text-dark">{product.sales_price} €</span>')
        
    return HttpResponse('')

@login_required
@require_POST
def bulk_approve_prices(request):
    from .models import ProductPriceHistory
    price_type = request.GET.get('type')
    
    # Approve pending net costs
    if price_type == 'net_cost' or not price_type:
        pending_net = Product.objects.filter(suggested_net_cost__isnull=False)
        for p in pending_net:
            old_price = p.net_cost
            p.net_cost = p.suggested_net_cost
            p.suggested_net_cost = None
            p.save()
            ProductPriceHistory.objects.create(
                product=p, user=request.user, price_type='net_cost',
                old_kb_price=old_price, new_kb_price=p.net_cost
            )
            
    # Approve pending sales prices
    if price_type == 'sales_price' or not price_type:
        pending_sales = Product.objects.filter(suggested_sales_price__isnull=False)
        for p in pending_sales:
            old_price = p.sales_price
            p.sales_price = p.suggested_sales_price
            p.suggested_sales_price = None
            p.save()
            ProductPriceHistory.objects.create(
                product=p, user=request.user, price_type='sales_price',
                old_kb_price=old_price, new_kb_price=p.sales_price
            )
        
    from django.shortcuts import redirect
    from django.contrib import messages
    messages.success(request, "All pending pricing updates have been approved and synchronized.")
    return redirect('product_list')

@login_required
@require_POST
def bulk_reject_prices(request):
    from .models import PriceRejectionLog
    from django.db.models import Q
    price_type = request.GET.get('type')
    
    logs = []
    
    if price_type == 'net_cost' or not price_type:
        pending_net = Product.objects.filter(suggested_net_cost__isnull=False)
        for p in pending_net:
            logs.append(PriceRejectionLog(
                product=p, user=request.user, price_type='net_cost', rejected_price=p.suggested_net_cost
            ))
            p.suggested_net_cost = None
        Product.objects.bulk_update(pending_net, fields=['suggested_net_cost'])
            
    if price_type == 'sales_price' or not price_type:
        pending_sales = Product.objects.filter(suggested_sales_price__isnull=False)
        for p in pending_sales:
            logs.append(PriceRejectionLog(
                product=p, user=request.user, price_type='sales_price', rejected_price=p.suggested_sales_price
            ))
            p.suggested_sales_price = None
        Product.objects.bulk_update(pending_sales, fields=['suggested_sales_price'])
            
    if logs:
        PriceRejectionLog.objects.bulk_create(logs)
    
    from django.shortcuts import redirect
    from django.contrib import messages
    messages.success(request, "All pending pricing updates have been rejected.")
    return redirect('product_list')

@login_required
def price_history_dashboard(request):
    from .models import ProductPriceHistory, PriceRejectionLog
    approvals = ProductPriceHistory.objects.all().order_by('-changed_at')
    rejections = PriceRejectionLog.objects.all().order_by('-created_at')
    
    return render(request, 'inventory/price_history.html', {
        'approvals': approvals,
        'rejections': rejections
    })

@login_required
@require_POST
def revert_price_action(request, history_id):
    from .models import ProductPriceHistory
    
    history = get_object_or_404(ProductPriceHistory, id=history_id)
    if not history.is_reverted:
        product = history.product
        if history.price_type == 'net_cost':
            product.net_cost = history.old_kb_price
        elif history.price_type == 'sales_price':
            product.sales_price = history.old_kb_price
        product.save()
        
        history.is_reverted = True
        history.save()
        
    return HttpResponse('<span class="badge bg-secondary rounded-pill px-3 py-2"><i class="fas fa-undo me-1"></i> Reverted</span>')

from django.views.generic import CreateView
from django.contrib.auth.mixins import UserPassesTestMixin
from django.urls import reverse_lazy
from .forms import ProductForm

class StaffRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        user = self.request.user
        return user.is_authenticated and (user.is_staff or user.is_superuser)
        
    def handle_no_permission(self):
        from django.shortcuts import redirect
        return redirect('home')

class ProductCreateView(StaffRequiredMixin, CreateView):
    model = Product
    form_class = ProductForm
    template_name = 'inventory/product_form.html'
    success_url = reverse_lazy('product_list')
    
    def form_valid(self, form):
        from django.contrib import messages
        messages.success(self.request, "Manual product added successfully. You can now configure its pricing or await automated integrations.")
        return super().form_valid(form)

