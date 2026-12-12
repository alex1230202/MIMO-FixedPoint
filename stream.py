"""Exercise the registered Q4.12 front end and overlap controller."""
import shutil
import subprocess
import numpy as np
from sweep import m,write,OUT
from synth import BUILD


def encode(a):
    peak = np.max(np.abs(a),axis=1)
    shift = np.searchsorted(127 << np.arange(10),peak)
    codes = np.rint(a/(1 << shift[:,None])).astype(np.int64)
    return codes,shift


def prepare():
    records = []
    # Force every signed input code, including negative full scale and ties.
    sweep = np.arange(-32768,32768,dtype=np.int64)
    boundary = np.zeros((len(sweep),12),dtype=np.int64)
    boundary[:,0] = sweep
    boundary[:,1] = sweep//2
    arrays = [boundary]
    for seed in range(9100,9116):
        sent,g,y = m.link(seed,4096,.95,20)
        a = m.words(g,y)
        raw = np.clip(np.rint(4096*a),-32768,32767).astype(np.int64)
        codes,shifts = encode(raw)
        soft,_ = m.quantize(a,8,'block')
        q = m.metrics(codes).argmin(1)
        ref = m.metrics(soft).argmin(1)
        records.append(dict(seed=seed,bits=4*len(sent),
            float_errors=m.POPCOUNT[sent^m.float_metrics(g,y).argmin(1)].sum(),
            block_errors=m.POPCOUNT[sent^ref].sum(),
            q412_errors=m.POPCOUNT[sent^q].sum(),changed=(ref!=q).sum()))
        arrays.append(raw)
    raw = np.vstack(arrays)
    codes,shift = encode(raw)
    costs = m.metrics(codes)
    expected = (costs.argmin(1)<<22) | costs.min(1)
    with (BUILD/'stream.hex').open('w') as file:
        for a,b,s,d in zip(raw,codes,shift,expected):
            file.write(f"{a[::-1].astype('>i2').tobytes().hex()} "
                       f"{b[::-1].astype('i1').tobytes().hex()} {s:x} {d:x}\n")
    return records,len(raw)


def run():
    BUILD.mkdir(exist_ok=True)
    records,n = prepare()
    tool = shutil.which('verilator') or 'verilator-cli'
    obj = BUILD/'stream'
    subprocess.run([tool,'--binary','--timing','-j','4','--top-module','tb_stream',
        '--Mdir',str(obj),'rtl/ml_detector.sv','rtl/receiver.sv','rtl/tb_stream.sv'],check=True)
    logs = []
    for args in ([],['+stress']):
        out = subprocess.check_output([obj/'Vtb_stream',*args],text=True)
        line = next(line for line in out.splitlines() if line.startswith(f'PASS stream vectors={n} '))
        logs.append(line)
        print(line)
    write('holdout.csv',records)
    (OUT/'stream.txt').write_text('\n'.join(logs)+'\n')


if __name__=='__main__':
    run()
