from pathlib import Path
import importlib.util,json,sys,hashlib,os
sys.dont_write_bytecode=True
src=Path(sys.argv[1]);out=Path(sys.argv[2]);receipt=Path(str(out)+'.receipt.json')
if src.resolve()==out.resolve():raise ValueError('input and output must differ')
spec=importlib.util.spec_from_file_location('skilltool',Path(__file__).with_name('tool.py'))
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
try:
 data=json.loads(src.read_text(encoding='utf-8-sig'));value=mod.run(data)
 content=json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)
 out.parent.mkdir(parents=True,exist_ok=True);tmp=out.with_suffix(out.suffix+'.tmp');tmp.write_text(content,encoding='utf8');os.replace(tmp,out)
 state={'status':'completed','input_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'output_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'review_count':len(value.get('review',[])) if isinstance(value,dict) else sum(len(v.get('review',[])) for v in value)}
except Exception as e:
 state={'status':'failed','error':str(e)}
 receipt.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf8');raise
receipt.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf8')
print(str(out))
