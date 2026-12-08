import json
from pathlib import Path
import re

from app.config import ORDERS_DATA_PATH
from app.schemas.actions import ActionResult


def _load_orders(orders_path: Path) -> dict[str, dict[str, str]]:
    if not orders_path.exists():
        return {}
    with orders_path.open("r", encoding="utf-8") as f:
        items = json.load(f)
    return {item["order_id"].upper(): item for item in items if "order_id" in item}


def lookup_order(
    summary: str,
    orders_path: Path = ORDERS_DATA_PATH,
) -> ActionResult:
    """Extract an order ID (e.g. ORD-1001) and look it up in the local repository."""
    match = re.search(r"\bORD-\d{4,}\b", summary, re.IGNORECASE)
    if not match:
        return ActionResult(
            tool_name="order_lookup",
            status="not_found",
            data={"message": "No order ID (e.g. ORD-1001) was found in the request."},
        )

    order_id = match.group(0).upper()
    orders = _load_orders(orders_path)
    order = orders.get(order_id)
    if not order:
        return ActionResult(
            tool_name="order_lookup",
            status="not_found",
            data={"order_id": order_id, "message": f"Order {order_id} was not found."},
        )

    return ActionResult(
        tool_name="order_lookup",
        status="executed",
        data={
            "order_id": order["order_id"],
            "order_status": order["order_status"],
            "carrier": order["carrier"],
            "eta": order["eta"],
        },
    )
