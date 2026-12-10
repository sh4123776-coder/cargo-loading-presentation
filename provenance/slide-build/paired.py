import os,sys,site,re,csv,json,math,html,shutil,zipfile
from pathlib import Path
from xml.etree import ElementTree as E
from PIL import Image
out=Path('outputs').resolve();base=out/'balanced-200gen'
tmp=Path(os.environ['TEMP'])/'cargo-merge-preview';preview=tmp/'paired';preview.mkdir(exist_ok=True)
def fr(n,d=2):return f'{float(n):,.{d}f}'.replace(',',' ').replace('.',',')
def secs(t):return fr(t,3 if t<1 else 2)+' s'
paper='FFFCF7';ink='18324A'; muted='486378';blue='266888';amber='A85B11';pale='D5DFE3'
runs=list(csv.DictReader((base/'comparison.csv').open()))
scenes=[]
for i,r in enumerate(runs):
 case=base/r['case'];n=int(r['cargoes']);ct=float(r['cplex_solver_wall_s']);gt=float(r['ga_elapsed_s']);cp=float(r['cplex_profit']) if r['cplex_profit'] else None;ref=float(r['reference_profit'])
 with (case/'cplex-automatic.log').open() as f:
  trace=[]
  for s in f:
   if s.startswith('TIMED,'):break
   m=re.match(r'Iteration:\s*(\d+)\s+Dual objective\s*=\s*([\d.Ee+-]+)',s.strip())
   if m:trace.append((int(m[1]),float(m[2])))
 assert len(trace)>1
 ga=[(float(v['elapsed_s']),float(v['profit'])) for v in csv.DictReader((case/'improvements.csv').open())]
 scene=[];scenes.append(scene)
 def text(x,y,w,h,t,size=13,c=ink,b=False,align='left'):scene.append(['text',x,y,w,h,t,size,c,b,align])
 def box(x,y,w,h,c):scene.append(['box',x,y,w,h,c])
 def path(points,c,width=1,dash=False,animate=False):scene.append(['path',points,c,width,dash,animate])
 def dot(x,y,c,tip=''):scene.append(['dot',x,y,c,tip])
 box(30,48,900,423,paper)
 text(43,53,850,37,r['case']+'  ·  '+fr(n,0)+' lots',27,ink,True)
 path([(480,103),(480,449)],pale,1)
 for side in range(2):
  left=43+side*454;c=[blue,amber][side]
  text(left,102,420,23,['CPLEX','Algorithme génétique'][side],18,c,True)
  amount=(fr(cp)+' $' if cp else 'Aucun plan retourné') if not side else fr(ga[-1][1])+' $'
  text(left,130,425,32,amount,24,ink,True)
  detail=('Optimum prouvé en '+secs(ct) if cp else 'Limite : 900 s  ·  durée mesurée : '+secs(ct)) if not side else '200 générations terminées en '+secs(gt)
  text(left,166,430,23,detail,14,c)
  data=trace if not side else ga
  label='Objectif dual (M$)' if not side else 'Meilleur bénéfice réalisable (M$)'
  text(left,204,420,19,label,12,muted,True)
  x0=left+58;x1=left+407;y0=348;y1=235
  minv=min(v for t,v in data);maxv=max(v for t,v in data)
  if side:maxv=max(maxv,ref)
  span=maxv-minv;lo=minv-.13*span;hi=maxv+.13*span;end=gt if side else trace[-1][0]
  X=lambda t:x0+(x1-x0)*t/end
  Y=lambda v:y0-(y0-y1)*(v-lo)/(hi-lo)
  for k in range(3):
   yy=y0+(y1-y0)*k/2;v=lo+(hi-lo)*k/2
   path([(x0,yy),(x1,yy)],pale,.6);text(left-2,yy-6,55,15,fr(v/1e6,3 if maxv<1e7 else 2),9.5,muted,False,'right')
  path([(x0,y0),(x1,y0)],muted,.7)
  ticks=([0,end/2,end] if not side else [0,end/2,end])
  for t in ticks:
   xx=X(t);text(xx-37,353,74,17,(fr(t,0) if not side else fr(t,3 if end<1 else 2)),10,muted,False,'center')
  text(left+55,373,352,19,'Itération du solveur' if not side else 'Temps écoulé (s)',12,muted,False,'center')
  if side:
   path([(x0,Y(ref)),(x1,Y(ref))],'8496A0',1,True)
   text(x0+5,Y(ref)-15,335,15,'Optimum CPLEX' if cp else 'Optimum certifié séparément',10,muted,False,'right')
  coords=[]
  for j,(a,v) in enumerate(data):
   if j and side:coords.append((X(a),Y(data[j-1][1])))
   coords.append((X(a),Y(v)))
  if side:coords.append((X(end),Y(ga[-1][1])))
  path(coords,c,1.9,False,True)
  text(x1-176,Y(data[-1][1])-18,168,17,fr(data[-1][1]/1e6,3 if maxv>1e7 else 4)+' M$',11,c,True,'right')
  if side:
   for t,v in ga:dot(X(t),Y(v),c,secs(t)+' · '+fr(v)+' $')
  else:
   for t,v in [trace[0],trace[-1]]:dot(X(t),Y(v),c,fr(t,0)+' · '+fr(v)+' $')
  if side:
   text(left,407,427,20,'Meilleur plan à '+secs(ga[-1][0])+'  ·  écart de '+fr(r['ga_gap_pct'])+' %',14,ink,True)
   text(left,432,427,18,fr(len(ga),0)+' records observés au cours des 200 générations.',12,muted)
  else:
   text(left,407,427,20,'Dernier objectif dual affiché : '+fr(trace[-1][1]/1e6,3)+' M$',14,ink,True)
   text(left,432,427,18,'Le journal suit le calcul de la borne du bénéfice.',12,muted)
 text(43,453,876,19,'Taille '+str(i+1)+' / 10     ·     '+('Clic ou → pour le jeu suivant' if i<9 else 'Clic ou → pour la conclusion'),11,muted)
def svg(scene):
 from html import escape
 ss=['<svg class="paircanvas" viewBox="0 52 960 421" role="img" aria-label="Comparaison CPLEX et algorithme génétique"><style>text{font-family:Calibri,Arial,sans-serif}.trace{stroke-dasharray:1;stroke-dashoffset:0;animation:traceIn .65s ease-out}@keyframes traceIn{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}@media(prefers-reduced-motion:reduce){.trace{animation:none}}</style>']
 for item in scene:
  typ,*a=item
  if typ=='text':
   x,y,w,h,t,sz,c,b,align=a;xx={'left':x,'center':x+w/2,'right':x+w}[align];anc={'left':'start','center':'middle','right':'end'}[align]
   ss.append(f'<text x="{xx:.2f}" y="{y+sz:.2f}" text-anchor="{anc}" fill="#{c}" font-size="{sz}" font-weight="{700 if b else 400}">{escape(t)}</text>')
  if typ=='box':
   x,y,w,h,c=a;ss.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#{c}"/>')
  if typ=='path':
   pts,c,lw,dash,anim=a;d='M'+' L'.join(f'{x:.3f},{y:.3f}' for x,y in pts);att='class="trace" pathLength="1"' if anim else ('stroke-dasharray="4 4"' if dash else '')
   ss.append(f'<path d="{d}" fill="none" stroke="#{c}" stroke-width="{lw}" {att}/>')
  if typ=='dot':
   x,y,c,t=a;ss.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="2.1" fill="#{c}"><title>{escape(t)}</title></circle>')
 ss.append('</svg>');return ''.join(ss)
deck=next(out.glob('Fret aérien*.pptx'));sec=next(out.glob('Variation des données*.html'))
for filename,target in [('team',deck.with_suffix('.html')),('section',sec)]:
 h=target.read_text(encoding='utf8')
 h=re.sub(r'Flèche droite : parcours de .*?dix tailles\.','Un clic par taille, de 1 000 à 512 000 lots. Les deux graphiques avancent ensemble.',h)
 s='<style>#plot .paircanvas{position:absolute;left:0;top:9.63%;width:100%;height:77.96%;background:var(--paper)}.slide.pair-active>h1{visibility:hidden}.slide.pair-active>.eyebrow{position:absolute;left:0;top:3%;margin-top:0!important;font-size:1.35cqw}</style>'
 h=h.replace('</head>',s+'</head>') if '</head>' in h else h.replace('<main id="stage">',s+'<main id="stage">')
 a=h.index('function graph(');b=h.index('function fullscreen()',a)
 js="""const paired=SCENES;
function draw(){
 slides.forEach((s,i)=>s.classList.toggle('active',slide===i));
 read('.progress').style.width=100*(slide+1)/slides.length+'%';
 slides[bench].classList.toggle('pair-active',selected>=0);
 if(slide!==bench)return;
 intro.hidden=selected>=0;plot.hidden=selected<0;
 if(selected>=0)plot.innerHTML=paired[selected];
}
function move(dir){
 if(slide===bench && ((dir>0 && selected<runs.length-1)||(dir<0 && selected>=0))){selected+=dir;draw();return;}
 slide=Math.max(0,Math.min(slides.length-1,slide+dir));
 if(slide===bench)selected=dir>0?-1:runs.length-1;
 draw();
}
"""
 h=h[:a]+js.replace('SCENES',json.dumps([svg(v) for v in scenes],ensure_ascii=False))+h[b:]
 (preview/(filename+'.html')).write_text(h,encoding='utf8')
# Native PowerPoint vectors and text with one on-click group per dataset.
lib=tmp/'libs';site.addsitedir(str(lib));sys.path.extend([str(lib/'win32'),str(lib/'win32/lib'),str(lib/'win32com')]);dll=os.add_dll_directory(str(lib/'pywin32_system32'))
import win32com.client as com
ppt=com.Dispatch('PowerPoint.Application');p=ppt.Presentations.Open(str(deck),True,False,False)
def color(s):r,g,b=bytes.fromhex(s);return r+256*g+65536*b
try:
 s=p.Slides(32)
 for i in range(s.TimeLine.MainSequence.Count,0,-1):
  eff=s.TimeLine.MainSequence(i);shape=eff.Shape;eff.Delete();shape.Delete()
 for shape in s.Shapes:
  if shape.HasTextFrame and 'Au clic, suivre' in shape.TextFrame.TextRange.Text:shape.TextFrame.TextRange.Text='Un clic par jeu de données, de 1 000 à 512 000 lots. Graines : données 20261208, AG 123.'
 for k,scene in enumerate(scenes):
  names=[]
  for typ,*a in scene:
   if typ=='text':
    x,y,w,h,t,sz,c,b,align=a;sh=s.Shapes.AddTextbox(1,x,y,w,h);tf=sh.TextFrame;tf.AutoSize=0;tf.WordWrap=0;tf.MarginLeft=tf.MarginRight=tf.MarginTop=tf.MarginBottom=0;rr=tf.TextRange;rr.Text=t;rr.Font.Name='Calibri';rr.Font.Size=sz;rr.Font.Bold=-1 if b else 0;rr.Font.Color.RGB=color(c);rr.ParagraphFormat.Alignment={'left':1,'center':2,'right':3}[align]
   elif typ in ('box','dot'):
    if typ=='box':x,y,w,h,c=a;sh=s.Shapes.AddShape(1,x,y,w,h)
    else:x,y,c,t=a;sh=s.Shapes.AddShape(9,x-2.1,y-2.1,4.2,4.2)
    sh.Fill.Solid();sh.Fill.ForeColor.RGB=color(c);sh.Line.Visible=0
   else:
    pts,c,lw,dash,anim=a
    if len(pts)==2:sh=s.Shapes.AddLine(*pts[0],*pts[1])
    else:
     fb=s.Shapes.BuildFreeform(0,*pts[0])
     for x,y in pts[1:]:fb.AddNodes(0,0,x,y)
     sh=fb.ConvertToShape();sh.Fill.Visible=0
    sh.Line.ForeColor.RGB=color(c);sh.Line.Weight=lw
    if dash:sh.Line.DashStyle=4
   names.append(sh.Name)
  g=s.Shapes.Range(tuple(names)).Group();g.Name='Comparaison '+runs[k]['case']
  effect=s.TimeLine.MainSequence.AddEffect(g,1,0,1)
 assert s.TimeLine.MainSequence.Count==10
 s.Export(str(preview/'last.png'),'PNG',1440,810)
 p.SaveAs(str(preview/'team.pptx'),24)
finally:p.Close()

