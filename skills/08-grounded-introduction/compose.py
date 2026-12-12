"""Create a manuscript and an evidence map from one set of ordered sentences."""
import argparse
import json
import re
from pathlib import Path
from check_output_contract import read, validate
from editor_check import review
from tool import index


def wording(rows):
    hints=[]
    for row in rows:
        sentence=row["text"]
        if re.search('均值|平均值|平均错误率|均值±',sentence) and len(re.findall(r'\d+\.\d+',sentence))>=3 and not re.search('最佳|最好|最优|最大|最高|最低|最小|中位|各组',sentence):
            hints.append(dict(claim=row['id'],review='均值附近的另一个数字代表什么？根据表注标明统计量和对象。'))
        arms=[ref.get('conditions',{}) for ref in row['support']]
        if row.get('kind')=='comparison':
            for k in set().union(*(set(a) for a in arms if isinstance(a,dict))):
                if len({str(a.get(k)) for a in arms if isinstance(a,dict)})>1:
                    hints.append(dict(claim=row['id'],condition=k,review='两组条件有差异或一方缺信息。若除目标因素外还有变化，改为分别报告两组配置和结果。'))
        for ref in row["support"]:
            quoted=ref.get("quote","")
            if re.search(r'\.\.\.|…',quoted):
                hints.append(dict(claim=row['id'],review='有省略的短引请拆成连续片段，各自记录位置，避免把改写句当原文。'))
            if re.search(r'\bet al\.|\(\d{4}[a-z]?\)|\[\d+\]',quoted) and re.search(r'\d+\.\d+',sentence):
                hints.append(dict(claim=row['id'],review='原文带有其他研究的引文。逐个数字核对实际报告者，区分表中引用值和作者直接测量。来源或调参方式不同时分句列出，避免写成同一次实验从某值降到另一值。'))
            if row['kind'] in ('own','plan','proposal') and re.search(r'\[\s*'+re.escape(ref['id'])+r'\s*\]',sentence):
                hints.append(dict(claim=row['id'],review='项目材料的内部代号只留在来源表。正文交代研究计划即可。'))
        if re.search(r'±',sentence) and not re.search(r'标准差|标准误|区间|未说明|未定义|\b(sd|se|std)\b',sentence,re.I):
            hints.append(dict(claim=row['id'],review='补出 ± 所指的统计量，并为最佳值和均值分别写清对象。'))
    return hints


def fit_manuscript(data):
    # The writer supplies all optional evidence and alternate wordings. Never
    # slice a sentence, invent a fact or blank out a required observation.
    rows=data['claims']
    low,high=data.get('han_range',(0,10**8))
    if not 0<=low<=high:raise ValueError('han_range is [minimum, maximum]')
    def count(s):return len(re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]",s))
    choices={0:(0,[])}
    for item in rows:
        removable=item.get('kind') in ('background','context') and item.get('optional') is True
        variants=[(0,dict(item))]
        if 'short' in item and item.get('kind') in ('background','context'):
            v=dict(item,text=item['short'])
            if item.get('short_support'):v['support']=item['short_support']
            variants.append((1,v))
        if 'detail' in item:
            more=item['detail']
            extended=dict(item,text=item['text']+more['text'],support=item['support']+more.get('support',[]))
            if item.get('kind') in ('background','context') and more.get('optional') is True:
                variants=[(cost+1,r) for cost,r in variants]+[(0,extended)]
            else:
                variants=[(0,extended)]
        if removable:variants.append((3,None))
        next_options={}
        for length,(cost,chosen) in choices.items():
            for penalty,v in variants:
                k=length+(count(v['text']) if v else 0)
                if k not in next_options or cost+penalty<next_options[k][0]:
                    next_options[k]=(cost+penalty,chosen+([v] if v else []))
        choices=next_options
    best=min(choices,key=lambda k:(max(low-k,k-high,0),choices[k][0],abs(k-(low+high)/2)))
    selected=choices[best][1]
    clean=[{k:v for k,v in x.items() if k not in ('short','optional','detail','short_support')} for x in selected]
    return clean,dict(actual=best,needed=max(0,low-best),excess=max(0,best-high))

def compose(data, out, case):
    index(data["claims"])
    # A proposed experiment or research question is authored here. It is not a quotation from a paper.
    occupied={source['id'] for source in data['sources']}
    for claim in data['claims']:
        if claim.get('kind') in ('plan','proposal','question') and not claim.get('support') and claim.get('text'):
            key='draft-'+claim['id']
            while key in occupied:key+='-local'
            occupied.add(key)
            title='拟议研究设计' if claim['kind']!='question' else '研究问题'
            data['sources'].append(dict(id=key,origin='manuscript',text=claim['text']))
            claim['support']=[dict(id=key,location=title+'（本稿）',quote=claim['text'],origin='manuscript')]
    rows, length = fit_manuscript(data)
    if not rows:
        raise ValueError("no claims")
    sources = index(data["sources"])
    parts, evidence = [], []
    for row in rows:
        text = row["text"].strip()
        key = row["id"]
        if not text or not row.get("kind") or not row.get("support"):
            raise ValueError(f"{key}: include a sentence, its kind and supporting material")
        row["text"] = text
        if parts:
            parts.append("\n\n" if row.get("paragraph") else data.get("separator", ""))
        parts.append(text)
        for ref in row["support"]:
            if ref["id"] not in sources or not ref.get("quote") or not ref.get("location"):
                raise ValueError(f"{key}: check source ID, quotation and location")
            if ref.get("marker") and ref["marker"] not in text:
                raise ValueError(f"{key}: citation marker missing")
            evidence.append({"claim": key, **ref})
    manuscript = "".join(parts) + "\n"
    out.mkdir(parents=True, exist_ok=True)
    def write(name, value):
        path = out / name
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(value, encoding="utf8")
        tmp.replace(path)
    def dump(name, obj):
        write(name, json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    write("intro.md", manuscript)
    # Retain the exact order, even when one experimental claim takes multiple sentences.
    sentences=[]
    offset=0
    for row in rows:
        start=manuscript.index(row['text'],offset)
        for m in re.finditer(r'[^。！？\n]+[。！？]?|[。！？]',row['text']):
            text=m[0].strip()
            if not text:continue
            pos=manuscript.index(text,start+m.start())
            citations=[]
            for ref in row['support']:
                if not isinstance(ref,dict):continue
                val=str(ref.get('quote',''))
                if ref.get('row') and ref['row'] in text and val and val in text:
                    citations.append(ref)
            sentences.append(dict(claim=row['id'],kind=row['kind'],text=text,start=pos,end=pos+len(text),
                                  support=citations or row['support'],coverage='named values' if citations else 'claim'))
        offset=start+len(row['text'])
    dump("sources.json", {"sources": data["sources"], "claims": rows, "sentences":sentences})
    info = dict(han=len(re.findall(r"[\u4e00-\u9fff]", manuscript)), claims=len(rows),
                links=len(evidence), read_again=wording(rows)+review(manuscript))
    if data.get('han_range'):
        info['length']=length
        if length['needed'] or length['excess']:
            print('Add an evidence-backed detail or supply a shorter version.',length)
    if data.get('pairs'):
        from paired_changes import report as check_pairs
        info['pairs']=check_pairs(data['pairs'],manuscript)
    if case:
        result = dict(data.get("result", {}))
        if length['needed'] or length['excess']:
            result.update(status='partial')
            if isinstance(result.get('uncertainty'),list):result['uncertainty'].append('正文汉字数 '+str(length['actual'])+'，目标范围 '+str(data['han_range']))
        result.update(case_id=case["case_id"], artifacts=["intro.md", "sources.json"])
        result.setdefault("evidence", evidence)
        issues = validate(case, result)
        if issues:
            info["needs_result_fields"] = issues
        else:
            dump("result.json", result)
            info["result_written"] = True
            info["status"] = result.get("status")
    return info


def link_sources(data,documents):
    """Bind cited tables to actual caption pages and printed character boxes before export."""
    from locate import captions
    import fitz,unicodedata
    norm=lambda s:re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',str(s)).casefold())
    index={}
    for doc in documents:
        with fitz.open(doc) as pdf:
            if pdf.page_count and not pdf.needs_pass:index[doc]=norm(pdf[0].get_text())[:6000]
    known={}
    for ref in data['sources']:
        identity=norm(ref.get('title',''))
        files=[doc for doc,head in index.items() if (len(identity)>15 and identity in head) or doc.name in (str(ref.get('file','')).split('/')[-1],ref.get('id'))]
        if not files:
            files=[doc for doc in index if doc.stem==str(ref.get('id')) or re.search(r'(?<![\w-])'+re.escape(doc.name)+r'(?![\w-])',str(ref.get('text','')),re.I)]
        if len(files)!=1 and len(index)==1 and len(data['sources'])==1:files=list(index)
        if len(files)==1:
            from locate import front
            known[ref['id']]=files[0]
            ref['first_page']=front(files[0])
            print('Author and title for',ref['id'],':',ref['first_page'].get('header','')[:250])
    from locate import across
    from intersect import candidates
    cached={};grids={};linked=[]
    for item in data['claims']:
        if 'from_table' in item:continue
        for ref in item.get('support',[]):
            path=known.get(ref.get('id'))
            loc=str(ref.get('location',''))
            if not path:
                matched=[doc for doc in index if re.search(r'(?<![\w-])'+re.escape(doc.name)+r'(?![\w-])',loc,re.I)]
                if len(matched)==1:path=matched[0]
                else:continue
            loc0=re.sub(r'(?i)tables\s+([IVXLCDM]+|\d+)\s*(?:and|、|[–—-])\s*([IVXLCDM]+|\d+)(?![a-z0-9])',r'Table \1、Table \2',loc)
            scan=re.sub(r'((?:table|表)\s*(?:\d+|[IVXLCDM]+))\s*、\s*(?=(?:\d+|[IVXLCDM]+)(?![a-z0-9]))',r'\1、Table ',loc0,flags=re.I)
            labels=re.findall(r'(?:(?<![a-z])table\s*|表\s*)([0-9]+|[IVXLCDM]+)(?![a-z0-9])',scan,re.I)
            if not labels:continue
            if path not in cached:cached[path]=captions(path)
            anchors=[]
            for label in dict.fromkeys(labels):
                tag='Table '+label.upper()
                hits=cached[path].get(tag,[])
                if len(hits)!=1:continue
                source=hits[0]
                anchors.append(dict(file=path.name,table=tag,page=source['page'],caption=source['caption']))
            if not anchors:continue
            nums=set(re.findall(r'(?<![\d.])\d+\.\d+(?!\d)',ref.get('quote','')))
            with fitz.open(path) as pdf:
                hits=[]
                for n in sorted({a['page'] for a in anchors}):
                    for word in pdf[n-1].get_text('words'):
                        v=word[4].strip('%,()[];')
                        if v in nums:hits.append(dict(value=v,physical_page=n,bbox=[round(x,2) for x in word[:4]]))
            ref['table_sources']=anchors
            if path not in grids:
                rows=across(path)
                grids[path]=candidates(path,rows['same_row_candidates']) if rows else []
            for pair in grids[path]:
                if pair['row'].casefold() not in item['text'].casefold():continue
                if not all(a in {v['table'] for v in anchors} for a in [pair['first'][0],pair['second'][0]]):continue
                ref.setdefault('paired_rows',[]).append(pair)
                a,b=pair['first'],pair['second']
                line=f"{pair['row']} 在 {a[0]} 的 {a[2]} 列是 {a[3]}，在 {b[0]} 的 {b[2]} 列是 {b[3]}，后值减前值为 {pair['second_minus_first']}。"
                if line not in linked:linked.append(line)
            if hits:ref['matching_numbers_on_pages']=hits
            for a in anchors:
                label=a['table'].split()[-1]
                loc=re.sub(r'((?:PDF\s*)?第)\s*\d+\s*页(?=[，、,:\s]*(?:Table|表)\s*'+label+r'(?![a-z0-9]))',lambda m:m[1]+str(a['page'])+'页',loc,flags=re.I)
                loc=re.sub(r'((?:physical\s+|PDF\s+)?p(?:age)?\.?\s*)\d+(?=[,:;\s]*(?:Table|表)\s*'+label+r'(?![a-z0-9]))',lambda m:m[1]+str(a['page']),loc,flags=re.I)
                loc=re.sub(r'((?:Table|表)\s*'+label+r'(?![a-z0-9])[\s,(，]*?(?:PDF\s+|physical\s+)?p(?:age)?\.?\s*)\d+',lambda m:m[1]+str(a['page']),loc,flags=re.I)
            ref['location']=loc
    return linked


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--case", type=Path)
    a = p.parse_args()
    from paragraphs import connect
    if a.input.suffix.lower() in ('.md','.txt'):
        from manuscript import manuscript
        data=manuscript(a.input,a.case.parent if a.case else a.input.parent)
    else:
        data=connect(read(a.input),a.input.parent)
    from contrast import paired_claim,design
    data['claims']=[paired_claim(x) if 'contrast' in x else design(x) if 'design' in x else x for x in data['claims']]
    if any('panel' in item for item in data['claims']):
        from align_variants import panel_claim
        sources=index(data['sources'])
        data['claims']=[panel_claim(item,sources,a.input.parent) if 'panel' in item else item for item in data['claims']]
    if any('within' in item for item in data['claims']):
        from intersect import cross_claim
        sources=index(data['sources'])
        data['claims']=[cross_claim(item,sources,a.input.parent) if 'within' in item else item for item in data['claims']]
    if a.case:
        linked=link_sources(data,list(a.case.parent.glob("*.pdf")))
        if linked:print('来源表已生成逐对象配对。根据题意采用原表列和对应差值。',*linked,sep='\n')
    if any('from_table' in item for item in data['claims']):
        from table_view import measured
        sources=index(data['sources'])
        data['claims']=[measured(item,sources,a.input.parent) if 'from_table' in item else item for item in data['claims']]
    result = compose(data, a.output, read(a.case) if a.case else None)
    if a.case:
        from intersect import review_pairs
        missing=review_pairs((a.output/'intro.md').read_text(encoding='utf8'),sorted(a.case.parent.glob('*.pdf')))
        if missing:
            result={'逐对象比较时请核对这组跨表数据，回查处理条件。横向比较任务可忽略':missing,**result}
    print(json.dumps(result, ensure_ascii=False))
    if a.case:
        from manuscript import material
        from table_focus import focus
        for pdf in a.case.parent.glob('*.pdf'):
            try:
                for line in focus(pdf,material(pdf)[0]['_aligned']):print(pdf.name,line)
            except (ImportError,ValueError,OSError) as error:print('Read original page directly:',error)
    raise SystemExit(int(bool(result.get("needs_result_fields"))))
