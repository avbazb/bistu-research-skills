"""Generate editable LaTeX from selected columns. Keep evidence beside the draft directory."""
from material import *

def esc(x):
    mapping={'~':r'\textasciitilde{}','^':r'\textasciicircum{}','\\':r'\textbackslash{}'}
    return re.sub(r'[\\%&$#{}_~^]',lambda m:mapping.get(m[0],'\\'+m[0]),str(x))

def build(t,i):
    cols=t['columns']
    groups=t.get('groups',[])
    if groups and (sum(g[1] for g in groups)!=len(cols) or any(type(g[1])!=int or g[1]<1 for g in groups)):
        raise ValueError('group spans cover selected data columns only')
    def header(x):
        bits=str(x).splitlines()
        return r'\shortstack{'+r'\\'.join(esc(s) for s in bits)+'}' if len(bits)>1 else esc(x)
    end=r' \\'
    pre=[]
    if groups:
        pre.append(' & '+' & '.join(r'\multicolumn{'+str(n)+'}{c}{'+header(k)+'}' for k,n in groups)+end)
        j=2
        for title,n in groups:
            pre.append(r'\cline{'+str(j)+'-'+str(j+n-1)+'}');j+=n
    pre+=[' & '.join(header(t.get('headers',{}).get(c,c)) for c in [t.get('label','Method'),*cols])+end,r'\hline']
    for row in t['rows']:
        key=str(row['index'])
        if row['index'] in t.get('rules_before',[]):pre.append(r'\hline')
        if key in t.get('sections',{}):
            pre.append(r'\multicolumn{'+str(len(cols)+1)+'}{@{}l}{\textit{'+esc(t['sections'][key])+'}}'+end)
        pre.append(' & '.join(esc(x) for x in [row['name'],*(row['values'][c] for c in cols)])+end)
    # The table body is emitted once. TeX measures it in the manuscript's font.
    caption=esc(t.get('caption',t.get('table',t['id'])))
    lines=[
        r'\ifdefined\BistuGridBox\else\newsavebox{\BistuGridBox}\fi',
        r'\begingroup',
        r'\def\GridRows{%', *pre, r'\hline}',
        r'\def\GridSet#1{\sbox{\BistuGridBox}{\small\setlength{\tabcolsep}{#1}%',
        r'\begin{tabular}{@{}l'+'r'*len(cols)+r'@{}}\hline\GridRows\end{tabular}}}',
        r'\GridSet{5pt}',
        r'\def\GridFloat{table}',
        r'\ifdim\wd\BistuGridBox>\columnwidth \GridSet{3pt}\fi',
    ]
    if t.get('wide') is True:
        lines += [r'\def\GridFloat{table*}',r'\GridSet{5pt}']
    elif t.get('wide') is not False:
        lines += [r'\ifdim\wd\BistuGridBox>\columnwidth \def\GridFloat{table*}\GridSet{5pt}\fi']
    # Savebox is deliberately reused inside the chosen float. A long first column
    # may then reflow. TeX records any unbreakable numeric/header overflow.
    lines += [
        r'\expandafter\begin\expandafter{\GridFloat}[t]',
        r'\centering',
        r'\caption{'+caption+r'}\label{tab:t'+str(i)+'}',
        r'\ifdim\wd\BistuGridBox>\linewidth \GridSet{3pt}\fi',
        r'\ifdim\wd\BistuGridBox>\linewidth',
        r'  \typeout{Table '+str(i)+r': \GridFloat, wrapping labels, available \the\linewidth}',
        r'  {\small\setlength{\tabcolsep}{3pt}%',
        r'  \begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}p{.32\linewidth}'+'r'*len(cols)+r'@{}}\hline\GridRows\end{tabular*}}%',
        r'\else',
        r'  \typeout{Table '+str(i)+r': \GridFloat, width \the\wd\BistuGridBox, available \the\linewidth}',
        r'  \usebox{\BistuGridBox}%',
        r'\fi']
    for n in t.get('notes',[]):
        lines.append(r'\par\smallskip\noindent\parbox{\linewidth}{\footnotesize '+esc(n)+'}')
    lines += [r'\expandafter\end\expandafter{\GridFloat}',r'\endgroup']
    return '\n'.join(lines)+'\n'

def produce(data,ts,out):
    draft=out/'draft';draft.mkdir(exist_ok=True)
    inputs=[];count=0
    for i,t in enumerate(ts.values(),1):
        (draft/f'table-{i}.tex').write_text(build(t,i),'utf8')
        inputs.append(r'\input{table-'+str(i)+'}')
        count+=len(t['rows'])*len(t['columns'])
    save(out/'transcription.json',ts)
    if data.get('title'):
        main=[r'\documentclass[twocolumn]{article}',r'\input{glyphtounicode}',r'\pdfgentounicode=1',r'\title{'+esc(data['title'])+'}',r'\author{}\date{}',r'\begin{document}',r'\maketitle']+inputs
        for line in data.get('paragraphs',[]):
            def ref(m):
                if not 1<=int(m[1])<=len(inputs):raise ValueError('unknown table reference')
                return r'Table~\ref{tab:t'+m[1]+'}'
            main+=[re.sub(r'\[\[table:(\d+)\]\]',ref,esc(line)),'']
        (draft/'main.tex').write_text('\n'.join(main+[r'\end{document}','']),'utf8')
    print(len(ts),'tables',count,'cells. Insert table-N.tex with an input command. No extra packages required for these tables.')

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('python3 make.py recipe.json OUTPUT_DIRECTORY')
    p=Path(sys.argv[1])
    data=load(p)
    out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    produce(data,tables(data,p.parent),out)
