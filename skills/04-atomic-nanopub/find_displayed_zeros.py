"""Locate displayed numeric zeros while preserving the source cell text."""

import argparse
import csv
from decimal import Decimal
import json
from pathlib import Path
import re


NUMBER = r'[+−-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?'
CELL = re.compile(rf'\s*(?P<value>{NUMBER})\s*%?(?:\s*±\s*(?P<companion>{NUMBER})\s*%?)?\s*')


def displayed_zeros(path):
    with path.open(encoding='utf-8-sig', newline='') as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames or len(reader.fieldnames) < 2:
            raise ValueError('expected a row label column and at least one data column')
        label, *metrics = reader.fieldnames
        for row in reader:
            for column in metrics:
                value = row.get(column) or ''
                match = CELL.fullmatch(value)
                if match is None:
                    continue
                zeros = [field for field, raw in match.groupdict().items()
                         if raw is not None and Decimal(raw.replace('−', '-')) == 0]
                if zeros:
                    yield {'row': row[label], 'column': column, 'reported_value': value, 'zero_fields': zeros}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_csv', type=Path, help='Read the first column as the row label')
    args = parser.parse_args()
    print(json.dumps(list(displayed_zeros(args.source_csv)), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
