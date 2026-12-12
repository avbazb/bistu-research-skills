"""Export one TriG per claim and read back the same files."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from read_back import inspect_file
from tool import index, run
from derive import derive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='JSON claim array or object containing claims')
    parser.add_argument('output_dir', type=Path)
    parser.add_argument('--bundle',action='store_true',help='Build comparisons from input observations, save claims.json alongside the TriG files')
    parser.add_argument('--count',type=int,help='Number of requested claims including derived results')
    args = parser.parse_args()

    data = json.loads(args.input.read_text(encoding='utf-8-sig'))
    rows = data.get('claims') if isinstance(data, dict) else data
    if not isinstance(rows, list):
        parser.error('provide a claim array')
    claims = list(index(rows).values())
    sources=data.get('sources',[]) if isinstance(data,dict) else []
    if args.bundle and isinstance(data,dict):
        base=claims[:]
        for spec in data.get('comparisons',[]):
            if not set(['id','reference','target','unit','scope','creator','order']).issubset(spec):
                parser.error('comparisons entry requires id, order, reference, target, unit, scope and creator')
            if spec['id'] in {item['id'] for item in claims}:parser.error('use a separate ID for each derived claim. Supply observations only when computing.')
            claims.append(derive(base,spec))
    if args.count is not None and len(claims)!=args.count:
        parser.error(f'expected {args.count} claims; found {len(claims)}. Check the source rows and comparisons.')
    if not claims:
        parser.error('provide at least one claim')
    names = [f'{number:02d}.trig' for number in range(1, len(claims) + 1)]
    targets = [args.output_dir / name for name in (*names, 'readback.json')]
    if args.bundle:targets.append(args.output_dir/'claims.json')
    leftovers={f.name for f in args.output_dir.glob('*.trig')}-set(names)
    if leftovers:parser.error(f'unrelated or stale TriG files: {sorted(leftovers)}. Choose an empty directory.')
    if args.input.resolve() in {target.resolve() for target in targets}:
        parser.error('keep the input at a separate path')

    args.output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='nanopub-export-', dir=args.output_dir) as temporary:
        stage = Path(temporary)
        checks = []
        for claim, name in zip(claims, names):
            path = stage / name
            path.write_text(run({'claims': [claim], 'sources':sources})['trig'], encoding='utf-8')
            result = inspect_file(path)
            if result['errors'] or len(result['records']) != 1:
                raise ValueError(f"{claim['id']}: invalid TriG readback {result['errors']}")
            record=result['records'][0]
            for key in ['subject','relation','object','scope','polarity','kind','reported_value']:
                if key not in claim: continue
                from rdflib import Literal
                expected=Literal(claim[key]).n3()
                if not any(pred=='urn:local:field:'+key and value==expected for _,pred,value in record['assertion']['statements']):
                    raise ValueError(f"{claim['id']}: mismatch in {key}")
            checks.append(dict(result, file=name, claim_id=claim['id']))
        report = stage / 'readback.json'
        report.write_text(json.dumps(checks, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        if args.bundle:
            package=dict(data) if isinstance(data,dict) else {}
            package['claims']=claims
            package.pop('comparisons',None)
            (stage/'claims.json').write_text(json.dumps(package,ensure_ascii=False,indent=2),encoding='utf8')
        for target in targets:
            (stage / target.name).replace(target)
    for target in targets:
        print(target)


if __name__ == '__main__':
    main()
