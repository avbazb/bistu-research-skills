"""Extract real PDF pages and optionally display their text line numbers."""

import argparse
import json
from pathlib import Path

import fitz


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('pages', type=int, nargs='*')
    parser.add_argument('--show-lines', action='store_true')
    parser.add_argument('--find', action='append', default=[], help='Print nearby lines for this literal text. Repeat as needed.')
    parser.add_argument('--context', type=int, default=2, help='Number of printed lines before and after a match.')
    args = parser.parse_args()
    if args.context < 0:
        parser.error('context must be zero or greater')
    pdf = args.pdf.resolve()
    if pdf == args.output.resolve():
        parser.error('choose an output different from the source PDF')
    with fitz.open(pdf) as document:
        pages = args.pages or list(range(1,len(document)+1))
        if any(not 1 <= page <= len(document) for page in pages):
            parser.error(f'physical page numbers must be between 1 and {len(document)}')
        sections = [{'id':f'{pdf.stem}:p{page}', 'pdf':str(args.pdf), 'page':page,
                     'text':document[page-1].get_text()} for page in pages]
    args.output.write_text(json.dumps({'sections':sections}, ensure_ascii=False, indent=2), encoding='utf8')
    if args.show_lines or args.find:
        targets = [term.casefold() for term in args.find]
        for section in sections:
            print(section['id'])
            lines = section['text'].splitlines()
            indices = range(len(lines))
            if targets:
                matches = [index for index,line in enumerate(lines) if any(term in line.casefold() for term in targets)]
                context = set()
                for index in matches:
                    context.update(range(max(0,index-args.context),min(len(lines),index+args.context+1)))
                indices = sorted(context)
            for index in indices:
                print(f'{index+1}\t{lines[index]}')
    else:
        print(args.output)


if __name__ == '__main__':
    main()
