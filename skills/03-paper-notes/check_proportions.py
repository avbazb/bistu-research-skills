"""Calculate a change in composition from the original counts."""

import argparse
from decimal import Decimal
from fractions import Fraction
import json


def compare(first_count, first_total, second_count, second_total, places=2):
    if not (first_total > 0 and 0 <= first_count <= first_total
            and second_total > 0 and 0 <= second_count <= second_total):
        raise ValueError('each group needs an item count between zero and its positive total')
    if not 0 <= places <= 12:
        raise ValueError('choose between 0 and 12 decimal places')
    first_share = Fraction(first_count * 100, first_total)
    second_share = Fraction(second_count * 100, second_total)

    def displayed(number):
        return f'{Decimal(round(number * 10**places)).scaleb(-places):.{places}f}'

    return {
        'first': {'count':first_count, 'total':first_total, 'percent':displayed(first_share)},
        'second': {'count':second_count, 'total':second_total, 'percent':displayed(second_share)},
        'count_change': second_count - first_count,
        'change_percentage_points': displayed(second_share - first_share),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('first_count', type=int)
    parser.add_argument('first_total', type=int)
    parser.add_argument('second_count', type=int)
    parser.add_argument('second_total', type=int)
    parser.add_argument('--places', type=int, default=2)
    args = parser.parse_args()
    try:
        result = compare(args.first_count, args.first_total, args.second_count, args.second_total, args.places)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
