"""Run only inside a disposable isolated workspace after reviewing the TeX project."""
from pathlib import Path
import subprocess,sys,shutil
p=Path(sys.argv[1]).resolve()
engine=sys.argv[2]
if engine not in ('xelatex','pdflatex','lualatex') or not p.is_file() or p.suffix!='.tex':raise ValueError('main.tex engine')
out=Path(sys.argv[3]).resolve()
if out.exists() or p.parent in out.parents:raise ValueError('choose a new directory outside source')
if any(f.is_symlink() for f in p.parent.rglob('*')):raise ValueError('resolve links first')
shutil.copytree(p.parent,out,ignore=shutil.ignore_patterns('.git','*.aux','*.log','*.fls','*.fdb_latexmk','*.toc','*.bcf','*.run.xml'))
pdf=out/p.with_suffix('.pdf').name
if pdf.exists():pdf.unlink()
cmd=['latexmk','-norc','-g',{'xelatex':'-xelatex','pdflatex':'-pdf','lualatex':'-lualatex'}[engine],'-latexoption=-no-shell-escape','-interaction=nonstopmode','-halt-on-error','-file-line-error','./'+p.name]
with (out/'build-transcript.txt').open('wb') as h:
    r=subprocess.run(cmd,cwd=out,stdout=h,stderr=subprocess.STDOUT,timeout=240)
print(out/'build-transcript.txt')
sys.exit(r.returncode or int(not pdf.exists() or not pdf.stat().st_size))
