"""Check aligned rows of printed numeric values against a transcribed TeX table."""
import re
import json
import argparse
from pathlib import Path
from collections import Counter
from decimal import Decimal

number=re.compile(r'^[+\-−]?\d+(?:\.\d+)?%?$')
def token(text):
    return str(Decimal(text.replace('−','-').rstrip('%')).normalize())

def blocks(page):
    groups=[]
    words=sorted(page.get_text('words'),key=lambda w:(w[3],w[0]))
    for w in words:
        if not number.fullmatch(w[4]):continue
        if not groups or w[3]-groups[-1][0]>2.0:
            groups.append([w[3],[]])
        groups[-1][1].append(w)
    results=[]
    for y,raw in groups:
        row=sorted(raw,key=lambda w:w[0])
        if len(row)<2 or not any('.' in w[4] for w in row):continue
        x=[(w[0]+w[2])/2 for w in row]
        if not results or y-results[-1][-1]['y']>32 or len(x)!=len(results[-1][-1]['x']) or any(abs(u-v)>8 for u,v in zip(x,results[-1][-1]['x'])):
            results.append([])
        results[-1].append(dict(y=round(y,1),x=x,values=[w[4] for w in row]))
    return [b for b in results if len(b)>1]

def differences(block,tex):
    pool=Counter()
    for row in re.split(r'\\\\',tex):
        line=[]
        for c in re.split(r'(?<!\\)&',row):
            t=re.sub(r'\\(?:textbf|mathbf|num|emph)\{([^{}]+)\}',r'\1',c)
            t=t.replace(r'\%','').strip(' \n\r\t$')
            if number.fullmatch(t):line.append(token(t))
        if line:pool[tuple(line)]+=1
    missing=[];matched=0
    for r in block:
        k=tuple(token(v) for v in r['values'])
        if pool[k]:
            matched+=1
            pool[k]-=1
        else:missing.append(dict(y=r['y'],values=r['values']))
    return matched,missing

def examine(pdf,physical_page=None,tex=None):
    import fitz
    out=[]
    with fitz.open(pdf) as d:
        if physical_page and not 1<=physical_page<=len(d):raise ValueError("page out of range")
        for n in ([physical_page] if physical_page else range(1,len(d)+1)):
            for group in blocks(d[n-1]):
                if tex is None:
                    out.append(dict(page=n,rows=[dict(y=r['y'],values=r['values']) for r in group]))
                else:
                    matched,missing=differences(group,tex)
                    if matched and missing:
                        out.append(dict(page=n,matched=matched,unmatched=missing))
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf",type=Path)
    p.add_argument("page",type=int)
    p.add_argument("--tex",type=Path)
    a=p.parse_args()
    print(json.dumps(examine(a.pdf,a.page,a.tex.read_text(encoding='utf8') if a.tex else None),ensure_ascii=False))
