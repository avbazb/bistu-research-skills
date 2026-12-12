"""Compile separate LaTeX projects and report each result independently."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from build import ENGINES
from check_output_contract import read
from record_case import new_result, record


def read_projects(path):
    projects = []
    names = set()
    for spec in read(path):
        entry = Path(spec['entry']).resolve()
        engine = spec['engine']
        required = spec.get('required_text', [])
        name = entry.parent.name
        if name in names:
            raise ValueError(f'{name}: use a different case directory for each project')
        if engine not in ENGINES:
            raise ValueError(f'{name}: unknown TeX engine {engine!r}')
        if not isinstance(required, list) or any(not isinstance(text, str) or not text.strip() for text in required):
            raise ValueError(f'{name}: required_text must contain nonempty strings')
        names.add(name)
        projects.append((entry, engine, required))
    if not projects:
        raise ValueError('list at least one project')
    return projects


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path, help='JSON array of entry, engine and optional required_text')
    parser.add_argument('build_directory', type=Path)
    parser.add_argument('--case-contract', type=Path, help='Record each case as built or pending in result.json')
    args = parser.parse_args()
    try:
        projects = read_projects(args.plan)
        destination = args.build_directory.resolve()
        if any(entry.parent == destination or entry.parent in destination.parents for entry, _, _ in projects):
            raise ValueError('use a build directory outside every case project')
        contract = read(args.case_contract) if args.case_contract else None
        if contract is not None:
            names = {row['id'] for row in new_result(contract)['cases']}
            if any(entry.parent.name not in names for entry, _, _ in projects):
                raise ValueError('case directory names must match IDs in the provided contract')
            if any(entry.parent.parent / 'result.json' == args.case_contract.resolve() for entry, _, _ in projects):
                raise ValueError('choose a contract path different from result.json')
        destination.mkdir(parents=True)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))

    results = []
    builder = Path(__file__).with_name('build.py')
    for entry, engine, required in projects:
        name = entry.parent.name
        output = entry.with_suffix('.pdf')
        build_directory = destination / name
        command = [sys.executable, '-B', '-X', 'utf8', str(builder), str(entry), engine,
                   str(build_directory), '--pdf-output', str(output)]
        for phrase in required:
            command.extend(('--require-text', phrase))
        if args.case_contract:
            command.extend(('--case-contract', str(args.case_contract.resolve())))
        attempt = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', errors='replace')
        record_path = entry.parent.parent / 'result.json'
        diagnostics = attempt.stderr.strip()
        if attempt.returncode and contract is not None:
            rel_entry = entry.relative_to(record_path.parent).as_posix()
            try:
                available = [rel_entry] if entry.is_file() else []
                record(contract, record_path, name, available,
                       ['Compilation or PDF text check did not pass.'], 'partial')
            except (OSError, ValueError, KeyError, TypeError) as error:
                diagnostics = '\n'.join(filter(None, (diagnostics, f'{record_path}: {error}')))
        result = {'case': name, 'exit_code': attempt.returncode, 'source': str(entry),
                  'pdf': str(output) if attempt.returncode == 0 else None, 'build_directory': str(build_directory)}
        if diagnostics:
            result['diagnostic'] = diagnostics
        results.append(result)
        print(f'{name}: {output if attempt.returncode == 0 else build_directory / "build-transcript.txt"}', flush=True)
    report = destination / 'build-results.json'
    report.write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(report)
    return int(any(result['exit_code'] for result in results))


if __name__ == '__main__':
    sys.exit(main())
