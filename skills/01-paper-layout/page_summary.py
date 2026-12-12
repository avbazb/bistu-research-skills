"""Print a page-source table from the final structured PDF output."""

import argparse
from collections import Counter
import json
from pathlib import Path


def summarize(document):
    pages = document['pages'] if isinstance(document, dict) else document
    yield '| Physical page | Rotation (degrees) | Text source | Native blocks | OCR blocks | Mixed blocks |'
    yield '| --- | ---: | --- | ---: | ---: | ---: |'
    for page in pages:
        sources = Counter(block.get('text_source', 'text_layer') for block in page['blocks'] if block['text'])
        text_source = page.get('text_source', 'text_layer' if sources else 'none')
        source = {'text_layer': 'Native text', 'ocr': 'OCR', 'mixed': 'Native text and OCR',
                  'none': 'No extracted text'}[text_source]
        if page.get('blank'):
            source = 'Blank page'
        yield (f"| {page['page']} | {page['rotation']} | {source} | {sources['text_layer']} | "
               f"{sources['ocr']} | {sources['mixed']} |")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('document', type=Path)
    args = parser.parse_args()
    document = json.loads(args.document.read_bytes())
    print('\n'.join(summarize(document)))


if __name__ == '__main__':
    main()
