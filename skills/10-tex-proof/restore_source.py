"""Recover the files actually used by a verified PDF build into a new directory."""
import argparse
from pathlib import Path
import shutil
import json
from build_audit import digest


def recover(pdf, builds, new):
    receipt=pdf.with_name(pdf.name+'.receipt.json')
    data=json.loads(receipt.read_bytes())
    if digest(pdf)!=data['pdf_sha256']:
        raise ValueError('PDF differs from receipt')
    recorded=data['build']['source_files']
    if not recorded or data['entry_sha256'] not in recorded.values():
        raise ValueError('missing entry in build inventory')
    if new.exists():
        raise ValueError('choose a new directory')
    for base in sorted(p for p in builds.iterdir() if p.is_dir() and not p.is_symlink()):
        paths=[]
        for name,expected in recorded.items():
            rel=Path(name)
            src=base/rel
            if rel.is_absolute() or '..' in rel.parts or not src.resolve().is_relative_to(base.resolve()):
                raise ValueError('invalid dependency path')
            if not src.is_file() or digest(src)!=expected:break
            paths.append((src,new/rel))
        else:
            new.mkdir(parents=True)
            for src,dest in paths:
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(src,dest)
            return dict(matched=base.name,files=sorted(recorded))
    raise ValueError('no saved build matches every recorded dependency')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf",type=Path)
    p.add_argument("builds",type=Path)
    p.add_argument("new",type=Path)
    a=p.parse_args()
    print(json.dumps(recover(a.pdf,a.builds,a.new),ensure_ascii=False))
