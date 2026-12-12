"""Hold rounding step constant, separate clipping and resolution losses."""
import csv
import numpy as np
from sweep import m, OUT, write


def run():
    rows = []
    for seed in range(4101,4117):
        sent,g,y = m.link(seed,4096,.95,20)
        a = m.words(g,y)
        full = np.rint(a*128).astype(np.int64)
        tight,clipped = m.quantize(a,8,1)
        wide,wide_clipped = m.quantize(a,10,4)
        np.testing.assert_array_equal(tight,np.clip(wide,-128,127))
        decisions = [m.metrics(v).argmin(1) for v in (tight,wide,full)]
        for flag in (False,True):
            mask = clipped==flag
            d,e,f = [x[mask] for x in decisions]
            err = [int(m.POPCOUNT[x^sent[mask]].sum()) for x in (d,e,f)]
            rows.append(dict(seed=seed,tight_clipped=int(flag),vectors=int(mask.sum()),
                wide_clipped=int(wide_clipped[mask].sum()),tight_errors=err[0],
                wide_errors=err[1],unbounded_errors=err[2],changed_vs_wide=int((d!=e).sum())))
            if not flag:
                np.testing.assert_array_equal(d,e)
                np.testing.assert_array_equal(e,f)
    with (OUT/'summary.csv').open() as file:
        counts = {r['method']:int(r['errors']) for r in csv.DictReader(file)
                  if r['db']=='20' and r['rho']=='0.95'}
    for method,key in [('tight8','tight_errors'),('Q10','wide_errors')]:
        if sum(r[key] for r in rows)!=counts[method]:
            raise RuntimeError('Clip study does not match sweep')
    write('isolation.csv',rows)


if __name__=='__main__':
    run()
