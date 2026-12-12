import csv
import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

OUT = Path('results')


def read(name):
    with (OUT/name).open() as f:
        return list(csv.DictReader(f))


def main():
    data,area,cases = [read(k) for k in ('summary.csv','xc7.csv','cases.csv')]
    fig,(a,b) = plt.subplots(1,2,figsize=(11.6,5.2))
    fig.subplots_adjust(top=.72,wspace=.26,bottom=.16,left=.075,right=.97)
    fig.text(.073,.90,'MIMO FixedPoint   /   Precision, clipping and parallelism',
             size=18,weight='bold',color='#182e4b')
    fig.text(.075,.82,'2 × 2 QPSK    •    transmit correlation 0.95    •    65,536 vectors per SNR    •    XC7 synthesis',
             size=11,color='#435e78')
    for method,label,c,style in [('tight8','8 bit, ±1','#cd532e','o-'),
                                  ('Q6','6 bit, ±4','#8460b0','s-'),
                                  ('Q8','8 bit, ±4','#2861b1','^-'),
                                  ('block8','8 bit, shared scale','#008271','o-'),
                                  ('ML','Float ML','#17283e','--')]:
        group = [r for r in data if r['rho']=='0.95' and r['method']==method]
        a.semilogy([int(r['db']) for r in group],[float(r['ber']) for r in group],style,
                   lw=2,ms=4,label=label,color=c)
    a.set(xlabel='Average receive SNR (dB)',ylabel='Uncoded BER')
    a.legend(frameon=False,fontsize=8.5,loc='lower left')
    x = np.arange(4)
    for i,(label,c) in enumerate([('1 lane · 17 cycles/input','#2861b1'),('4 lanes · 5 cycles/input','#008271')]):
        y = [int(r['lut']) for r in area[i::2]]
        bars = b.bar(x+(i-.5)*.36,y,width=.34,label=label,color=c)
        b.bar_label(bars,padding=3,fontsize=9)
    b.set(xticks=x,xticklabels=['6','8','10','12'],xlabel='Signed input width (bits)',
          ylabel='LUT1–LUT6 primitives',ylim=(0,1800))
    b.legend(frameon=False,loc='upper left',fontsize=9)
    for ax in (a,b):
        ax.set_axisbelow(True)
        ax.grid(axis='y',alpha=.18)
        ax.spines[['right','top']].set_visible(False)
    fig.savefig(OUT/'overview.png',dpi=150)
    template = Path('template.html').read_text(encoding='utf8')
    rx,hold = read('receiver.csv'),read('holdout.csv')
    page = template.replace('/*DATA*/',json.dumps([data,area,cases,rx,hold],separators=(',',':')))
    Path('MIMO-FixedPoint.html').write_text(page,encoding='utf8')


if __name__=='__main__':
    main()
