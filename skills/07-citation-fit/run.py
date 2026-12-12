"""Audit citation keys and optionally write the fully numbered draft."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import sys

sys.dont_write_bytecode = True
from tool import run


def write_atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    file = NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False)
    temporary = Path(file.name)
    try:
        with file:
            file.write(content)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('audit', type=Path)
    parser.add_argument('--draft', type=Path, help='Complete Markdown draft containing the citation keys')
    parser.add_argument('--numbered', type=Path, help='Path for the numbered Markdown')
    parser.add_argument('--bibliography', type=Path, help='Path for the final cited bibliography as JSON')
    args = parser.parse_args()
    receipt = Path(f'{args.audit}.receipt.json')
    paths = [p.resolve() for p in (args.input, args.audit, receipt, args.draft, args.numbered, args.bibliography)
             if p is not None]
    if len(paths) != len(set(paths)):
        parser.error('use different paths for inputs and outputs')

    try:
        source = args.input.read_bytes()
        data = json.loads(source.decode('utf-8-sig'))
        state = {'status':'completed', 'input_sha256':hashlib.sha256(source).hexdigest()}
        if args.draft:
            draft = args.draft.read_bytes()
            data['text'] = draft.decode('utf-8-sig')
            state['draft_sha256'] = hashlib.sha256(draft).hexdigest()
        value = run(data)
        if args.numbered:
            write_atomic(args.numbered, value['text'])
            state['numbered_sha256'] = hashlib.sha256(args.numbered.read_bytes()).hexdigest()
        if args.bibliography:
            bibliography = [dict(item, number=value['number'][item['id']]) for item in value['ordered']]
            write_atomic(args.bibliography, json.dumps(bibliography, ensure_ascii=False, indent=2, allow_nan=False))
            state['bibliography_sha256'] = hashlib.sha256(args.bibliography.read_bytes()).hexdigest()
        write_atomic(args.audit, json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))
        state['output_sha256'] = hashlib.sha256(args.audit.read_bytes()).hexdigest()
        state['review_count'] = len(value['review'])
    except Exception as error:
        write_atomic(receipt, json.dumps({'status':'failed', 'error':str(error)}, ensure_ascii=False, indent=2))
        raise

    write_atomic(receipt, json.dumps(state, ensure_ascii=False, indent=2))
    print(args.audit)


if __name__ == '__main__':
    main()
