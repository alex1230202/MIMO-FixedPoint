"""Measure BER from simulator output, independently of the Python decisions."""
import shutil
import subprocess
import csv
from synth import BUILD
from sweep import m, np, write, OUT


def run():
    BUILD.mkdir(exist_ok=True)
    tool = shutil.which('verilator') or 'verilator-cli'
    obj = BUILD/'replay'
    subprocess.run([tool,'--binary','--timing','--trace','-j','4','--top-module','replay',
                    '--Mdir',str(obj),'rtl/ml_detector.sv','rtl/replay.sv'],check=True)
    data = [m.link(s,4096,.95,20) for s in range(4101,4117)]
    sent,g,y = map(np.concatenate,zip(*data))
    with (OUT/'summary.csv').open() as f:
        expected = {r['method']:int(r['errors']) for r in csv.DictReader(f)
                    if r['rho']=='0.95' and r['db']=='20'}
    rows = []
    for name,span in [('tight8',1),('Q8',4),('block8','block')]:
        codes,_ = m.quantize(m.words(g,y),8,span)
        vectors = [r.tobytes().hex() for r in codes[:,::-1].astype(np.int8)]
        path = BUILD/'replay.hex'
        if name=='tight8':
            path.write_text('\n'.join(vectors[i] for i in (38,60,69))+'\n')
            subprocess.run([obj/'Vreplay','+wave'],check=True)
        path.write_text('\n'.join(vectors)+'\n')
        subprocess.run([obj/'Vreplay'],check=True)
        actual = np.loadtxt(BUILD/'out.hex',dtype=int,converters=lambda s:int(s,16))
        costs = m.metrics(codes)
        np.testing.assert_array_equal(actual[:,0],costs.argmin(1))
        np.testing.assert_array_equal(actual[:,1],costs.min(1))
        errors = int(m.POPCOUNT[sent^actual[:,0]].sum())
        if errors!=expected[name]:
            raise ValueError('RTL BER mismatch')
        rows.append(dict(method=name,vectors=len(sent),bit_errors=errors,bits=len(sent)*4,
                         mismatches=0,ber=errors/(4*len(sent))))
    write('replay.csv',rows)


if __name__=='__main__':
    run()
