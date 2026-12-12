"""Validate a result against the explicit fields and common JSON types in a case."""

import argparse
import json
from pathlib import Path
import sys
import re
import math


TYPES = {
    'array': (list,), 'boolean': (bool,), 'integer': (int,), 'null': (type(None),),
    'number': (int, float), 'object': (dict,), 'string': (str,),
}


def read(path):
    def invalid_constant(value):
        raise ValueError(f'Invalid JSON number: {value}')

    with path.open(encoding='utf-8-sig') as stream:
        return json.load(stream, parse_constant=invalid_constant)


def inspect(value, rule, label, errors):
    if not isinstance(rule, dict):
        return
    kind = rule.get('type')
    allowed = kind if isinstance(kind, list) else [kind]
    types = tuple(t for k in allowed if isinstance(k, str) for t in TYPES.get(k, ()))
    if types and type(value) not in types:
        errors.append(f'{label}: expected {kind}, received {type(value).__name__}')
        return
    if "const" in rule and (type(value)!=type(rule['const']) or value!=rule['const']):
        errors.append(f'{label}: differs from required constant')
    if isinstance(value, str):
        if len(value) < rule.get('minLength',0) or len(value)>rule.get('maxLength',len(value)):
            errors.append(f'{label}: invalid string length')
        if 'pattern' in rule and not re.search(rule['pattern'],value):
            errors.append(f'{label}: does not match required pattern')
    if isinstance(value, float) and not math.isfinite(value):
        errors.append(f'{label}: non-finite number')
    choices = rule.get('enum')
    if isinstance(choices, list) and not any(type(value) is type(choice) and value == choice for choice in choices):
        errors.append(f'{label}: not an allowed value')
    if isinstance(value, dict):
        if rule.get('additionalProperties') is False:
            for key in sorted(value.keys()-rule.get('properties',{}).keys()):
                errors.append(f'{label}.{key}: unexpected field')
        for name in rule.get('required', []):
            if name not in value:
                errors.append(f'{label}.{name}: missing required field')
        for name, child in rule.get('properties', {}).items():
            if name in value:
                inspect(value[name], child, f'{label}.{name}', errors)
    if isinstance(value, list):
        if len(value)>rule.get('maxItems',len(value)):
            errors.append(f'{label}: too many items')
        if rule.get('uniqueItems') and len(set(json.dumps(v,sort_keys=True) for v in value))!=len(value):
            errors.append(f'{label}: duplicate items')
        size = rule.get('minItems')
        if isinstance(size, int) and len(value) < size:
            errors.append(f'{label}: needs at least {size} items')
        for index, item in enumerate(value):
            inspect(item, rule.get('items'), f'{label}[{index}]', errors)
    if type(value) in (int, float):
        for key, exceeds in (('minimum', lambda bound: value < bound), ('maximum', lambda bound: value > bound)):
            bound = rule.get(key)
            if type(bound) in (int, float) and exceeds(bound):
                errors.append(f'{label}: outside {key} {bound}')


def validate(case, result):
    if not isinstance(case, dict) or not isinstance(result, dict):
        raise ValueError('case.json and result.json must contain JSON objects')
    errors = []
    if 'case_id' not in case or 'case_id' not in result or case['case_id'] != result['case_id']:
        errors.append('$.case_id: must match the input case exactly')
    contract = case.get('output_contract')
    if isinstance(contract, list) and all(isinstance(name, str) for name in contract):
        inspect(result, {'required': contract}, '$', errors)
    elif isinstance(contract, dict):
        if any(name in contract for name in ('required', 'properties', 'type')):
            inspect(result, contract, '$', errors)
        else:
            inspect(result, {'required': list(contract), 'properties': contract}, '$', errors)
    else:
        errors.append('$.output_contract: read the supplied contract and verify its fields manually')
    try:
        import jsonschema
    except ImportError:
        jsonschema=None
    if jsonschema and isinstance(contract,dict) and any(k in contract for k in ['properties','type','required']):
        def external(x):
            if isinstance(x,list):return any(external(v) for v in x)
            return isinstance(x,dict) and any((k in ('$ref','$dynamicRef') and not str(v).startswith('#')) or external(v) for k,v in x.items())
        if not external(contract):
            try:
                cls=jsonschema.validators.validator_for(contract)
                cls.check_schema(contract)
                errors=[e for e in errors if e.startswith('$.case_id: must match')]
                for violation in cls(contract).iter_errors(result):
                    errors.append(f'{violation.json_path}: {violation.message[:250]}')
            except (jsonschema.exceptions.SchemaError,ValueError,KeyError):
                pass
    return errors


def listed_artifacts(result):
    records = [result]
    cases = result.get('cases', [])
    if isinstance(cases, list):
        records.extend(case for case in cases if isinstance(case, dict))
    paths = set()
    for record in records:
        artifacts = record.get('artifacts')
        if isinstance(artifacts, list):
            for artifact in artifacts:
                path = artifact.get('path') if isinstance(artifact, dict) else artifact
                if isinstance(path, str):
                    paths.add(path)
    return paths


def stale_build(output):
    from hashlib import sha256
    warnings=[]
    for proof in output.rglob('*.pdf.receipt.json'):
        if not proof.is_file() or not proof.resolve().is_relative_to(output.resolve()):continue
        try:
            info=read(proof)
        except (OSError,ValueError):
            warnings.append(f'{proof.name}: unreadable build receipt')
            continue
        if not isinstance(info,dict):continue
        pdf=proof.with_suffix('').with_suffix('')
        for kind,path in [('pdf_sha256',pdf),('entry_sha256',pdf.with_suffix('.tex'))]:
            if kind not in info or not path.is_file() or not path.resolve().is_relative_to(output.resolve()):continue
            if sha256(path.read_bytes()).hexdigest()!=info[kind]:
                warnings.append(f'{path.relative_to(output)}: differs from the last build receipt. Rebuild and check PDF and source together.')
    return warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', type=Path)
    parser.add_argument('result', type=Path)
    parser.add_argument('--artifact', action='append', default=[],
                        help='Required output file path, relative to result.json or absolute')
    args = parser.parse_args()
    try:
        result = read(args.result)
        errors = validate(read(args.case), result)
        output = args.result.resolve().parent
        for value in sorted(set(args.artifact) | listed_artifacts(result)):
            if not value.strip():
                errors.append('artifacts: empty file path')
                continue
            artifact = (output / value).resolve()
            if not artifact.is_relative_to(output) or not artifact.is_file():
                errors.append(f'{value}: required file is missing from the output directory')
            elif not artifact.stat().st_size:
                errors.append(f'{value}: output file is empty')
    except (OSError, ValueError, TypeError, AttributeError) as error:
        errors = [str(error)]
    report={'issues':errors}
    if not errors:
        from source_version import first_pages,review as check_version
        try:
            fronts=first_pages(args.case.parent)
        except ImportError:
            fronts={}
        if fronts:
            entries=[json.dumps(result,ensure_ascii=False)]
            for filename in sorted(listed_artifacts(result)):
                f=output/filename
                if f.suffix in ('.tex','.md','.json') and f.stat().st_size<800000:
                    entries.append(f.read_text(encoding='utf8',errors='replace'))
            mismatches=check_version(' '.join(entries),fronts)
            if mismatches:report["verify_version"]=mismatches
        from locate import check
        different=stale_build(output)
        if different:
            report['rebuild_required']=different
            errors.append('The build receipt does not match the delivered files. Restore the correct draft, rerun bundle.py in a fresh log directory with --archive-edits, then recheck the PDF and result.')
        from crosspage import check_documents
        warnings=check(args.case.parent,result) + check_documents(args.case.parent,output)
        if warnings: report['recheck_caption_pages']=warnings
    print(json.dumps(report,ensure_ascii=False))
    return int(bool(errors))


if __name__ == '__main__':
    sys.exit(main())
