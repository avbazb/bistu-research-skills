"""Calculate a signed change in the direction specified by the draft."""

import argparse
from decimal import Decimal, localcontext
import json


def compare(target, reference):
    if not target.is_finite() or not reference.is_finite():
        raise ValueError('target and reference must be finite')
    with localcontext() as precision:
        precision.prec = max(len(target.as_tuple().digits), len(reference.as_tuple().digits), 28)
        change = target - reference
        relative = change * 100 / reference if reference else None
    return {'target':str(target), 'reference':str(reference), 'target_minus_reference':str(change),
            'relative_percent':str(relative) if relative is not None else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', required=True, type=Decimal)
    parser.add_argument('--reference', required=True, type=Decimal)
    args = parser.parse_args()
    try:
        result = compare(args.target,args.reference)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
