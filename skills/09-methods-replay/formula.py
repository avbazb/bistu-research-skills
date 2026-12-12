"""Recompute the reported outcome and changes under a new protocol. Python standard library."""
import ast,math,statistics,operator,sys
def map_unary(fn,x):
    if isinstance(x,(tuple,list)):return [fn(a) for a in x]
    return fn(x)
def calculate(expression,names):
    binary={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Pow:operator.pow,ast.Mod:operator.mod}
    tests={ast.Lt:operator.lt,ast.LtE:operator.le,ast.Gt:operator.gt,ast.GtE:operator.ge,ast.Eq:operator.eq,ast.NotEq:operator.ne}
    functions={'sqrt':math.sqrt,'log':math.log,'exp':math.exp,'prod':math.prod,'mean':statistics.mean,'median':statistics.median,'geomean':statistics.geometric_mean,'log10':math.log10,'log2':math.log2,'floor':math.floor,'ceil':math.ceil,'sum':sum,'min':min,'max':max,'abs':abs,'len':len}
    def visit(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):return n.value
        if isinstance(n,ast.Name):return names[n.id]
        if isinstance(n,ast.BinOp) and type(n.op) in binary:
            a,b=visit(n.left),visit(n.right)
            if isinstance(a,(str,list)) or isinstance(b,(str,list)):raise ValueError('use scalar terms')
            if isinstance(n.op,ast.Pow) and abs(b)>1024:raise ValueError('exponent too large')
            return binary[type(n.op)](a,b)
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.USub,ast.UAdd)):return -visit(n.operand) if isinstance(n.op,ast.USub) else +visit(n.operand)
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in functions and not n.keywords:
            fn=functions[n.func.id];args=list(map(visit,n.args))
            if n.func.id in ('log','log2','log10','exp','sqrt','abs','floor','ceil') and len(args)==1:return map_unary(fn,args[0])
            return fn(*args)
        if isinstance(n,ast.Subscript):return visit(n.value)[visit(n.slice)]
        if isinstance(n,ast.Compare) and len(n.ops)==1:return tests[type(n.ops[0])](visit(n.left),visit(n.comparators[0]))
        if isinstance(n,ast.IfExp):return visit(n.body if visit(n.test) else n.orelse)
        raise ValueError('unsupported expression element '+type(n).__name__)
    return visit(ast.parse(expression,mode='eval').body)
def compute(data):
    trace={}
    def score(row,settings):
        def parse(v):
            if not isinstance(v,str):return v
            try:return float(v)
            except ValueError:return v
        names={**settings,**{k:parse(v) for k,v in row.items()}}
        for code,term in data.get('definitions',{}).items():names[code]=calculate(term,names)
        trace[row['id']]={key:names[key] for key in data.get('definitions',{})}
        return calculate(data['formula'],names)
    items=report(data,score)['results']
    for line in items:line['derived']=trace[line['id']]
    return items
def run(cfg):
    results=compute(cfg)
    variants=[]
    for alt in cfg.get('variants',[]):
        revised=compute({**cfg,**alt,'settings':{**cfg['settings'],**alt.get('settings',{})},'records':cfg['records']})
        diffs=[]
        for base,new in zip(results,revised):
            diffs.append(dict(id=new['id'],old=base['reported_score'],new=new['reported_score'],eligibility_changed=base['eligible']!=new['eligible'],
                              score_change=str(Decimal(str(new['raw_score']))-Decimal(str(base['raw_score']))),reason=new['reason']))
        variants.append(dict(id=alt['id'],differences=diffs,results=revised))
    return dict(results=results,variants=variants)
if __name__=='__main__':
    base=Path(__file__).resolve().parent
    cfg=Path(sys.argv[1]) if len(sys.argv)>1 else base/'config.json'
    out=Path(sys.argv[2]) if len(sys.argv)>2 else base/'deltas.json'
    out.write_text(json.dumps(run(json.loads(cfg.read_text(encoding='utf-8-sig'))),ensure_ascii=False,indent=2)+'\n','utf8')
