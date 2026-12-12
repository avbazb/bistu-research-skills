"""Build translated passages from selected source blocks and sentence ranges."""
import json
from pathlib import Path
import re
import sys
from sources5 import extract,normalize,read,save
from make import main as render

def sentences(raw):
    # Keep decimals, figure numbers, citations and abbreviations inside their sentence.
    text=normalize(raw)
    boundaries=[0]
    for m in re.finditer(r'(?<=[.!?])\s+(?=[A-Z0-9•“‘(\[])|(?<=[。！？])\s*|\s+(?=•)',text):
        if re.search(r'(?:\b(?:figs?|dr|prof|mr|ms|eqs?|tabs?|no|vs|al|i\.e|e\.g)|\b[A-Z])\.$',text[:m.start()],re.I):
            continue
        boundaries.append(m.end())
    boundaries.append(len(text))
    return [s for lo,hi in zip(boundaries,boundaries[1:]) if (s:=text[lo:hi].strip())]

def passages(path,pages=()):
    for page in (pages or [None]):
        for src in extract(dict(file=str(path),page=page),path.parent):
            key=f"p{src['page']}b{src['block']}" if 'page' in src else f"t{src['paragraph']}"
            yield key,src,sentences(src['text'])

def select(location,lookup):
    selected=[]
    for item in location.split('+'):
        key,_,span=item.strip().partition(':')
        if key not in lookup:raise ValueError(f'{key}: use a block ID from --show')
        block,lines=lookup[key]
        start,end=1,len(lines)
        if span:
            a,_,b=span.partition('-')
            start=int(a)
            end=int(b or a)
        if not 1<=start<=end<=len(lines):
            raise ValueError(f'{item}: select sentences 1 through {len(lines)}')
        selected.append(dict(block,sentences=[start,end],text=' '.join(lines[start-1:end])))
    return selected

def compose(data,base,out):
    path=(base/data['file']).resolve()
    lookup={k:(b,rows) for k,b,rows in passages(path)}
    pieces,translated,metadata=[],{},[]
    for i,entry in enumerate(data['segments'],1):
        loc,translation,*extra=entry
        anchors=select(loc,lookup)
        original=' '.join(a['text'] for a in anchors)
        key=f's{i}'
        references=extra[0] if extra else {}
        if not isinstance(references,dict):raise ValueError('optional third field is a map from source phrases to their contextual translations')
        def replace(m):
            a=m[1]
            if a not in references:raise ValueError(f'{loc}: missing the meaning of {a}')
            return references[a]
        value=re.sub(r'\{\{([^{}]+)\}\}',replace,translation)
        pieces.append(dict(id=key,text=original,location=loc,joins=data.get('joins',{})))
        translated[key]=value
        metadata.append(dict(id=key,selection=loc,source_blocks=anchors,meanings=references))
    out.mkdir(exist_ok=True,parents=True)
    render(dict(pieces=pieces,translations=translated,terms=data.get('terms',{}),
                context=data.get('context',''),notes=data.get('notes',[])),base,out)
    if not all(translated.values()):return
    pairs=read(out/'pairs.json')
    review=[]
    for pair,record in zip(pairs,metadata):
        pair.update(record)
        pair['location']=pair.pop('source_blocks')
        for k,v in record['meanings'].items():review.append(f"- {record['selection']}　{k}　{v}")
    save(out/'pairs.json',pairs)
    if review:
        with (out/'review.md').open('a',encoding='utf8') as f:
            f.write('\n## 指代、操作和数量范围\n\n'+'\n'.join(review)+'\n')

def related(lookup,selected,limit=5):
    """Return precise number matches in other blocks, preferring equations and nearby definitions."""
    def numbers(s):
        return set(re.findall(r'(?<![0-9.])(?:[0-9]+\.[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+%)(?!\d)',s))
    values=set().union(*(numbers(s['text']) for s in selected))
    skip={f"p{s['page']}b{s['block']}" if 'page' in s else f"t{s['paragraph']}" for s in selected}
    if not values:return []
    found=[]
    keys=list(lookup)
    for index,key in enumerate(keys):
        if key in skip:continue
        block,lines=lookup[key]
        shared=numbers(block['text']) & values
        if not shared:continue
        eq=lambda s:len(s)<225 and bool(re.search(r'[=¼≈≃∝±−]',s)) and bool(re.search(r'\d',s))
        evidence=[key]
        for k in keys[max(0,index-1):index+2]:
            near=lookup[k][0]
            if k!=key and k not in skip and near.get('page')==block.get('page') and eq(near['text']):
                evidence.append(k)
        weight=3*int(eq(block['text']))+2*(len(evidence)-1)+len(shared)
        focus=next((s for s in lines if numbers(s)&shared),block['text'])
        excerpt=' '.join([key,focus[:365]]+[k+' '+lookup[k][0]['text'] for k in evidence[1:]])
        found.append((weight,key,sorted(shared),excerpt))
    return sorted(found,key=lambda p:-p[0])[:limit]

def outline(path,selectors,output):
    """Prepare the exact full-block ranges selected by the translator."""
    lookup={key:(b,lines) for key,b,lines in passages(path)}
    book=['@source '+path.as_posix()]
    selection=[]
    for sel in selectors:
        if '..' in sel:
            a,b=sel.split('..')
            keys=list(lookup)
            if a not in keys or b not in keys or keys.index(a)>keys.index(b):raise ValueError('choose ordered full-block IDs')
            selection.extend(keys[keys.index(a):keys.index(b)+1])
        else:selection.append(sel)
    seen=set()
    chosen=[]
    for word in selection:
        if word in seen:raise ValueError(f'{word} selected twice')
        seen.add(word)
        chunks=select(word,lookup)
        chosen.extend(chunks)
        book.append('@'+word+' ')
        for ch in chunks:
            print('@'+word,ch['text'])
    with output.open('x',encoding='utf8') as stream:stream.write('\n'.join(book)+'\n')
    print('Fill the translation beside each selected location in',output)
    print('To split a long passage, preserve all selected sentence numbers. Use {{term}} with @meaning for ambiguous references.')
    matches=related(lookup,chosen)
    if matches:
        print('同一篇论文其他位置出现了相同读数。以下内容用于回查，译文仍限于上方选段。')
        for _,key,values,context in matches:
            print(' / '.join(values),context)

def markup(raw):
    data=dict(terms={},segments=[],notes=[],joins={},uncertainty=[])
    for n,line in enumerate(raw.splitlines(),1):
        if not line.strip():continue
        key,sep,rest=line.strip().partition(' ')
        rest=rest.strip()
        if key=='@source':data['file']=rest
        elif key in ('@term','@join'):
            a,sep,b=rest.partition('|')
            if not sep:raise ValueError(f'line {n}: separate the two forms with |')
            data['terms' if key=='@term' else 'joins'][a.strip()]=b.strip()
        elif key=='@note':data['notes'].append(rest)
        elif key=='@unknown':data['uncertainty'].append(rest)
        elif key=='@answer':data['answer']=rest
        elif key=='@meaning':
            a,sep,b=rest.partition('|')
            if not data['segments'] or not sep:raise ValueError(f'line {n}: use @meaning after a translated passage')
            data['segments'][-1][2][a.strip()]=b.strip()
        elif key.startswith('@') and re.fullmatch(r'@(?:p[0-9]+b[0-9]+|t[0-9]+)[:+pbt0-9-]*',key):
            data['segments'].append([key[1:],rest,{}])
        elif key.startswith('@'):raise ValueError(f'line {n}: unknown marker {key}')
        elif data['segments']:data['segments'][-1][1]+=('\n' if data['segments'][-1][1] else '')+line.rstrip()
        else:raise ValueError(f'line {n}: put an @ location before the translation')
    if not data.get('file') or not data['segments']:raise ValueError('give @source and at least one @ location')
    return data

def stage(case,out,data,finished):
    from check_output_contract import validate
    contract=read(case)
    if not data.get('answer'):return
    files=['zh.md','pairs.json','terms.json','review.md']
    if not all((out/f).is_file() for f in files):return
    item=dict(case_id=contract['case_id'],status='completed' if finished else 'partial',
        answer=data['answer'],artifacts=files,evidence=['pairs.json','review.md'],
        changes=['根据原文区块与句子顺序生成双语对照和译稿。'],uncertainty=data.get('uncertainty',[]))
    target=out/'result.json'
    if target.exists() and (read(target).get('changes')!=item['changes'] or read(target).get('case_id')!=item['case_id']):
        print('Existing result kept:',target)
        return
    issues=validate(contract,item)
    if issues:
        print('Use the original contract to complete result.json:',issues)
        return
    save(target,item)
    print(target,item['status'])

if __name__=='__main__':
    if sys.argv[1]=='--outline':
        outline(Path(sys.argv[2]).resolve(),sys.argv[4:],Path(sys.argv[3]))
    elif sys.argv[1]=='--show':
        path=Path(sys.argv[2]).resolve()
        for key,_,lines in passages(path,list(map(int,sys.argv[3:]))):
            for n,line in enumerate(lines,1):print(f'{key}:{n} {line}')
    else:
        cfg=Path(sys.argv[1]).resolve()
        out=Path(sys.argv[2])
        data=read(cfg) if cfg.suffix.lower()=='.json' else markup(cfg.read_text(encoding='utf-8-sig'))
        compose(data,cfg.parent,out)
        if '--case' in sys.argv and all(r[1] for r in data['segments']):
            stage(Path(sys.argv[sys.argv.index('--case')+1]),out,data,'--reviewed' in sys.argv)
