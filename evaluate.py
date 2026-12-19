import sys,json,itertools
from engine import blocks,parse,Grouper
from collections import Counter

def evaluate(path):
    with open(path) as f: rows=[r for b in blocks(f) if (r:=parse(b)) and r.get('issue_id')]
    result={}
    for mode in ('raw','exact','hybrid'):
        g=Grouper(mode); pred=[g.assign(r['trace'])[0] for r in rows]; tp=fp=fn=0
        for i,j in itertools.combinations(range(len(rows)),2):
            a=rows[i]['issue_id']==rows[j]['issue_id']; b=pred[i]==pred[j]; tp+=a and b; fp+=not a and b; fn+=a and not b
        p=tp/(tp+fp) if tp+fp else 0; r=tp/(tp+fn) if tp+fn else 0
        result[mode]=dict(reports=len(rows),groups=len(set(pred)),precision=p,recall=r,f1=2*p*r/(p+r) if p+r else 0)
    return result
if __name__=='__main__': print(json.dumps(evaluate(sys.argv[1]),indent=2))
