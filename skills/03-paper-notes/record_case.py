"""Save one case's verified files in a result contract with a cases array."""

import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from check_output_contract import listed_artifacts, read, validate


def new_result(source):
    contract = source.get('output_contract')
    properties = contract.get('properties', {}) if isinstance(contract, dict) else {}
    items = properties.get('cases', {}).get('items', {}).get('properties', {})
    names = items.get('id', {}).get('enum')
    if not names or not all(isinstance(name, str) for name in names):
        raise ValueError('Use the supplied contract to write result.json when its case IDs are not enumerated.')
    return {
        'case_id': source['case_id'],
        'status': 'partial',
        'cases': [
            {'id': name, 'status': 'partial', 'artifacts': [], 'evidence': []}
            for name in names
        ],
    }


def record(source, result_path, case, files, evidence, status):
    root = result_path.resolve().parent
    result_path.parent.mkdir(parents=True, exist_ok=True)
    lock = result_path.with_suffix(result_path.suffix + '.lock')
    with lock.open('x', encoding='utf-8'):
        pass
    try:
        result = read(result_path) if result_path.exists() else new_result(source)
        matches = [item for item in result['cases'] if item['id'] == case]
        if len(matches) != 1:
            raise ValueError(f'Expected a single case with id {case!r}.')
        if status == 'completed' and not files:
            raise ValueError('List the files produced for the completed case.')
        artifacts = [(root / name).resolve().relative_to(root).as_posix() for name in files]
        matches[0].update(status=status, artifacts=list(dict.fromkeys(artifacts)), evidence=evidence)
        statuses = {item['status'] for item in result['cases']}
        result['status'] = statuses.pop() if len(statuses) == 1 else 'partial'

        issues = validate(source, result)
        for value in listed_artifacts(result):
            artifact = (root / value).resolve()
            if not value.strip() or not artifact.is_relative_to(root) or not artifact.is_file() or not artifact.stat().st_size:
                issues.append(f'{value!r} is not a nonempty file under {root}.')
        if issues:
            raise ValueError('; '.join(issues))
        with NamedTemporaryFile(mode='w', encoding='utf-8', dir=root, delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
        try:
            temporary.replace(result_path)
        finally:
            temporary.unlink(missing_ok=True)
    finally:
        lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('contract', type=Path)
    parser.add_argument('result', type=Path)
    parser.add_argument('case')
    parser.add_argument('files', nargs='*', help='Paths relative to the directory containing result.json')
    parser.add_argument('--evidence', action='append', default=[])
    parser.add_argument('--status', choices=('partial', 'completed', 'failed'), default='partial')
    args = parser.parse_args()
    try:
        if args.contract.resolve() == args.result.resolve():
            raise ValueError('Choose a result path different from the input contract.')
        record(read(args.contract), args.result, args.case, args.files, args.evidence, args.status)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(args.result)


if __name__ == '__main__':
    main()
