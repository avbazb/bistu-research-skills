"""Generate searchable notes and verify their source excerpts."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

sys.dont_write_bytecode = True

from check_output_contract import read
from record_case import new_result, record
from tool import index, run


def write_json(path, value):
    payload = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False).encode('utf-8')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return hashlib.sha256(payload).hexdigest()


def receipt_path(output):
    return output.with_suffix(output.suffix + '.receipt.json')


def query_record(value, query_id):
    return {
        'query_results': {query_id: value['query_results'][query_id]},
        'source_check': value['source_check'],
        'review': value['review'],
    }


def write_result(output, value, input_hash, empty_queries, query_id=None):
    receipt = {
        'status': 'incomplete' if empty_queries else 'completed',
        'input_sha256': input_hash,
        'output_sha256': write_json(output, value),
        'review_count': len(value['review']),
    }
    if query_id is not None:
        receipt['query_id'] = query_id
    if empty_queries:
        receipt['empty_queries'] = empty_queries
    write_json(receipt_path(output), receipt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--summary', action='store_true', help='Print query hit IDs and evidence points to review.')
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--query-id', help='Execute only this query ID from the input queries array.')
    selection.add_argument('--split-queries', type=Path, metavar='DIRECTORY',
                           help='Also save each executed query and its receipt in this directory.')
    parser.add_argument('--require-hits', action='store_true', help='Exit with code 1 if a selected query finds no notes.')
    parser.add_argument('--case-contract', type=Path, help='Register the final answer and searches in result.json.')
    parser.add_argument('--answer', type=Path, help='The answer file alongside notes.json for case registration.')
    args = parser.parse_args()
    source = args.input
    output = args.output
    primary_paths = {source.resolve(), output.resolve(), receipt_path(output).resolve()}
    if len(primary_paths) != 3:
        parser.error('the input, output and execution receipt must use different paths')
    if (args.case_contract is None) != (args.answer is None):
        parser.error('--case-contract and --answer are used together')
    if args.case_contract and args.query_id is not None:
        parser.error('run all queries when registering a case')

    try:
        raw = source.read_bytes()
        data = json.loads(raw)
        input_hash = hashlib.sha256(raw).hexdigest()
        queries = index(data.get('queries', []))
        if args.query_id is not None:
            if args.query_id not in queries:
                raise ValueError(f'Unknown query ID: {args.query_id}')
            data = dict(data, queries=[queries[args.query_id]])
        if (args.split_queries is not None or args.require_hits or args.case_contract) and not queries:
            raise ValueError('at least one query is required')
        separate = {}
        if args.split_queries is not None:
            separate = {query_id: args.split_queries / f'query-{number:02}.json'
                        for number, query_id in enumerate(queries, 1)}
            paths = {path.resolve() for output_path in separate.values()
                     for path in (output_path, receipt_path(output_path))}
            if primary_paths & paths or len(paths) != 2 * len(separate):
                parser.error('the split query files must not overlap the input, output or receipts')
        registration = None
        if args.case_contract:
            project = source.resolve().parent
            manifest = project.parent / 'result.json'
            contract = read(args.case_contract)
            ids = {case['id'] for case in new_result(contract)['cases']}
            if project.name not in ids:
                raise ValueError('the notes directory must match a case ID in the contract')
            artifacts = [source, args.answer, output, receipt_path(output)]
            for path in separate.values():
                artifacts.extend((path, receipt_path(path)))
            resolved = [path.resolve() for path in artifacts]
            if (manifest == args.case_contract.resolve() or len(set(resolved)) != len(resolved)
                    or any(not path.is_relative_to(project) for path in resolved)):
                raise ValueError('use distinct artifacts within the case directory and a separate contract')
            if not args.answer.is_file() or not args.answer.stat().st_size:
                raise ValueError('write the nonempty final answer before registering the case')
            registration = (contract, manifest, project.name, [str(path) for path in resolved])
        value = run(data)
        if args.query_id is not None:
            value = query_record(value, args.query_id)
        query_results = value.get('query_results', {})
        empty_queries = [query_id for query_id, hits in query_results.items() if not hits] if args.require_hits or registration else []
        for query_id, output_path in separate.items():
            empty = [query_id] if query_id in empty_queries else []
            write_result(output_path, query_record(value, query_id), input_hash, empty, query_id)
        write_result(output, value, input_hash, empty_queries, args.query_id)
        if registration:
            evidence = list(dict.fromkeys(hit['location'] for hits in query_results.values() for hit in hits
                                          if hit.get('location')))
            record(*registration, evidence, 'partial' if empty_queries else 'completed')
            print(registration[1])
    except (OSError, ValueError, KeyError, TypeError) as error:
        write_json(receipt_path(output), {'status': 'failed', 'error': str(error)})
        parser.error(str(error))

    print(output)
    for query_id, output_path in separate.items():
        print(f'{query_id}: {output_path}')
    if args.summary:
        for query_id, hits in query_results.items():
            print(f'{query_id}: {len(hits)} hits')
            for note in hits:
                print(f"  {note['id']} | {note.get('location', '')}")
        for item in value['review']:
            print('Review:', json.dumps(item, ensure_ascii=False))
    if empty_queries:
        print('Queries with no hits:', ', '.join(empty_queries), file=sys.stderr)
    return int(bool(empty_queries))


if __name__ == '__main__':
    sys.exit(main())
