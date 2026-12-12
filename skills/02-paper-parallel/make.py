"""Start a parallel manuscript with protected spans, then render translated blocks or exact matches."""
from sources5 import *
import tool
from collections import Counter
def protect(s,terms):
    lookup={}
    regex=r'\$\$[\s\S]+?\$\$|\$[^\n$]+\$|\\(?:cite\w*|ref|eqref)\{[^}]+\}|\[\d[\d, –-]*\]|(?<!\w)[+−-]?\d+(?:[.,]\d+)*(?:[eE][+-]?\d+)?(?:\s?(?:%|‰|°C|mm|cm|km|mg|kg|MHz|Hz|ms)\b?|\s?[%‰])?'
    regex=regex.replace(r'\b?',r'(?![A-Za-z])')
    patterns=[tool.term_pattern(k).pattern for k in sorted(terms,key=len,reverse=True)]
    def swap(m):
        key='⟦'+str(len(lookup)+1)+'⟧'
        lookup[key]=terms.get(m[0],m[0])
        return key
    return re.sub('|'.join(patterns+[regex]),swap,s),lookup
def segment(item,base):
    blocks=[]
    for spec in item.get('regions',[item]):
        if 'text' in spec:blocks.append(dict(text=spec['text'],source=spec.get('location','supplied text')))
        else:blocks.extend(extract(spec,base))
    s=' '.join(v['text'] for v in blocks)
    for printed,word in item.get('joins',{}).items():s=s.replace(printed,word)
    if item.get('start'):s=s[s.index(item['start']):]
    if item.get('end'):s=s[:s.index(item['end'])]
    if not s.strip():raise ValueError(item['id']+' has no text in selected region')
    return s.strip(),blocks
def main(data,base,out):
    terms=data.get('terms',{})
    mem=read(base/data['memory']) if data.get('memory') else {}
    targets=data.get('translations',{})
    if isinstance(targets,str):targets=read(base/targets)
    pieces=[];pairs=[];pending={};reused=[]
    for item in data['pieces']:
        s,blocks=segment(item,base);k=item['id']
        masked,lookup=protect(s,terms)
        sig=hashlib.sha256(json.dumps([s,terms,data.get('context','')],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        pieces.append(dict(id=k,source=s,protected=masked,substitutions=lookup,location=blocks))
        value=targets.get(k)
        if not value and sig in mem:
            value=mem[sig]['translation'];reused.append(k)
        if not value:
            pending[k]=masked;continue
        markers=re.findall('⟦[0-9]+⟧',value)
        if markers:
            if Counter(markers)!=Counter(lookup.keys()):raise ValueError('use every marker once in '+k)
            value=re.sub('⟦[0-9]+⟧',lambda m:lookup[m[0]],value)
        pairs.append(dict(id=k,source=s,translation=value,location=blocks))
        mem[sig]=dict(source=s,translation=value)
    tool.index(pieces)
    save(out/'segments.json',pieces);save(out/'terms.json',terms)
    if pending:
        save(out/'to-translate.json',pending)
        print('Translate these blocks. Save a separate translations file and rerun.',json.dumps(pending,ensure_ascii=False));return
    result=tool.run(dict(source=[dict(id=r['id'],text=r['source']) for r in pairs],draft=[dict(id=r['id'],text=r['translation']) for r in pairs],terms=terms))
    save(out/'pairs.json',pairs);save(out/'memory.json',mem)
    (out/'zh.md').write_text('\n\n'.join(q['translation'] for q in pairs)+'\n','utf8')
    report=['# 译文复核',f'共 {len(pairs)} 段，按原文、术语表和上下文精确复用 {len(reused)} 段。']+data.get('notes',[])
    for q in pieces:
        report.append(q['id']+'　'+ ' / '.join(q['substitutions'].values()))
    if result['review']:report+=['## 待复核的原译文差异']+['- '+str(x) for x in result['review']]
    (out/'review.md').write_text('\n\n'.join(report)+'\n','utf8')
    print(len(pairs),'aligned blocks, exact reuse',len(reused))
if __name__=='__main__':main(*setup())
