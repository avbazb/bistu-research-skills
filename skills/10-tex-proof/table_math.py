"""Summarize numerical rows in simple TeX tables for a final editorial check."""
import re
import json
import argparse
from pathlib import Path
from decimal import Decimal


def enumerate_counts(text):
    numbers=['zero','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve']
    warnings=[]
    pattern=r'\b('+r'|'.join(numbers)+r'|\d+)\s+(?:\w+\s+){0,3}(?:changes|differences|metrics|scores|values|tasks|configurations)\s*(?:\([^)]*\)\s*)?are\s+(.{1,600}?)(?:\.(?=\s|$)|\n\n|$)'
    for m in re.finditer(pattern,text,re.S|re.I):
        count=m[1].lower()
        stated=int(count) if count.isdigit() else numbers.index(count)
        entries=re.findall(r':\s*[$+−\s-]*\d+(?:\.\d+)?',m[2])
        if len(entries)>=2 and len(entries)!=stated:
            warnings.append(dict(stated=stated,labelled_values=len(entries),phrase=m[0][:250]))
    return warnings


def rows(text):
    found=[]
    for table in re.finditer(r'\\begin\{(tabularx?|tabular\*|longtable)\}(.*?)\\end\{\1\}', text,re.S):
        records=[]
        for row in re.split(r'\\\\(?:\[[^]]+\])?',table[2]):
            cells=re.split(r'(?<!\\)&',row)
            if len(cells)<2:
                continue
            nums=[]
            for raw in cells[1:]:
                val=re.sub(r'\\(?:textbf|mathbf|num|textit|emph)\{([^{}]+)\}',r'\1',raw)
                val=val.replace(r'\%','').strip(' \n\r\t$').replace('−','-')
                if re.fullmatch(r'[+-]?\d+(?:\.\d+)?',val):
                    nums.append(Decimal(val))
                elif val in ('-','--','---','—','–','N/A',''):
                    nums.append(None)
                else:
                    break
            if len(nums)==len(cells)-1 and any(n is not None for n in nums):
                records.append((cells[0].strip().splitlines()[-1] if cells[0].strip() else '',nums))
        if records:
            comparisons=[]
            for idx,(target,values) in enumerate(records):
                for base,previous in records[max(0,idx-25):idx]:
                    if len(previous)!=len(values):
                        continue
                    changes=[str(v-u) if u is not None and v is not None else None for u,v in zip(previous,values)]
                    comparisons.append(dict(target=target,reference=base,target_minus_reference=changes))
            header_review=[]
            width=len(records[0][1])
            for raw in re.split(r'\\\\',table[2]):
                spans=re.findall(r'\\multicolumn\s*\{(\d+)\}',raw)
                if len(spans)==1 and re.search(r'&\s*$',raw) and int(spans[0])<width:
                    header_review.append(f"Single group covers {spans[0]} of {width} data columns and ends with an empty heading. Check the last column against the original.")
            found.append(dict(header_review=header_review,parsed_rows=len(records),labels=[r[0] for r in records],differences=comparisons))
    return found


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('tex',type=Path)
    args=p.parse_args()
    print(json.dumps(rows(args.tex.read_text(encoding='utf-8-sig')),ensure_ascii=False,indent=2))
