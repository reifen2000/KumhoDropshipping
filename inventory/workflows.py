from typing import TypedDict, Literal, Optional
from langgraph.graph import StateGraph, END
from .models import Order, Product

class OrderState(TypedDict):
    order_id: str
    sku: str
    quantity: int
    stock_source: Optional[Literal['LOCAL', 'KUMHO', 'NONE']]
    error: Optional[str]

# --- Nodes ---

def check_stock(state: OrderState):
    """Checks if stock is available locally or needs dropshipping."""
    sku = state['sku']
    qty = state['quantity']
    
    try:
        product = Product.objects.get(sku=sku)
        if product.stock_quantity >= qty:
            return {"stock_source": "LOCAL"}
        # In a real scenario, we'd check Kumho API here if local stock is 0
        # For now, assume it's available at Kumho if not local
        return {"stock_source": "KUMHO"}
    except Product.DoesNotExist:
        return {"stock_source": "NONE", "error": "Product not found"}

def route_order(state: OrderState):
    """Routes the order based on stock source."""
    source = state['stock_source']
    print(f"Routing order {state['order_id']} to {source}")
    # Here you would trigger specific emails or API calls
    return {}

def sync_erp(state: OrderState):
    """Syncs the order to the external ERP."""
    print(f"Syncing order {state['order_id']} to External ERP")
    return {}

def notify_dashboard(state: OrderState):
    """Alerts dashboard of issues."""
    print(f"ALERT: Order {state['order_id']} failed. Reason: {state.get('error')}")
    return {}

# --- Conditional Edges ---

def decide_route(state: OrderState):
    if state['stock_source'] == 'NONE':
        return "notify_dashboard"
    return "route_order"

# --- Graph Definition ---

def compile_workflow():
    workflow = StateGraph(OrderState)
    
    workflow.add_node("check_stock", check_stock)
    workflow.add_node("route_order", route_order)
    workflow.add_node("sync_erp", sync_erp)
    workflow.add_node("notify_dashboard", notify_dashboard)
    
    workflow.set_entry_point("check_stock")
    
    workflow.add_conditional_edges(
        "check_stock",
        decide_route,
        {
            "route_order": "route_order",
            "notify_dashboard": "notify_dashboard"
        }
    )
    
    workflow.add_edge("route_order", "sync_erp")
    workflow.add_edge("sync_erp", END)
    workflow.add_edge("notify_dashboard", END)
    
    return workflow.compile()
