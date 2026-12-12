"""Compare JSON from separate executions. Ignore spacing and key order only."""
import argparse
from pathlib import Path
from decimal import Decimal
import json


def read(path):
    def pairs(items):
        data={}
        for key,value in items:
            if key in data:raise ValueError("duplicate JSON key: "+key)
            data[key]=value
        return data
    def invalid(value):
        raise ValueError("non-finite number: "+value)
    return json.loads(path.read_bytes(),parse_int=Decimal,parse_float=Decimal,
                      parse_constant=invalid,object_pairs_hook=pairs)


def compare(original, rebuilt, path=""):
    if type(original) is not type(rebuilt):
        yield [path,'type changed']
    elif isinstance(original,dict):
        for k in sorted(original.keys()|rebuilt.keys()):
            child=path+'/'+k.replace('~','~0').replace('/','~1')
            if k not in original:yield [child,'only in rebuilt']
            elif k not in rebuilt:yield [child,'missing in rebuilt']
            else:yield from compare(original[k],rebuilt[k],child)
    elif isinstance(original,list):
        if len(original)!=len(rebuilt):yield [path,'length changed']
        for i,(x,y) in enumerate(zip(original,rebuilt)):
            yield from compare(x,y,path+'/'+str(i))
    elif original!=rebuilt:
        yield [path,'value changed',str(original)[:150],str(rebuilt)[:150]]


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('saved',type=Path)
    p.add_argument('regenerated',type=Path)
    a=p.parse_args()
    if a.saved.samefile(a.regenerated):p.error('provide two separate files')
    changes=list(compare(read(a.saved),read(a.regenerated)))
    print(json.dumps(dict(differences=len(changes),first=changes[:20]),ensure_ascii=False))
    raise SystemExit(int(bool(changes)))
