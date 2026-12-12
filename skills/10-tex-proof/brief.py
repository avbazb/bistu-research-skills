"""Build an editable English article under the requested project directory."""
from pathlib import Path
import argparse,subprocess,tempfile,shutil,sys,re
def compact(s):
    """Put the only wide table with the title, allowing text to start directly beneath."""
    if not re.search(r'\\documentclass\s*\[[^]]*twocolumn[^]]*\]\s*\{article\}',s):
        raise ValueError('use --wide only for the standard two-column article class')
    start=re.search(r'\\begin\s*\{document\}\s*\\maketitle\b',s)
    spans=list(re.finditer(r'\\begin\{table\*\}(?:\[[^]]*\])?(.*?)\\end\{table\*\}',s,re.S))
    if not start or len(spans)!=1 or s.count(r'\maketitle')!=1:
        raise ValueError('use --wide with one table* in main.tex and maketitle immediately after begin{document}')
    tbl=spans[0]
    before=re.sub(r'\\(?:clearpage|newpage)\s*$','',s[start.end():tbl.start()])
    tail=re.sub(r'^\s*\\(?:clearpage|newpage)\s*','\n',s[tbl.end():])
    prefix=r'''\makeatletter
\newcommand{\WideTitleTable}{%
\twocolumn[{%
\begin{@twocolumnfalse}
\maketitle
\begin{minipage}{\textwidth}
\def\@captype{table}
''' + tbl[1]+r'''
\end{minipage}\par\medskip
\end{@twocolumnfalse}
}]}
\makeatother
\begin{document}
\WideTitleTable
'''
    return balance_columns(s[:start.start()]+prefix+before+tail)

def balance_columns(s):
    # Also handle an editable draft which already has its title and table combined.
    start=re.search(r'\\begin\s*\{document\}\s*\\WideTitleTable\b',s)
    if not start or r'\newcommand{\WideTitleTable}' not in s:return s
    tail=s[start.end():]
    if re.search(r'\\nobalance\b|\{(?:multicols|paracol)\}',tail):return s
    if r'\balance' in tail:
        if tail.lstrip().startswith(r'\balance'):return s
        # A late command after the first column has shipped leaves the right column nearly empty.
        if tail.count(r'\balance')!=1 or not re.search(r'(?m)^[ \t]*\\balance[ \t]*$',tail):return s
        tail=re.sub(r'(?m)^[ \t]*\\balance[ \t]*\n?', '',tail)
        s=s[:start.end()]+tail
    head=s[:start.start()]
    loaded=set()
    for v in re.findall(r'\\usepackage(?:\[[^]]*\])?\{([^}]+)\}',head):
        loaded.update(t.strip() for t in v.split(','))
    if loaded.intersection({'flushend','pbalance'}):return s
    if 'balance' not in loaded:
        head+=r'\IfFileExists{balance.sty}{\usepackage{balance}}{\providecommand{\balance}{}}'+'\n'
    return head+start[0]+'\n'+r'\balance'+'\n'+s[start.end():]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('entry',type=Path)
    p.add_argument('--target',type=Path,default=Path('/app/output/project'))
    p.add_argument('--case',type=Path,default=Path('/input/case.json'))
    p.add_argument('--wide',action='store_true')
    p.add_argument('--archive-edits',action='store_true',help='Keep a previous edited bundle under the fresh build logs.')
    p.add_argument('--keep-float',action='store_true',help='Leave the source float and its placement as written')
    p.add_argument('--verified-citation',action='store_true')
    p.add_argument('--keep-byline',action='store_true')
    a=p.parse_args()
    entry=a.entry.resolve();dest=a.target.resolve()
    if entry.name!='main.tex' or not entry.is_file():p.error('use a dedicated source directory with main.tex')
    in_place=entry.parent==dest and (dest/'.bundle.json').is_file()
    if entry.parent.name in ('work','output') or (not in_place and (dest.is_relative_to(entry.parent) or entry.is_relative_to(dest))):
        p.error('put the draft and destination in separate subdirectories')
    if entry.parent==Path(entry.anchor) or any(f.is_symlink() for f in entry.parent.rglob('*')):p.error('use a plain source directory')
    with tempfile.TemporaryDirectory() as tmp:
        draft=Path(tmp)/'draft'
        shutil.copytree(entry.parent,draft,ignore=shutil.ignore_patterns('main.pdf','*.aux','*.log','*.fls','*.toc','*.out','*.synctex.gz','*.fdb_latexmk'))
        source=draft/'main.tex'
        body=source.read_text('utf8')
        eligible=(body.count(r'\begin{table*}')==1 and body.count(r'\begin{table}')==0
                  and re.search(r'\\documentclass\s*\[[^]]*twocolumn[^]]*\]\s*\{article\}',body)
                  and re.search(r'\\begin\s*\{document\}\s*\\maketitle\b',body) and not a.keep_float)
        if a.wide or eligible:source.write_text(compact(body),'utf8')
        elif not a.keep_float:source.write_text(balance_columns(body),'utf8')
        # Archive prior drafts outside the published artifact tree, including in-place rebuilds.
        log_root=entry.parent.parent
        if Path('/app/output').is_dir() and (dest.is_relative_to(Path('/app/output').resolve()) or entry.is_relative_to(Path('/app/output').resolve())):
            log_root=Path('/app/work')
            log_root.mkdir(parents=True,exist_ok=True)
        elif in_place:
            log_root=dest.parent.parent if dest.parent.name=='output' else dest.parent
        logs=Path(tempfile.mkdtemp(prefix='brief-',dir=log_root))
        cmd=[sys.executable,'-B',Path(__file__).with_name('bundle.py'),source,'pdflatex',logs,dest,'--searchable-english']
        if a.case.exists():cmd+=['--case',a.case]
        if a.verified_citation:cmd+=['--verified-citation']
        if a.keep_byline:cmd+=['--keep-byline']
        if in_place or a.archive_edits:cmd.append('--archive-edits')
        rc=subprocess.run(cmd)
        if rc.returncode:raise SystemExit(rc.returncode)
        print('Project:',dest,'Logs and preview:',logs)
if __name__=='__main__':main()
