"""Parse a batch of PDFs and export ordered text and bounding boxes together."""

import argparse
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import fitz

from tool import run


def audit_coordinates(documents, submitted):
    submitted_by_id = {doc['id']:doc for doc in submitted['documents']}
    review = {}
    for document in documents:
        other = submitted_by_id.get(document['id'], {'blocks':[]})
        candidate = [(block.get('page',1),fitz.Rect(block['box']),' '.join(block['text'].split()))
                     for block in other['blocks']]
        changed = []
        missing = []
        for block in document['blocks']:
            text = ' '.join(block['text'].split())
            if len(text) < 12:
                continue
            region = fitz.Rect(block['box'])
            same_text = [box for page,box,content in candidate if page == block['page'] and text in content]
            if not same_text:
                missing.append({'page':block['page'],'text':text})
            elif not any((region & box).get_area() >= .8 * region.get_area() for box in same_text):
                changed.append({'page':block['page'],'text':text,'original_box':list(region)})
        review[document['id']] = {'missing_text':missing,'coordinates_to_check':changed}
    return review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--verify', action='store_true',
                        help='Compare existing result with native text boxes without writing files.')
    args = parser.parse_args()
    if args.manifest.resolve() == args.output.resolve():
        parser.error('choose different files for the manifest and the result')
    manifest = json.loads(args.manifest.read_bytes())
    requested = manifest['documents']
    ids = [doc['id'] for doc in requested]
    if not ids or len(ids) != len(set(ids)) or any(not re.fullmatch(r'[A-Za-z0-9_-]+', name) for name in ids):
        parser.error('provide unique document IDs made of letters, digits, hyphens or underscores')
    text_paths = {(args.output.parent / f'{name}.txt').resolve() for name in ids}
    if text_paths & {args.manifest.resolve(), args.output.resolve()}:
        parser.error('choose manifest and result paths different from the generated text files')
    documents = []
    for spec in requested:
        pages = run(dict(spec, output_format='document'))['pages']
        excluded = set(spec.get('exclude_blocks',[]))
        blocks = [dict(block, page=page['page']) for page in pages for block in page['blocks']
                  if block['id'] not in excluded]
        documents.append({'id':spec['id'], 'text_artifact':spec['id']+'.txt', 'blocks':blocks})
    if args.verify:
        print(json.dumps(audit_coordinates(documents,json.loads(args.output.read_bytes())),ensure_ascii=False))
        return
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='parsed-documents-', dir=args.output.parent) as temporary:
        stage = Path(temporary)
        for document in documents:
            (stage / document['text_artifact']).write_text(
                '\n'.join(block['text'] for block in document['blocks'])+'\n', encoding='utf-8')
        result = {'case_id':manifest['case_id'], 'documents':documents}
        prepared = stage / args.output.name
        prepared.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        for document in documents:
            artifact = document['text_artifact']
            (stage / artifact).replace(args.output.parent / artifact)
        prepared.replace(args.output)


if __name__ == '__main__':
    main()
