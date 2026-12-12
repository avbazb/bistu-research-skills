"""Recalculate consequences of the printed equation y = m*x + b."""
import argparse
import json
from decimal import Decimal


def calculate(m, b, x=None, reported=None, precision=False):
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
    if precision:
        def bounds(v):
            half=Decimal(1).scaleb(v.as_tuple().exponent)/2
            return [v-half,v+half]
        ms,bs=bounds(m),bounds(b)
        def limits(a):return [str(min(a)),str(max(a))]
        band=dict(assumption='Each printed coefficient was independently rounded to its final shown place. Outer bounds only, not a confidence interval.',slope=limits(ms),intercept=limits(bs))
        if x is not None:
            band['response']=limits([v*x+c for v in ms for c in bs])
            band['max_absolute_change']=str(max(abs(Decimal(k)-y) for k in band['response']))
        if ms[0]*ms[1]>0:
            band['zero']=limits([-c/v for v in ms for c in bs])
            if reported is not None:band['reported_zero_in_bounds']=Decimal(band['zero'][0])<=reported<=Decimal(band['zero'][1])
        else:band['zero']=None
        result['rounding_sensitivity']=band
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("slope")
    p.add_argument("intercept")
    p.add_argument("--x")
    p.add_argument("--reported-zero")
    p.add_argument('--rounded',action='store_true',help='Propagate half a printed unit from both coefficients, preserving trailing zeros in the input.')
    a = p.parse_args()
    print(json.dumps(calculate(a.slope,a.intercept,a.x,a.reported_zero,a.rounded),indent=2))
