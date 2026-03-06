"""
MarginOps Bridge API
====================
Two server-to-server endpoints used exclusively by the MarginOps pricing engine.

Authentication: X-API-Key header must match MARGINOPS_API_KEY in .env

Endpoints
---------
GET  /api/marginops/products/
    Returns all products that have an EAN, with their current stock + net_cost.
    MarginOps reads this to keep its Products table in sync before scraping.

POST /api/marginops/push-price/
    Receives a suggested_sales_price for an EAN calculated by MarginOps.
    Writes it to Product.suggested_sales_price so staff can review + approve
    via the existing approval workflow.
"""

import json
import re

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import Product


def _check_api_key(request) -> bool:
    expected = getattr(settings, "MARGINOPS_API_KEY", "")
    if not expected:
        return False
    return request.headers.get("X-API-Key", "") == expected


# ── GET /api/marginops/products/ ───────────────────────────────────────────

@require_http_methods(["GET"])
def export_products(request):
    """
    Export all products that have an EAN.
    Used by MarginOps to sync cost + stock before running the pricing engine.
    """
    if not _check_api_key(request):
        return JsonResponse({"error": "Unauthorized — invalid or missing X-API-Key"}, status=401)

    qs = (
        Product.objects
        .filter(ean__isnull=False)
        .exclude(ean="")
        .values(
            "ean", "sku", "name", "stock_quantity", "net_cost", "sales_price",
            "width", "ratio", "diameter", "load_index", "speed_index", "specs",
        )
    )
    products = list(qs)

    # Ensure decimal fields are serialisable as floats; expand specs JSONB
    for p in products:
        p["net_cost"]    = float(p["net_cost"])
        p["sales_price"] = float(p["sales_price"])
        specs = p.get("specs") or {}
        p["model"]            = specs.get("design_1", "")
        _pt_raw = str(specs.get("product_type", "") or "").strip()
        _pt_m   = re.match(r'(\d+)', _pt_raw)
        _pt_int = int(_pt_m.group(1)) if _pt_m else 0
        p["saison"] = {110: "Summer", 210: "Winter", 310: "All-Season"}.get(_pt_int, "")
        p["fuel_efficiency"]  = specs.get("fuel_efficiency", "")
        p["wet_grip"]         = specs.get("wet_grip", "")
        p["noise_level"]      = specs.get("noise_level", "")
        del p["specs"]

    return JsonResponse({"products": products, "count": len(products)})


# ── POST /api/marginops/push-price/ ────────────────────────────────────────

@csrf_exempt
@require_http_methods(["POST"])
def push_price(request):
    """
    Receive a MarginOps price suggestion for a single EAN.
    Writes to Product.suggested_sales_price + suggested_sales_price_reason.
    The existing staff approval UI handles the approve/reject step.
    """
    if not _check_api_key(request):
        return JsonResponse({"error": "Unauthorized — invalid or missing X-API-Key"}, status=401)

    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, ValueError):
        return JsonResponse({"error": "Invalid JSON body"}, status=400)

    ean    = str(data.get("ean", "")).strip()
    price  = data.get("suggested_sales_price")
    reason = str(data.get("reason", "MarginOps suggestion"))

    if not ean:
        return JsonResponse({"error": "'ean' is required"}, status=400)
    if price is None:
        return JsonResponse({"error": "'suggested_sales_price' is required"}, status=400)

    try:
        price = float(price)
    except (TypeError, ValueError):
        return JsonResponse({"error": "'suggested_sales_price' must be a number"}, status=400)

    if price <= 0:
        return JsonResponse({"error": "'suggested_sales_price' must be > 0"}, status=400)

    updated = Product.objects.filter(ean=ean).update(
        suggested_sales_price=price,
        suggested_sales_price_reason=reason,
    )

    if updated == 0:
        return JsonResponse({"error": f"No product found with EAN {ean}"}, status=404)

    return JsonResponse({
        "status":                "ok",
        "ean":                   ean,
        "suggested_sales_price": price,
        "reason":                reason,
        "products_updated":      updated,
    })
