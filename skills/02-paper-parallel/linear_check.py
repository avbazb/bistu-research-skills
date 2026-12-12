"""Recalculate consequences of the printed equation y = m*x + b."""
import argparse
import json
from decimal import Decimal


def calculate(m, b, x=None, reported=None):
    m, b = Decimal(m), Decimal(b)
    if not all(v.is_finite() for v in (m,b)):
        raise ValueError("non-finite coefficient")
    zero = -b/m if m else None
    result = dict(change_per_x=str(m), at_zero=str(b),
                  zero_of_displayed_line=str(zero) if zero is not None else None)
    if reported is not None:
        reported = Decimal(reported)
        result.update(reported_zero=str(reported), y_at_reported_zero=str(m*reported+b))
        if zero is not None:
            result["matches_at_reported_precision"] = (zero.quantize(reported) == reported)
    if x is not None:
        x = Decimal(x)
        y = m*x+b
        result.update(x=str(x), y=str(y), ratio_y_over_x=str(y/x) if x else None)
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("slope")
    p.add_argument("intercept")
    p.add_argument("--x")
    p.add_argument("--reported-zero")
    a = p.parse_args()
    print(json.dumps(calculate(a.slope,a.intercept,a.x,a.reported_zero),indent=2))
