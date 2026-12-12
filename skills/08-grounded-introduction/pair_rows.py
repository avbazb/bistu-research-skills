"""Find nearby rows with aligned metrics for a comparison. Verify controls in the paper."""
from pathlib import Path
import argparse
import json
import re
import unicodedata
from itertools import combinations

NUM=re.compile(r'^[+−-]?(?:\d+\.\d+|\.\d+|\d+%)(?:%|\*|†)?$')
CUE=re.compile(r'(?i)\b(?:w/o|with(?:out)?|no|only|all|remove[ds]?|omit(?:ted)?|add(?:ed)?|versus|vs|baseline|control)\b|[+] |移除|使用|未加|对照')
TITLE=re.compile(r'(?im)^\s*(?:table|表)\s*[\dA-Z]+[.:：][^\n]+')
def rows(words):
    bands=[]
    for w in sorted(words,key=lambda t:(t[1]+t[3])/2):
        cy=(w[1]+w[3])/2
        if not bands or cy-bands[-1][0]>2.5:bands.append((cy,[]))
        bands[-1][1].append(w)
    for cy,band in bands:
        line=sorted(band,key=lambda t:t[0])
        numbers=[j for j,w in enumerate(line) if NUM.fullmatch(w[4])]
        if not numbers:continue
        first=numbers[0]
        label=' '.join(w[4] for w in line[:first]).strip()
        if not label or len(label)>100:continue
        seq=[]
        for w in line[first:]:
            if not NUM.fullmatch(w[4]):break
            seq.append(w)
        if len(seq)<2 or len(seq)>12:continue
        yield dict(label=label,values=[w[4] for w in seq],y=round(cy,1),
                   x=[round((w[0]+w[2])/2,1) for w in seq])


def pairs(candidates):
    for a,b in combinations(candidates,2):
        if abs(a['y']-b['y'])>55 or len(a['x'])!=len(b['x']):continue
        if any(abs(u-v)>8 for u,v in zip(a['x'],b['x'])):continue
        labels=[a['label'],b['label']]
        if labels[0]==labels[1] or any(s.endswith(('.',':','。')) for s in labels):continue
        sets=[set(re.findall(r'[\w-]+',s.lower())) for s in labels]
        overlap=len(sets[0]&sets[1])/max(1,len(sets[0]|sets[1]))
        cue=bool(CUE.search(' '.join(labels)))
        yield (3*overlap+int(cue)+min(len(a['x']),5)/10-abs(a['y']-b['y'])/100,
               dict(first=a,second=b))


def scan(pdf,count):
    import fitz
    all_pairs=[]
    with fitz.open(pdf) as doc:
        if doc.needs_pass:return {'skip':'encrypted'}
        for pg in doc:
            raw=unicodedata.normalize('NFKC',pg.get_text())
            titles=[s.strip()[:135] for s in TITLE.findall(raw)]
            if not titles:continue
            cue=bool(re.search('ablation|消融|controlled comparison', ' '.join(titles),re.I))
            for rank,pair in pairs(list(rows(pg.get_text('words')))):
                all_pairs.append((rank+int(cue)*1.9,dict(page=pg.number+1,headings=titles,**pair)))
    top=[]
    per_page={}
    for _,pair in sorted(all_pairs,key=lambda x:-x[0]):
        page=pair["page"]
        if per_page.get(page,0)>=2:continue
        top.append(pair)
        per_page[page]=per_page.get(page,0)+1
        if len(top)>=count:break
    return top


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('pdf',type=Path,nargs='+')
    ap.add_argument('--limit',type=int,default=4)
    args=ap.parse_args()
    print(json.dumps({p.name:scan(p,args.limit) for p in args.pdf},ensure_ascii=False))