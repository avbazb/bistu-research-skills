from contextlib import ExitStack
from tempfile import TemporaryDirectory


NUMBER = r'[+−-]?(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)(?:[eE][+−-]?\d+)?%?'
TABLE_EDGE_CONTEXT_POINTS = 48


def ocr_configuration(options, resources):
    language = options.get('language', 'eng')
    tessdata = options.get('tessdata')
    if not tessdata:
        return language, None
    directory = Path(tessdata).resolve()
    files = [directory / f'{code}.traineddata' for code in language.split('+')]
    if not all(path.is_file() for path in files):
        raise ValueError(f'language data for {language} is missing in {directory}')
    if sys.platform == 'win32' and not str(directory).isascii():
        # The Windows Tesseract build can fail to open a Unicode model path.
        readable = Path(resources.enter_context(TemporaryDirectory(prefix='paper-layout-ocr-')))
        for path in files:
            shutil.copyfile(path, readable / path.name)
        directory = readable
    return language, str(directory)


def mark_repeated_margins(pages):
    recurring = {}
    for page in pages:
        height = page['size'][1]
        for block in page['blocks']:
            _, top, _, bottom = block['box']
            side = 'header' if bottom <= height * 0.09 else (
                'footer' if top >= height * 0.91 else None
            )
            text = ' '.join(block['text'].split()).casefold()
            if not side or not text:
                continue
            kind = f'running_{side}'
            printed_page = re.fullmatch(r'([0-9]{1,4})(?:\s*/\s*([0-9]{1,4}))?', text)
            if printed_page:
                kind = 'page_number'
                text = (int(printed_page[1]) - page['page'], printed_page[2])
            key = (kind, side, text)
            recurring.setdefault(key, []).append((page['page'], block))
    for (kind, _, _), occurrences in recurring.items():
        if len({number for number, _ in occurrences}) < 2:
            continue
        for _, block in occurrences:
            block['role_candidate'] = kind


def structure_regions(page_number, requested, blocks):
    regions = []
    for region in requested:
        if region['page'] != page_number:
            continue
        left, top, right, bottom = region['box']
        need(left < right and top < bottom, 'expected a nonempty structure region')
        members = []
        for block in blocks:
            x0, y0, x1, y1 = block['box']
            if left <= (x0 + x1) / 2 <= right and top <= (y0 + y1) / 2 <= bottom:
                members.append(block)
        regions.append(dict(region, block_ids=[item['id'] for item in members],
                            text='\n'.join(item['text'] for item in members)))
    return regions


def column_for(box, width):
    if box.x1 <= width * .53 and box.x0 < width * .45:
        return 'L'
    if box.x0 >= width * .47:
        return 'R'
    return 'span'


def line_columns(line_boxes, block_column, width):
    columns = [column_for(box, width) for box in line_boxes]
    for box, column in zip(line_boxes, columns):
        if column != 'span':
            yield column
        elif block_column != 'span':
            yield block_column
        elif box.x1 <= width / 2 and any(
            neighbor_col == 'L' and abs(neighbor.y0 - box.y0) <= 1
            and 0 <= box.x0 - neighbor.x1 <= 1.5 * box.height
            for neighbor, neighbor_col in zip(line_boxes, columns)
        ):
            yield 'L'
        else:
            yield 'span'


def table_caption_breaks(page, text_blocks, matrix, width):
    import fitz

    captions = []
    right_columns = []
    for block in text_blocks:
        lines = block.get('lines', [])
        if not lines:
            continue
        box = fitz.Rect(block['bbox']) * matrix
        column = column_for(box, width)
        if column == 'R':
            right_columns.append(box)
        else:
            opening = ''.join(span['text'] for span in lines[0]['spans']).strip()
            if re.match(r'(?i)^(?:table\s+|表\s*)(?:\d+\b|[IVXLCDM]+\b)', opening):
                line_height = (fitz.Rect(lines[0]['bbox']) * matrix).height
                captions.append((box, line_height, column))
    if not captions:
        return []

    rules = [drawing['rect'] * matrix for drawing in page.get_drawings()]
    full_width_rules = sorted(box.y0 for box in rules if box.width >= .65 * width and box.height <= 1.5)
    breaks = set()
    for caption, line_height, column in captions:
        for rule_y in full_width_rules:
            if not 0 <= rule_y - caption.y1 <= 2 * line_height:
                continue
            if column == 'span' or any(abs(right.y0 - caption.y0) <= line_height / 2
                                       and 0 <= rule_y - right.y1 <= 2 * line_height for right in right_columns):
                breaks.update((round(caption.y0, 2), round(rule_y, 2)))
                break
    return sorted(breaks)


def join_table_regions(pages, groups):
    regions = {(page['page'], region['id']): region for page in pages for region in page['regions']}
    joined = []
    for group in groups:
        table = {'id': group['id']}
        try:
            header_count = group.get('header_rows', 1)
            segments = group['segments']
            keys = [(segment['page'], segment['region']) for segment in segments]
            need(len(keys) >= 2 and len(set(keys)) == len(keys), 'list at least two distinct table regions')
            need([page for page, _ in keys] == sorted(page for page, _ in keys), 'list table regions in page order')
            need(type(header_count) is int and header_count >= 0, 'header_rows must be a nonnegative integer')
            header = None
            data = []
            for index, (segment, key) in enumerate(zip(segments, keys)):
                page, region_id = key
                region = regions.get(key)
                if region and region.get('review'):
                    raise ValueError(f'page {page} region {region_id}: {region["review"]}')
                need(region and region['rows'], f'page {page} region {region_id} has no extracted rows')
                head = segment.get('header_rows', header_count)
                need(head in (0, header_count) and (index > 0 or head == header_count),
                     f'page {page} region {region_id} has an inconsistent header row count')
                rows = region['rows']
                column_count = len(rows[0]['cells'])
                observed_header = [row['cells'] for row in rows[:header_count]]
                if index == 0:
                    header = observed_header
                    columns = column_count
                elif observed_header == header:
                    head = header_count
                need(head < len(rows), f'page {page} region {region_id} has no data rows')
                need(column_count == columns, f'page {page} region {region_id} has a different column count')
                if head:
                    need(observed_header == header, f'page {page} region {region_id} has different header text')
                data.extend(dict(row, page=page, region_id=region_id) for row in rows[head:])
            table.update(header=header, rows=data,
                         segments=[{'page': page, 'region_id': region_id} for page, region_id in keys])
        except (KeyError, TypeError, ValueError) as error:
            table['review'] = str(error)
        joined.append(table)
    return joined


def table_text_lines(words, tolerance):
    lines = []
    for x, y, text in sorted(words, key=lambda word: (word[1], word[0])):
        if not lines or y - lines[-1][0] > tolerance:
            lines.append((y, []))
        lines[-1][1].append((x, text))
    return [{'y': round(y, 2), 'text': ' '.join(text for _, text in sorted(line))} for y, line in lines]


def table_cell_text(words, line_tolerance):
    if line_tolerance is None:
        return ' '.join(text for _, text in sorted((x, text) for x, _, text in words))
    return ' '.join(line['text'] for line in table_text_lines(words, line_tolerance))


def join_uncertainty_rows(rows):
    joined = []
    for row in rows:
        cells = [(index, value) for index, value in enumerate(row['cells']) if value]
        if joined and cells and all(re.fullmatch(r'±\s*' + NUMBER, value) for _, value in cells):
            parent = joined[-1]
            if all(re.fullmatch(NUMBER, parent['cells'][index]) for index, _ in cells):
                for index, value in cells:
                    parent['cells'][index] += ' ' + value
                parent.setdefault('continuation_y', []).append(row['y'])
                continue
        joined.append(row)
    return joined


def table_edge_context(words, box, margin):
    left, top, right, bottom = box
    sides = {'above': [], 'below': []}
    for word in words:
        x = (word[0] + word[2]) / 2
        y = (word[1] + word[3]) / 2
        if not left <= x <= right:
            continue
        if top - margin <= y < top:
            sides['above'].append((word[0], y, word[4]))
        elif bottom < y <= bottom + margin:
            sides['below'].append((word[0], y, word[4]))
    return {name: table_text_lines(content, 2.5) for name, content in sides.items()}


def run(d):
    import fitz
    if d['pdf']==':demo:':
        doc=fitz.open();p=doc.new_page()
        for x,y,s in [(40,60,'A study of measurement error across two independent groups of instruments'),(330,120,'Right column'),(40,120,'Left column')]:p.insert_text((x,y),s)
    else:doc=fitz.open(d['pdf'])
    ocr = d.get('ocr')
    document_output = d.get('output_format') == 'document' or 'table_groups' in d
    text_flags = fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES
    library_error = getattr(getattr(fitz, 'mupdf', None), 'FzErrorBase', RuntimeError)
    with doc, ExitStack() as resources:
        need(not doc.needs_pass, 'PDF requires a password before text extraction')
        pages=[]
        ocr_settings = None
        for n in d.get('pages',range(1,len(doc)+1)):
            need(1<=n<=len(doc),'page outside PDF')
            p=doc[n-1]
            # PyMuPDF returns text boxes in the unrotated coordinate system.
            w=p.cropbox.width
            blocks=[]
            textpage = None
            ocr_note = None
            text_blocks = p.get_text('dict', flags=text_flags)['blocks']
            partial = ocr is not None and bool(text_blocks) and n in ocr.get('partial_pages', [])
            if ocr is not None and (not text_blocks or partial):
                try:
                    if ocr_settings is None:
                        ocr_settings = ocr_configuration(ocr, resources)
                    language, tessdata = ocr_settings
                    recognized = p.get_textpage_ocr(flags=text_flags, language=language,
                                                    dpi=ocr.get('dpi', 200), full=not partial, tessdata=tessdata)
                    text_blocks = p.get_text('dict', textpage=recognized)['blocks']
                    textpage = recognized
                    ocr_note = 'verify OCR text against original page' if text_blocks else 'OCR found no text'
                except (OSError, RuntimeError, ValueError, library_error) as error:
                    ocr_note = f'OCR unavailable: {error}'
            rotated_scan = textpage is not None and p.rotation != 0
            layout_matrix = p.rotation_matrix if rotated_scan else fitz.Identity
            layout_width = p.rect.width if rotated_scan else w
            for j,b in enumerate(text_blocks):
                block_column = column_for(fitz.Rect(b['bbox']) * layout_matrix, layout_width)
                lines = b.get('lines', [])
                layout_boxes = [fitz.Rect(line['bbox']) * layout_matrix for line in lines]
                columns = line_columns(layout_boxes, block_column, layout_width)
                for m, (line, layout_box, column) in enumerate(zip(lines, layout_boxes, columns)):
                    x,y,r,z=line['bbox']
                    spans=[dict(text=a['text'],size=round(a['size'],2),flags=a['flags'],box=list(a['bbox'])) for a in line['spans']]
                    s=''.join(a['text'] for a in spans)
                    block = dict(id=f'p{n}b{j}l{m}', box=[round(a,2) for a in (x,y,r,z)],
                                 text=s.strip(), spans=spans, col=column)
                    if ocr is not None:
                        block['text_source'] = 'ocr' if textpage is not None else 'text_layer'
                    if partial and textpage is not None:
                        sources = {'ocr' if 'glyphlessfont' in a.get('font','').casefold() else 'text_layer'
                                   for a in line['spans'] if a['text'].strip()}
                        if sources:
                            block['text_source'] = next(iter(sources)) if len(sources) == 1 else 'mixed'
                    blocks.append((round(layout_box.y0, 2), block))
            breaks = [(top, None) for top in table_caption_breaks(p, text_blocks, layout_matrix, layout_width)]
            ordered=[];band=[]
            for top, block in sorted(breaks + blocks, key=lambda entry: entry[0]) + [(0, None)]:
                if block and block['col']!='span':band.append((top,block));continue
                ordered.extend(block for _, block in sorted(band,key=lambda entry:(entry[1]['col'],entry[0])))
                band=[]
                if block:ordered.append(block)
            regions=[]
            for region in d.get('regions',[]):
                if region['page']!=n:continue
                import bisect
                x,y,r,z=region['box'];cuts=region.get('cuts',[])
                need(x<r and y<z and all(a<b for a,b in zip([x]+cuts,cuts+[r])),'invalid region or cuts')
                display = region.get('coordinates') == 'display'
                if display and not p.rect.contains(fitz.Rect(region['box'])):
                    regions.append({'id': region['id'], 'box': region['box'], 'rows': [], 'coordinates': 'display',
                                    'review': f'box exceeds displayed page size {p.rect.width:g} × {p.rect.height:g} pt; '
                                              'use coordinates after page rotation'})
                    continue
                words = p.get_text('words', textpage=textpage)
                if display:
                    words = [(*(fitz.Rect(word[:4]) * p.rotation_matrix), *word[4:]) for word in words]
                context_points = region.get('edge_context', TABLE_EDGE_CONTEXT_POINTS if d.get('table_groups') else 0)
                context = table_edge_context(words, region['box'], context_points) if context_points else None
                words=sorted((a for a in words if x<=(a[0]+a[2])/2<=r and y<=(a[1]+a[3])/2<=z),key=lambda a:((a[1]+a[3])/2,a[0]))
                rows=[];cross=[]
                cell_line_tolerance = region.get('cell_line_tolerance')
                for a in words:
                    cy=(a[1]+a[3])/2
                    if not rows or cy-rows[-1]['y']>region.get('tolerance',2.5):
                        rows.append(dict(y=round(cy,2),cells=[[] for _ in range(len(cuts)+1)]))
                    if any(a[0]<c<a[2] for c in cuts):cross.append(a[4])
                    rows[-1]['cells'][bisect.bisect(cuts,(a[0]+a[2])/2)].append((a[0],cy,a[4]))
                for row in rows:
                    row['cells'] = [table_cell_text(cell, cell_line_tolerance) for cell in row['cells']]
                uncertainties = region.get('join_uncertainty_rows', cell_line_tolerance is not None)
                if uncertainties:
                    rows = join_uncertainty_rows(rows)
                region_record = dict(id=region['id'], box=region['box'], rows=rows,
                                     crossing=cross, word_count=len(words))
                if context is not None:
                    region_record['edge_context'] = context
                if display:
                    region_record['coordinates'] = 'display'
                    region_record['source_box'] = list(fitz.Rect(region['box']) * p.derotation_matrix)
                if 'numeric_columns' in region:
                    columns = region['numeric_columns']
                    need(isinstance(columns, list)
                         and all(type(column) is int and 0 <= column <= len(cuts) for column in columns),
                         'numeric column index is outside the region')
                    number = NUMBER + (r'(?:\s+±\s*' + NUMBER + r')?' if uncertainties else '')
                    region_record['numeric_review'] = [
                        {'row_y': row['y'], 'column': column, 'text': row['cells'][column]}
                        for row in rows for column in sorted(set(columns))
                        if row['cells'][column] and row['cells'][column] not in {'-', '–', '—'}
                        and not re.fullmatch(number, row['cells'][column])
                    ]
                regions.append(region_record)
            if d.get('render'):
                dest=Path(d['render']);dest.mkdir(parents=True,exist_ok=True)
                p.get_pixmap(matrix=fitz.Matrix(2,2)).save(str(dest/f'p{n}.png'))
            review = ocr_note or ('OCR or blank' if not blocks else 'verify order and nontext against page')
            page_record = dict(page=n,size=[w,p.cropbox.height],rotation=p.rotation,blocks=ordered,
                               regions=regions,review=review,images=len(p.get_images()))
            if ocr is not None:
                page_record['text_source'] = 'ocr' if textpage is not None and ordered else (
                    'text_layer' if ordered else 'none')
                if partial and textpage is not None:
                    detected_sources = {block['text_source'] for block in ordered if block['text']}
                    page_record['text_source'] = ('mixed' if len(detected_sources) > 1
                                                  else next(iter(detected_sources), 'none'))
            if document_output:
                page_record['display_size'] = [p.rect.width, p.rect.height]
                for order, block in enumerate(ordered, 1):
                    block['reading_order'] = order
                page_record['blank'] = not ordered and not page_record['images'] and not p.get_drawings()
            if d.get('layout_regions'):
                page_record['layout_regions'] = structure_regions(n, d['layout_regions'], ordered)
            pages.append(page_record)
        if d.get('running_margins'):
            mark_repeated_margins(pages)
        if document_output:
            document = {'source_pdf':d['pdf'], 'coordinate_system':'unrotated PDF page, top-left origin, points',
                        'pages':pages}
            if 'table_groups' in d:
                document['tables'] = join_table_regions(pages, d['table_groups'])
            return document
        return pages

"""Local work files only. JSON is read as UTF-8, including BOM."""
import sys,json,re,collections,hashlib,subprocess,shutil
from pathlib import Path
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def emit(x):print(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False))
def need(v,msg):
    if not v:raise ValueError(msg)
def index(rows):
    out={}
    for r in rows:
        k=r['id'];need(k and k not in out,'empty or duplicate id '+str(k));out[k]=r
    return out
def check(case,result):
    errors=[]
    if 'case_id' not in case or case.get('case_id')!=result.get('case_id'):errors.append('case_id')
    c=case.get('output_contract')
    keys=c.get('required',list(c.get('properties',c))) if isinstance(c,dict) else c
    if not isinstance(keys,list) or not all(isinstance(k,str) for k in keys):errors.append('inspect contract manually')
    else:errors.extend('missing '+k for k in keys if k not in result)
    emit(dict(top_level_issues=errors,contract=c))
    return bool(errors)
if __name__=='__main__':
    if sys.argv[1]=='check':sys.exit(check(read(sys.argv[2]),read(sys.argv[3])))
    if sys.argv[1]=='inspect':
        c=read(sys.argv[2]);emit({k:c.get(k) for k in ('case_id','output_contract')});sys.exit()
    if sys.argv[1]=='demo':data=read(Path(__file__).with_name('example.json'))
    else:data=read(sys.argv[1])
    emit(run(data))

