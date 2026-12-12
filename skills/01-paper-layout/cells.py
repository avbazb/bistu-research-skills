"""Extract a ruled or whitespace grid in PDF points. Keep empty cells and the words behind each value."""
import argparse,bisect,csv,json
from pathlib import Path
import fitz


def infer(page, limits, columns, group_size=None, clip=None):
    """Use a common vertical gutter, preserving the original cells in every repeated group."""
    words=page.get_text('words',clip=clip)
    ends=[[w for w in words if w[4]==word] for word in limits]
    if any(len(hits)!=1 for hits in ends):
        raise ValueError('use unique words in the first and last row, or pass --x and --y')
    top,bottom=ends[0][0],ends[1][0]
    if not columns or columns<2 or bottom[3]<top[1]:
        raise ValueError('provide a valid row range and the number of printed columns')
    grouped=[]
    for w in sorted(words,key=lambda w:(w[1]+w[3])/2):
        cy=(w[1]+w[3])/2
        if not top[1]<=cy<=bottom[3]:continue
        if not grouped or abs(cy-grouped[-1][0])>2.5:grouped.append((cy,[]))
        grouped[-1][1].append(w)
    spans=[]
    for _,row in grouped:
        row.sort(key=lambda w:w[0])
        if len(row)<columns or (group_size and len(row)!=columns):
            raise ValueError('irregular data row; specify --x and --y to preserve missing or merged cells')
        k=len(row)-columns+1
        spans.append([(row[0][0],row[k-1][2])]+[(w[0],w[2]) for w in row[k:]])
    x=[min(r[0][0] for r in spans)-1]
    for j in range(columns-1):
        lo=max(r[j][1] for r in spans);hi=min(r[j+1][0] for r in spans)
        if lo>=hi:raise ValueError('no common gutter; set --x and --y manually')
        x.append((lo+hi)/2)
    x.append(max(r[-1][1] for r in spans)+1)
    y=[min(w[1] for w in grouped[0][1])-0.5]
    for a,b in zip(grouped,grouped[1:]):y.append((a[0]+b[0])/2)
    y.append(max(w[3] for w in grouped[-1][1])+0.5)
    return x,y


def grid(page, xs, ys, clip=None):
    for edges in (xs,ys):
        if len(edges)<2 or any(a>=b for a,b in zip(edges,edges[1:])):
            raise ValueError('use strictly increasing boundaries including the outer edges')
    words=page.get_text('words',clip=clip)
    rows=[]
    for i,(y,bottom) in enumerate(zip(ys,ys[1:])):
        row=[]
        for j,(x,right) in enumerate(zip(xs,xs[1:])):
            row.append(dict(row=i+1,column=j+1,box=[x,y,right,bottom],words=[],crosses_boundary=False))
        rows.append(row)
    for a,b,c,d,text,*_ in words:
        i=bisect.bisect_right(ys,(b+d)/2)-1
        j=bisect.bisect_right(xs,(a+c)/2)-1
        if 0<=i<len(rows) and 0<=j<len(rows[i]):
            cell=rows[i][j]
            cell['words'].append(dict(text=text,box=[round(v,2) for v in (a,b,c,d)]))
            if a<xs[j]-1 or c>xs[j+1]+1 or b<ys[i]-2 or d>ys[i+1]+2:
                cell['crosses_boundary']=True
    for row in rows:
        for cell in row:
            bands=[]
            for word in sorted(cell['words'],key=lambda w:w['box'][1]):
                if not bands or word['box'][1]-bands[-1][0]['box'][1]>2:
                    bands.append([])
                bands[-1].append(word)
            cell['text']=' '.join(w['text'] for band in bands for w in sorted(band,key=lambda w:w['box'][0]))
    if not any(c['words'] for row in rows for c in row):
        raise ValueError('No words inside this grid. Check the page, box and OCR layer.')
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pdf',type=Path);p.add_argument('page',type=int)
    for axis in ['x','y']:p.add_argument('--'+axis,nargs='+',type=float)
    p.add_argument('--data-rows',nargs=2,metavar=('FIRST_WORD','LAST_WORD'))
    p.add_argument('--columns',type=int)
    p.add_argument('--group-size',type=int,help='Number of printed columns in one repeated group')
    p.add_argument('--out',type=Path)
    p.add_argument('--clip',nargs=4,type=float,metavar=('LEFT','TOP','RIGHT','BOTTOM'))
    p.add_argument('--words',action='store_true')
    a=p.parse_args()
    with fitz.open(a.pdf) as doc:
        if not 1<=a.page<=len(doc):p.error('physical page outside PDF')
        pg=doc[a.page-1]
        region=fitz.Rect(a.clip) if a.clip else None
        if region is not None and region.is_empty:p.error('empty --clip rectangle')
        if a.words:
            for w in pg.get_text('words',clip=region):print(*[round(x,2) for x in w[:4]],w[4])
            return
        if a.data_rows:
            if a.x or a.y:p.error('choose automatic or manual boundaries')
            a.x,a.y=infer(pg,a.data_rows,a.columns,a.group_size,region)
        if a.group_size and (a.group_size<1 or not a.x or (len(a.x)-1)%a.group_size):
            p.error('each row must contain complete groups')
        if not (a.x and a.y and a.out):p.error('provide --x, --y, --out or inspect with --words')
        rows=grid(pg,a.x,a.y,region)
    a.out.mkdir(parents=True,exist_ok=True)
    with (a.out/'table.csv').open('w',encoding='utf8',newline='') as f:
        csv.writer(f).writerows([c['text'] for c in r] for r in rows)
    suspect=[[c['row'],c['column']] for r in rows for c in r if c['crosses_boundary']]
    result=dict(source=a.pdf.name,page=a.page,coordinates='unrotated PDF points from upper left',rows=rows,check_boundary=suspect)
    if a.group_size:
        result['groups']=[dict(printed_row=i+1,first_column=j+1,values=[c['text'] for c in row[j:j+a.group_size]])
                          for i,row in enumerate(rows) for j in range(0,len(row),a.group_size)]
        with (a.out/'long.csv').open('w',encoding='utf8',newline='') as f:
            csv.writer(f).writerows(g['values'] for g in result['groups'])
    (a.out/'cells.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(dict(rows=len(rows),columns=len(rows[0]),check_boundary=suspect)))
if __name__=='__main__':main()
