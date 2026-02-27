from django.contrib import admin
from django.urls import path
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils.html import format_html
from django import forms
from django.db.models import Q, Sum
from .models import Product, Order, Shipment, Supplier
# from .tasks import process_kumho_inventory_feed
import pandas as pd
import io

class CsvImportForm(forms.Form):
    csv_file = forms.FileField()
    delimiter = forms.ChoiceField(choices=[(';', 'Semicolon (;)'), (',', 'Comma (,)'), ('\t', 'Tab')], initial=';')
    skiprows = forms.IntegerField(initial=2, min_value=0, help_text="Number of rows to skip at the start of the file (e.g. for metadata headers)")

class SaisonFilter(admin.SimpleListFilter):
    title = 'Saison'
    parameter_name = 'saison'

    def lookups(self, request, model_admin):
        return (
            ('summer', 'Sommer'),
            ('winter', 'Winter'),
            ('all_season', 'Ganzjahres'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'summer':
            return queryset.filter(specs__product_type__in=['110', '11m'])
        if self.value() == 'winter':
            return queryset.filter(specs__product_type__in=['210', '21m'])
        if self.value() == 'all_season':
            return queryset.filter(specs__product_type='310')

class XLFilter(admin.SimpleListFilter):
    title = 'Verstärkte (XL)'
    parameter_name = 'xl'

    def lookups(self, request, model_admin):
        return (
            ('yes', 'Yes'),
            ('no', 'No'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'yes':
            # Check specs for 'rfd' or 'XL' in name
            return queryset.filter(Q(specs__rfd__icontains='XL') | Q(name__icontains='XL'))
        if self.value() == 'no':
             return queryset.exclude(Q(specs__rfd__icontains='XL') | Q(name__icontains='XL'))

class ROFFilter(admin.SimpleListFilter):
    title = 'Run Flat (ROF)'
    parameter_name = 'rof'

    def lookups(self, request, model_admin):
        return (
            ('yes', 'Yes'),
            ('no', 'No'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'yes':
             return queryset.filter(Q(specs__design_2__icontains='XRP') | Q(name__icontains='ROF'))
        if self.value() == 'no':
             return queryset.exclude(Q(specs__design_2__icontains='XRP') | Q(name__icontains='ROF'))

class MarkeFilter(admin.SimpleListFilter):
    title = 'Marke'
    parameter_name = 'marke'

    def lookups(self, request, model_admin):
        # dynamic lookups based on existing brands
        # For efficiency, we might want to hardcode major ones or cache this
        return (
            ('KUMHO', 'Kumho'),
            ('MICHELIN', 'Michelin'),
            ('CONTINENTAL', 'Continental'),
            ('BRIDGESTONE', 'Bridgestone'),
            ('GOODYEAR', 'Goodyear'),
            ('PIRELLI', 'Pirelli'),
            ('HANKOOK', 'Hankook'),
            # Add more as needed
        )

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(Q(specs__brand__icontains=self.value()) | Q(name__icontains=self.value()))

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    # Simplified List View
    list_display = ('get_artikel', 'ean', 'get_marke', 'get_dimensionen', 'get_modell', 'get_saison', 'get_stock_display', 'net_cost')
    
    # Refined limits/filters as requested
    list_filter = (SaisonFilter, MarkeFilter, 'stock_quantity')
    search_fields = ('sku', 'name', 'ean')
    change_list_template = "inventory/product_change_list.html"

    class Media:
        css = {
            'all': ('css/admin_custom.css?v=2',)
        }

    # Detail View Configuration
    readonly_fields = ('get_noise', 'get_rolling', 'get_wet', 'get_verstarke', 'get_rof', 'updated_at', 'get_marke', 'get_dimensionen', 'get_modell', 'get_saison')
    
    fieldsets = (
        ('Core Info', {
            'fields': ('sku', 'ean', 'name', 'stock_quantity', 'price_net')
        }),
        ('Technical Specs (Read Only)', {
            'fields': (
                'get_dimensionen', 'get_marke', 'get_modell', 'get_saison',
                'get_noise', 'get_rolling', 'get_wet', 'get_verstarke', 'get_rof'
            )
        }),
        ('Raw Data', {
            'classes': ('collapse',),
            'fields': ('specs', 'width', 'ratio', 'diameter', 'load_index', 'speed_index', 'updated_at')
        }),
    )

    def get_search_results(self, request, queryset, search_term):
        # 1. Custom Matchcode Search
        # Pattern: G2152517 (Season, Width, Ratio, Diameter)
        import re
        match = re.match(r'^([GWSgws])(\d{3})(\d{2})(\d{1,2})$', search_term.strip())
        
        if match:
            season_char, width, ratio, diameter = match.groups()
            
            # Map Season
            season_char = season_char.upper()
            season_codes = []
            if season_char == 'S': # Summer
                season_codes = ['110', '11m']
            elif season_char == 'W': # Winter
                season_codes = ['210', '21m']
            elif season_char == 'G': # Ganzjahres
                season_codes = ['310']
            
            # Apply Filter
            if season_codes:
                queryset = queryset.filter(
                    specs__product_type__in=season_codes,
                    width=int(width),
                    ratio=int(ratio),
                    diameter=int(diameter) # Filters integer 17, ignoring "R", "ZR" etc.
                )
                return queryset, False # distinct=False

        # 2. Default Search
        return super().get_search_results(request, queryset, search_term)

    def get_stock_display(self, obj):
        """Displays total stock. Groups by EAN, then Name, then Physical Specs."""
        # 1. Try EAN Grouping
        if obj.ean:
            siblings_ean = Product.objects.filter(ean=obj.ean)
            if siblings_ean.count() > 1:
                total = siblings_ean.aggregate(Sum('stock_quantity'))['stock_quantity__sum'] or 0
                return format_html('<span title="Sum of {} variants with same EAN">{}</span>', siblings_ean.count(), total)

        # 2. Try Name Grouping
        siblings_name = Product.objects.filter(name=obj.name)
        if siblings_name.count() > 1:
            total = siblings_name.aggregate(Sum('stock_quantity'))['stock_quantity__sum'] or 0
            return format_html('<span title="Sum of {} variants with same Name">{}</span>', siblings_name.count(), total)

        # 3. Try Physical Attributes Grouping (The "Same Tire" logic)
        # Match: Width, Ratio, Diameter, Load, Speed, Pattern (Design)
        pattern = (obj.specs or {}).get('design', '')
        if pattern and obj.width and obj.ratio and obj.diameter:
            siblings_specs = Product.objects.filter(
                width=obj.width,
                ratio=obj.ratio,
                diameter=obj.diameter,
                load_index=obj.load_index,
                speed_index=obj.speed_index,
                specs__design=pattern
            )
            if siblings_specs.count() > 1:
                total = siblings_specs.aggregate(Sum('stock_quantity'))['stock_quantity__sum'] or 0
                return format_html(
                    '<span title="Sum of {} variants with same Specs (Pattern/Size)">{}</span>', 
                    siblings_specs.count(), total
                )

        return obj.stock_quantity
    get_stock_display.short_description = "Stock (Quantity)"
    get_stock_display.admin_order_field = 'stock_quantity'

    def get_artikel(self, obj):
        return obj.sku
    get_artikel.short_description = "Artikel"
    get_artikel.admin_order_field = 'sku'

    def get_noise(self, obj):
        return (obj.specs or {}).get('noise_performance', '')
    get_noise.short_description = "Geräuschemission (Dezibel)"

    def get_rolling(self, obj):
        return (obj.specs or {}).get('rolling_resistance', '')
    get_rolling.short_description = "Kraftstoffeffizienz"

    def get_wet(self, obj):
        return (obj.specs or {}).get('wet_grip', '')
    get_wet.short_description = "Nasshaftung"

    def get_verstarke(self, obj):
        # "If XL is written in Dimension column" -> Check if XL is in the constructed dimension string or specs
        dim = self.get_dimensionen(obj)
        return "Yes" if "XL" in dim else "No"
    get_verstarke.short_description = "Verstärkte"

    def get_rof(self, obj):
        # "If ROF is written..."
        return "Yes" if (obj.specs or {}).get('rfd') == 'Y' else "No"
    get_rof.short_description = "Run on Flat"

    def get_saison(self, obj):
        specs = obj.specs or {}
        # Try to get PRODUCT_TYPE
        ptype = specs.get('product_type', '')
        ptype = str(ptype).strip()
        
        mapping = {
            '110': 'Sommer',
            '11m': 'Sommer',
            '210': 'Winter',
            '21m': 'Winter',
            '310': 'Ganzjahres'
            # 300, 400, 500, 600, 700, 11n, 50n, A00, B00, C00 -> Empty (default)
        }
        return mapping.get(ptype, '')
    get_saison.short_description = "Saison"
    search_fields = ('sku', 'name', 'ean')
    change_list_template = "inventory/product_change_list.html"

    def get_marke(self, obj):
        # Try to get from specs first
        specs = obj.specs or {}
        brand = specs.get('brand_text') or specs.get('brand')
        if brand:
            return brand

        # Fallback to Name parsing
        if not obj.name:
            return ""
        parts = obj.name.split(' ', 1)
        if parts:
            code = parts[0].upper()
            if code == 'KH':
                return "Kumho"
            return code
        return ""
    get_marke.short_description = "Marke"

    def get_dimensionen(self, obj):
        specs = obj.specs or {}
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
        part2_components = [const, rim, comm_mark]
        part2 = "".join([c for c in part2_components if c])
        
        # 3. 99T (LI1SP1)
        part3 = f"{li1}{sp1}" if li1 or sp1 else ""
        
        # Join with spaces: 215/65 R17 99T TL XL
        parts = [p for p in [part1, part2, part3, tltt, rfd] if p]
        return " ".join(parts)
        
    get_dimensionen.short_description = "Dimensionen"

    def get_modell(self, obj):
        specs = obj.specs or {}
        # Template: DESIGN_1 DESIGN_2
        d1 = specs.get('design_1', '')
        d2 = specs.get('design_2', '')
        
        parts = [p for p in [d1, d2] if p]
        return " ".join(parts)
        
    get_modell.short_description = "Modell"

    def get_urls(self):
        urls = super().get_urls()
        my_urls = [
            path('import-pricat/', self.admin_site.admin_view(self.import_pricat), name='import_pricat'),
            path('missing-eans/', self.admin_site.admin_view(self.missing_eans_view), name='product_missing_eans'),
        ]
        return my_urls + urls

    def missing_eans_view(self, request):
        from .services.kumho_ftp import KumhoFTP
        context = dict(
           self.admin_site.each_context(request),
        )
        context['opts'] = self.model._meta
        context['title'] = "Missing EANs Report"
        
        try:
            ftp = KumhoFTP()
            df = ftp.fetch_stock_file()
            
            # FTP EANs
            ftp_eans = set(df['ean'].dropna().astype(str).str.strip())
            
            # DB EANs
            db_eans = set(Product.objects.exclude(ean__isnull=True).exclude(ean='').values_list('ean', flat=True))
            
            # Missing EANs
            missing_eans = ftp_eans - db_eans
            
            # Prepare data for template
            missing_data = []
            if missing_eans:
                # Filter DF for missing EANs
                missing_rows = df[df['ean'].isin(missing_eans)]
                # Convert to list of dicts
                missing_data = missing_rows.to_dict('records')
                
            context['missing_products'] = missing_data
            context['ftp_count'] = len(ftp_eans)
            context['db_count'] = len(db_eans)
            context['missing_count'] = len(missing_eans)
            
        except Exception as e:
            context['error'] = str(e)
            
        return render(request, "inventory/missing_eans.html", context)

    def changelist_view(self, request, extra_context=None):
        response = super().changelist_view(request, extra_context)
        
        # Calculate Total Stock for the current filtered queryset
        try:
            # response.context_data might be None if it's a redirect or not a TemplateResponse
            if hasattr(response, 'context_data') and response.context_data:
                cl = response.context_data.get('cl')
                if cl:
                    queryset = cl.queryset
                    total_stock = queryset.aggregate(Sum('stock_quantity'))['stock_quantity__sum'] or 0
                    response.context_data['total_stock'] = total_stock
        except Exception:
            pass
            
        return response

    def import_pricat(self, request):
        from pricing.services import calculate_ek
        from decimal import Decimal
        
        if request.method == "POST":
            form = CsvImportForm(request.POST, request.FILES)
            if form.is_valid():
                csv_file = request.FILES["csv_file"]
                delimiter = form.cleaned_data["delimiter"]
                try:
                    content = csv_file.read()
                    skip_rows_count = form.cleaned_data['skiprows']
                    
                    # Robust parsing: 
                    # - skip bad lines
                    # - use python engine
                    # - encoding: ISO-8859-1 for German Windows CSVs
                    # - skiprows: from form
                    df = pd.read_csv(
                        io.BytesIO(content), 
                        sep=delimiter, 
                        dtype=str, 
                        on_bad_lines='skip', 
                        engine='python',
                        encoding='ISO-8859-1', # Fix for 0xa0 / German chars
                        skiprows=skip_rows_count             # Fix verify header start
                    )
                    
                    # Normalize headers
                    df.columns = [c.lower().strip() for c in df.columns]
                    
                    updated_count = 0
                    for _, row in df.iterrows():
                        # Support various column names
                        sku = row.get('sku') or row.get('item number') or row.get('artikelnummer') or row.get('supplier_code')
                        
                        if sku:
                            # Clean up the row data (remove nan/None)
                            clean_row = {k: v for k, v in row.to_dict().items() if pd.notna(v) and v != ''}

                            # Parse numeric fields safely
                            # Price: try 'gross_price' first as requested, then others
                            price_raw = row.get('gross_price') or row.get('price') or row.get('preis') or '0'
                            
                            # Description
                            description = row.get('description_1') or row.get('description') or row.get('bezeichnung') or f"Product {sku}"
                            
                            # Stock - 'pos' might be quantity, but defaulting to 0 if unsure. 
                            # User can clarify if 'pos' or 'reserved' or others imply stock.
                            stock_raw = row.get('stock') or row.get('bestand') or '0'

                            # Tyre Specifics
                            width = row.get('width_mm')
                            ratio = row.get('aspect_ratio')
                            diameter = row.get('rim_inch')
                            load_index = row.get('li1')
                            speed_index = row.get('sp1')
                            comm_mark = row.get('comm_mark') # Capture comm_mark
                            
                            try:
                                stock_val = int(float(str(stock_raw).replace(',', '.')))
                            except:
                                stock_val = 0
                                
                            try:
                                price_val = Decimal(str(price_raw).replace(',', '.'))
                            except:
                                price_val = Decimal('0.00')

                            # Calculate Net Cost based on Pricing Engine 
                            season_raw = clean_row.get('season') or clean_row.get('saison') or ''
                            p_data = {'brand': 'Kumho', 'season': season_raw, 'diameter': int(diameter) if diameter and str(diameter).isdigit() else 0}
                            calculated_net_cost = calculate_ek(p_data, price_val)

                            Product.objects.update_or_create(
                                sku=sku,
                                defaults={
                                    'stock_quantity': stock_val,
                                    'kb_price': price_val,
                                    'net_cost': calculated_net_cost,
                                    'name': description,
                                    'ean': str(row.get('ean')).strip().replace('.0', '') if pd.notna(row.get('ean')) else None,
                                    
                                    # Tyre Specs (stored in model fields for easier querying if needed, but primarily reliance on specs now)
                                    'width': int(width) if width and str(width).isdigit() else None,
                                    'ratio': int(ratio) if ratio and str(ratio).isdigit() else None,
                                    'diameter': int(diameter) if diameter and str(diameter).isdigit() else None,
                                    'load_index': load_index,
                                    'speed_index': speed_index,
                                    
                                    # Full Data
                                    'specs': clean_row
                                }
                            )
                            updated_count += 1

                    if updated_count == 0:
                        debug_info = f"Columns found: {list(df.columns)}. First row: {df.iloc[0].to_dict() if not df.empty else 'Empty'}"
                        self.message_user(request, f"Import Successful but 0 items processed. (Skipped bad lines). Debug info: {debug_info}", level=messages.WARNING)
                    else:
                        from inventory.tasks import sync_kumho_stock
                        sync_kumho_stock.delay(force=True)
                        self.message_user(request, f"Import Successful: Processed {updated_count} items. Live FTP Stock Sync triggered in background.")
                    return redirect("..")
                except Exception as e:
                    self.message_user(request, f"Error importing CSV: {str(e)}", level=messages.ERROR)
        
        form = CsvImportForm()
        payload = {"form": form}
        return render(request, "admin/csv_form.html", payload)

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_id_tyre24', 'customer_name', 'status', 'total_amount', 'created_at')
    list_filter = ('status',)
    readonly_fields = ('workflow_state',)

@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = ('tracking_number', 'order', 'carrier', 'shipped_at')

admin.site.register(Supplier)
