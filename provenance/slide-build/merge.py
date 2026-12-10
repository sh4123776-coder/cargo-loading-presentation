from pathlib import Path
import os,sys,site,csv,re,base64,html,zipfile
from xml.etree import ElementTree as ET
tmp=Path(os.environ['TEMP'])/'cargo-merge-preview'
lib=tmp/'libs'
site.addsitedir(str(lib));sys.path.extend([str(lib/'win32'),str(lib/'win32/lib'),str(lib/'win32com')]);dll=os.add_dll_directory(str(lib/'pywin32_system32'))
import win32com.client as com
ppt=com.Dispatch('PowerPoint.Application')
source=Path.home()/'Downloads/Optimisation fret aerien - CPLEX et AG.pptx'
dest=Path('outputs/Fret aérien - Présentation équipe.pptx').resolve()
p=ppt.Presentations.Open(str(source),True,False,False)
def color(s):
 v=bytes.fromhex(s);return v[0]+v[1]*256+v[2]*65536
navy='18324A'; orange='B4650A'; blue='2C6D97';muted='49657C';paper='FFFCF7'
def find(sl, needle):
 for shp in sl.Shapes:
  if shp.HasTextFrame and needle in shp.TextFrame.TextRange.Text:return shp
 raise ValueError(needle)
def replace(sl,old,new):
 sh=find(sl,old);sh.TextFrame.TextRange.Replace(old,new)
def tx(s,x,y,w,h,val,size=17,bold=False,col=navy,bg=None):
 sh=s.Shapes.AddTextbox(1,x,y,w,h);tf=sh.TextFrame;tf.AutoSize=0;tf.WordWrap=-1
 tf.MarginLeft=tf.MarginRight=1;tf.MarginTop=tf.MarginBottom=0
 tr=tf.TextRange;tr.Text=val;tr.Font.Name='Calibri';tr.Font.Size=size;tr.Font.Bold=-1 if bold else 0;tr.Font.Color.RGB=color(col)
 if bg:sh.Fill.Solid();sh.Fill.ForeColor.RGB=color(bg)
 return sh
def rect(s,x,y,w,h,fill):
 a=s.Shapes.AddShape(1,x,y,w,h);a.Line.Visible=0;a.Fill.Solid();a.Fill.ForeColor.RGB=color(fill);return a
def line(s,x,y,x2,y2,c,weight=1,dash=False):
 a=s.Shapes.AddLine(x,y,x2,y2);a.Line.ForeColor.RGB=color(c);a.Line.Weight=weight
 if dash:a.Line.DashStyle=4
 return a
def table(s,x,y,widths,rows,rh=30,fs=14):
 tb=s.Shapes.AddTable(len(rows),len(widths),x,y,sum(widths),len(rows)*rh).Table
 for j,w in enumerate(widths,1):tb.Columns(j).Width=w
 for i,row in enumerate(rows,1):
  for j,value in enumerate(row,1):
   cell=tb.Cell(i,j);sh=cell.Shape;sh.Fill.ForeColor.RGB=color(navy if i==1 else ('FFFFFF' if i%2==0 else 'EDF3F6'))
   t=sh.TextFrame;t.MarginTop=t.MarginBottom=2;t.MarginLeft=t.MarginRight=6;t.VerticalAnchor=3
   r=t.TextRange;r.Text=value;r.Font.Name='Calibri';r.Font.Size=fs;r.Font.Bold=(-1 if i==1 or j==1 else 0);r.Font.Color.RGB=color('FFFFFF' if i==1 else navy)
  tb.Rows(i).Height=rh
 return tb
def callout(s,y,head,body):
 rect(s,43,y,876,60,'EDF3F6');rect(s,43,y,4,60,orange)
 tx(s,56,y+5,846,22,head,17,True);tx(s,56,y+29,848,29,body,15)
def content_slide(title,source,idx):
 sl=p.Slides(28).Duplicate().Item(1);sl.MoveTo(idx)
 for j in range(sl.Shapes.Count,0,-1):
  sh=sl.Shapes(j)
  if sh.Top>=90 and sh.Top<498:sh.Delete()
 for j in range(sl.TimeLine.MainSequence.Count,0,-1):sl.TimeLine.MainSequence(j).Delete()
 h=find(sl,'six scénarios');h.TextFrame.TextRange.Text=title;h.Width=855;h.TextFrame.TextRange.Font.Size=26
 find(sl,'JEUX PERTURBÉS').TextFrame.TextRange.Text='5 · VARIATION DES DONNÉES'
 tx(sl,43,477,850,20,source,10,False,muted)
 return sl
def f(n,d=2):return f'{float(n):,.{d}f}'.replace(',',' ').replace('.',',')
def stamp(s,ls):
 g=s.Shapes.Range(tuple(z.Name for z in ls)).Group() if len(ls)>1 else ls[0]
 s.TimeLine.MainSequence.AddEffect(g,1,0,1)
def metric(s,x,y,w,title,value):
 return [tx(s,x,y,w,21,title,15,True),tx(s,x,y+22,w,42,value,16)]
try:
 replace(p.Slides(1),'[Prénom Nom] · [Prénom Nom] — Décembre 2026','1MR Ideas · Décembre 2026')
 replace(p.Slides(2),'Six scénarios, CPLEX puis AG','Manifestes, capacités et test de taille')
 replace(p.Slides(27),'Nombre de lots et capacités modifiés : la robustesse des deux méthodes','Du minimum de 30 % au test de 512 000 lots')
 # Insert immediately before the existing conclusion, working from a clean copy of slide 28.
 a=content_slide('À neuf lots, le minimum dépasse la capacité','Manifestes de l’équipe et essai complémentaire à neuf lots. Équilibrage actif.',30)
 tx(a,43,95,874,48,'Sur S0, les soutes sont pleines en poids. En gardant cet avion, chaque lot supplémentaire réserve 30 % de son poids avant tout choix de chargement.',17)
 table(a,43,153,[105,155,145,158,149,166],[['Lots','Offre totale','Minimum à 30 %','Poids disponible','CPLEX','AG de l’équipe'],['4','68 t','20,4 t','34 t','11 900 $','11 876,76 $'],['6','92 t','27,6 t','34 t','11 971 $','11 971 $'],['8','112 t','33,6 t','34 t','11 686,50 $','11 686,50 $'],['9','130 t','39 t','34 t','Irréalisable','Non exécuté']],36)
 callout(a,365,'Que change le neuvième lot ?','Il reprend les 18 t de C1. Ses 5,4 t obligatoires dépassent les 0,4 t encore libres après les minima.')
 b=content_slide('Comment le bénéfice réagit-il à la capacité ?', 'Campagne initiale de l’équipe. Temps de calcul publiés pour ces exécutions.',31)
 tx(b,43,95,874,51,'Les essais suivants reprennent les quatre lots de référence, puis le manifeste à six lots. Les limites en poids et en volume changent ensemble.',17)
 table(b,43,150,[303,135,145,135,160],[['Configuration','Lots','Optimum CPLEX','Meilleur AG','Temps CPLEX / AG'],['Capacités des soutes +20 %','4','14 280 $','14 216,37 $','0,001 / 6,35 s'],['Capacités des soutes −20 %','4','9 409 $','9 407,52 $','0,002 / 6,50 s'],['Poids 11 / 17 / 9 t¹','6','13 123 $','13 119,67 $','0,001 / 7,17 s']],43)
 callout(b,359,'Un agrandissement de 20 % rapporte 2 380 $ de plus que S0','Les 6,8 t supplémentaires sont chargées en C3 à 350 $/t. ¹ Volumes du cas à six lots : 7 500 / 9 500 / 6 000 m³.')
 c=content_slide('Six variations isolent l’effet de chaque paramètre','Scénarios du dépôt GA_with_balance. Chaque essai repart des quatre lots de S0. Bénéfices arrondis au centime.',32)
 table(c,43,107,[138,364,181,195],[['Cas du dépôt','Nouvelle valeur','CPLEX','AG'],['S1 · poids','5 / 8 / 6 t : 19 t pour 20,4 t exigées','Irréalisable','Arrêt au prétest'],['S2 · volume','3 000 / 4 000 / 3 000 m³ : 923 m³ manquent','Irréalisable','Arrêt au prétest'],['S3 · offre','8 / 6 / 10 / 5 t disponibles','9 685,00 $','9 685,00 $'],['S4 · volume / t','700 / 850 / 750 / 600 m³/t','9 601,67 $','9 582,46 $'],['S5 · minimum','45 % de chaque lot','11 529,50 $','11 529,44 $'],['S6 · équilibre','Rapport des charges : 10 / 12 / 6','9 713,00 $','9 713,00 $']],35,14)
 callout(c,368,'De 30 % à 45 % obligatoires : le bénéfice maximal baisse de 370,50 $','Les minima occupent désormais 30,6 des 34 tonnes. L’AG du dépôt utilise 100 individus et 200 générations.')
 s=content_slide('De 1 000 à 512 000 lots équilibrés','Générateur et journal des améliorations : benchmark_scaling.py, stress_balanced.py et campagne balanced-900s.',33)
 tx(s,43,103,440,31,'Les manifestes générés en Python',21,True)
 gen=Path('genetic-algorithm/benchmark_scaling.py').read_text()
 code='\r'.join(l.strip() for l in gen.splitlines() if any(l.strip().startswith(z) for z in ['sample = np.random.default_rng','available = np.floor','volume = np.floor','profit = np.round','scale = available.sum()']))
 sh=tx(s,43,147,505,103,code,10,False,navy,'EDF3F6');sh.TextFrame.TextRange.Font.Name='Consolas'
 tx(s,43,263,500,101,'Chaque manifeste conserve les lots précédents. Les capacités des soutes augmentent avec l’offre. Le minimum de 30 % et l’équilibre sont imposés partout.',17)
 tx(s,570,103,350,31,'Réglages de la campagne',20,True)
 tx(s,570,146,350,197,'CPLEX automatique · limite de 900 s\r\rAG adapté : 8 individus, tournoi de 3, 1 élite, croisement 80 %, mutation 20 %.\r\rArrêt après 8 générations sans gain significatif, 200 générations ou 900 s.',15)
 tx(s,43,366,874,68,'Tailles testées (milliers de lots)\r1   /   2   /   4   /   8   /   16   /   32   /   64   /   128   /   256   /   512',20,True)
 tx(s,43,435,875,27,'Au clic, suivre les profits enregistrés sur quatre tailles. Graines : données 20261208, AG 123.',13,False,muted)
 root=Path('outputs/balanced-900s');runs=list(csv.DictReader((root/'comparison.csv').open()))
 for ri in (0,6,8,9):
  r=runs[ri]; pts=[(float(k['elapsed_s']),float(k['profit'])) for k in csv.DictReader((root/r['case']/'improvements.csv').open())]
  ref=float(r['reference_profit']);end=float(r['ga_elapsed_s']);cp=r['cplex_profit']
  lo=pts[0][1]-(ref-pts[0][1])*.19;hi=ref+(ref-pts[0][1])*.2
  X=lambda v:100+465*v/end
  Y=lambda v:354-(v-lo)*187/(hi-lo)
  items=[rect(s,38,94,885,375,paper),tx(s,43,101,840,39,f(r['cargoes'],0)+' lots · bénéfice au cours de la recherche',23,True),tx(s,43,143,485,24,'Meilleur bénéfice (millions de dollars)',13)]
  for j in range(4):
   v=lo+(hi-lo)*j/3
   items.extend([line(s,100,Y(v),565,Y(v),'D9E2E6'),tx(s,44,Y(v)-7,55,18,f(v/1e6,2),11)])
  for j in range(5):items.append(tx(s,X(end*j/4)-17,360,58,18,f(end*j/4,3 if end<1 else 2),11))
  items.extend([tx(s,182,384,355,22,'Temps depuis le lancement de l’AG (s)',13),line(s,100,Y(ref),565,Y(ref),blue if cp else muted,2,True),tx(s,200,Y(ref)-21,365,20,'Optimum CPLEX' if cp else 'Optimum certifié séparément',13,True,blue if cp else muted)])
  items+=metric(s,600,146,307,'CPLEX',f(cp)+' $ en '+f(r['cplex_solver_wall_s'])+' s' if cp else 'Limite de 900 s atteinte ; aucun plan retourné.')
  items.append(tx(s,43,421,872,38,'Le trait horizontal situe la référence finale. Chaque point orange est un nouveau meilleur plan réalisable.' if cp else 'Le plan équilibré de référence atteint une borne supérieure calculée indépendamment de ce passage CPLEX.',14,False,muted));stamp(s,items)
  for j,(t,v) in enumerate(pts):
   items=[]
   if j:
    prevT,prevV=pts[j-1];items.extend([line(s,X(prevT),Y(prevV),X(t),Y(prevV),orange,2),line(s,X(t),Y(prevV),X(t),Y(v),orange,2)])
   if j==len(pts)-1:items.append(line(s,X(t),Y(v),X(end),Y(v),orange,2))
   point=s.Shapes.AddShape(9,X(t)-2.8,Y(v)-2.8,5.6,5.6);point.Fill.ForeColor.RGB=color(orange);point.Line.Visible=0;items+=[point,rect(s,594,218,327,182,paper)]
   items+=metric(s,600,223,310,'Meilleur bénéfice AG',f(v)+' $ à '+f(t,4)+' s')
   items+=metric(s,600,288,310,'Écart à l’optimum',f((ref-v)/ref*100)+' %')
   if j==len(pts)-1:items.append(tx(s,600,348,310,56,'Arrêt par stagnation après '+f(end,4)+' s ('+r['generations']+' générations).',15,True))
   stamp(s,items)
 # The two original placeholder slides are now superseded.
 p.Slides(29).Delete();p.Slides(28).Delete()
 con=p.Slides(p.Slides.Count)
 subs=[('Pour ce programme linéaire, CPLEX ; l’AG, quand le problème se complique','Quel plan choisir quand le temps compte ?'),('6 / 6','11 900 $'),('scénarios à l’optimum par CPLEX','optimum sur les quatre lots'),('En quelques millisecondes, avec coûts réduits, prix d’ombre et intervalles de sensibilité.','CPLEX : 0,078 s de CPU. L’AG atteint 11 876,76 $ en 14,44 s de CPU.'),('≤ 0,45 %','1,86 s'),('d’écart pour l’AG','pour l’AG à 256 000 lots'),('Plans toujours faisables et équilibrés, mais en 6 à 15 s et sans preuve d’optimalité.','Son bénéfice est à 2,30 % de l’optimum que CPLEX certifie en 535,44 s.'),('30 $','4,08 s'),('par tonne de C2 perdue','pour l’AG à 512 000 lots'),('La sensibilité CPLEX chiffre directement l’impact d’un changement de disponibilité.','Écart de 2,31 % à un optimum certifié séparément. CPLEX atteint sa limite sans plan.'),('L’AG prend tout son intérêt avec des lots indivisibles, des contraintes non linéaires ou des instances de grande taille.','CPLEX certifie le bénéfice et éclaire les décisions de capacité. L’AG adapté fournit vite un plan si cet écart est acceptable.')]
 for old,new in subs:replace(con,old,new)
 tx(con,43,469,490,38,'Références : résultats de l’équipe, dépôt elve011/genetic-algorithm et essais équilibrés de 900 s.',11,False,'D8E5EE')
 assert p.Slides.Count==32
 p.SaveAs(str(dest),24)
 imageDir=tmp/'final';imageDir.mkdir(exist_ok=True)
 for i in range(1,33):p.Slides(i).Export(str(imageDir/f'{i}.png'),'PNG',1600,900)
 print('Saved',p.Slides.Count,'slides and',p.Slides(31).TimeLine.MainSequence.Count,'benchmark reveals.')
finally:p.Close()

