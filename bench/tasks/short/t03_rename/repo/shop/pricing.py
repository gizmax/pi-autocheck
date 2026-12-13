def calc_price(base, vat=0.21):
    return round(base * (1 + vat), 2)
