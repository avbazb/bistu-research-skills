"""Read explicitly selected text frames in document order. Keep original page boxes."""
import argparse,json,unicodedata
from pathlib import Path
import fitz


def ordered(page,frames):
    seen=set()
    source=page.get_text('dict',flags=0)
    groups=[]
    for no,rect in enumerate(frames,1):
        clip=fitz.Rect(rect)
        if clip.is_empty:raise ValueError('empty frame')
        lines=[]
        for b,block in enumerate(source['blocks']):
            for j,line in enumerate(block.get('lines',[])):
                bbox=fitz.Rect(line['bbox'])
                if not clip.contains((bbox.tl+bbox.br)*.5):continue
                key=(b,j)
                if key in seen:raise ValueError('text line selected by more than one frame')
                content=''.join(span['text'] for span in line['spans']).strip()
                if not content:continue
                seen.add(key)
                lines.append(dict(text=content,box=[round(x,2) for x in bbox],block=b))
        lines.sort(key=lambda l:(round(l['box'][1],1),l['box'][0]))
        if not lines:raise ValueError(f'no text in frame {no}')
        groups.append(dict(frame=no,box=list(clip),lines=lines))
    return groups


def render(groups):
    parts=[]
    for g in groups:
        prev=None
        for line in g['lines']:
            text=unicodedata.normalize('NFKC',line['text'])
            if prev==line['block'] and parts:parts[-1]+=' '+text
            else:parts.append(text)
            prev=line['block']
    return '\n\n'.join(parts)+'\n'


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf',type=Path)
    parser.add_argument('page',type=int)
    parser.add_argument('--frame',nargs=4,type=float,action='append',required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    with fitz.open(args.pdf) as doc:
        if not 1<=args.page<=len(doc):parser.error('page outside document')
        groups=ordered(doc[args.page-1],args.frame)
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/'body.txt').write_text(render(groups),encoding='utf8')
    (args.out/'flow.json').write_text(json.dumps(dict(page=args.page,frames=groups),ensure_ascii=False,indent=2),encoding='utf8')
    for g in groups:
        print(g['frame'],g['lines'][0]['text'], '...',g['lines'][-1]['text'])
