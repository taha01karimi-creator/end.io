"""Order totals."""

import config


def calculate(lines, free_shipping=config.FREE_SHIPPING, shipping_cost=config.SHIPPING_COST):
    """lines: list of dicts with price, old_price and quantity."""
    subtotal = 0
    discount = 0

    for line in lines:
        subtotal += line["price"] * line["quantity"]
        if line["old_price"] > line["price"]:
            discount += (line["old_price"] - line["price"]) * line["quantity"]

    if subtotal == 0 or subtotal >= free_shipping:
        shipping = 0
    else:
        shipping = shipping_cost

    return {
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "total": subtotal + shipping,
    }
