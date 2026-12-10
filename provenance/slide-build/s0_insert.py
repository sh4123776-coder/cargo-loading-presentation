from pathlib import Path
import os,sys,site,csv,tempfile,shutil
tmp=Path(os.environ['TEMP'])/'cargo-merge-preview';lib=tmp/'libs'
site.addsitedir(str(lib));sys.path.extend([str(lib/'win32'),str(lib/'win32/lib'),str(lib/'win32com')]);dll=os.add_dll_directory(str(lib/'pywin32_system32'))
import win32com.client as com
from PIL import Image,ImageChops
ppt=com.Dispatch('PowerPoint.Application')
dest=next(Path('outputs').glob('Fret aérien*.pptx')).resolve()
work=tmp/'with-timeline.pptx'
rows=list(csv.DictReader(Path('outputs/S0-timed-replay/improvements.csv').open()))
points=[(float(r['elapsed_wall_s']),float(r['best_so_far_usd'])) for r in rows]
assert len(points)==36
def fr(v,n):return f'{v:,.{n}f}'.replace(',',' ').replace('.',',')
def color(s):
 v=bytes.fromhex(s);return v[0]+256*v[1]+65536*v[2]
navy='18324A';blue='2C6D97';orange='AD600F';gray='486378'; light='EAF2F6'
p=ppt.Presentations.Open(str(dest),True,False,False)
assert p.Slides.Count==32
def txt(x,y,w,h,text,sz,b=False,c=navy,align=1):
 a=s.Shapes.AddTextbox(1,x,y,w,h);t=a.TextFrame;t.AutoSize=0;t.WordWrap=0;t.MarginTop=t.MarginBottom=t.MarginLeft=t.MarginRight=0
 r=t.TextRange;r.Text=text;r.Font.Name='Calibri';r.Font.Size=sz;r.Font.Bold=-1 if b else 0;r.Font.Color.RGB=color(c);r.ParagraphFormat.Alignment=align
 return a
def line(x,y,xx,yy,c,w=1,dash=False):
 a=s.Shapes.AddLine(x,y,xx,yy);a.Line.ForeColor.RGB=color(c);a.Line.Weight=w
 if dash:a.Line.DashStyle=4
def rect(x,y,w,h,c):
 a=s.Shapes.AddShape(1,x,y,w,h);a.Line.Visible=0;a.Fill.Solid();a.Fill.ForeColor.RGB=color(c);return a
try:
 s=p.Slides(26).Duplicate().Item(1)
 for i in range(s.TimeLine.MainSequence.Count,0,-1):s.TimeLine.MainSequence(i).Delete()
 for i in range(s.Shapes.Count,0,-1):
  a=s.Shapes(i)
  if a.Top>=85 and a.Top<498:a.Delete();continue
  if a.HasTextFrame:
   t=a.TextFrame.TextRange
   if '185 fois' in t.Text:t.Text='S0 : à quel moment le bénéfice augmente-t-il ?';t.Font.Size=26
 for a in s.NotesPage.Shapes:
  if a.Type==14 and a.PlaceholderFormat.Type==2:a.TextFrame.TextRange.Text=''
 txt(43,98,410,25,'Évolution du meilleur bénéfice de l’AG',18,True)
 txt(43,125,432,22,'CPLEX : optimum de 11 900 $ en 0,078 s de CPU (essai initial)',12,True,blue)
 txt(43,151,330,18,'Bénéfice ($)',11,False,gray)
 X=lambda v:90+v/7.0794088*350
 Y=lambda v:340-(v-10600)/1400*165
 for k in [10700,11000,11300,11600,11900]:
  yy=Y(k);line(90,yy,440,yy,blue if k==11900 else 'CFDDE5',1.3 if k==11900 else .6,k==11900)
  txt(42,yy-7,43,16,fr(k,0),10,False,gray,3)
 line(90,340,440,340,gray)
 for v in [.0938101,1.3209179,2.6985193,4.5069154,5.5634136,6.9559269]:
  xx=X(v);line(xx,340,xx,344,gray);txt(xx-21,348,42,16,fr(v,3),10,False,gray,2)
 for i,(t,v) in enumerate(points):
  if i:
   t0,v0=points[i-1];line(X(t0),Y(v0),X(t),Y(v0),orange,1.7);line(X(t),Y(v0),X(t),Y(v),orange,1.7)
  a=s.Shapes.AddShape(9,X(t)-1.9,Y(v)-1.9,3.8,3.8);a.Line.Visible=0;a.Fill.ForeColor.RGB=color(orange)
 line(X(points[-1][0]),Y(points[-1][1]),X(7.0794088),Y(points[-1][1]),orange,1.7)
 txt(59,371,400,19,'Temps écoulé depuis le début de l’initialisation (s)',12,False,gray,2)
 txt(480,98,445,25,'Les 36 records, dans l’ordre de lecture ↓',17,True)
 txt(480,124,450,19,'Temps écoulé (s) et bénéfice ($), par colonne',12,False,gray)
 for g in range(3):
  x=480+g*148
  rect(x,151,142,19,navy)
  txt(x+3,152,53,16,'Temps (s)',10.5,True,'FFFFFF',3)
  txt(x+59,152,78,16,'Bénéfice ($)',10.5,True,'FFFFFF',3)
  for j in range(12):
   i=g*12+j;t,v=points[i];yy=171+j*17.7
   if j%2==0:rect(x,yy,142,17.7,'EAF2F6')
   txt(x+1,yy+1,55,16,fr(t,4),11.5,False,navy,3)
   txt(x+58,yy+1,79,16,fr(v,2),11.5,i==35,orange if i==35 else navy,3)
 rect(43,406,876,60,light);rect(43,406,4,60,orange)
 txt(56,411,850,25,'Sur S0, l’AG a utilisé 185 fois plus de temps CPU : 14,44 s contre 0,078 s.',17,True)
 txt(56,439,850,23,'Avec 12 variables, CPLEX résout vite le modèle ; l’AG parcourt 200 générations. Que change la taille du jeu ?',14)
 txt(43,476,869,19,'Courbe : nouvelle exécution de l’AG (7,079 s écoulées). Les 200 meilleurs bénéfices par génération concordent avec ceux de l’essai initial.',10,False,gray)
 p.SaveAs(str(work),24)
 d=tmp/'final33';d.mkdir(exist_ok=True)
 for i in range(1,34):p.Slides(i).Export(str(d/f'{i}.png'),'PNG',1600,900)
 assert p.Slides.Count==33 and p.Slides(32).TimeLine.MainSequence.Count==16
 assert ImageChops.difference(Image.open(d/'26.png').convert('RGB'),Image.open(tmp/'final/26.png').convert('RGB')).getbbox() is None
finally:p.Close()

