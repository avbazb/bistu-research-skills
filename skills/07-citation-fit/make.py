"""Find competing passage candidates per claim. Cite only explicitly selected sources."""
from sources5 import *
from collections import Counter
import math,tool
def tokens(s):
    words=re.findall(r'[a-z0-9]+|[\u4e00-\u9fff]+',normalize(re.sub(r'(?<=[a-z])-\s+(?=[a-z])','',s.lower())))
    for w in words:
        if '\u4e00'<=w[0]<='\u9fff' and len(w)>1:
            for j in range(len(w)-1):yield w[j:j+2]
        else:yield w
def ranker(docs):
    counts=[Counter(tokens(d['text'])) for d in docs]
    df=Counter(w for bag in counts for w in bag)
    avg=sum(sum(b.values()) for b in counts)/max(len(counts),1) or 1
    def search(query):
        terms=set(tokens(query))
        scores=[]
        for j,bag in enumerate(counts):
            hits=terms&bag.keys()
            if not hits:continue
            k=1.2*(.25+.75*sum(bag.values())/avg)
            score=sum(math.log(1+(len(docs)-df[w]+.5)/(df[w]+.5))*bag[w]*2.2/(bag[w]+k) for w in sorted(hits))
            scores.append(dict(**docs[j],matches=sorted(hits),score=round(score,5)))
        return sorted(scores,key=lambda r:-r['score'])
    return search
def relabel(data,base,out):
    text=data['original']
    bynum=data['old_numbers'];reviews=data.get('occurrences',{})
    source=tool.run(dict(refs=data['refs'],old_numbers=bynum,text=text))
    pieces=[];audit=[];cursor=0
    for i,hit in enumerate(source['occurrences'],1):
        at=hit['offset'];end=text.index(']',at)+1
        update=reviews.get(str(i),{})
        keys=update.get('use',hit['refs'])
        marker='{{cite:'+','.join(keys)+'}}' if keys else ''
        pieces.extend([text[cursor:at],marker])
        audit.append(dict(position=i,previous=text[at:end],old_ids=hit['refs'],use=keys,
                      context=text[max(at-46,0):end],evidence=update.get('evidence'),scope=update.get('scope'),version=update.get('version')))
        cursor=end
    pieces.append(text[cursor:])
    marked=''.join(pieces)
    for edit in data.get('edits',[]):
        if not edit['old'] or marked.count(edit['old'])!=1:raise ValueError('specify one unique fragment between citations')
        marked=marked.replace(edit['old'],edit['new'],1)
    result=tool.run(dict(text=marked,refs=data['refs'],merges=data.get('merges',[])))
    mapping={m['from']:m['retained'] for m in result.get('merges',[])}
    for hit in audit:hit['new_numbers']=sorted({result['number'][mapping.get(k,k)] for k in hit['use']})
    bib=[]
    for i,entry in enumerate(result['ordered'],1):
        fields=[str(entry[k]) for k in ['author','title','year','venue','doi'] if entry.get(k)]
        if not entry.get('doi') and entry.get('url'):fields.append(entry['url'])
        bib.append(f'[{i}] '+'. '.join(fields))
    paper=result['text']+('\n\n## 参考文献\n\n'+'\n\n'.join(bib) if bib else '')+'\n'
    (out/'paper.md').write_text(paper,'utf8')
    save(out/'audit.json',dict(original=text,old_numbers=bynum,original_records=data['refs'],identities=data.get('identities',[]),occurrences=audit,
         edits=data.get('edits',[]),**result))
    print(result['text'])

def main(data,base,out):
    if 'original' in data and 'old_numbers' in data:return relabel(data,base,out)
    refs=tool.index(data['refs']);docs=[]
    for k,spec in refs.items():
        if not spec.get('file'):continue
        for b in extract(spec,base):
            docs.append(dict(ref=k,passage=k+'-'+str(len(docs)+1),**b))
    search=ranker(docs)
    sources={q['passage']:q for q in docs}
    old=data.get('old_numbers',{})
    audit=[];parts=[];ready=True
    for row in data['claims']:
        hits=search(row.get('query',row['text']))
        per={}
        for h in hits:
            candidates=per.setdefault(h['ref'],[])
            if len(candidates)<data.get('limit',2):candidates.append(h)
        selected=[sources[k] for k in row.get('select',[])]
        keys=list(dict.fromkeys(h['ref'] for h in selected))
        oldrefs=[dict(number=k,ref=old.get(str(k)),record=refs.get(old.get(str(k)))) for k in row.get('old',[])]
        mark='{{cite:'+','.join(keys)+'}}' if keys else ''
        if not keys and not row.get('omit_reason'):ready=False
        line=row['text']
        if '{cite}' not in line and (keys or row.get('omit_reason')):
            # An existing terminal citation occupies the same slot as the generated marker.
            line=re.sub(r'(?:\[\s*\d+(?:\s*[,，–-]\s*\d+)*\s*\])+(?=[。.!?！？]?\s*$)','{cite}',line)
        if '{cite}' in line:line=line.replace('{cite}',mark)
        elif mark:
            stop=re.search('[。！？.!?]$',line)
            line=line[:-1]+mark+line[-1] if stop else line+mark
        if row.get('paragraph'):parts.append('\n\n')
        parts.append(line)
        audit.append(dict(id=row['id'],old=oldrefs,original=row.get('original'),revised=row['text'],candidates=per,selected=selected,references=keys,
                          scope=row.get('scope',row.get('omit_reason')),version=row.get('version')))
    save(out/'candidates.json',audit)
    if not ready:
        for q in audit:print(q['id'],[(k,x[0]['passage'],x[0]['text'][:100]) for k,x in q['candidates'].items()])
        print('Choose passage ids in select after reading candidates.json or explain removal via omit_reason.');return
    result=tool.run(dict(refs=data['refs'],merges=data.get('merges',[]),text=''.join(parts)))
    aliases={m['from']:m['retained'] for m in result.get('merges',[])}
    for q in audit:
        q['new']=sorted({result['number'][aliases.get(k,k)] for k in q['references']})
        del q['candidates']
    bib=[]
    for i,ref in enumerate(result['ordered'],1):
        parts=[str(ref[k]) for k in ['author','title','year','venue','doi'] if ref.get(k)]
        if not ref.get('doi') and ref.get('url'):parts.append(ref['url'])
        bib.append(f'[{i}] '+'. '.join(parts))
    (out/'paper.md').write_text(result['text']+('\n\n## 参考文献\n\n'+'\n\n'.join(bib) if bib else '')+'\n','utf8')
    save(out/'audit.json',dict(occurrences=audit,**result))
    print('claims',len(audit),'references',len(bib))
def retrieve(queries,files):
    for f in files:
        docs=list(extract(dict(file=f),Path.cwd()))
        search=ranker(docs)
        for question in queries.split('|'):
            print(f,question)
            for hit in search(question)[:2]:
                print('page',hit.get('page'),'block',hit.get('block',hit.get('paragraph')),hit.get('bbox'),hit['text'][:720])
if __name__=='__main__':
    if sys.argv[1]=='--find':retrieve(sys.argv[2],sys.argv[3:])
    else:main(*setup())
