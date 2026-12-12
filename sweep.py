"""Common random numbers across detectors, SNRs and transmit correlations."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import csv
from pathlib import Path
import numpy as np
import model as m

OUT = Path('results')
OUT.mkdir(exist_ok=True)
CONFIGS = [('Q6',6,4),('Q8',8,4),('Q10',10,4),('Q12',12,4),
           ('tight8',8,1),('block6',6,'block'),('block8',8,'block')]


def write(name, rows):
    with (OUT/name).open('w',newline='') as f:
        w = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def run():
    records,examples = [],[]
    for rho in (0.,.95):
        for db in (0,5,10,15,20,25):
            for seed in range(4101,4117):
                sent,g,y = m.link(seed,4096,rho,db)
                a = m.words(g,y)
                costs = m.float_metrics(g,y)
                ref = costs.argmin(1)
                for name in ['ZF','MMSE','ML']:
                    det = ref if name=='ML' else m.linear(g,y,0 if name=='ZF' else 10**(-db/10))
                    records.append(dict(rho=rho,db=db,seed=seed,method=name,
                                        errors=m.POPCOUNT[det^sent].sum(),bits=4*len(sent),
                                        changes=(det!=ref).sum(),clip=0,ties=0))
                for name,w,span in CONFIGS:
                    codes,clip = m.quantize(a,w,span)
                    d = m.metrics(codes)
                    det = d.argmin(1)
                    tied = (d==d.min(1,keepdims=True)).sum(1)>1
                    records.append(dict(rho=rho,db=db,seed=seed,method=name,
                                        errors=m.POPCOUNT[det^sent].sum(),bits=4*len(sent),
                                        changes=(det!=ref).sum(),clip=clip.sum(),ties=tied.sum()))
                    if seed==4101 and db==20 and rho==.95 and name in ['Q6','tight8','block6']:
                        idx = np.flatnonzero((ref==sent)&(det!=ref))
                        for i in idx[:3]:
                            examples.append(dict(method=name,index=i,truth=sent[i],float_ml=ref[i],
                                fixed_ml=det[i],clipped=int(clip[i]),tied=int(tied[i]),
                                analog=' '.join(map(str,a[i])),words=' '.join(map(str,codes[i])),
                                distances=' '.join(map(str,d[i]))))
    write('batches.csv',records)
    write('cases.csv',examples)
    groups = {}
    for r in records:
        groups.setdefault((r['rho'],r['db'],r['method']),[]).append(r)
    rows = []
    for (rho,db,name),group in groups.items():
        def total(k):
            return int(sum(r[k] for r in group))
        n = total('bits')//4
        rows.append(dict(rho=rho,db=db,method=name,vectors=n,errors=total('errors'),
                         ber=total('errors')/(4*n),changed=total('changes')/n,
                         clipped=total('clip')/n,tied=total('ties')/n))
    write('summary.csv',rows)


if __name__=='__main__':
    run()
