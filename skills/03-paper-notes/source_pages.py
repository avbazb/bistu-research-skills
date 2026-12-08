from pathlib import Path
import sys,json,fitz
pdf=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]);doc=fitz.open(pdf)
pages=list(map(int,sys.argv[3:])) or list(range(1,len(doc)+1))
if any(n < 1 or n > len(doc) for n in pages):
    raise ValueError('physical page numbers must be between 1 and '+str(len(doc)))
data={'sections':[{'id':pdf.stem+':p'+str(n),'pdf':str(pdf),'page':n,'text':doc[n-1].get_text()} for n in pages]}
out.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
print(str(out))
