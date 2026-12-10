from pathlib import Path
import csv,json,re,os,sys,site,base64,io,shutil,math,zipfile
from PIL import Image
import numpy as np
out=Path('outputs').resolve(); root=out/'minimum-load-sweep'; work=Path(os.environ['TEMP'])/'cargo-merge-preview/minimum';work.mkdir(exist_ok=True)
rows=list(csv.DictReader((root/'comparison.csv').open()))
assert len(rows)==28
series={}
files={}
for r in rows:
 k=r['case'];pct=r['minimum_pct'];folder=out/r['history_dir'];gen=list(csv.DictReader((folder/'generations.csv').open()));events=list(csv.DictReader((folder/'improvements.csv').open()))
 cfolder=out/'balanced-200gen'/k if pct=='30' else folder
 points=[];op=float(r['cplex_optimum']);assert r['cplex_status']=='Optimal'
 with (cfolder/'cplex-automatic.log').open() as h:
  for line in h:
   if line.startswith('TIMED,'):break
   m=re.match(r'Iteration:\s*(\d+)\s+Dual objective\s*=\s*([\d.Ee+-]+)',line.strip())
   if m:points.append([int(m[1]),float(m[2])])
 assert len(points)>=2
 gs=[[float(v['elapsed_s']),float(v['best_so_far_profit']),int(v['generation'])] for v in gen]
 ev=[[float(v['elapsed_s']),float(v['profit']),int(v['generation'])] for v in events]
 assert len(gs)==200
 series.setdefault(k,{})[pct]=dict(k=k,n=int(r['cargoes']),cp=op,ct=float(r['cplex_s']),gt=float(r['ga_s']),rt=float(r['ga_s']),gap=float(r['gap_gen200_pct']),ref=op,gen=gs,ev=ev,dual=points,firstGap=float(r['gap_gen1_pct']))
 files[k,pct]=folder
def fr(v,d=2):return f'{float(v):,.{d}f}'.replace(',',' ').replace('.',',')
def gap(v,g):return 100*(1-v['gen'][g][1]/v['ref'])
colors=['376D8B','A75D10','47815D','864E86'];levels=['0','15','30','45']
graph_max=math.ceil(max(v['firstGap'] for scenarios in series.values() for v in scenarios.values()))
def trace(d):return [gap(d,j) for j in range(200)]
f=next(out.glob('Comparaison - 10*.html'))
h=f.read_text(encoding='utf8');assert 'const sensitivity=' not in h
h=h.replace('<div class="pair">','<div id="minimumControls" class="modes" aria-label="Minimum à charger"></div><div class="pair">',1)
h=h.replace('<section id="var">','<section id="minOverlay"></section><section id="var">',1)
h=h.replace('</style>',"""#minimumControls{margin:8px 0 15px}#minOverlay{margin:8px 0 18px}#minOverlay .cmp{display:grid;grid-template-columns:1fr 1fr;gap:25px;align-items:center}#minOverlay table td:first-child,#minOverlay table th:first-child{text-align:left}#minOverlay svg{width:100%;height:auto}#minOverlay p{font-size:15px;margin:5px 0}.sw{display:inline-block;width:16px;height:3px;margin:0 6px 3px 0}@media(max-width:750px){#minOverlay .cmp{grid-template-columns:1fr}} </style>""",1)
h=h.replace('function show(){','const sensitivity='+json.dumps(series,separators=(',',':'))+';\nconst gapMax='+str(graph_max)+';\n'+(work/'controls.js').read_text(encoding='utf8')+'\nfunction show(){',1)
h=h.replace('const r=sets[ix],data=replay?',"""const base=sets[ix],group=sensitivity[base.k],active=group?minimum:'30';
const r=active==='30'?base:group[active];showMinimum(group,active);
const data=replay?""")
h=h.replace("+' cargaisons';","+' cargaisons · minimum '+active+' %';",1)
h=h.replace("(replay?'Répétition chronométrée : 200 générations en ':'Essai initial : 200 générations en ')","(active==='30'&&replay?'Répétition chronométrée : 200 générations en ':'200 générations en ')")
h=h.replace('Trois soutes, équilibre et minimum de 30 % dans tous les essais.',"Trois soutes équilibrées. Minimum sélectionné : '+active+' %.")
h=h.replace("by('details').innerHTML=data.map","""if(active!=='30'){
 by('firstlast').textContent='Premier plan à '+num(r.ev[0][0],4)+' s ; meilleur profit à '+num(r.ev.at(-1)[0],4)+' s (génération '+r.ev.at(-1)[2]+').';
 by('note').textContent='Chaque niveau de minimum possède son propre optimum CPLEX. Les temps et les 200 générations de cet essai ont été mesurés ensemble.';
}
by('details').innerHTML=data.map""")
(work/'direct.html').write_text(h,encoding='utf8')
# New summary slide, preserving the ten-size comparison on slide 32.
lib=work.parent/'libs';site.addsitedir(str(lib));sys.path.extend([str(lib/'win32'),str(lib/'win32/lib'),str(lib/'win32com')]);dll=os.add_dll_directory(str(lib/'pywin32_system32'))
import win32com.client as com
def col(s):r,g,b=bytes.fromhex(s);return r+g*256+b*65536
ppt=com.Dispatch('PowerPoint.Application');deck=next(out.glob('Fret aérien*.pptx'))
p=ppt.Presentations.Open(str(deck),True,False,False)
try:
 assert p.Slides.Count==33
 s=p.Slides(31).Duplicate().Item(1);s.MoveTo(33)
 for j in range(s.TimeLine.MainSequence.Count,0,-1):s.TimeLine.MainSequence(j).Delete()
 for j in range(s.Shapes.Count,0,-1):
  sh=s.Shapes(j)
  if 90<sh.Top<495:sh.Delete()
  elif sh.HasTextFrame and 'Six variations' in sh.TextFrame.TextRange.Text:
   sh.TextFrame.TextRange.Text='Le minimum de transport et l’écart à l’optimum';sh.TextFrame.TextRange.Font.Size=26
 def tx(x,y,w,h,t,size=12,c='18324A',bold=False):
  a=s.Shapes.AddTextbox(1,x,y,w,h);tf=a.TextFrame;tf.AutoSize=0;tf.WordWrap=0;tf.MarginLeft=tf.MarginRight=tf.MarginTop=tf.MarginBottom=0
  rr=tf.TextRange;rr.Text=t;rr.Font.Name='Calibri';rr.Font.Size=size;rr.Font.Bold=-1 if bold else 0;rr.Font.Color.RGB=col(c)
 def line(coords,color,width=1):
  if len(coords)==2:a=s.Shapes.AddLine(*coords[0],*coords[1])
  else:
   b=s.Shapes.BuildFreeform(0,*coords[0])
   for x,y in coords[1:]:b.AddNodes(0,0,x,y)
   a=b.ConvertToShape();a.Fill.Visible=0
  a.Line.ForeColor.RGB=col(color);a.Line.Weight=width
 tx(43,100,870,23,'Écart au bénéfice optimal CPLEX (%) du premier au dernier relevé de l’AG. Plus bas = plus proche.',16)
 for j,rate in enumerate(levels):
  xx=45+180*j;line([(xx,144),(xx+23,144)],colors[j],2.5);tx(xx+30,135,145,20,'Minimum '+rate+' %',14)
 for idx,(k,group) in enumerate(series.items()):
  x=46+(idx%4)*220;y=171+(idx//4)*126;tx(x,y,210,19,fr(group['0']['n'],0)+' lots',15,bold=True)
  left=x+17;right=x+204;top=y+30;bottom=y+91
  for val in [0,graph_max]:
   yy=bottom-(bottom-top)*val/graph_max;line([(left,yy),(right,yy)],'D1DDE4',.55);tx(x,yy-6,17,14,str(val),9,'516B7E')
  for j,rate in enumerate(levels):
   vals=trace(group[rate]);prev=None;coords=[]
   for ii,v in enumerate(vals):
    xx=left+(right-left)*ii/199;yy=bottom-(bottom-top)*v/graph_max
    if prev is None:coords.append((xx,yy))
    elif abs(v-prev)>1e-10:coords.extend([(xx,coords[-1][1]),(xx,yy)])
    prev=v
   if coords[-1][0]<right:coords.append((right,coords[-1][1]))
   line(coords,colors[j],1.6)
  tx(left,y+93,40,13,'G1',9,'516B7E');tx(right-25,y+93,30,13,'G200',9,'516B7E')
 tx(706,320,215,25,'À 64 000 lots',16,bold=True)
 z=series['S12']
 tx(706,350,217,42,'Écart final : '+fr(z['0']['gap'])+' % à 0 %\rcontre '+fr(z['45']['gap'])+' % à 45 %.',13)
 tx(43,425,875,44,'Un minimum de 45 % réserve 90 % du poids disponible. La part du chargement que l’AG doit choisir diminue.',15,bold=True)
 tx(43,450,875,20,'À 64 000 lots, l’optimum passe de '+fr(z['0']['ref']/1e6)+' M$ à '+fr(z['45']['ref']/1e6)+' M$ entre ces deux extrêmes.',13)
 tx(43,473,880,22,'28 configurations · mêmes manifestes, soutes, équilibre et graines · 200 générations pour l’AG · limite de 900 s pour CPLEX.',10,'526B80')
 p.SaveAs(str(work/'team.pptx'),24)
 s.Export(str(work/'summary.png'),'PNG',1600,900)
 p.Slides(34).Export(str(work/'end.png'),'PNG',1600,900)
finally:p.Close()
def imgsect(path,title):
 buf=io.BytesIO();Image.open(work/path).convert('RGB').save(buf,format='WEBP',quality=95)
 return '<section class="slide team" aria-label="'+title+'"><img alt="'+title+'" style="width:100%;height:100%;object-fit:contain;margin:0" src="data:image/webp;base64,'+base64.b64encode(buf.getvalue()).decode()+'"></section>'
for key,file in [('team',deck.with_suffix('.html')),('section',next(out.glob('Variation des données*.html')))]:
 s=file.read_text(encoding='utf8')
 last=list(re.finditer(r'<section\b.*?</section>',s,flags=re.S))[-1]
 summary=imgsect('summary.png','Sensibilité au minimum de transport de 0 à 45 % sur sept tailles')
 if key=='team':
  s=s[:last.start()]+summary+imgsect('end.png','Conclusion et références')+s[last.end():];s=s.replace('32 / 33','32 / 34')
 else:
  # Mask the full-deck page number and supply the section-specific number.
  summary=summary.replace('</section>','<div class="number" style="background:#fffcf7;right:0;bottom:0;padding:1.6% 4.1%">07 / 08</div></section>')
  s=s[:last.start()]+summary+s[last.start():];s=s.replace('07 / 07','08 / 08')
  for i in range(1,7):s=s.replace(f'{i:02} / 07',f'{i:02} / 08')
 (work/(key+'.html')).write_text(s,encoding='utf8')
with zipfile.ZipFile(work/'evidence.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
 z.write(root/'comparison.csv','comparison.csv')
 for (k,pct),folder in files.items():
  for name in ('generations.csv','improvements.csv'):
   z.write(folder/name,f'{k}/{pct}pct/{name}')

