"""Run the delivered queries against the delivered nodes and edges."""

import argparse
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from tool import run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--summary', action='store_true', help='Print graph totals, hit IDs, endpoints and evidence locations.')
    parser.add_argument('--check', action='store_true', help='Compare with the delivered result without rewriting it.')
    parser.add_argument('--query-id', help='Show one named query from this bundle.')
    args = parser.parse_args()
    folder = Path(__file__).resolve().parent
    graph = json.loads((folder/'graph.json').read_bytes())
    for part in ('nodes','edges'):
        standalone=json.loads((folder/f'{part}.json').read_bytes())
        if graph[part]!=standalone:
            raise ValueError(f'{part}.json differs from graph.json. Re-export both from the same input.')
    result = run(graph, folder)
    queries = result.get('query_results', {'query': result})
    selected = queries
    if args.query_id:
        if args.query_id not in queries:
            parser.error(f'query {args.query_id!r} is unavailable here; choose from {", ".join(queries)}')
        selected = {args.query_id: queries[args.query_id]}
    output = folder/'query-results.json'
    if args.check:
        if json.loads(output.read_bytes()) != result:
            raise ValueError(f'Query replay differs from {output}')
    else:
        output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(output)
    if args.summary or args.query_id:
        print(f"Nodes: {len(result['nodes'])} | Edges: {len(result['edges'])} | Queries: {len(queries)}")
        for name, query in selected.items():
            print(f"{name} ({len(query['hits'])} hits)")
            for hit in query['hits']:
                edge = hit['edge']
                print(f"  {edge['id']} {edge['from']} {edge['relation']} {edge['to']} | {edge['location']}")
                print(f"    {hit['source']['name']} | {hit['target']['name']} | {edge['scope']}")
                if edge.get('value') is not None and 'computed_difference' not in edge:
                    print("    ", edge["value"], edge.get("unit",""))
                if 'second_evidence' in edge:
                    print("    ", edge['second_evidence']['location'])
                if 'computed_difference' in edge:
                    item = edge['computed_difference']
                    print(f"    {item['target']['name']} {item['target']['value']} − "
                          f"{item['reference']['name']} {item['reference']['value']} = "
                          f"{item['target_minus_reference']} {item['difference_unit']}")
                    if 'relative_change_percent' in item:
                        change = item['relative_change_percent']
                        relative = f'{change}%' if change is not None else 'undefined (zero reference)'
                        print(f"    Relative to {item['reference']['name']}: {relative}")
            for review in query['review']:
                print('  Review:', review)


if __name__ == '__main__':
    main()
