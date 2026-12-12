"""Freeze checked notes and run a portable offline query over those exact records."""
import argparse,json,shutil,subprocess,sys
from pathlib import Path


def search(folder):
    from tool import query_notes
    p=argparse.ArgumentParser(description='Run stored queries or search by text and facets')
    p.add_argument('--text');p.add_argument('--where',type=json.loads);p.add_argument('--check',action='store_true')
    p.add_argument('--write',action='store_true',help='Regenerate answers.json from all stored queries')
    a=p.parse_args()
    if a.write and (a.text or a.where or a.check):p.error('use --write alone')
    data=json.loads((folder/'notes.json').read_bytes())
    if a.text or a.where:
        print(json.dumps(query_notes({'text':a.text or '','where':a.where or {}},data['notes']),ensure_ascii=False,indent=2))
        return
    results={q['id']:query_notes(q,data['notes']) for q in data['queries']}
    if a.write:
        missing=[q['id'] for q in data['queries'] if not results[q['id']] and not q.get('allow_empty')]
        if missing:p.error('review empty queries: '+str(missing))
        (folder/'answers.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
    elif a.check:
        if results!=json.loads((folder/'answers.json').read_bytes()):sys.exit('answers.json differs. Review notes and queries, then run python3 query.py --write followed by --check.')
    else:
        print(json.dumps(results,ensure_ascii=False,indent=2))


def export():
    from tool import run
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path);p.add_argument('folder',type=Path)
    p.add_argument('--pages',type=Path,help='Read sections directly from source_pages.py output')
    a=p.parse_args();data=json.loads(a.input.read_bytes())
    if a.pages:
        if 'sections' in data:p.error('choose --pages or inline sections')
        data['sections']=json.loads(a.pages.read_bytes())['sections']
        for item in data['notes']:
            for e in item.get('evidence',[]):e.setdefault('section',item['section'])
    if not data.get('queries'):data['queries']=[dict(id='lookup',text=data.get('query',''))]
    result=run(data)
    if result['review']:
        advice=[]
        for item in result['review']:
            if item[1]=='check excerpt':
                advice.append('Use source_pages.py --show-lines and cite an inclusive line range instead of retyping.')
                break
        p.error(json.dumps(result['review']+advice,ensure_ascii=False))
    missing=[q['id'] for q in data['queries'] if not result['query_results'][q['id']] and not q.get('allow_empty')]
    if missing:p.error(f'No hits for {missing}. Try a short literal tag or a where filter. Set allow_empty only for a verified absence.')
    out=a.folder
    if a.input.resolve()==(out/'notes.json').resolve():p.error('keep input separate')
    out.mkdir(exist_ok=True,parents=True)
    for name,value in [('notes',dict(notes=list(result['notes'].values()),queries=data['queries'],outline=result['outline'],source_check=result['source_check'])),('answers',result['query_results'])]:
        (out/(name+'.json')).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')
    shutil.copyfile(Path(__file__).with_name('tool.py'),out/'tool.py')
    shutil.copyfile(__file__,out/'query.py')
    subprocess.run([sys.executable,'-B',out/'query.py','--check'],check=True)
    print(json.dumps({k:len(v) for k,v in result['query_results'].items()},ensure_ascii=False))


if __name__=='__main__':
    sys.dont_write_bytecode=True
    if Path(__file__).name=='query.py':search(Path(__file__).resolve().parent)
    else:export()
