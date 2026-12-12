"""Find positive and negative differences between two columns of a table."""

import argparse
import csv
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('table', type=Path, help='CSV containing both displayed values and row labels')
    parser.add_argument('reference')
    parser.add_argument('target')
    args = parser.parse_args()

    differences = []
    skipped = []
    with args.table.open(encoding='utf-8-sig', newline='') as source:
        rows = csv.DictReader(source)
        header = rows.fieldnames or []
        columns = {args.reference, args.target}
        if len(columns) != 2 or not columns.issubset(header) or len(set(header)) != len(header):
            parser.error('select two distinct columns from a CSV with unique column names')
        for number, row in enumerate(rows, 2):
            left = (row[args.reference] or '').strip()
            right = (row[args.target] or '').strip()
            percent = left.endswith('%') and right.endswith('%')
            try:
                reference = Decimal(left[:-1] if percent else left)
                target = Decimal(right[:-1] if percent else right)
            except InvalidOperation:
                skipped.append(number)
                continue
            if not reference.is_finite() or not target.is_finite():
                skipped.append(number)
                continue
            differences.append({
                'row': number,
                'conditions': {key: row[key] for key in header if key not in columns},
                'reference': left,
                'target': right,
                'target_minus_reference': str(target-reference),
                'difference_unit': 'percentage points' if percent else 'same as inputs',
            })
    positive = [row for row in differences if Decimal(row['target_minus_reference']) > 0]
    negative = [row for row in differences if Decimal(row['target_minus_reference']) < 0]
    print(json.dumps({
        'reference_column': args.reference, 'target_column': args.target,
        'positive': positive, 'negative': negative, 'skipped_rows': skipped,
        'has_opposite_comparisons': bool(positive and negative),
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
