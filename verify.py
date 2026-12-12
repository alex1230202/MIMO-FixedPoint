"""Compile both architectures and run bit-exact SystemVerilog regressions."""
from pathlib import Path
import shutil
import subprocess
from model import vectors, metrics
from synth import BUILD, WIDTHS


def generate(w):
    a = vectors(w)
    d = metrics(a)
    path = BUILD/f'w{w}.hex'
    with path.open('w') as f:
        for row,idx,cost in zip(a,d.argmin(1),d.min(1)):
            packed = sum((int(v) % (1<<w)) << (w*i) for i,v in enumerate(row))
            f.write(f'{packed:0{3*w}x} {idx:x} {cost:x}\n')
    return path


def run():
    tool = shutil.which('verilator') or 'verilator-cli'
    BUILD.mkdir(exist_ok=True)
    logs = []
    for w in WIDTHS:
        path = generate(w)
        for lanes in (1,4):
            obj = BUILD/f'obj_{w}_{lanes}'
            subprocess.run([tool,'--binary','--timing','-j','4','--top-module','tb',
                            '--Mdir',str(obj),f'-GW={w}',f'-GLANES={lanes}',
                            'rtl/ml_detector.sv','rtl/tb.sv'],check=True)
            out = subprocess.check_output([str(obj/'Vtb'),f'+file={path}'],text=True)
            line = f'PASS W={w} LANES={lanes} vectors=12289 latency={16//lanes}'
            if line not in out.splitlines():
                raise RuntimeError(out)
            logs.append(line)
            print(line,flush=True)
    Path('results/rtl.txt').write_text('\n'.join(logs)+'\n')


if __name__ == '__main__':
    run()
