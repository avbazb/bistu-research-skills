"""Run only inside a disposable isolated workspace after reviewing the TeX project."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory

from check_output_contract import read,validate
from record_case import record
from build_audit import diagnostics, snapshot
from tool import check_overfull, check_pdf_text, check_tex_source


ENGINES = {'xelatex': '-xelatex', 'pdflatex': '-pdf', 'lualatex': '-lualatex'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('entry', type=Path)
    parser.add_argument('engine', choices=ENGINES)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--project-root', type=Path, help='Source root when the main TeX file is in a subdirectory')
    parser.add_argument('--pdf-output', type=Path, help='Copy the new PDF here after compiling the source successfully')
    parser.add_argument('--case-contract', type=Path, help='Record the compiled project as partial in the parent result.json')
    parser.add_argument('--require-text', action='append', default=[], metavar='PHRASE',
                        help='Check that the compiled PDF prints this phrase before copying it to the final path.')
    parser.add_argument('--allow-warnings', action='store_true', help='Allow a draft PDF with unresolved references or missing glyphs. Warnings stay in the receipt.')
    args = parser.parse_args()
    if any(not phrase.strip() for phrase in args.require_text):
        parser.error('--require-text needs nonempty printable text')

    entry = args.entry.resolve()
    project = args.project_root.resolve() if args.project_root else entry.parent
    destination = args.destination.resolve()
    if not entry.is_file() or entry.suffix.lower() != '.tex' or project not in entry.parents:
        parser.error('entry must be a TeX file inside the source project')
    if (destination.exists() and (not destination.is_dir() or any(destination.iterdir()))) or project in destination.parents:
        parser.error('choose a new destination outside the source project')
    if args.pdf_output and args.pdf_output.resolve().is_relative_to(destination):
        parser.error('keep exported PDF outside the build log directory')
    if args.pdf_output and args.pdf_output.suffix.lower() != '.pdf':
        parser.error('pdf output must have a .pdf extension')
    result_path = project.parent / 'result.json'
    if args.case_contract:
        if not args.pdf_output or not args.pdf_output.resolve().is_relative_to(project):
            parser.error('recording requires --pdf-output inside the case project directory')
        if args.case_contract.resolve() == result_path.resolve():
            parser.error('choose a case contract different from the result path')
    if any(item.is_symlink() for item in project.rglob('*')):
        parser.error('resolve source links first')

    with TemporaryDirectory(prefix="tex-check-") as tmp:
        working=Path(tmp).resolve() / 'project'
        if working.is_relative_to(project):parser.error('choose a project below the temp root or set TMPDIR outside it')
        try:
            return build(args,entry,project,working,result_path)
        finally:
            if working.exists():
                shutil.copytree(working,destination,symlinks=True,dirs_exist_ok=True)
                print(destination/'build-transcript.txt')


def stage_case(contract, result_path, project, files):
    schema=contract.get('output_contract')
    props=schema.get('properties',{}) if isinstance(schema,dict) else {}
    if 'cases' in props:
        record(contract,result_path,project.name,files,[files[2]],'partial')
        return
    if result_path.exists():
        print('Existing result preserved. Refresh status and evidence after review.')
        return
    fields=set(props)|set(schema.get('required',[]) if isinstance(schema,dict) else schema or [])
    if not {'status','artifacts','case_id'}<=fields:
        print('Use the input contract to write the task-specific result.')
        return
    partial={'case_id':contract['case_id'],'status':'partial','artifacts':files,
             'answer':f'Built {files[1]} from {files[0]}. Content and layout review pending.',
             'evidence':[files[2]],'changes':['Compiled the edited source and saved the PDF and build record.'],
             'uncertainty':['Verify the source references, requested changes and rendered pages.']}
    partial={k:v for k,v in partial.items() if k in fields}
    errors=validate(contract,partial)
    if errors:
        print('Fill task-specific fields in result.json:',errors[:4])
        return
    with result_path.open('x',encoding='utf8') as stream:
        json.dump(partial,stream,ensure_ascii=False,indent=2)
    print('Partial result saved. Add actual evidence and review findings before changing status.')


def build(args,entry,project,destination,result_path):
    shutil.copytree(project, destination, ignore=shutil.ignore_patterns(
        '.git', '*.aux', '*.log', '*.fls', '*.fdb_latexmk', '*.toc', '*.bcf', '*.run.xml'))
    compiled_entry = destination / entry.relative_to(project)
    pdf = compiled_entry.with_suffix('.pdf')
    pdf.unlink(missing_ok=True)
    review = [finding for source in sorted(destination.rglob('*.tex'))
              for finding in check_tex_source(source)]
    if args.case_contract:
        from crosspage import inventory, review as review_pages
        from source_version import first_pages, metadata
        for name,first in first_pages(args.case_contract.parent).items():
            print('Check publication version',name,metadata(first)[:3])
        captions=inventory(args.case_contract.parent)
        for name,groups in captions.items():
            print(name,'source caption pages (physical, one-based)',{key: sorted({hit["page"] for hit in hits}) for key,hits in groups.items()})
        from source_rows import examine
        texts=[x.read_text(encoding='utf8',errors='replace') for x in destination.rglob("*.tex")]
        for source_pdf,groups in captions.items():
            pages=sorted({h['page'] for key,items in groups.items() if key.startswith('Table ') for h in items})
            for n in pages:
                for issue in examine(args.case_contract.parent/source_pdf,n,'\n'.join(texts)):
                    msg="RECHECK TABLE ROWS: "+source_pdf+" "+json.dumps(issue,ensure_ascii=False)[:600]
                    print(msg,file=sys.stderr)
                    review.append(dict(kind='source_row_review',path=str(compiled_entry),line=1,action=msg))
        for source in destination.rglob("*.tex"):
            for msg in review_pages(source.read_text(encoding="utf8",errors="replace"),captions):
                print("RECHECK SOURCE PAGE:",json.dumps(msg,ensure_ascii=False),file=sys.stderr)
                review.append(dict(kind="check_source_page",path=str(source),line=1,**msg))
    from table_math import rows, enumerate_counts
    tables=[]
    for source in sorted(destination.rglob('*.tex')):
        for warning in enumerate_counts(source.read_text(encoding='utf8',errors='replace')):
            review.append(dict(kind='numbered_list',path=str(source),line=1,action='Check count in prose: '+str(warning)))
        for values in rows(source.read_text(encoding='utf8',errors='replace')):
            tables.append(dict(source=source.relative_to(destination).as_posix(),**values))
            for warning in values['header_review']:print(warning,file=sys.stderr)
            print('Parsed rows:',values['parsed_rows'],'Last row minus previous rows:',json.dumps(values['differences'][-3:],ensure_ascii=False)[:580])
    if tables:
        (destination/'table-math.json').write_text(json.dumps(tables,indent=2,ensure_ascii=False),encoding='utf8')
    report = destination / 'build-review.json' 
    report.write_text(json.dumps(review, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for finding in review:
        source = Path(finding['path']).relative_to(destination)
        finding["path"]=source.as_posix()
        print(f"{source}:{finding['line']}: {finding['action']}", file=sys.stderr)
    log = destination / 'build-transcript.txt'
    command = ['latexmk', '-norc', '-g', ENGINES[args.engine], '-latexoption=-no-shell-escape',
               '-interaction=nonstopmode', '-halt-on-error', '-file-line-error', './' + compiled_entry.name]
    with log.open('wb') as output:
        completed = subprocess.run(command, cwd=compiled_entry.parent, stdout=output,
                                   stderr=subprocess.STDOUT, timeout=240)
    tex_log = compiled_entry.with_suffix('.log')
    if tex_log.is_file():
        overflowing = check_overfull(tex_log.read_text(encoding='utf-8', errors='replace'))
        if overflowing:
            review.extend(overflowing)
            report.write_text(json.dumps(review, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            for finding in overflowing:
                print(f"{tex_log.name}:{finding['log_line']}: {finding['context']}", file=sys.stderr)
    status = completed.returncode or int(not pdf.is_file() or not pdf.stat().st_size)
    transcript = log.read_text(encoding="utf8", errors="replace")
    last = tex_log.read_text(encoding="utf8", errors="replace") if tex_log.exists() else ""
    issues = diagnostics(last, transcript, status)
    review.extend(issues)
    for finding in issues[:6]:
        print(f"{finding['kind']}: {finding['context']}",file=sys.stderr)
    report.write_text(json.dumps(review,ensure_ascii=False,indent=2), encoding="utf8")
    if not args.allow_warnings and any(r['kind'] in ('reference','glyph','rerun') for r in issues):
        status = status or 1
    if status == 0 and args.require_text:
        missing = check_pdf_text({'path': pdf, 'required': args.require_text})['missing']
        if missing:
            review.extend({'kind': 'missing_pdf_text', 'expected_text': phrase} for phrase in missing)
            report.write_text(json.dumps(review, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            for phrase in missing:
                print(f'Compiled PDF is missing: {phrase}', file=sys.stderr)
            return 1
    if status == 0 and args.pdf_output and args.pdf_output.resolve() != pdf:
        output = args.pdf_output.resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        details = snapshot(compiled_entry,destination,args.engine,command,transcript)
        try:
            import fitz
        except ImportError:
            pass
        else:
            with fitz.open(pdf) as doc:
                details['pages']=len(doc)
                details['page_size_pt']=[list(page.rect)[2:] for page in doc]
                if not args.allow_warnings and any('??' in page.get_text() for page in doc):
                    print('Check visible double question marks in built PDF.',file=sys.stderr)
        print(json.dumps({k:details[k] for k in ('rounds','engine_version','pages','page_size_pt') if k in details}))
        with NamedTemporaryFile(dir=output.parent, delete=False) as stream:
            temporary = Path(stream.name)
        try:
            shutil.copyfile(pdf, temporary)
            temporary.replace(output)
        finally:
            temporary.unlink(missing_ok=True)
        proof = output.with_name(output.name + '.receipt.json')
        receipt = {
            'entry_sha256': hashlib.sha256(compiled_entry.read_bytes()).hexdigest(),
            'pdf_sha256': hashlib.sha256(pdf.read_bytes()).hexdigest(),
            'engine': args.engine, 'build':details, 'diagnostics':review,
        }
        if args.require_text:
            receipt['verified_text'] = args.require_text
        proof.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(output)
        if args.case_contract:
            files = [path.relative_to(project.parent).as_posix() for path in (entry, output, proof)]
            try:
                stage_case(read(args.case_contract),result_path, project,files)
            except (OSError, KeyError, TypeError, ValueError) as error:
                print('Result registration failed:',error,file=sys.stderr)
                return 1
            if result_path.exists():print(result_path)
    return status


if __name__ == '__main__':
    sys.exit(main())
