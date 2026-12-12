import re
from pathlib import Path


PAGE_MARKER = re.compile(r'(?:=+ PDF PAGE ([1-9]\d*) =+|PAGE ([1-9]\d*))')


def source_lookup(sources, source_root=None):
    result = {}
    for source_id, source in index(sources).items():
        if 'text_path' not in source:
            result[source_id] = {'paragraphs': source['paragraphs']}
            continue
        path = Path(source['text_path'])
        if source_root is not None:
            path = source_root / path
        lines = path.read_text(encoding='utf-8-sig').splitlines()
        paragraphs = {}
        ranges = source.get('paragraphs', {})
        for paragraph_id, bounds in ranges.items():
            start, end = bounds
            need(type(start) is int and type(end) is int and 1 <= start <= end <= len(lines),
                 f'{source_id}/{paragraph_id}: invalid source line range')
            paragraphs[paragraph_id] = '\n'.join(lines[start - 1:end])
        result[source_id] = {'paragraphs': paragraphs, 'lines': lines, 'ranges': ranges}
        if source.get('physical_page_markers'):
            markers = [(line_number, int(marker[1] or marker[2])) for line_number, line in enumerate(lines, 1)
                       if (marker := PAGE_MARKER.fullmatch(line.strip()))]
            page_numbers = [page for _, page in markers]
            need(markers and page_numbers == sorted(set(page_numbers)),
                 f'{source_id}: expected ascending physical-page markers without duplicates')
            result[source_id]['page_markers'] = markers
    return result


"""Resolve an exact, distinctive excerpt to a single source and line interval."""


def pin(row, sources):
    if any(k in row for k in ("paragraph_id", "quote_lines")):
        return row
    quote = ' '.join(row.get("quote", "").split())
    if len(quote)<12:
        return row
    matches=[]
    for source_id, item in sources.items():
        if "source_id" in row and row["source_id"]!=source_id:
            continue
        if "lines" not in item:
            if any(quote in ' '.join(p.split()) for p in item['paragraphs'].values()):
                return row
            continue
        lines=item["lines"]
        for i, line in enumerate(lines):
            if not line.strip():
                continue
            excerpt=' '.join(line.split())
            if not quote.startswith(excerpt):
                continue
            j=i
            while len(excerpt)<len(quote) and j+1<len(lines) and quote.startswith(excerpt+" "):
                j+=1
                excerpt=' '.join((excerpt+" "+lines[j]).split())
            if excerpt==quote:
                matches.append((source_id,i+1,j+1))
                if len(matches)>1:
                    return row
    if len(matches)!=1:
        return row
    file_id,first,last=matches[0]
    return dict(row,source_id=file_id,quote_lines=[first,last],alignment="unique full lines")


def check_evidence(record, sources):
    record=pin(record,sources)
    source_id = record.get('source_id')
    paragraph_id = record.get('paragraph_id')
    prefix = f"{record['id']} source evidence"
    need(source_id in sources, f'{prefix}: supply source_id and quote_lines [first,last] from a single source, remove hand-copied quote unless it matches the full lines. Got source_id {source_id}')
    source = sources[source_id]
    raw_quote = record.get('quote', '')
    pages = None
    if paragraph_id in source['paragraphs']:
        paragraph = ' '.join(source['paragraphs'][paragraph_id].split())
    else:
        generated_id = isinstance(paragraph_id, str) and paragraph_id.startswith('lines:')
        need('quote_lines' in record and (paragraph_id is None or generated_id),
             f'{prefix}: supply quote_lines [first,last] and omit copied quote for text_path sources, or give a valid paragraph_id. Got {paragraph_id}')
        paragraph = None
    if 'quote_lines' in record:
        need('lines' in source, f'{prefix}: quote_lines requires text_path')
        selected = record['quote_lines']
        need(isinstance(selected, list) and len(selected) == 2, f'{prefix}: quote_lines must be [start, end]')
        start, end = selected
        lower, upper = source['ranges'].get(paragraph_id, (1, len(source['lines'])))
        need(type(start) is int and type(end) is int and lower <= start <= end <= upper,
             f'{prefix}: quote_lines outside the cited paragraph')
        if paragraph is None:
            generated_id = f'lines:{start}-{end}'
            need(paragraph_id in (None, generated_id), f'{prefix}: expected paragraph_id {generated_id}')
            paragraph_id = generated_id
        exact = ' '.join(' '.join(source['lines'][start - 1:end]).split())
        need(not raw_quote or ' '.join(raw_quote.split()) == exact,
             f'{prefix}: supplied quote differs from quote_lines')
        raw_quote = exact
        if 'page_markers' in source:
            markers = source['page_markers']
            prior = [page for line, page in markers if line <= start]
            following = [page for line, page in markers if start < line <= end]
            need(prior, f'{prefix}: no physical-page marker before quote')
            pages = [prior[-1], *following]
            need(record.get('pdf_pages', pages) == pages, f'{prefix}: expected physical PDF pages {pages}')
    quote = ' '.join(raw_quote.split())
    need(quote and (paragraph is None or quote in paragraph), f'{prefix}: quote absent from cited paragraph')
    evidence = dict(record, paragraph_id=paragraph_id, quote=quote)
    if pages is not None:
        evidence['pdf_pages'] = pages
    if not evidence.get('location') and 'quote_lines' in record:
        location = f'{source_id} lines {start}-{end}'
        if pages is not None:
            physical_pages = ', '.join(str(page) for page in pages)
            location += f' (physical PDF pages {physical_pages})'
        evidence['location'] = location
    return evidence


def query_edges(query, nodes, edges, aliases):
    term = query.get('term', '')
    node_ids = [term] if term in nodes else aliases.get(term.casefold().strip(), [])
    direction = query.get('direction')
    need(direction in (None, 'in', 'out'), 'direction must be in or out')
    if len(node_ids) > 1:
        return [], [['ambiguous query', term, node_ids]]
    filters = {field: query[field] for field in ('relation', 'scope', 'polarity', 'source_id', 'study', 'metric', 'evidence_type')
               if field in query}
    relations = filters.pop('relation', [])
    if isinstance(relations, str):
        relations = [relations]
    need(isinstance(relations, list) and all(isinstance(item, str) and item for item in relations),
         'relation must be a string or list of nonempty strings')
    hits = []
    for edge in edges.values():
        start, end = edge['from'], edge['to']
        incident = (start in node_ids and direction != 'in') or (end in node_ids and direction != 'out')
        if (not term or incident) and (not relations or edge['relation'] in relations) and all(
            edge.get(field) == value for field, value in filters.items()
        ):
            hits.append({'edge': edge, 'source': nodes[start], 'target': nodes[end]})
    return hits, []


def edge_difference(edge):
    from decimal import Decimal, InvalidOperation

    request = edge['difference']
    left = request['reference']
    right = request['target']
    names = [item.get('name') for item in (left, right)]
    need(all(isinstance(name, str) and name.strip() for name in names) and names[0] != names[1],
         f"{edge['id']}: name two distinct comparison operands")
    unit = request.get('unit')
    need(isinstance(unit, str) and unit.strip(), f"{edge['id']}: give the shared unit")
    try:
        before = Decimal(str(left['value']))
        after = Decimal(str(right['value']))
        observed = Decimal(str(request['reported'])) if 'reported' in request else None
    except InvalidOperation as error:
        raise ValueError(f"{edge['id']}: comparison values must be numbers") from error
    need(before.is_finite() and after.is_finite() and (observed is None or observed.is_finite()),
         f"{edge['id']}: comparison values must be finite")
    delta = after - before
    result = {
        'reference': left,
        'target': right,
        'input_unit': unit,
        'target_minus_reference': str(delta),
        'difference_unit': 'pp' if unit in ('%', 'percent') else unit,
        'reported_matches': observed == delta if observed is not None else None,
    }
    if request.get('report_relative'):
        result['relative_change_percent'] = str(delta / before * 100) if before else None
    return result


def run(d, source_root=None):
    nodes = index(d['nodes'])
    edges = index(d['edges'])
    aliases = {}
    review = []
    sources = source_lookup(d['sources'], source_root) if 'sources' in d else None
    if sources is not None:
        errors = []
        for records in (nodes, edges):
            for key, record in records.items():
                try:
                    records[key] = check_evidence(record, sources)
                    for field in ('condition_evidence','mentions','reference_evidence','second_evidence'):
                        if field not in record: continue
                        entries=record[field] if isinstance(record[field],list) else [record[field]]
                        for entry in entries:
                            check_evidence(dict(entry,id=key+'/'+field),sources)
                except ValueError as error:
                    errors.append(str(error))
        need(not errors, '\n'.join(errors))
    for k,v in nodes.items():
        need(v.get('type') and v.get('location') and v.get('quote'),k+' node evidence')
        for s in [v['name']]+v.get('aliases',[]):
            ids=aliases.setdefault(s.casefold().strip(),[])
            if k not in ids:ids.append(k)
    seen={}
    for k,e in edges.items():
        a,b=e['from'],e['to'];need(a in nodes and b in nodes,k+' dangling endpoint')
        for f in ('relation','scope','location','quote','polarity'):need(e.get(f),k+' missing '+f)
        if 'difference' in e:
            difference = edge_difference(e)
            edges[k] = dict(e, computed_difference=difference)
            if difference['reported_matches'] is False:
                review.append([k, 'declared difference disagrees with target minus reference',
                               difference['target_minus_reference'], difference['difference_unit']])
        key=(a,e['relation'],b,e['scope'])
        if key in seen:review.append([seen[key],k,'compare polarity and sources'])
        seen[key]=k
    result = dict(nodes=nodes, edges=edges, ambiguous={k: v for k, v in aliases.items() if len(v) > 1},
                  review=review)
    if 'queries' in d:
        results = {}
        for identifier, query in index(d['queries']).items():
            filters = query.get('query', query)
            need(isinstance(filters, dict), f'{identifier}: query must contain a filter object')
            hits, query_review = query_edges(filters, nodes, edges, aliases)
            if 'expected_sources' in query:
                expected = query['expected_sources']
                need(isinstance(expected, list) and all(isinstance(value, str) and value for value in expected),
                     f'{identifier}: expected_sources must be a list of source IDs')
                hit_sources = {hit['edge'].get('source_id') for hit in hits}
                missing = sorted(set(expected) - hit_sources)
                if missing:
                    query_review.append([identifier, 'expected sources missing from query', missing])
            if 'expected_edges' in query:
                expected = query['expected_edges']
                need(isinstance(expected, list) and all(isinstance(value, str) and value for value in expected),
                     f'{identifier}: expected_edges must be a list of edge IDs')
                hit_ids = {hit['edge']['id'] for hit in hits}
                missing = sorted(set(expected) - hit_ids)
                if missing:
                    query_review.append([identifier, 'expected edges missing from query', missing])
            results[identifier] = {'hits': hits, 'review': query_review}
            review.extend(query_review)
        result['query_results'] = results
    else:
        result['hits'], query_review = query_edges(d.get('query', {}), nodes, edges, aliases)
        review.extend(query_review)
    return result

"""Local work files only. JSON is read as UTF-8, including BOM."""
import sys,json,collections,hashlib,subprocess,shutil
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

