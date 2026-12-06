"""Convert GBP pence to another currency's minor units using an ECB-style rate string.

JPY has no fractional minor unit, so yen amounts must be converted from pounds
(pence / 100), not as if pence were pounds. USD cents stay 1:1 with pence
times GBPUSD.
"""

def to_minor(pence, rate, to_yen):
    whole, frac = str(rate).split('.')
    numer = int(whole + frac)
    scale = 10 ** len(frac)
    # JPY minor unit is 1 yen, so divide pence by 100. USD minor unit is 1 cent,
    # so pence * rate already yields cents.
    denom = (100 if to_yen else 1) * scale
    value = pence * numer
    return (value + denom // 2) // denom
