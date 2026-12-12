"""Look for a change of table axis. A variable in one table may be fixed in another caption."""
from decimal import Decimal,InvalidOperation
from itertools import combinations
import re
def quoted(field,text):
    label=str(field).strip()
    if label.isdecimal() or len(label)<2:return False
    return bool(re.search(r'(?<!\w)'+re.escape(label)+r'(?!\w)',text,flags=re.I))

def cross(rows,captions):
    """Require unambiguous reciprocal caption references. All matches still need a metric check."""
    out=[]
    for group in rows:
        for a,b in combinations(group,2):
            if a['grid']==b['grid']:continue
            if len(set(a['columns']) & set(b['columns'])):continue
            for left,right in combinations(captions,2):
                ltext=left['caption'].split('. ')[0]
                rtext=right['caption'].split('. ')[0]
                for x,y in [(a,b),(b,a)]:
                    if left['page']!=x['page'] or right['page']!=y['page']:continue
                    first=[k for k in x['columns'] if quoted(k,rtext) and not quoted(k,ltext)]
                    last=[k for k in y['columns'] if quoted(k,ltext) and not quoted(k,rtext)]
                    if len(first)!=1 or len(last)!=1:continue
                    va=x['columns'][first[0]]
                    vb=y['columns'][last[0]]
                    try:delta=Decimal(vb)-Decimal(va)
                    except InvalidOperation:continue
                    if not delta.is_finite():continue
                    out.append(dict(row=x['row'],first=[left['tag'],x['page'],first[0],va],second=[right['tag'],y['page'],last[0],vb],second_minus_first=str(delta)))
    return out

def candidates(path,repeated):
    from locate import captions
    tags=[dict(tag=label,**s) for label,matches in captions(path).items() if label.startswith('Table ') for s in matches]
    return cross(repeated,tags)

def review_pairs(text,paths):
    from locate import across
    results=[]
    for path in paths:
        source=path.name
        table=across(path)
        if not table:continue
        rows=candidates(path,table['same_row_candidates'])
        for row in rows:
            if row['row'].casefold() not in text.casefold():continue
            vals=[row[k][-1] for k in ('first','second')]
            included=[bool(re.search(r'(?<![\d.])'+re.escape(v)+r'(?!\d)',text)) for v in vals]
            if sum(included)==1:
                results.append(dict(file=source,possible_missing_measurement=row,discussion=sorted(table['discussion'],key=lambda item:len(re.findall(r'(?i)compar\w* (?:with|to)|\bsame\b|对照|相同',item['excerpt'])),reverse=True)[0:1]))
                break
    return results

def cross_claim(item,sources,base):
    """Build one sentence per entity in two confirmed views of the same experiment."""
    from pathlib import Path
    from locate import across
    spec=item['within'];src=spec['source']
    path=Path(sources[src]['file'])
    if not path.is_absolute():
        path=next((p for p in [base/path,Path('/input')/path] if p.is_file()),base/path)
    table=across(path)
    rows=candidates(path,table['same_row_candidates']) if table else []
    texts=[];refs=[];outcomes=[]
    unit=spec['unit'];change_unit='个百分点' if unit=='%' else unit
    for name in spec['rows']:
        matches=[r for r in rows if r['row']==name and {r['first'][0],r['second'][0]}==set(spec['tables'])]
        if len(matches)!=1:raise ValueError('select a unique matched row and two table labels from intersect.py')
        r=matches[0];a,b=r['first'],r['second']
        if a[0]!=spec['tables'][0]:a,b=b,a
        delta=Decimal(b[-1])-Decimal(a[-1])
        change=('上升' if delta>0 else '下降')+str(abs(delta))+change_unit if delta else '保持不变'
        outcomes.append([name+' 的'+spec['metric'],unit,a[3],b[3]])
        texts.append(name+' 的'+spec['metric']+'从'+a[3]+unit+'变为'+b[3]+unit+'，'+change)
        for tag,page,col,value in [a,b]:
            refs.append(dict(id=src,row=name,column=col,quote=value,location=f'{path.name} 物理页 {page} {tag} {name} / {col}',physical_page=page))
    if not texts:raise ValueError('name the objects being compared')
    if spec.get('arms'):
        from contrast import named_claim
        return named_claim(item,spec,outcomes,refs)
    return dict(item,text=spec['lead'].rstrip('，。')+'，'+'。'.join(texts)+'。',support=refs+item.get('support',[]))


def experiments(path, rows):
    """Group matching rows and show the nearby prose that explains what actually changed."""
    import fitz,unicodedata
    if not rows:return []
    grouped={}
    for item in rows:
        key=tuple(item[k][0] for k in ('first','second'))
        grouped.setdefault(key,[]).append(item)
    with fitz.open(path) as pdf:
        for tables,items in grouped.items():
            pages={v[k][1] for v in items for k in ('first','second')}
            extracts=[]
            for n in sorted({p+i for p in pages for i in (-1,0,1) if 1<=p+i<=len(pdf)}):
                for block in pdf[n-1].get_text('blocks'):
                    raw=' '.join(block[4].split())
                    s=unicodedata.normalize('NFKC',raw).lower()
                    if len(s)<70:continue
                    for m in re.finditer(r'\b(?:compar(?:ed|ison)|instead of|whereas|versus|rather than|relative to|in contrast|unlike)\b|相比|对照|比较',s):
                        focus=s[max(0,m.start()-175):m.end()+230]
                        score=3*int(bool(re.search(r'\b(?:same|equal|identical|fixed|similar|constant)\b|相同|固定',focus)))
                        score+=2*int(bool(re.search(r'\d|%|increase|improv|decreas|higher|lower|提高|降低',focus)))
                        score+=sum(name['row'].casefold() in s for name in items)
                        snippet=raw[max(0,m.start()-190):m.end()+242]
                        extracts.append((score,n,snippet))
                        break
            print('同一行在两张表的配对结果，先据正文确认共享条件和两种操作。')
            for score,n,excerpt in sorted(extracts,key=lambda x:-x[0])[:3]:
                print('物理页',n,excerpt)
            sample=dict(id='paired',kind='prior',within=dict(source=path.stem,tables=tables,
                        rows=list(dict.fromkeys(v['row'] for v in items)),metric='指标名',unit='%',
                        citation='作者（年份）',common='在共同条件下比较了两种设置',
                        arms=['执行第一种操作','执行第二种操作']))
            print('可直接放入 claims 的一项，替换中文内容并补充条件出处')
            print(json.dumps(sample,ensure_ascii=False))

if __name__=='__main__':
    import json,sys
    from pathlib import Path
    from locate import across
    for name in sys.argv[1:]:
        from locate import front
        path=Path(name);print(name,front(path).get('header',''));views=across(path)
        rows=candidates(path,views['same_row_candidates']) if views else []
        print(path.name,json.dumps(rows,ensure_ascii=False))
        if rows:
            experiments(path,rows)
