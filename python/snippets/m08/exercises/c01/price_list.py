"""price_list.py: a Black Friday price list built with discounts.py."""

import discounts

# Three products from data/products.csv: id -> (name, unit price in USD).
PRODUCTS = {
    "P001": ("Wireless Earbuds", 79.99),
    "P002": ("Noise-Cancelling Headphones", 249.00),
    "P006": ("Espresso Machine", 349.00),
}

for product_id, (name, price) in PRODUCTS.items():
    promo = discounts.apply_discount(price, 0.2)
    print(f"{product_id} {name:<28} {price:7.2f} -> {promo:7.2f}")

assert discounts.apply_discount(100.0, 0.1) == 90.0
assert discounts.__name__ == "discounts"
