from shop.pricing import calc_price

def line(name, base):
    return f"{name}: {calc_price(base):.2f} Kč"
