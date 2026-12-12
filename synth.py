"""Map both architectures to XC7 primitives without pads or clock buffers."""
import csv
import json
from pathlib import Path
import shutil
import subprocess

WIDTHS = (6, 8, 10, 12)
BUILD = Path('build')


def run():
    BUILD.mkdir(exist_ok=True)
    tool = shutil.which('yowasp-yosys') or 'yosys'
    rows = []
    for w in WIDTHS:
        for lanes in (1,4):
            out = BUILD/f'xc7_{w}_{lanes}.json'
            cmd = ('read_verilog -sv rtl/ml_detector.sv; '
                   f'chparam -set W {w} -set LANES {lanes} ml_detector; '
                   'synth_xilinx -family xc7 -top ml_detector -noiopad -noclkbuf; '
                   f'check -assert; tee -o {out} stat -json')
            subprocess.run([tool,'-q','-p',cmd], check=True)
            result = json.loads(out.read_text())
            cells = result['design']['num_cells_by_type']
            row = dict(width=w,lanes=lanes,latency=16//lanes,interval=16//lanes+1,
                       lut=sum(cells.get(f'LUT{i}',0) for i in range(1,7)),
                       ff=sum(n for k,n in cells.items() if k.startswith('FD')),
                       dsp=cells.get('DSP48E1',0),carry4=cells.get('CARRY4',0))
            print(row,flush=True)
            rows.append(row)
    with open('results/xc7.csv','w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)




def receiver_area():
    from sweep import write
    BUILD.mkdir(exist_ok=True)
    tool = shutil.which('yowasp-yosys') or 'yosys'
    rows = []
    for name in ('overlap','receiver'):
        out = BUILD/f'{name}.json'
        top = 'ml_detector' if name=='overlap' else name
        config = 'chparam -set OVERLAP 1 -set LANES 4 ml_detector; ' if name=='overlap' else ''
        cmd = ('read_verilog -sv rtl/ml_detector.sv rtl/receiver.sv; '+config+
               f'synth_xilinx -family xc7 -top {top} -noiopad -noclkbuf; '
               f'check -assert; tee -o {out} stat -json')
        subprocess.run([tool,'-q','-p',cmd],check=True)
        cells = json.loads(out.read_text())['design']['num_cells_by_type']
        rows.append(dict(design=name,lut=sum(cells.get(f'LUT{i}',0) for i in range(1,7)),
            ff=sum(n for k,n in cells.items() if k.startswith('FD')),dsp=cells.get('DSP48E1',0)))
    write('receiver.csv',rows)


if __name__=='__main__':
    run()
    receiver_area()
