"""Read text and font weight from a table region of the source PDF."""

import argparse
from bisect import bisect_right
import csv
import sys
from pathlib import Path

from tex_results import tex_text


def render_cell(spans, bold_flag):
    parts = []
    previous = ''
    right = 0
    for span in spans:
        raw = span['text']
        text = tex_text(raw.strip())
        text = text.replace('±', r'\ensuremath{\pm}').replace('−', r'\ensuremath{-}')
        if parts and (previous[-1].isspace() or raw[0].isspace() or
                      span['bbox'][0] - right > 0.16 * span['size']):
            parts.append(' ')
        parts.append(r'\textbf{' + text + '}' if span['flags'] & bold_flag else text)
        previous, right = raw, span['bbox'][2]
    return ''.join(parts)


def column_cuts(spans, columns):
    if not spans:
        raise ValueError('no text spans in the selected table rows')
    gaps = []
    right_edge = None
    for left, right in sorted((span['bbox'][0], span['bbox'][2]) for span in spans):
        if right_edge is not None and left - right_edge > 0.2:
            gaps.append((left + right_edge) / 2)
        right_edge = right if right_edge is None else max(right_edge, right)
    found = len(gaps) + 1
    if found != columns:
        raise ValueError(f'found {found} separated bands for {columns} requested columns; check the selected '
                         'rows and count, or pass explicit --latex-rows cuts')
    return gaps


def group_rows(spans):
    rows = []
    for span in sorted(spans, key=lambda item: (item['origin'][1], item['origin'][0])):
        baseline = span['origin'][1]
        if not rows or baseline - rows[-1][0] > 0.6:
            rows.append((baseline, []))
        rows[-1][1].append(span)
    return [sorted(row, key=lambda span: span['origin'][0]) for _, row in rows]


def rows_between(rows, first, last):
    def positions(label):
        anchor = ' '.join(label.casefold().split())
        matches = []
        for index, row in enumerate(rows):
            text = ' '.join(' '.join(span['text'] for span in row).casefold().split())
            if anchor and (text == anchor or text.startswith(anchor + ' ')):
                matches.append(index)
        return matches

    starts, ends = positions(first), positions(last)
    if len(starts) != 1 or len(ends) != 1 or starts[0] > ends[0]:
        raise ValueError('first and last row labels must each identify one row in top-to-bottom order; narrow --box')
    return rows[starts[0]:ends[0] + 1]


def latex_body(spans, cuts, bold_flag):
    rows = []
    for line in spans:
        cells = [[] for _ in range(len(cuts) + 1)]
        for span in line:
            x, y = span['origin']
            left, _, right, _ = span['bbox']
            if any(left + 0.1 < cut < right - 0.1 for cut in cuts):
                raise ValueError(f'a column cut intersects {span["text"]!r} at baseline {y:.2f}')
            cells[bisect_right(cuts, x)].append(span)
        rows.append(cells)
    if not rows:
        raise ValueError('no text spans in the selected table box')
    return '\n'.join(' & '.join(render_cell(cell, bold_flag) for cell in row) + r' \\' for row in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('page', type=int, help='Physical page number starting at 1')
    parser.add_argument('--box', type=float, nargs=4, metavar=('LEFT', 'TOP', 'RIGHT', 'BOTTOM'),
                        help='Region in unrotated PDF points')
    parser.add_argument('--row-range', nargs=2, metavar=('FIRST', 'LAST'),
                        help='Print rows between these literal starting labels, including both.')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--latex-rows', type=float, nargs='+', metavar='CUT',
                      help='Print editable LaTeX body rows using these column separators in PDF points.')
    mode.add_argument('--latex-columns', type=int, metavar='COUNT',
                      help='Print editable LaTeX body rows from a table box with COUNT separated columns.')
    args = parser.parse_args()
    latex = args.latex_columns is not None or args.latex_rows is not None
    if latex and not (args.box or args.row_range):
        parser.error('choose a table body with --box or --row-range')
    if args.row_range and not latex:
        parser.error('--row-range needs --latex-rows or --latex-columns')
    if args.latex_columns is not None and args.latex_columns < 1:
        parser.error('expected a positive column count')

    import fitz

    with fitz.open(args.pdf) as document:
        if not 1 <= args.page <= len(document):
            parser.error('page outside the PDF')
        page = document[args.page - 1]
        clip = fitz.Rect(*args.box) if args.box else None
        if clip is not None and (clip.is_empty or clip.is_infinite):
            parser.error('expected a nonempty table box')
        if args.latex_rows is not None:
            limits = [clip.x0 if clip else 0, *args.latex_rows,
                      clip.x1 if clip else page.cropbox.width]
            if not all(left < right for left, right in zip(limits, limits[1:])):
                parser.error('choose increasing cuts within the table width')
        layout = page.get_text('dict', clip=clip, flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)
    spans = [span for block in layout['blocks'] for line in block.get('lines', ())
             for span in line['spans'] if span['text'].strip()]
    if latex:
        try:
            rows = group_rows(spans)
            if args.row_range:
                rows = rows_between(rows, *args.row_range)
            cuts = args.latex_rows
            if args.latex_columns is not None:
                cuts = column_cuts([span for row in rows for span in row], args.latex_columns)
            print(latex_body(rows, cuts, fitz.TEXT_FONT_BOLD))
        except ValueError as error:
            parser.error(str(error))
        return
    writer = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    writer.writerow(('baseline_y', 'left_x', 'weight', 'font', 'text'))
    for span in sorted(spans, key=lambda item: (round(item['origin'][1], 1), item['origin'][0])):
        x, y = span['origin']
        weight = 'bold' if span['flags'] & fitz.TEXT_FONT_BOLD else 'regular'
        writer.writerow((round(y, 2), round(x, 2), weight, span['font'], span['text']))


if __name__ == '__main__':
    main()
