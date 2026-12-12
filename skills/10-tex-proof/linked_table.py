"""Compile references to table cells into normal editable LaTeX commands."""
import re

ID=r'[1-9]\d*\.[1-9]\d*\.[1-9]\d*'
REF=re.compile(r'\[\[(?:cell:('+ID+r')|delta:('+ID+r'),\s*('+ID+r'))\]\]')
NUMBER=re.compile(r'[-+]?(?:\d+\.?\d*|\.\d+)\Z')

def linked(groups,texts,escape):
    values={f'{gi}.{ri}.{ci}':str(v) for gi,g in enumerate(groups,1)
            for ri,row in enumerate(g['rows'],1) for ci,v in enumerate(row,1)}
    used={}
    def bind(key):
        if key not in values:
            raise ValueError('Missing cell '+key+' (group.row.column, each starting at 1)')
        value=values[key]
        if not NUMBER.fullmatch(value):
            raise ValueError('Use a plain decimal for cell '+key+'. State the unit in the heading or prose.')
        used[key]=value
    def paragraph(text):
        start=0
        parts=[]
        for match in REF.finditer(text):
            item,a,b=match.groups()
            parts.append(escape(text[start:match.start()]))
            if item:
                bind(item)
                parts.append(r'\StudyValue{'+item+'}')
            else:
                bind(a);bind(b)
                parts.append(r'\StudyChange{'+a+'}{'+b+'}')
            start=match.end()
        parts.append(escape(text[start:]))
        result=''.join(parts)
        if '[[cell:' in result or '[[delta:' in result:
            raise ValueError('Use [[cell:1.1.2]] or [[delta:1.1.2,1.2.2]]')
        return result
    prose=[paragraph(t) for t in texts]
    macros=''
    if used:
        macros=r'''% A cell key is group.row.column. Each index starts at 1.
% Edit a value once here. The table and prose share the definition.
\usepackage{xfp}
\newcommand{\SetStudyValue}[2]{\expandafter\def\csname StudyCell#1\endcsname{#2}}
\newcommand{\StudyValue}[1]{\csname StudyCell#1\endcsname}
% Signed difference, second reading minus first.
\newcommand{\StudyChange}[2]{\ensuremath{\fpeval{\StudyValue{#2}-(\StudyValue{#1})}}}
'''
        macros+=''.join(r'\SetStudyValue{'+k+'}{'+v+'}\n' for k,v in values.items() if k in used)
    def render(gi,ri,row):
        out=[]
        for ci,v in enumerate(row,1):
            key=f'{gi}.{ri}.{ci}'
            out.append(r'\StudyValue{'+key+'}' if key in used else escape(v))
        return out
    return macros,render,prose
