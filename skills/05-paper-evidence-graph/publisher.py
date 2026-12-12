"""Link a cited JATS table to the article by DOI. Keep data rows separate from narrative claims."""
from decimal import Decimal
from pathlib import Path
import hashlib
import re
import xml.etree.ElementTree as ET

def line(elem):
    return ' '.join(''.join(elem.itertext()).split()) if elem is not None else ''

def identifier(s):
    return re.sub(r'^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)','',str(s).strip().casefold())

def expand(parent):
    grid={}
    for i,tr in enumerate(parent.findall('./tr')):
        j=0
        for cell in tr:
            if cell.tag not in ('th','td'):continue
            while (i,j) in grid:j+=1
            height=int(cell.get('rowspan',1))
            width=int(cell.get('colspan',1))
            if min(height,width)<1 or height*width>2048:raise ValueError('inspect irregular cell spans')
            val=line(cell)
            for r in range(i,i+height):
                for c in range(j,j+width):
                    if (r,c) in grid:raise ValueError('overlapping table cells')
                    grid[r,c]=val
            j+=width
    if not grid:return []
    n=max(j for i,j in grid)+1
    return [[grid.get((r,c),'') for c in range(n)] for r in range(max(i for i,j in grid)+1)]

def table_data(table):
    heads=expand(table.find('./thead')) if table.find('./thead') is not None else []
    body=expand(table.find('./tbody')) if table.find('./tbody') is not None else expand(table)
    if not body:return [],[]
    if not heads:
        # Some JATS publishers put a repeated header below each full-width section title.
        blocks=[body[i+1] for i,r in enumerate(body[:-1]) if len(r)>1 and len(set(r))==1 and r[0]]
        if len(blocks)>1 and all(r==blocks[0] for r in blocks) and len(set(blocks[0]))==len(blocks[0]) and all(re.search(r'[^\W\d_]',v) for v in blocks[0]):
            return blocks[0],body
        return [],body
    labels=[' / '.join(dict.fromkeys(t for t in col if t)) for col in zip(*heads)]
    return labels,body

def section_for(table,n):
    """Read a section title only when the next row repeats the known headings."""
    for i in range(n-2,-1,-1):
        cells=table['rows'][i]
        if len(set(cells))==1 and len(cells)>1 and table['rows'][i+1]==table['columns']:
            return cells[0]
    return ''

def matched(path,source):
    doi=identifier(source.get('doi',''))
    if not doi:return []
    docs=[]
    for xml in sorted(Path(path).parent.glob('*.xml')):
        try:
            raw=xml.read_bytes()
            doc=ET.fromstring(raw)
        except (OSError,ET.ParseError):continue
        for el in doc.iter():el.tag=el.tag.split('}')[-1]
        key=doc.find('./front/article-meta/article-id[@pub-id-type="doi"]')
        if identifier(line(key))==doi:
            docs.append((xml,doc,hashlib.sha256(raw).hexdigest()))
    if len({h for _,_,h in docs})!=1:return []
    xml,doc,h=docs[0]
    tables=[]
    for wrap in doc.findall('./body//table-wrap'):
        label=line(wrap.find('./label'))
        if not label:continue
        pid=[p for p,t in source['paragraphs'].items() if re.search(r'(?<!\w)'+re.escape(label)+r'(?!\w)',t,re.I)]
        if not pid:continue
        table=wrap.find('.//table')
        if table is None:continue
        try:columns,rows=table_data(table)
        except (ValueError,TypeError):continue
        if not rows:continue
        tables.append(dict(source_id=source['id'],xml=xml.name,sha256=h,doi=doi,
            table_id=wrap.get('id'),label=label,caption=line(wrap.find('caption')),
            cited_by=pid,columns=columns,rows=rows))
    return tables

def describe(table):
    yield table['label']+' | '+str(table['table_id'])+' | '+table['caption'][:155]
    yield ' | '.join(table['columns'])
    for i,cells in enumerate(table['rows'],1):
        if cells==table['columns']:continue
        if len(set(cells))==1 and len(cells)>1:
            yield str(i)+' | '+cells[0]
            continue
        s=str(i)+' | '+' | '.join(cells)
        fields=table['columns']
        if len(fields)==len(cells):
            values=[(Decimal(t.rstrip('%')),k) for k,t in zip(fields,cells)
                    if re.fullmatch(r'[-+]?\d+(?:\.\d+)?%?',t)]
            if values and len(values)>=2 and len(values)==len(cells)-2 and not any(
                    re.fullmatch(r'[-+]?\d+(?:\.\d+)?%?',t) for t in cells[:2]):
                top=max(x for x,k in values)
                s+=' | 行内最大值 '+str(top)+' ('+', '.join(k for x,k in values if x==top)+')'
        yield s
