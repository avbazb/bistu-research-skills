"""Create an editable page map and extract the draft from the source immediately."""
import sys,json,unicodedata,statistics,re
from pathlib import Path
from material import areas,save
import fitz,make

def plan(pg,path):
    blocks=[]
    for b in pg.get_text('dict',flags=0)['blocks']:
        spans=[z for line in b['lines'] for z in line['spans'] if z['text'].strip()]
        if not spans:continue
        text=' '.join(''.join(z['text'] for z in ln['spans']).strip() for ln in b['lines'])
        text=unicodedata.normalize('NFKC',text).strip()
        x,t,r,y=b['bbox'];weight=sum(len(s['text']) for s in spans)
        size=sum(s['size']*len(s['text']) for s in spans)/weight
        blocks.append(dict(id=b['number'],box=list(b['bbox']),text=text,size=size,
                           lines=len(b['lines']),width=r-x,top=t,left=x,bottom=y,right=r))
    sample=[b['size'] for b in blocks if b['lines']>=2 and len(b['text'])>115 and re.search(r'[^\W\d_]{4}',b['text'])]
    size=statistics.median(sample) if sample else 10
    mid=pg.cropbox.width/2
    captions=[];pool=[]
    for b in blocks:
        match=re.match(r'^(Table|Fig(?:ure)?\.?|图|表)\s*([0-9]+[a-z]?|[IVXLCDM]+)(?=[.：:、]|[\u4e00-\u9fff])',b['text'],re.I)
        if match:
            b.update(name=b['text'][:match.end(2)],table=match[1].casefold() in ('table','表'))
            captions.append(b);continue
        heading=bool(b['lines']==1 and re.match(r'^(?:[IVXLCDM]+\.|\d+(?:\.\d+)*\.?)\s+[A-Z]',b['text']) and b['size']>=.78*size)
        if (not heading and b['size']<.93*size) or b['width']<.108*pg.cropbox.width:continue
        if not re.search(r'[^\W\d_]{3}',b['text']):continue
        if len(re.findall(r'\d+[.]\d+',b['text']))>3 and len(b['text'].split())<b['lines']*2:continue
        pool.append(b)
    # A full-width paragraph splits the page into independent column bands.
    spans=[b for b in pool if b['left']<mid-22 and b['right']>mid+22]
    def order(b):
        return (sum(s['top']<b['top'] for s in spans),b in spans,b['left']>mid-6,b['top'])
    pool.sort(key=order)
    page=dict(file=str(path),page=pg.number+1,frames=[b['box'] for b in pool],
              legends={b['name']:b['box'] for b in captions if not b['table']})
    for b in pool:print('body',b['id'],b['text'][:48],'...',b['text'][-22:])
    for b in captions:print('caption',b['id'],b['name'],b['text'][:70])
    found=[]
    for side,rec,group in areas(pg):
        if all(re.fullmatch(r'c\d+',s) for s in rec['columns']):continue
        if any(re.search('[\uE000-\uF8FF\uFFFD]',col) for col in rec['columns']):continue
        x=min(w[0] for y,ws,ps in group for w in ws)
        r=max(w[2] for y,ws,ps in group for w in ws)
        y1,y2=rec['y']
        def distance(b):
            vertical=min(abs(y1-b['bottom']),abs(b['top']-y2))
            return vertical+abs((x+r-b['left']-b['right'])/5)
        possible=[b for b in captions if b['table'] and b['left']<r and b['right']>x and distance(b)<75]
        if not possible:continue
        c=min(possible,key=distance)
        k='t'+str(len(found)+1)
        found.append(dict(id=k,file=str(path),**rec,table=c['name'],caption=c['text'],caption_box=c['box'],csv=k+'.csv'))
        print(k,c['name'],len(group),'rows',rec['columns'])
    return dict(pages=[page],tables=found)
if __name__=='__main__':
    if len(sys.argv)<4:raise SystemExit('page.py PAPER.pdf PAGE_OR_CAPTION WORK_DIRECTORY [OUTPUT_TABLE_1.csv ...]')
    path=Path(sys.argv[1]).resolve();out=Path(sys.argv[3])
    with fitz.open(path) as pdf:
        key=sys.argv[2]
        if key.isdigit():n=int(key)
        else:
            # Prefer an actual printed legend to mentions of the table within running text.
            labels=[x.strip() for x in key.split(',')]
            pattern=lambda label:re.compile(r'^\s*'+r'\s+'.join(re.escape(t) for t in label.split())+r'\s*[:.：、]',re.I)
            hits=[pg.number+1 for pg in pdf if all(any(pattern(label).match(b[4]) for b in pg.get_text('blocks')) for label in labels)]
            if len(hits)!=1:raise ValueError(f'Found {hits} for {labels}. Supply the physical page number.')
            n=hits[0]
            print('physical page',n)
        if not 1<=n<=len(pdf):raise ValueError('select a page starting at 1')
        job=plan(pdf[n-1],path)
    # A page note belongs outside the transcription. Leave the authors' words untouched.
    if len(sys.argv)>4:
        if len(sys.argv)-4!=len(job['tables']):print('Review candidate tables before assigning filenames.')
        else:
            for t,name in zip(job['tables'],sys.argv[4:]):t['csv']=name
    make.p=out/'job.json';save(make.p,job)
    draft=out/'draft';draft.mkdir(exist_ok=True)
    make.produce(job,make.tables(job,out),draft)
    if (draft/'body.txt').is_file():
        print('Source text is in draft/body.txt. Copy the file unchanged. Retain original grammar, orthography, case and punctuation. Edit frame coordinates or joins in job.json for extraction issues. Put comments in the answer, outside body.txt.')
    print('Original table header and data boxes are in draft/structure.json. Inspect and copy the files requested by the task.')
