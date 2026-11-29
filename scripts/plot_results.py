#!/usr/bin/env python3
"""Figures generated directly from results/summary.csv and data/measurements.csv."""
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
with (ROOT/'results/summary.csv').open(newline='') as f:
    rows = list(csv.DictReader(f))
with (ROOT/'data/measurements.csv').open(newline='') as f:
    raw = list(csv.DictReader(f))
dest=ROOT/'figures'
dest.mkdir(exist_ok=True)
cols={'S':'#434c5e','P4':'#178f9e','P8':'#d68636'}
labels={'S':'Secuencial (1 hilo)','P4':'Concurrente (4 hilos)','P8':'Concurrente (8 hilos)'}
fig, ax=plt.subplots(figsize=(6.6,3.25))
for cond in ['S','P4','P8']:
    sub=sorted([r for r in rows if r['condition']==cond],key=lambda r:int(r['n_dependencies']))
    xs=[int(r['n_dependencies']) for r in sub]
    med=[float(r['median_ms']) for r in sub]
    p95=[float(r['p95_ms']) for r in sub]
    ax.plot(xs,med,'-o',label=labels[cond]+' · mediana',c=cols[cond],linewidth=1.7,markersize=4)
    ax.plot(xs,p95,'--',label=labels[cond]+' · p95',c=cols[cond],linewidth=1.15,alpha=.75)
ax.axhline(90,linestyle=':',color='#ae2020',linewidth=1.2,label='Umbral 90 ms (n=16)')
ax.set_xlabel('Número de dependencias por agregación')
ax.set_ylabel('Tiempo real medido (ms)')
ax.set_xticks([4,8,16]);ax.grid(alpha=.2,axis='y')
ax.legend(loc='upper left',fontsize=6.5,ncol=2)
fig.tight_layout();fig.savefig(dest/'mediana_p95.pdf');fig.savefig(dest/'mediana_p95.png',dpi=170);plt.close(fig)

fig,ax=plt.subplots(figsize=(6.6,2.8))
values=[]
for cond in ['S','P4','P8']:
    values.append([float(r['duration_ms']) for r in raw if int(r['n_dependencies'])==16 and r['condition']==cond])
bp=ax.boxplot(values,patch_artist=True,showfliers=True,medianprops={'color':'#101010','linewidth':2})
for box,cond in zip(bp['boxes'],['S','P4','P8']):
    box.set_facecolor(cols[cond]);box.set_alpha(.5)
ax.set_xticks([1,2,3]);ax.set_xticklabels(['Secuencial','4 hilos','8 hilos']);ax.set_ylabel('Duración por petición (ms)')
ax.axhline(90,c='#ae2020',ls=':',linewidth=1,label='Umbral p95, 90 ms')
ax.legend(fontsize=7);ax.grid(alpha=.2,axis='y');fig.tight_layout();fig.savefig(dest/'distribucion_16.pdf');fig.savefig(dest/'distribucion_16.png',dpi=170);plt.close(fig)

from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
fig,ax=plt.subplots(figsize=(8.5,2.9));ax.set_xlim(0,14);ax.set_ylim(0,5);ax.axis('off')
def box(x,y,w,h,title,sub,bg):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.1,rounding_size=0.15',lw=1.1,ec='#334155',fc=bg))
    ax.text(x+w/2,y+h*.64,title,ha='center',va='center',fontsize=10,weight='bold')
    ax.text(x+w/2,y+h*.30,sub,ha='center',va='center',fontsize=8)
def arrow(x0,y0,x1,y1):
    ax.add_patch(FancyArrowPatch((x0,y0),(x1,y1),arrowstyle='-|>',mutation_scale=12,color='#475569',lw=1.1))
box(.3,1.75,2.8,1.55,'Agregador HTTP','S / P4 / P8','#e0edf2')
box(5,1.75,3.7,1.55,'Servicios simulados','4, 8 o 16 respuestas JSON','#fef1d6')
box(10.3,1.75,3.3,1.55,'Instrumentación','perf_counter_ns','#e6f4e8')
arrow(3.2,2.5,4.85,2.5);arrow(8.8,2.5,10.15,2.5)
ax.text(7.0,3.5,'HTTP local · demora controlada 15 ms · backlog 64',fontsize=8,ha='center')
box(3.9,.1,3.0,.88,'CSV de observaciones','270 filas individuales','#f6e7e6')
box(8.0,.1,3.3,.88,'Análisis','mediana, p95/p99, Wilcoxon','#f6e7e6')
arrow(11.95,1.65,9.7,1.08);arrow(7.0,.54,7.85,.54)
fig.tight_layout();fig.savefig(dest/'arquitectura_experimento.pdf');fig.savefig(dest/'arquitectura_experimento.png',dpi=180);plt.close(fig)

fig,ax=plt.subplots(figsize=(7.0,2.85));ax.set_xlim(0,12);ax.set_ylim(0,4.5);ax.axis('off')
box(0.2,1.9,3.25,1.25,'Variable independiente','Trabajadores: 1 / 4 / 8','#e0edf2')
box(8.55,1.9,3.25,1.25,'Variable dependiente','Duración total (ms)','#e6f4e8')
arrow(3.55,2.5,8.45,2.5)
ax.text(6,2.8,'Efecto de la concurrencia',ha='center',fontsize=9,weight='bold')
box(4.6,3.48,2.85,.8,'Moderador','N = 4 / 8 / 16','#fef1d6')
box(3.55,.25,5,.87,'Controles','15 ms, localhost, backlog 64, entorno fijo','#f4edf7')
arrow(6.0,3.4,6.0,2.9);arrow(6.0,1.22,6.0,2.13)
fig.tight_layout();fig.savefig(dest/'modelo_conceptual.pdf');fig.savefig(dest/'modelo_conceptual.png',dpi=180);plt.close(fig)
