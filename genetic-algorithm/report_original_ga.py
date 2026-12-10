"""Publish a self-contained French run sheet from actual original-GA outputs."""
from pathlib import Path
import csv
import json
import os
import re
import sys
import time


OUT = Path(__file__).resolve().parents[1] / "outputs" / "original-ga"


def records():
    with (OUT / "comparison.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        folder = OUT / "runs" / f"{row['cargoes']}-{row['minimum_pct']}"
        row.pop("manifest")
        row["points"] = []
        if row["ga_status"] == "completed":
            with (folder / "generations.csv").open() as f:
                row["points"] = [[int(r["generation"]), float(r["elapsed_s"]), float(r["best_so_far_profit"])]
                                 for r in csv.DictReader(f)]
        elif row["ga_status"] == "running":
            log = folder / "ga.log"
            if log.exists():
                found = re.findall(r"Generation\s+(\d+)/200 \|", log.read_text(encoding="utf-8",errors="replace"))
                row["progress"] = int(found[-1]) if found else 0
    return rows


PAGE = """<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>AG original et CPLEX · Tests de charge</title>
<style>*{box-sizing:border-box}body{max-width:1200px;margin:auto;padding:3vw;background:#fffcf6;color:#193952;font:16px/1.45 'Segoe UI',sans-serif}h1{font-size:clamp(28px,4vw,48px);line-height:1.1;margin:0 0 10px}h2{margin:0;font-size:20px}label{margin-right:18px}select{padding:7px;font:inherit}header{padding-bottom:1em}.cols{display:grid;grid-template-columns:1fr 1.7fr;gap:18px;margin:20px 0}article{border:1px solid #d6dce0;padding:20px;border-radius:8px}strong{font-size:23px}p{margin:.55em 0}svg{width:100%;height:auto}table{border-collapse:collapse;width:100%;text-align:right}th,td{padding:6px 8px;border-bottom:1px solid #d4dce0}td:first-child,th:first-child{text-align:left}tr[data-index]{cursor:pointer}.active{background:#e4edef}button{padding:5px 10px}small{color:#496276}@media(max-width:750px){.cols{grid-template-columns:1fr}main{overflow:auto}}</style>
<header><h1>AG original et CPLEX</h1><p>Trois soutes équilibrées · Population de 100 · 200 générations · Graine 42</p>
<small>Temps écoulé mesuré pour chaque méthode. Le bénéfice de l’AG est publié après validation de la génération 200. Actualisez la page pour suivre les essais.</small></header>
<label>Jeu de données <select id="size"></select></label><label>Minimum par cargaison <select id="pct"></select></label>
<div class="cols"><article><h2>CPLEX</h2><p id="cp"></p></article><article><h2>Algorithme génétique original</h2><p id="ga"></p><div id="trace"></div></article></div>
<main><table><thead><tr><th>Jeu</th><th>Cargaisons</th><th>Minimum</th><th>État de l’AG</th><th>Bénéfice AG</th><th>Temps AG</th><th>Écart à l’optimum</th></tr></thead><tbody></tbody></table></main>
<script>const data=DATA;const el=s=>document.querySelector(s),size=el('#size'),pct=el('#pct');
const fmt=(v,d=2)=>Number(v).toLocaleString('fr-FR',{maximumFractionDigits:d});const val=(v,u)=>v===''?'—':fmt(v)+(u||'');
const status=r=>r.ga_status==='completed'?'Terminé':r.ga_status==='running'?(r.progress?'En cours · G'+r.progress+'/200':'Initialisation'):r.ga_status==='queued'?'En attente':r.ga_status.startsWith('matrix')?'Mémoire insuffisante (calcul préalable)':'Échec de l’exécution';
size.innerHTML=[...new Set(data.map(r=>r.cargoes))].map(n=>'<option value="'+n+'">'+fmt(n)+'</option>').join('');
function rates(){pct.innerHTML=data.filter(r=>r.cargoes===size.value).map(r=>'<option value="'+r.minimum_pct+'">'+r.minimum_pct+' %</option>').join('')}
function plot(r){const a=r.points;if(!a.length)return '';const x=t=>65+560*t/a.at(-1)[1],ref=Number(r.cplex_profit),ys=a.map(p=>p[2]);if(ref)ys.push(ref);const lo=Math.min(...ys),hi=Math.max(...ys);const y=v=>153-122*(v-lo)/(hi-lo||1),f=v=>fmt(v/1e6,3)+' M$';
let d='M'+x(a[0][1])+' '+y(a[0][2]);for(const p of a.slice(1))d+='H'+x(p[1])+'V'+y(p[2]);
return '<svg viewBox="0 0 660 190" role="img" aria-label="Bénéfice par temps écoulé, 200 générations"><path d="M65 23V154H626" stroke="#aab9c4" fill="none"/>'+
(ref?'<path d="M65 '+y(ref)+'H625" stroke="#b46714" stroke-dasharray="5 4"/><text x="620" y="20" text-anchor="end">Optimum CPLEX</text>':'')+
'<path d="'+d+'" fill="none" stroke="#227568" stroke-width="2"/>'+a.map(p=>'<circle r="1.6" cx="'+x(p[1])+'" cy="'+y(p[2])+'" fill="#227568"><title>G'+p[0]+' · '+fmt(p[1],3)+' s · '+fmt(p[2])+' $</title></circle>').join('')+
'<g font-size="11" fill="#345"><text x="2" y="35">'+f(hi)+'</text><text x="2" y="155">'+f(lo)+'</text><text x="65" y="178">0 s</text><text x="625" y="178" text-anchor="end">'+fmt(a.at(-1)[1])+' s</text></g></svg>'}
function draw(){const r=data.find(r=>r.cargoes===size.value&&r.minimum_pct===pct.value);el('#cp').innerHTML='<strong>'+val(r.cplex_profit,' $')+'</strong><br>'+(r.cplex_status==='Optimal'?'Optimum prouvé':'Limite de temps')+' · '+fmt(r.cplex_elapsed_s,3)+' s';
el('#ga').innerHTML=r.points.length?'<strong>'+val(r.ga_profit,' $')+'</strong><br>'+fmt(r.ga_elapsed_s,3)+' s · Écart '+fmt(r.gap_pct,3)+' %':status(r);
el('#trace').innerHTML=plot(r);el('tbody').innerHTML=data.map((v,i)=>'<tr data-index="'+i+'" class="'+(v===r?'active':'')+'"><td>'+v.dataset+'</td><td>'+fmt(v.cargoes)+'</td><td>'+v.minimum_pct+' %</td><td>'+status(v)+'</td><td>'+val(v.ga_profit,' $')+'</td><td>'+val(v.ga_elapsed_s,' s')+'</td><td>'+val(v.gap_pct,' %')+'</td></tr>').join('')}
size.onchange=()=>{rates();draw()};pct.onchange=draw;el('tbody').onclick=e=>{const tr=e.target.closest('tr');if(tr){const r=data[+tr.dataset.index];size.value=r.cargoes;rates();pct.value=r.minimum_pct;draw();window.scrollTo(0,0)}};rates();draw();</script></html>"""


if __name__ == "__main__":
    previous = None
    while True:
        rows = records()
        payload = json.dumps(rows, ensure_ascii=False)
        if payload != previous:
            tmp = OUT / "comparaison.tmp.html"
            tmp.write_text(PAGE.replace("const data=DATA;", "const data="+payload+";"), encoding="utf-8")
            os.replace(tmp, OUT / "Comparaison - AG original.html")
            previous = payload
        if "--watch" not in sys.argv or not any(r["ga_status"] in ("running", "queued") for r in rows):
            break
        time.sleep(10)
