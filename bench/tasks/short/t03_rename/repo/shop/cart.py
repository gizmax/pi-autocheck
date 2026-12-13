from .pricing import calc_price

def cart_total(items):
    return round(sum(calc_price(i["base"], i.get("vat", 0.21)) * i.get("qty", 1) for i in items), 2)
