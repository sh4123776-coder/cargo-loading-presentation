from pathlib import Path
import json,base64,csv
from PIL import Image
from html import escape
root=Path('outputs/balanced-900s')
rows=sorted([json.loads(f.read_text()) for f in root.glob('S*/result.json')],key=lambda r:r['cargoes'])
def money(x):return 'None reported' if x is None else f'${x:,.2f}'
def png(case,name):
 f=root/case/name
 with Image.open(f) as im:im.verify()
 return 'data:image/png;base64,'+base64.b64encode(f.read_bytes()).decode()
body=[]
summary=[]
for r in rows:
 c=r['case'];events=list(csv.DictReader((root/c/'improvements.csv').open()))
 assert all(float(b['elapsed_s'])>=float(a['elapsed_s']) and float(b['profit'])>float(a['profit']) for a,b in zip(events,events[1:]))
 assert abs(float(events[-1]['profit'])-r['ga_profit'])<1e-6
 gap='—' if r['ga_gap_pct'] is None else f"{r['ga_gap_pct']:.2f}%"
 summary.append('<tr>'+''.join('<td>'+str(x)+'</td>' for x in (c,f"{r['cargoes']:,}",r['cplex_status'],money(r['cplex_profit']),f"{r['cplex_solver_wall_s']:.3f}",money(r['ga_profit']),f"{r['ga_elapsed_s']:.4f}",gap))+'</tr>')
 body.append(f"""<section><h2>{c} · {r['cargoes']:,} cargoes</h2>
 <p>First feasible GA plan {r['first_feasible_s']:.4f} s · final best reached at {r['time_to_best_s']:.4f} s · {len(events)} recorded bests · {r['generations']} generations · {escape(r['ga_stop'])}.</p>
 <div class="pair"><figure><img alt="Academic CPLEX result for {c}" src="{png(c,'cplex-result.png')}"><figcaption>Screen capture of the academic CPLEX log excerpt with parsed status and elapsed time.</figcaption></figure>
 <figure><img alt="GA profit over time for {c}" src="{png(c,'ga-progress.png')}"><figcaption>Every strictly improving feasible result and the final plateau. Reference: {escape(r['reference_method'])}, {money(r['reference_profit'])}.</figcaption></figure></div></section>""")
h='''<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Balanced cargo stress tests</title><style>*{box-sizing:border-box}body{max-width:1500px;margin:auto;padding:4vw;background:#faf9f4;color:#183944;font:17px/1.5 Segoe UI,Arial,sans-serif}h1,h2{line-height:1.1}h1{font-size:clamp(32px,4vw,62px)}h2{margin:1.5em 0 .3em}section{border-top:1px solid #bad0cc;margin-top:2em}.pair{display:grid;grid-template-columns:1fr 1fr;gap:1.2em}figure{margin:0}img{width:100%}figcaption{font-size:.88em;color:#405a63}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{padding:.5em;text-align:right;border-bottom:1px solid #c5d2cc}th{background:#e5ede7}.methods{max-width:100ch}@media(max-width:900px){.pair{grid-template-columns:1fr}}</style><h1>Balanced cargo stress tests</h1><p>One aircraft · three holds · at least 30% of every shipment · identical weight-capacity utilization · 900 seconds per solver.</p>'''
h+='<div class=scroll><table><tr>'+''.join('<th>'+x+'</th>' for x in ['Case','Cargoes','CPLEX status','CPLEX profit','CPLEX s','GA profit','GA s','GA gap'])+'</tr>'+''.join(summary)+'</table></div>'
h+='''<div class=methods><h2>How to read the runs</h2><p>Each doubling retains the previous manifest as a prefix. Both methods receive the same generated inputs. CPLEX time is solve wall time, excluding OPL model generation and report writing. GA time includes initialization, evolution, and candidate validation. Each graph uses its own GA elapsed-time axis.</p><p>The large-instance GA uses eight feasible plans, tournament selection, convex crossover (0.8), mutation (0.2), and one elite. The randomized initializer ranks cargo by volume-adjusted profit, then splits each selected cargo across the holds in proportion to weight capacity. This guarantees balance but restricts the GA to a subset of feasible allocations. It replaces the dense random-LP initializer used for S0–S5. The best plan includes any feasible mutation donor. Stop after eight generations without a material improvement, 200 generations, or 900 seconds. One GA seed (123) per case; data seed 20261208.</p><p>Gap is (exact reference minus GA profit) divided by the reference. A certified independent reference, where present, comes from a feasible balanced allocation attaining an upper bound computed using total weight alone. It is identified separately from the result CPLEX returned.</p></div>'''
(root/'Results.html').write_text(h+''.join(body)+'</html>',encoding='utf8')
print(len(rows),'cases, report validated')

