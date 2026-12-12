"""Build a single self-contained working copy. Deliver source and PDF together after a successful check."""
from pathlib import Path
import hashlib,json,shutil,sys,argparse,tempfile,subprocess,re
from build import stage_case
from check_output_contract import read
import fitz


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def attach_transcript(source,record):
    log=record/'build-transcript.txt'
    entry=source/log.name
    if not log.is_file() or not log.stat().st_size:raise ValueError('missing build transcript')
    if entry.exists():raise ValueError('keep build-transcript.txt out of the input tree')
    shutil.copy2(log,entry)
    return entry


def publish(source,dest,record,archive_edits=False):
    if dest.is_symlink() or (dest.exists() and not dest.is_dir()):raise ValueError('choose an ordinary project directory')
    if dest.exists() and any(dest.iterdir()):
        previous=dest/'.bundle.json'
        if dest.is_symlink() or not previous.is_file() or previous.is_symlink():raise ValueError('use a new project folder')
        files=[p for p in dest.rglob('*') if p.is_file()]
        if any(p.is_symlink() for p in dest.rglob('*')):raise ValueError('unexpected links in project')
        saved=read(previous)
        if not archive_edits and saved!={p.relative_to(dest).as_posix():digest(p) for p in files if p!=previous}:
            raise ValueError('Edited delivery. Merge wanted changes into draft and rebuild with --archive-edits to preserve the existing directory under logs/previous.')
    (source/'.bundle.json').write_text(json.dumps({p.relative_to(source).as_posix():digest(p) for p in source.rglob('*') if p.is_file()},indent=2),encoding='utf8')
    old=source.parent/'previous-verified-build'
    if dest.exists():
        if old.exists():raise ValueError('use a new build directory')
        dest.rename(old)
    if old.exists():
        try:shutil.copytree(old,record/'previous')
        except Exception:
            old.rename(dest)
            raise
    try:source.rename(dest)
    except OSError:
        if old.exists() and not dest.exists():old.rename(dest)
        raise


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('engine',choices=['pdflatex','xelatex','lualatex'])
    cli.add_argument('logs',type=Path)
    cli.add_argument('target',type=Path)
    cli.add_argument('--case',type=Path)
    cli.add_argument('--keep-byline',action='store_true',help='Preserve the verified author of the supplied work or a required facsimile.')
    cli.add_argument('--verified-citation',action='store_true',help='Use for an independently checked outside work or a translated title.')
    cli.add_argument('--archive-edits',action='store_true',help='Archive existing edited bundle in new log folder and publish the verified draft.')
    cli.add_argument('--searchable-english',action='store_true',help='Use standard mapped Computer Modern in a plain English pdfLaTeX copy')
    args=cli.parse_args()
    source=args.source.resolve()
    target=args.target.resolve()
    logs=args.logs.resolve()
    if source.parent.name in ('work','output') or source.parent==Path(source.anchor):cli.error('place the TeX project in its own subdirectory')
    if args.target.is_symlink() or args.source.is_symlink() or any(p.is_symlink() for p in source.parent.rglob('*')):
        cli.error('use ordinary files and directories')
    for a,b in [(source.parent,target),(logs,source.parent),(logs,target)]:
        if a.is_relative_to(b) or b.is_relative_to(a):cli.error('keep source, output and build logs separate')
    if args.logs.is_symlink() or (logs.exists() and (not logs.is_dir() or any(logs.iterdir()))):cli.error('choose a fresh build log directory')
    if source.suffix!='.tex' or not source.is_file():cli.error('use a main .tex file')
    if args.case and not args.verified_citation:
        from cite_check import single
        warning=single(source,args.case.parent)
        if warning:
            cli.error('书目中唯一一篇文献的引号内题名与附件首页不符。核对题名、作者、来源。若已核实另引文献或译名，加 --verified-citation。 '+str(warning))
    if args.case and not args.keep_byline:
        from byline import compare
        possible=compare(source,args.case.parent)
        if possible:
            cli.error('核对作者 '+str(possible)+r'。写新短文时，来源作者只进引文，稿件未署名则填 \author{}。原稿修复、原样复排或确已核准的署名可用 --keep-byline。')
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent,prefix='.assembling-') as temp:
        staged=Path(temp)/target.name
        shutil.copytree(source.parent,staged,ignore=shutil.ignore_patterns('.git','*.aux','*.log','*.fls','*.fdb_latexmk','*.toc','*.bcf','*.run.xml','.bundle.json'))
        entry=staged/source.name
        # Keep the input intact. Rebuild from the staged sources, with old receipts outside the project.
        for name in ('BUILD-RECORD.md','build-transcript.txt',entry.stem+'.pdf.receipt.json',entry.stem+'.pdf','build-review.json'):
            prev=staged/name
            if prev.is_file():
                prior=Path(temp)/'prior-input'
                prior.mkdir(parents=True,exist_ok=True)
                if (prior/name).exists():cli.error('use a fresh log directory for this build')
                shutil.move(str(prev),str(prior/name))
        if args.searchable_english:
            if args.engine!='pdflatex':cli.error('English mapping option is for pdflatex')
            import re
            src=entry.read_text(encoding='utf8')
            src=re.sub(r'(?m)^[ \t]*\\usepackage\s*\[T1\]\s*\{fontenc\}[ \t]*(?:%[^\n]*)?$', '',src)
            additions=[]
            if 'glyphtounicode' not in src:additions.append(r'\input{glyphtounicode}')
            if r'\pdfgentounicode' not in src:additions.append(r'\pdfgentounicode=1')
            if additions:
                start=re.search(r'(?m)^[ \t]*\\begin\s*\{document\}',src)
                if not start:cli.error('use a standalone document for font mapping')
                src=src[:start.start()]+'\n'.join(additions)+'\n'+src[start.start():]
            entry.write_text(src,encoding='utf8')
        pdf=entry.with_suffix('.pdf')
        call=[sys.executable,'-B',str(Path(__file__).with_name('build.py')),str(entry),args.engine,str(logs),'--pdf-output',str(pdf)]
        if args.case:call+=['--case-contract',str(args.case.resolve())]
        result=subprocess.run(call)
        if result.returncode:return result.returncode
        if (Path(temp)/'prior-input').exists():shutil.copytree(Path(temp)/'prior-input',logs/'prior-input')
        receipt=pdf.with_suffix('.pdf.receipt.json')
        r=read(receipt)
        if digest(entry)!=r['entry_sha256'] or digest(pdf)!=r['pdf_sha256']:raise ValueError('source or PDF changed during build')
        with fitz.open(pdf) as doc:
            for i,page in enumerate(doc):
                text=page.get_text()
                if i<4:
                    page.get_pixmap(matrix=fitz.Matrix(1.2,1.2)).save(logs/f'page-{i+1}.png')
                (logs/f'page-{i+1}.txt').write_text(text,encoding='utf8')
        info=r['build']
        report=staged/'BUILD-RECORD.md'
        report.write_text('# Build record\n\n'+info['engine_version']+'\n\n'+' '.join(info['command'])+'\n\nPasses: '+', '.join(info['rounds'])+'\n\nPages: '+str(info.get('pages','?'))+'\n\nPDF SHA-256: '+r['pdf_sha256']+'\n\nSource SHA-256: '+r['entry_sha256']+'\n',encoding='utf8')
        text=entry.read_text(encoding='utf8',errors='replace')
        uses=[]
        for names in re.findall(r'\\(?:usepackage|RequirePackage)\s*(?:\[[^]]*\])?\s*\{([^}]+)\}',text):
            uses.extend(x.strip() for x in names.split(','))
        declared=', '.join(sorted(set(uses))) or 'See the document class and the transcript.'
        with report.open('a',encoding='utf8') as stream:
            stream.write('\n## Rebuild this project\n\nRun the recorded command from the directory containing '+entry.name+
                         ' with the same TeX engine and latexmk if listed. The transcript records the files loaded during compilation.\n\n'
                         'Packages declared in the main source (including conditional loads): '+declared+'\n')
        transcript=attach_transcript(staged,logs)
        names=[target.name+'/'+p.name for p in (entry,pdf,receipt,report,transcript)]
        publish(staged,target,logs,args.archive_edits)
        if args.case:
            stage_case(read(args.case),target.parent/'result.json',target,names)
        print('Ready for content review:',names,'Preview:',logs/'page-1.png')
        print('Only edit the draft at',source,'and rebuild. A source author belongs in the citation of a new article. Finish the output manifest after checking the PDF.')
    return 0


if __name__=='__main__':sys.exit(main())
