"""Verify the exported graph and repeat its import with a temporary database."""

import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from import_graph import record_imports, verify_import


def main():
    bundle = Path(__file__).resolve().parent.parent
    raw = (bundle / 'graph.json').read_bytes()
    graph = json.loads(raw)
    receipt = json.loads((bundle / 'import-counts.json').read_bytes())
    verified = verify_import(
        graph, bundle / 'graph.sqlite', receipt, hashlib.sha256(raw).hexdigest(), bundle
    )
    with TemporaryDirectory(prefix='graph-import-check-') as temporary:
        passes = record_imports(graph, Path(temporary) / 'fresh.sqlite', len(receipt['passes']), bundle)
    if passes != receipt['passes']:
        raise ValueError('A fresh import returned different counts from the exported receipt.')
    print(json.dumps(dict(verified, passes=passes), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
