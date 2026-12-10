from pathlib import Path
import os, json, csv, re, zipfile
out=Path('outputs'); root=out/'balanced-200gen'; work=Path(os.environ['TEMP'])/'cargo-merge-preview/plots-direct';work.mkdir(exist_ok=True)
sets=[]
for row in csv.DictReader((root/'comparison.csv').open()):
 k=row['case'];case=root/k;rep=root/'generation-replay'/k
 meta=json.loads((case/'result.json').read_text())
 def events(folder):
  return [[float(r['elapsed_s']),float(r['profit']),int(r['generation'])] for r in csv.DictReader((folder/'improvements.csv').open())]
 es=events(case);rs=events(rep);assert [t[1:] for t in rs]==[t[1:] for t in es]
 gs=[[float(r['elapsed_s']),float(r['best_so_far_profit']),int(r['generation'])] for r in csv.DictReader((rep/'generations.csv').open())]
 assert len(gs)==200 and gs[-1][1]==es[-1][1]
 trace=[]
 with (case/'cplex-automatic.log').open() as f:
  for line in f:
   if line.startswith('TIMED,'):break
   m=re.match(r'Iteration:\s*(\d+)\s+Dual objective\s*=\s*([\d.Ee+-]+)',line.strip())
   if m:trace.append([int(m[1]),float(m[2])])
 sets.append(dict(k=k,n=meta['cargoes'],cp=meta['cplex_profit'],ct=meta['cplex_solver_wall_s'],gt=meta['ga_elapsed_s'],ref=meta['reference_profit'],gap=meta['ga_gap_pct'],ev=es,gen=gs,rt=json.loads((rep/'timing.json').read_text())['ga_elapsed_s'],dual=trace))
template=(work/'template.txt').read_text(encoding='utf8')
page=template.replace('/*DATA*/[]',json.dumps(sets,separators=(',',':')))
(work/'direct.html').write_text(page,encoding='utf8')
# Keep the graph selector visible throughout the benchmark slide in both existing HTML presentations.
for key,file in [('team',next(out.glob('Fret aérien*.html'))),('section',next(out.glob('Variation des données*.html')))]:
 s=file.read_text(encoding='utf8')
 if 'data-pairnav' not in s:
  s=s.replace('const guided=[0,6,8,9];','')
  s=s.replace('<div id="plot"></div>','<div id="plot"></div><nav data-pairnav aria-label="Sélection du jeu de données"></nav>')
  s=s.replace('<main id="stage">','<style>[data-pairnav]{display:none}.pair-active [data-pairnav]{display:flex;gap:.25cqw;align-items:center;position:absolute;top:87.2%;left:4.5%;right:4%;z-index:4}.pair-active [data-pairnav] button{font:600 1.05cqw Calibri,Arial;color:#18324a;border:1px solid #bbcbd2;background:#fffdf8;border-radius:.35cqw;padding:.28cqw .5cqw;cursor:pointer}.pair-active [data-pairnav] [aria-current=true]{background:#244f6c;color:white}</style><main id="stage">')
  s=s.replace("if(selected>=0)plot.innerHTML=paired[selected];","""if(selected>=0){
 plot.innerHTML=paired[selected];
 document.querySelector('[data-pairnav]').innerHTML=runs.map((r,i)=>'<button data-case="'+i+'" aria-current="'+(selected===i)+'">'+fmt(r.n)+'</button>').join('')+'<button data-overview>Réglages</button>';
 }""")
  s=s.replace('selected=dir>0?-1:runs.length-1','selected=dir>0?0:runs.length-1').replace('dir<0 && selected>=0','dir<0 && selected>0')
  s=s.replace('draw();\n</script>','if(location.hash==="#graphiques"){slide=bench;selected=0;}\ndraw();\n</script>')
  assert 'location.hash' in s
 (work/(key+'.html')).write_text(s,encoding='utf8')
with zipfile.ZipFile(work/'historiques.zip','w',zipfile.ZIP_DEFLATED) as z:
 for r in sets:
  case=root/r['k']
  z.write(case/'improvements.csv',r['k']+'/essai-initial/records.csv')
  for name in ('generations.csv','improvements.csv','timing.json'):
   z.write(root/'generation-replay'/r['k']/name,r['k']+'/repetition/'+name)

