"""Count a saved draft body using the requested unit and limits."""

import argparse
import json
from pathlib import Path
import re
import unicodedata


def count(text, unit):
    if unit == 'han':
        return sum(
            char == '〇' or unicodedata.name(char, '').startswith(
                ('CJK UNIFIED IDEOGRAPH', 'CJK COMPATIBILITY IDEOGRAPH')
            )
            for char in text
        )
    if unit == 'words':
        return len(re.findall(r"[^\W_]+(?:['’\-][^\W_]+)*", text))
    return sum(not char.isspace() for char in text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('body', type=Path)
    parser.add_argument('unit', choices=['han', 'words', 'nonspace'])
    parser.add_argument('minimum', type=int)
    parser.add_argument('maximum', type=int)
    parser.add_argument('--require', action='append', default=[],
                        help='Require a literal fragment of the actual draft body. Repeat as needed.')
    args = parser.parse_args()
    if not 0 <= args.minimum <= args.maximum:
        parser.error('limits must satisfy 0 <= minimum <= maximum')
    body = args.body.read_text(encoding='utf-8-sig')
    measured = count(body, args.unit)
    passed = args.minimum <= measured <= args.maximum
    result = {
        'unit': args.unit, 'count': measured, 'minimum': args.minimum,
        'maximum': args.maximum, 'within_limits': passed,
    }
    folded_body = body.casefold()
    missing = [fragment for fragment in args.require if fragment.casefold() not in folded_body]
    if args.require:
        result['missing_fragments'] = missing
    print(json.dumps(result, ensure_ascii=False))
    return int(not passed or bool(missing))


if __name__ == '__main__':
    raise SystemExit(main())
