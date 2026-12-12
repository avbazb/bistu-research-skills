"""Collect actionable diagnostics from the last log and fingerprint local dependencies."""
import re
from pathlib import Path
import hashlib
import subprocess


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def diagnostics(log, transcript, code):
    findings = []
    lines = log.splitlines()
    kinds = {
        'reference': r'undefined references|Reference .+ undefined|Citation .+ undefined|undefined citations|multiply defined|multiply-defined|No file .+\.bbl',
        'glyph': r'Missing character:|Font shape .+ undefined',
        'rerun': r'Rerun to get|Please \(re\)run Biber|Label\(s\) may have changed',
        'missing_dependency': r"(?:File .+ not found|font .+ cannot be found|I couldn't open database file)",
        'source_error': r'^(?:! |.+:\d+: ).*(?:Error|Undefined control sequence|Missing |Extra |Runaway argument|Misplaced |Double |Emergency stop)',
    }
    for i, line in enumerate(lines):
        for kind, pattern in kinds.items():
            if re.search(pattern, line, re.I):
                findings.append(dict(kind=kind, log_line=i+1, context='\n'.join(lines[i:i+3])[:420]))
                break
    if code and not any(f['kind'] in ('source_error', 'missing_dependency') for f in findings):
        failure = next((line for line in transcript.splitlines() if re.match(r'^(?:! |.+:\d+: )', line)), None)
        findings.append(dict(kind='compiler_exit', code=code, context=failure or transcript[-400:]))
    return findings


def snapshot(entry, root, engine, cmd, transcript):
    def version(name):
        p = subprocess.run([name,'--version'], capture_output=True, text=True, errors='replace',timeout=10)
        return p.stdout.splitlines()[0] if p.stdout else 'unknown'
    source = {}
    paths = set()
    recorder = entry.with_suffix('.fls')
    if recorder.exists():
        for line in recorder.read_text(encoding='utf8', errors='replace').splitlines():
            if line.startswith('INPUT '):
                path=(entry.parent/line[6:]).resolve()
                if path.is_file():
                    paths.add(path)
    externals = []
    for path in sorted(paths | {entry}):
        if path.is_relative_to(root):
            if path.suffix not in ('.aux','.bbl','.log','.out','.bcf','.toc','.nav','.snm','.vrb','.fls'):
                source[path.relative_to(root).as_posix()] = digest(path)
        elif path.suffix.lower() in ('.sty','.cls','.otf','.ttf','.pfb','.bst','.def'):
            externals.append({'name':path.name,'sha256':digest(path)})
    for bibliography in root.rglob('*.bib'):
        source[bibliography.relative_to(root).as_posix()] = digest(bibliography)
    return dict(command=cmd, cwd=entry.parent.relative_to(root).as_posix(), engine_version=version(engine),
                latexmk=version('latexmk'), rounds=re.findall(r"Run number \d+ of rule ['“]([^'”]+)",transcript),
                source_files=source, system_inputs=externals)
