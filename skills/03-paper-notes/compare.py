"""Address a comparison by two literal PDF fragments, then compute all selected endpoints."""
import re,json,sys
from decimal import Decimal
from pathlib import Path
from material import run_export,load
from tool import folded
import fitz

def read_rows(file,n):
    with fitz.open(file) as doc:
        if not 1<=n<=len(doc):raise ValueError('choose a physical page starting at 1')
        pg=doc[n-1]
        return pg.get_text()

def locate(text,needle):
    # Preserve the original line breaks and precision even though selection ignores whitespace.
    rows=text.splitlines()
    tokens=[(k,w) for k,line in enumerate(rows) for w in folded(line).split()]
    terms=folded(needle).split()
    hits=[i for i,item in enumerate(tokens) if terms and item[1]==terms[0] and [b for a,b in tokens[i:i+len(terms)]]==terms]
    if len(hits)!=1:raise ValueError(f'{needle!r} has {len(hits)} matches. Use exact adjacent printed words from --show, including punctuation and a distinctive label.')
    j=hits[0];a,b=tokens[j][0],tokens[j+len(terms)-1][0]
    return dict(quote=' '.join(w for k,w in tokens[j:j+len(terms)]),source_lines=[a+1,b+1])

def number(row,index):
    # Slash-separated cells contain multiple metrics. Labels and settings are
    # outside the final K fields, so their numbers never become measurements.
    tokens=[x for term in row['quote'].split() for x in term.split('/')]
    try:v=tokens[index]
    except IndexError:raise ValueError('choose enough values at the end of each source row')
    try:
        d=Decimal(v.rstrip('%％').replace('−','-'))
        if not d.is_finite():raise ValueError('non-finite')
    except Exception:raise ValueError('expected a number, got '+repr(v)+' in '+row['quote'])
    return d,v

def options(page):
    """List rows with identical numeric controls except one. Descriptive labels remain visible."""
    from itertools import combinations
    from collections import defaultdict
    byblock=defaultdict(list)
    for w in page.get_text('words'):
        byblock[w[5]].append(w)
    pairs=[]
    for words in byblock.values():
        lines=[]
        for w in sorted(words,key=lambda w:w[1]+w[3]):
            y=(w[1]+w[3])/2
            if not lines or y-lines[-1][0]>2.7:lines.append((y,[]))
            lines[-1][1].append(w)
        rows=[]
        for _,ws in lines:
            row=sorted(ws,key=lambda w:w[0])
            tail=len(row)
            while tail and re.fullmatch(r'[-+−]?\d+\.\d+(?:/\d+\.\d+)*%?',row[tail-1][4]):tail-=1
            if len(row)-tail<2:continue
            k=tail
            while k and re.fullmatch(r'[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+|[a-zA-Z%]+)?',row[k-1][4]):k-=1
            if tail-k<2:continue
            tokens=[w[4] for w in row]
            segment=' '.join(tokens[k:])
            if segment not in folded(page.get_text()):continue
            rows.append((tokens[k:tail],segment,[(w[0]+w[2])/2 for w in row[k:]],' '.join(tokens[:k])))
        for (a,l,x,lab),(b,r,y,rab) in combinations(rows,2):
            if len(a)!=len(b) or len(x)!=len(y) or any(abs(u-v)>12 for u,v in zip(x,y)):continue
            different=[(u,v) for u,v in zip(a,b) if u!=v]
            if len(different)!=1:continue
            pairs.append(dict(same=[u for u,v in zip(a,b) if u==v],change=different[0],labels=[lab,rab],quotes=[l,r]))
    return pairs


def header_support(text,labels):
    # Labels such as v1.0/2.0 are part of the header, not measured endpoints.
    versions=set(re.findall(r'\d+\.\d+',labels))
    if not versions:return []
    found=[]
    for i,line in enumerate(text.splitlines(),1):
        if re.search(r'(?i)\b(?:v|version\s*)\d+\.\d+',line) and versions.intersection(re.findall(r'\d+\.\d+',line)):
            found.append(dict(quote=line.strip(),source_lines=[i,i]))
    return found if len(found)==1 else []


def build(spec,base,out):
    notes=[];sources={};queries=[]
    for q in spec['items']:
        evidence=[]
        for ref in q['evidence']:
            path=(base/ref.get('file',spec.get('file',''))).resolve()
            n=ref['page']
            key=str(path)+'#'+str(n)
            if key not in sources:
                section=dict(id='s'+str(len(sources)+1),pdf=str(path),page=n)
                sources[key]=(section,read_rows(path,n))
            sec,text=sources[key]
            for quote in ref['quotes']:
                evidence.append(dict(section=sec['id'],location=path.name+' p.'+str(n),**locate(text,quote)))
        if not evidence:raise ValueError('give an original quote')
        seen={r['section'] for r in evidence}
        for sec,txt in sources.values():
            if sec['id'] in seen:
                for label in header_support(txt,str(q.get('metrics',[]))):
                    evidence.append(dict(section=sec['id'],location=Path(sec['pdf']).name+' p.'+str(sec['page']),**label))
        note=dict(id=q['id'],section=evidence[0]['section'],claim=q['claim'],conditions=q['conditions'],
                  location=q['location'],evidence=evidence,facets={'item':q['id']},tags=q.get('tags',[]),kind='interpretation')
        cols=q.get('metrics',[])
        if cols:
            note.update(calculation=[],derived_values=[],kind='measurement_and_calculation')
            a,b=evidence[:2]
            note['arms']=[a['quote'],b['quote']]
            for j,field in enumerate(cols,-len(cols)):
                x,l=number(a,j);y,r=number(b,j)
                label,unit=field
                delta=format(y-x,'f')
                note['calculation'].append(dict(metric=label,before=l,after=r,formula=r+' − '+l,value=delta,unit=unit))
                note['derived_values'].append(delta)
                note['claim']+=' '+label+' '+l+' → '+r+'，差值 '+delta+' '+unit+'。'
        notes.append(note)
        queries.append(dict(id=q['id'],where={'item':q['id']}))
        print(q['id'],note['claim'])
    run_export('notebook.py',dict(sections=[entry[0] for entry in sources.values()],notes=notes,queries=queries),out)

if __name__=='__main__':
    if sys.argv[1:2]==['--show']:
        for page in sys.argv[3:]:
            print('PDF page',page)
            with fitz.open(sys.argv[2]) as pdf:
                for match in options(pdf[int(page)-1]):
                    print('Aligned settings with one numeric change. Check row labels and units:',json.dumps(match,ensure_ascii=False))
                for b in pdf[int(page)-1].get_text('blocks'):
                    s=folded(b[4])
                    if len(s)<520 or len(re.findall(r'\d+\.\d+',s))>=3:print(s)
    elif len(sys.argv)==3:
        path=Path(sys.argv[1]);build(load(path),path.parent,Path(sys.argv[2]))
    else:raise SystemExit('compare.py --show FILE PAGES...   or   compare.py JOB.json OUTPUT')
