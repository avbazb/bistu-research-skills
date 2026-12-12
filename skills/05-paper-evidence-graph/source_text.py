"""Save native PDF text with readable physical page markers."""

import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--pages', nargs='+', type=int, help='One-based physical pages to include')
    args = parser.parse_args()
    if args.pdf.resolve() == args.output.resolve():
        parser.error('choose an output path different from the source PDF')

    import fitz

    with fitz.open(args.pdf) as document:
        pages = sorted(set(args.pages)) if args.pages else range(1, len(document) + 1)
        if any(not 1 <= number <= len(document) for number in pages):
            parser.error('page outside the PDF')
        text = ''.join(f'=== PDF PAGE {number} ===\n{document[number - 1].get_text()}\n'
                       for number in pages)
    args.output.write_text(text, encoding='utf-8')
    print(args.output)


if __name__ == '__main__':
    main()
