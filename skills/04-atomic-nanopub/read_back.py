"""Read back the assertion, provenance and publication info in local TriG files."""

import argparse
import json
from pathlib import Path
import sys

from rdflib import Dataset, Namespace, URIRef
from rdflib.namespace import RDF


NP = Namespace('http://www.nanopub.org/nschema#')
ROLES = {'assertion':NP.hasAssertion, 'provenance':NP.hasProvenance,
         'publication_info':NP.hasPublicationInfo}


def statements(graph):
    return sorted([str(subject), str(predicate), obj.n3()] for subject, predicate, obj in graph)


def inspect_file(path):
    dataset = Dataset()
    dataset.parse(path, format='trig')
    records = []
    errors = []
    heads = sorted((str(pub), pub, str(graph), graph)
                   for pub, _, _, graph in dataset.quads((None, RDF.type, NP.Nanopublication, None)))
    for _, pub, _, head_id in heads:
        head = dataset.graph(head_id)
        linked = {role:list(head.objects(pub, predicate)) for role, predicate in ROLES.items()}
        if any(len(links) != 1 or not isinstance(links[0], URIRef) for links in linked.values()):
            errors.append(f'{pub}: expected one named graph for every role')
            continue
        ids = {role:links[0] for role, links in linked.items()}
        if len({head_id, *ids.values()}) != 4:
            errors.append(f'{pub}: head and three linked graphs must be distinct')
            continue
        graphs = {role:dataset.graph(graph_id) for role, graph_id in ids.items()}
        if any(not graph for graph in graphs.values()):
            errors.append(f'{pub}: linked graph is empty or missing')
            continue
        if not any(graphs['provenance'].predicate_objects(ids['assertion'])):
            errors.append(f'{pub}: provenance does not describe the assertion graph')
        if not any(graphs['publication_info'].predicate_objects(pub)):
            errors.append(f'{pub}: publication info does not describe the nanopublication')
        records.append({
            'nanopublication':str(pub), 'head':str(head_id),
            **{role:{'graph':str(ids[role]), 'statements':statements(graphs[role])}
               for role in ROLES},
        })
    if not heads:
        errors.append('no nanopublication head')
    return {'file':str(path), 'records':records, 'errors':errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', nargs='+', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.resolve() in {path.resolve() for path in args.files}:
        parser.error('choose a different output path')
    checks = []
    for path in args.files:
        try:
            checks.append(inspect_file(path))
        except (OSError, SyntaxError, UnicodeError, ValueError) as error:
            checks.append({'file':str(path),'records':[],'errors':[str(error)]})
    args.output.write_text(json.dumps(checks, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return int(any(item['errors'] for item in checks))


if __name__ == '__main__':
    sys.exit(main())
