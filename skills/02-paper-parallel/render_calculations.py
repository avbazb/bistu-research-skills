"""Fill calculation markers in a methods draft from its computed JSON values."""

import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re


MARKER = re.compile(r'\{\{calc:([A-Za-z][A-Za-z_0-9.]*)(?::([0-9]{1,2}))?\}\}')


def render(draft, values):
    def replace(match):
        key = match[1]
        value = values
        for part in key.split('.'):
            if not isinstance(value, dict) or part not in value:
                raise ValueError(f'missing computed value: {key}')
            value = value[part]
        if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
            raise ValueError(f'expected a computed number or display string: {key}')
        if isinstance(value, Decimal) and not value.is_finite():
            raise ValueError(f'invalid number: {key}')
        if isinstance(value, str) and (not value.strip() or '\n' in value or '\r' in value):
            raise ValueError(f'expected a nonempty single-line display value: {key}')
        if match[2] is not None:
            try:
                number = Decimal(value)
            except InvalidOperation as error:
                raise ValueError(f'expected a numeric value for decimal places: {key}') from error
            if not number.is_finite():
                raise ValueError(f'invalid number: {key}')
            return format(number, f'.{int(match[2])}f')
        return str(value)

    rendered = MARKER.sub(replace, draft)
    if '{{calc:' in rendered:
        raise ValueError('unresolved calculation marker')
    return rendered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('values', type=Path)
    parser.add_argument('draft', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if len({path.resolve() for path in (args.values, args.draft, args.output)}) != 3:
        parser.error('use separate input and output files')
    values = json.loads(args.values.read_text(encoding='utf-8-sig'), parse_float=Decimal)
    rendered = render(args.draft.read_text(encoding='utf-8-sig'), values)
    args.output.write_text(rendered, encoding='utf-8')


if __name__ == '__main__':
    main()
