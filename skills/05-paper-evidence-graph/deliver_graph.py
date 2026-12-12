"""Export graph files, run the deliverable query and optionally prove duplicate import."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_output_contract import read
from record_case import record
from tool import PAGE_MARKER, run


def export_evidence(graph, stage, source_root=Path(".")):
    sources = [source for source in graph.get('sources', ()) if 'text_path' in source]
    file_source_ids = {source['id'] for source in sources}
    ranges_by_source = {}
    for part in ('nodes', 'edges'):
        for record in graph[part]:
            if 'quote_lines' in record and record.get('source_id') in file_source_ids:
                ranges_by_source.setdefault(record['source_id'], []).append(record['quote_lines'])
    for index, source in enumerate(sources, 1):
        lines = (source_root / source['text_path']).read_text(encoding='utf-8-sig').splitlines()
        spans = [*source.get('paragraphs', {}).values(), *ranges_by_source.get(source['id'], ())]
        excerpt = [''] * len(lines)
        for start, end in spans:
            excerpt[start - 1:end] = lines[start - 1:end]
        if source.get('physical_page_markers'):
            for line_number, line in enumerate(lines):
                if PAGE_MARKER.fullmatch(line.strip()):
                    excerpt[line_number] = line
        relative = Path('evidence') / f'{index}.txt'
        (stage / relative).parent.mkdir(exist_ok=True)
        (stage / relative).write_text('\n'.join(excerpt) + '\n', encoding='utf-8')
        source['text_path'] = relative.as_posix()


def query_entry(folder):
    name=folder.name
    if not name or name in ('.','..'):raise ValueError('choose a named graph directory')
    return """from pathlib import Path
import runpy,sys
base=Path(__file__).resolve().parent / %r
sys.dont_write_bytecode=True
sys.path.insert(0,str(base))
if len(sys.argv)==1:sys.argv.extend(['--check','--summary'])
runpy.run_path(str(base/'query.py'),run_name='__main__')
"""%name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='JSON graph with sources, nodes, edges and queries')
    parser.add_argument('output_dir', type=Path)
    parser.add_argument('--entry', action='store_true',help='Provide a portable query.py in the parent directory as well')
    parser.add_argument('--repeat-import', action='store_true')
    parser.add_argument('--case-contract', type=Path,
                        help='Record this directory in the parent result.json as a partial case.')
    args = parser.parse_args()
    out = args.output_dir
    result_path = out.parent / 'result.json'
    wrapper=out.parent/'query.py'
    if args.entry and (wrapper.is_symlink() or (wrapper.exists() and wrapper.read_text(encoding='utf8')!=query_entry(out))):
        parser.error('preserve the existing query.py or choose a new output directory')
    if args.case_contract and args.case_contract.resolve() == result_path.resolve():
        parser.error('choose a case contract different from the result path')
    graph = json.loads(args.input.read_bytes())
    source_root=args.input.resolve().parent
    checked = run(graph, source_root)
    out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='graph-export-',dir=out) as workspace:
        stage = Path(workspace)
        graph_file = stage/'graph.json'
        for name in ('nodes','edges'):
            graph[name] = list(checked[name].values())
        export_evidence(graph, stage, source_root)
        graph_file.write_text(json.dumps(graph,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        for name in ('nodes','edges'):
            (stage/f'{name}.json').write_text(json.dumps(graph[name],ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        shutil.copyfile(Path(__file__).with_name('query_template.py'),stage/'query.py')
        shutil.copyfile(Path(__file__).with_name('tool.py'),stage/'tool.py')
        subprocess.run([sys.executable,'-B','-X','utf8',stage/'query.py'],check=True,stdout=subprocess.DEVNULL)
        if args.repeat_import:
            report = stage/'import-counts.json'
            subprocess.run([sys.executable,'-B','-X','utf8',Path(__file__).with_name('import_graph.py'),
                            graph_file,stage/'graph.sqlite',report,'--bundle-replay',stage/'replay',
                            '--source-root',stage],check=True)
            shutil.copyfile(Path(__file__).with_name('check_import.py'), stage/'replay/check_import.py')
            (stage/'import-command.txt').write_text('python3 replay/check_import.py\n', encoding='utf-8')
            receipt = json.loads(report.read_bytes())
            receipt['database'] = 'graph.sqlite'
            report.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
            subprocess.run([sys.executable,'-B','replay/check_import.py'],cwd=stage,check=True,stdout=subprocess.DEVNULL)
        files = [path for path in stage.rglob('*') if path.is_file()]
        destinations = [out / path.relative_to(stage) for path in files]
        if args.input.resolve() in {path.resolve() for path in destinations}:
            parser.error('keep the working input at a different path from the exported files')
        for source,destination in zip(files,destinations):
            destination.parent.mkdir(parents=True,exist_ok=True)
            source.replace(destination)
    if args.entry:
        wrapper.write_text(query_entry(out),encoding='utf8')
        subprocess.run([sys.executable,'-B',wrapper,'--check'],check=True,stdout=subprocess.DEVNULL)
        destinations.append(wrapper)
    if args.case_contract:
        try:
            record(read(args.case_contract), result_path, out.name,
                   sorted(file.relative_to(out.parent).as_posix() for file in destinations),
                   [(out / 'query-results.json').relative_to(out.parent).as_posix()], 'partial')
        except (OSError, ValueError, KeyError, TypeError) as error:
            parser.error(str(error))
        print(result_path)
    print(out/'query-results.json')
    if args.repeat_import:
        print(out/'import-counts.json')
        print(out/'import-command.txt')


if __name__ == '__main__':
    main()
