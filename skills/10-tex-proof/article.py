"""Typeset a short results article. Input strings are literal text, not TeX commands."""
from pathlib import Path
import json,re,sys,subprocess

def literal(s):
    escapes={'&':r'\&','%':r'\%','#':r'\#','$':r'\$','_':r'\_', '{':r'\{','}':r'\}',
             '~':r'\textasciitilde{}','^':r'\textasciicircum{}','\\':r'\textbackslash{}',
             '→':r'$\rightarrow$','←':r'$\leftarrow$','−':r'$-$','±':r'$\pm$','×':r'$\times$',
             '–':'--','—':'---','’':"'",'‘':chr(96),'“':chr(96)*2,'”':"''"}
    return ''.join(escapes.get(c,c) for c in str(s))

def reuse(data):
    """Name a read or difference once. Equal numbers alone never establish identity."""
    keys=data.get('readings',{})
    def resolve(hit):
        key=hit[1].strip()
        if key not in keys:
            raise ValueError('Unknown named reading '+key+' in readings')
        item=keys[key].strip()
        if not re.fullmatch(r'\[\[(?:cell|delta|read):[^\[\]]+\]\]',item):
            raise ValueError('Define '+key+' using a cell, delta or read reference')
        return item
    def pair(m):
        key=m[1]
        expr=keys.get(key,'')
        ref=re.fullmatch(r'\[\[delta:([\d.]+),\s*([\d.]+)\]\]',expr)
        if ref:
            a,b=('[[cell:'+v+']]' for v in ref.groups())
        else:
            ref=re.fullmatch(r'\[\[read:([^|]+)\|([^|]+)\|([^|]+)\]\]',expr)
            if not ref:raise ValueError('pair needs a difference named in readings: '+key)
            a,b=('[[read:'+v+'|'+ref[3]+']]' for v in ref.groups()[:2])
        return a+'% to '+b+'% (signed change '+expr+' percentage points)'
    def expand(text):
        text=re.sub(r'\[\[pair:([^\[\]]+)\]\]',pair,text)
        return re.sub(r'\[\[use:([^\[\]]+)\]\]',resolve,text)
    copy=dict(data,paragraphs=[expand(t) for t in data['paragraphs']])
    if data.get('notes'):copy['notes']=expand(data['notes'])
    return copy

def from_pdf(data,base):
    data=reuse(data)
    """Keep each requested row in full. Select the discussion columns separately."""
    from table_view import scan
    spec=data['source_table']
    doc=base/spec['file']
    index=int(spec.get('index',1))
    page=int(data['pdf_page'])
    tables=scan(doc,[page])
    if not 1<=index<=len(tables):raise ValueError(f'choose a table index on physical page {page} from table_view.py')
    table=tables[index-1]
    columns=spec.get('columns',table['columns'])
    def one(name):
        matches=[r for r in table['rows'] if r['name']==name]
        if len(matches)!=1:raise ValueError(f'choose an unambiguous original row: {[r["name"] for r in table["rows"]]}')
        return matches[0]
    chosen=[one(name) for name in spec['rows']] if 'rows' in spec else table['rows']
    if not chosen or not columns:raise ValueError('select rows and columns')
    if len(set(columns))!=len(columns) or any(c not in table['columns'] for c in columns):
        raise ValueError(f'choose distinct column names from {table["columns"]}')
    source=dict(file=doc.name,page=page,table_index=index,columns=columns,rows=[])
    output=[]
    addresses={}
    for i,row in enumerate(chosen,1):
        label=row['name']
        values=[row['values'][c].replace('−','-') for c in columns]
        output.append([label]+values)
        source['rows'].append(dict(name=label,y=row['y'],values=values,
               boxes=[row['boxes'][table['columns'].index(c)] for c in columns]))
        for j,c in enumerate(columns,2):addresses[label,c]=f'1.{i}.{j}'
    def replace(m):
        fields=m[1].split('|')
        if len(fields)==2:
            a,c=fields
            return '[[cell:'+addresses[a,c]+']]'
        a,b,c=fields
        return '[[delta:'+addresses[a,c]+','+addresses[b,c]+']]'
    def inline(t):
        try:return re.sub(r'\[\[read:([^\]]+)\]\]',replace,t)
        except (KeyError,ValueError) as e:raise ValueError(f'check named PDF row and column in {t}: {e}') from e
    paragraphs=[inline(t) for t in data['paragraphs']]
    data=dict(data,readings={k:inline(v) for k,v in data.get('readings',{}).items()})
    config=dict(data,headers=[spec.get('stub','Method')]+columns,groups=[dict(rows=output)],paragraphs=paragraphs)
    if data.get('notes'):config['notes']=inline(data['notes'])
    return config,source

def manuscript(d):
    d=reuse(d)
    number=literal(d['original_table'])
    pages='PDF p.~'+literal(d['pdf_page'])
    if d.get('printed_page'):pages+=', printed p.~'+literal(d['printed_page'])
    fields=d['headers'];n=len(fields)
    from linked_table import linked
    original=d['paragraphs']+[d.get('notes','')]
    ranked=[]
    def compare(m):
        direction,a,b=m.groups()
        terms=[]
        for key in (a,b):
            hit=re.fullmatch(r'\[\[delta:([\d.]+),\s*([\d.]+)\]\]',d.get('readings',{}).get(key,''))
            if not hit:raise ValueError('rank needs a named pair: '+key)
            old,new=hit.groups()
            terms.append((d.get('labels',{}).get(key,key),old,new))
        ranked.append((direction,terms))
        return 'STUDYRANKTOKEN'+str(len(ranked))+'END'
    processed=[re.sub(r'\[\[rank:(lower|higher)\|([^|\]]+)\|([^|\]]+)\]\]',compare,t) for t in original]
    directions=[]
    def describe(m):
        ref=d.get('readings',{}).get(m[1],'')
        hit=re.fullmatch(r'\[\[delta:([\d.]+),\s*([\d.]+)\]\]',ref)
        if not hit:raise ValueError('direction needs a named difference: '+m[1])
        directions.append(hit.groups())
        return 'STUDYDIRTOKEN'+str(len(directions))+'END'
    processed=[re.sub(r'\[\[direction:([^\[\]]+)\]\]',describe,t) for t in processed]
    links=['[[cell:'+addr+']]' for _,terms in ranked for _,a,b in terms for addr in (a,b)]
    links.extend('[[cell:'+addr+']]' for pair in directions for addr in pair)
    macros,render,prose=linked(d['groups'],processed+links,literal)
    prose=prose[:len(original)]
    for index,(direction,terms) in enumerate(ranked,1):
        lhs,rhs=terms if direction=='higher' else list(reversed(terms))
        delta=lambda t:r'(\StudyValue{'+t[2]+r'}-\StudyValue{'+t[1]+'})'
        # The sign tells whether the first or second named condition improved more.
        expr=delta(lhs)+'-'+delta(rhs)
        template=(r'\ifcase\numexpr\fpeval{1+sign('+expr+r')}\relax '
            +'The observed change is more favorable for '+literal(terms[1][0])+r'.\or '
            +r'The observed changes are equal.\or '
            +'The observed change is more favorable for '+literal(terms[0][0])+r'.\fi{}')
        prose=[v.replace('STUDYRANKTOKEN'+str(index)+'END',template) for v in prose]
    for index,(a,b) in enumerate(directions,1):
        delta=r'(\StudyValue{'+b+r'}-(\StudyValue{'+a+r'}))'
        amount=r'\fpeval{abs('+delta+r')} percentage point\ifnum\fpeval{sign(abs('+delta+r')-1)}=0\relax\else s\fi{}'
        phrase=(r'\ifcase\numexpr\fpeval{1+sign('+delta+r')}\relax '+amount+
                r' lower\or unchanged\or '+amount+r' higher\fi{}')
        prose=[v.replace('STUDYDIRTOKEN'+str(index)+'END',phrase) for v in prose]
    table_note=prose.pop()
    rows=[]
    def add_row(cells,formatted=False):
        if len(cells)!=n:raise ValueError('expected '+str(n)+' columns: '+str(cells))
        rows.append(' & '.join(cells if formatted else map(literal,cells))+r' \\')
    if d.get('spans'):
        parts=[];rules=[];start=1
        for count,title in d['spans']:
            if count<1:raise ValueError('a grouped heading must cover at least one column')
            parts.append(r'\multicolumn{'+str(count)+'}{c}{'+literal(title)+'}')
            if title:rules.append(r'\cmidrule(lr){'+str(start)+'-'+str(start+count-1)+'}')
            start+=count
        if start!=n+1:raise ValueError('sum of spans must cover all columns including the stub')
        rows.extend([' & '.join(parts)+r' \\',''.join(rules)])
    add_row(fields)
    for gi,group in enumerate(d['groups'],1):
        rows.append(r'\midrule')
        if group.get('name'):
            rows.append(r'\multicolumn{'+str(n)+r'}{@{}l}{\textit{'+literal(group['name'])+r'}} \\')
        for ri,cells in enumerate(group['rows'],1):add_row(render(gi,ri,cells),True)
    notes=''
    if d.get('notes'):notes=r'\par\smallskip\raggedright\footnotesize '+table_note
    return r'''\documentclass[10pt,twocolumn]{article}
\usepackage[margin=0.78in]{geometry}
\usepackage{booktabs}
\IfFileExists{balance.sty}{\usepackage{balance}}{\providecommand{\balance}{}}
\usepackage[hidelinks]{hyperref}
''' + macros + r'''\newcommand{\OriginalTable}{Table~'''+number+r'''}
\title{'''+literal(d['title'])+r'''}
\author{'''+literal(d.get('byline',''))+r'''}
\date{}
\begin{document}
\maketitle
\begin{table*}[t]
\centering\small
\caption{'''+literal(d['caption'])+r''' Source: \OriginalTable{} in \cite{origin} ('''+pages+r''').}
\label{tab:observations}
\setlength{\tabcolsep}{4pt}
\begin{tabular}{@{}l'''+('r'*(n-1))+r'''@{}}
\toprule
'''+'\n'.join(rows)+r'''
\bottomrule
\end{tabular}
'''+notes+r'''
\end{table*}
\balance
\noindent Table~\ref{tab:observations} reproduces '''+literal(d.get('scope','the measurements'))+r''' from \OriginalTable{} of '''+literal(d['attribution'])+r'''~\cite{origin} ('''+pages+r''').

'''+'\n\n'.join(prose)+r'''
\begin{thebibliography}{1}
\bibitem{origin} '''+literal(d['reference'])+r'''
\end{thebibliography}
\end{document}
'''

if __name__=='__main__':
    src=Path(sys.argv[1]).resolve()
    data=json.loads(src.read_bytes())
    # Keep the editable input, generated draft and submitted sources in distinct locations.
    draft=src.parent/(src.stem+'-draft')
    draft.mkdir(exist_ok=True)
    if 'source_table' in data:
        data,evidence=from_pdf(data,src.parent)
        trace=src.with_name(src.stem+'-cells.json')
        trace.write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        print('Source cells:',trace,flush=True)
    tex=draft/'main.tex' 
    tex.write_text(manuscript(data),encoding='utf8')
    print('Draft:',tex,flush=True)
    cmd=[sys.executable,'-B',Path(__file__).with_name('brief.py'),tex,*sys.argv[2:]]
    if data.get('byline'):cmd.append('--keep-byline')
    raise SystemExit(subprocess.call(cmd))
