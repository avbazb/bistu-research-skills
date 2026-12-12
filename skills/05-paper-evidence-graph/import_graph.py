"""Import the graph into local SQLite and record the count after each pass."""

import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import sys

sys.dont_write_bytecode = True
from tool import run


def import_pass(connection, records):
    inserted = 0
    with connection:
        connection.execute('BEGIN IMMEDIATE')
        for kind, identifier, payload in records:
            old = connection.execute('SELECT payload FROM graph_records WHERE kind = ? AND id = ?',
                                     (kind, identifier)).fetchone()
            if old is None:
                connection.execute('INSERT INTO graph_records VALUES (?, ?, ?)', (kind, identifier, payload))
                inserted += 1
            elif old[0] != payload:
                raise ValueError(f'{kind} {identifier} already exists with different content')
        totals = dict(connection.execute('SELECT kind, COUNT(*) FROM graph_records GROUP BY kind'))
    return {'inserted':inserted, 'nodes':totals.get('node',0), 'edges':totals.get('edge',0)}


def graph_records(graph, source_root=None):
    checked = run(graph, source_root)
    return [(kind, identifier, json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
            for kind, part in (('node','nodes'), ('edge','edges'))
            for identifier, record in checked[part].items()]


def record_imports(graph, database, repeats, source_root=None):
    records = graph_records(graph, source_root)
    with closing(sqlite3.connect(database, isolation_level=None)) as connection:
        connection.execute('CREATE TABLE IF NOT EXISTS graph_records ('
                           'kind TEXT NOT NULL, id TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(kind, id))')
        return [dict(import_pass(connection, records), pass_number=n)
                for n in range(1, repeats + 1)]


def verify_import(graph, database, report, digest, source_root=None):
    if report['graph_sha256'] != digest:
        raise ValueError('the supplied graph differs from the graph recorded in the import report')
    expected = set(graph_records(graph, source_root))
    with closing(sqlite3.connect(f'{database.resolve().as_uri()}?mode=ro', uri=True)) as connection:
        records = set(connection.execute('SELECT kind,id,payload FROM graph_records'))
    last = report['passes'][-1]
    counts = {'nodes':sum(row[0] == 'node' for row in records),
              'edges':sum(row[0] == 'edge' for row in records)}
    if not expected.issubset(records) or any(last[name] != count for name,count in counts.items()):
        raise ValueError('database records or counts differ from the import report')
    return dict(counts, graph_sha256=digest, verified=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('graph', type=Path)
    parser.add_argument('database', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--repeats', type=int, default=2)
    parser.add_argument('--bundle-replay', type=Path,
                        help='Copy the local import and query scripts to this deliverable directory.')
    parser.add_argument('--verify', action='store_true', help='Check an existing report and database without changing either.')
    parser.add_argument('--source-root', type=Path, help='Directory containing source paths relative to this graph.')
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error('choose at least one import pass')
    if len({p.resolve() for p in (args.graph,args.database,args.output)}) != 3:
        parser.error('choose different input, database and report files')
    raw = args.graph.read_bytes()
    graph = json.loads(raw.decode('utf-8-sig'))
    digest = hashlib.sha256(raw).hexdigest()
    if args.verify:
        print(json.dumps(verify_import(graph, args.database, json.loads(args.output.read_bytes()), digest,
                                       args.source_root)))
        return
    passes = record_imports(graph, args.database, args.repeats, args.source_root)
    result = {'graph_sha256':digest, 'database':str(args.database),
              'passes':passes}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
    if args.bundle_replay is not None:
        args.bundle_replay.mkdir(parents=True, exist_ok=True)
        for name in ('import_graph.py', 'run.py', 'tool.py'):
            shutil.copy2(Path(__file__).with_name(name), args.bundle_replay / name)


if __name__ == '__main__':
    main()
