from pathlib import Path
import os,csv,json,re,zipfile,base64,html,io,shutil,sys
from PIL import Image
from xml.etree import ElementTree as ET
out=Path('outputs')
tmp=Path(os.environ['TEMP'])/'cargo-merge-preview'
root=out/'balanced-200gen'
runs=list(csv.DictReader((root/'comparison.csv').open()))
assert len(runs)==10 and all(r['generations']=='200' for r in runs)
def f(v,n=2):return f'{float(v):,.{n}f}'.replace(',',' ').replace('.',',')
small={(r['series'],r['case']):r for r in csv.DictReader((root/'small-cases/comparison.csv').open())}
assert len(small)==13
deck=next(out.glob('Fret aérien*.pptx')).resolve()
original=(tmp/'merge.py').read_text(encoding='utf8')
scope=globals()
pre=original[:original.index('try:\n replace(p.Slides(1)')].replace('p=ppt.Presentations.Open(str(source),True,False,False)','p=ppt.Presentations.Open(str(deck),True,False,False)')
exec(pre,scope)
dest=tmp/'fixed200.pptx'
renders=tmp/'fixed200';renders.mkdir(exist_ok=True)
try:
 def gettable(sl):return next(a.Table for a in sl.Shapes if a.HasTable)
 for slnum,group,ids,col in ((29,'team',[0,1,2],6),(30,'team',[3,4,5],4),(31,'github',[1,2,3,4,5,6],4)):
  slide=p.Slides(slnum);tab=gettable(slide)
  for j,k in enumerate(ids,2):
   v=small[group,'S'+str(k)]
   if v['feasible']=='False':continue
   assert int(v['generations'])==200
   tab.Cell(j,col).Shape.TextFrame.TextRange.Text=f(v['ga_profit'])+' $'
   if slnum==30:
    t=tab.Cell(j,5).Shape.TextFrame.TextRange
    t.Text=t.Text.split(' / ')[0]+' / '+f(v['ga_wall_s'])+' s'
  if slnum==30:replace(slide,'Campagne initiale de l’équipe. Temps de calcul publiés pour ces exécutions.','Essais de l’équipe. CPLEX : temps du solveur. AG : temps écoulé mesuré sur 200 générations.')
 s=p.Slides(32)
 for j in range(s.TimeLine.MainSequence.Count,0,-1):s.TimeLine.MainSequence(j).Delete()
 for j in range(s.Shapes.Count,0,-1):
  sh=s.Shapes(j)
  if 91<=sh.Top<498:sh.Delete()
 tx(s,43,477,850,20,'Manifestes identiques aux essais CPLEX ; bénéfices et temps de l’AG mesurés sur 200 générations.',10,False,muted)
 code=original[original.index(' tx(s,43,103,440'):original.index(' # The two original placeholder')]
 code=code.replace('balanced-900s','balanced-200gen').replace('Arrêt après 8 générations sans gain significatif, 200 générations ou 900 s.','L’AG termine après exactement 200 générations, même si le bénéfice plafonne.').replace('Arrêt par stagnation après ','Durée totale : ')
 import textwrap
 exec(textwrap.dedent(code),scope)
 con=p.Slides(33)
 for old,new in [('1,86 s',f(runs[8]['ga_elapsed_s'])+' s'),('4,08 s',f(runs[9]['ga_elapsed_s'])+' s'),('2,30 %',f(runs[8]['ga_gap_pct'])+' %'),('2,31 %',f(runs[9]['ga_gap_pct'])+' %'),('essais équilibrés de 900 s','essais équilibrés : AG 200 générations, CPLEX 900 s')]:
  replace(con,old,new)
 assert s.TimeLine.MainSequence.Count==sum(1+int(runs[i]['improvements']) for i in (0,6,8,9))
 p.SaveAs(str(dest),24)
 for i in [29,30,31,32,33]:p.Slides(i).Export(str(renders/f'{i}.png'),'PNG',1600,900)
finally:p.Close()

data=[]
for r in runs:
 hist=list(csv.DictReader((root/r['case']/'improvements.csv').open()))
 vals=[[float(v['elapsed_s']),float(v['profit']),v['phase'],int(v['generation'])] for v in hist]
 assert vals[-1][1]==float(r['ga_profit']) and len(vals)==int(r['improvements'])
 data.append(dict(n=int(r['cargoes']),cp=float(r['cplex_profit']) if r['cplex_profit'] else None,ct=float(r['cplex_solver_wall_s']),gt=float(r['ga_elapsed_s']),ref=float(r['reference_profit']),gap=float(r['ga_gap_pct']),gen=200,pts=vals))
def updatehtml(h):
 h,n=re.subn(r'const runs=.*?;\s*const slides=',lambda m:'const runs='+json.dumps(data)+';\nconst slides=',h,flags=re.S);assert n==1
 return h.replace('Arrêt au premier seuil atteint : 8 générations sans gain supérieur à 10⁻⁶ $, 200 générations ou 900 s.','L’AG termine après exactement 200 générations, même si le bénéfice plafonne.').replace(' générations · stagnation.',' générations.').replace('1,86 s',f(data[8]['gt'])+' s').replace('4,08 s',f(data[9]['gt'])+' s').replace('2,30 %',f(data[8]['gap'])+' %').replace('2,31 %',f(data[9]['gap'])+' %').replace('exécutions locales balanced-900s','exécutions locales balanced-200gen')
fr=next(out.glob('Variation des données*.html'))
(renders/'section.html').write_text(updatehtml(fr.read_text(encoding='utf8')),encoding='utf8')
h=updatehtml(deck.with_suffix('.html').read_text(encoding='utf8'))
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None
 pres=ET.fromstring(z.read('ppt/presentation.xml'));rel=ET.fromstring(z.read('ppt/_rels/presentation.xml.rels'));paths={a.attrib['Id']:'ppt/'+a.attrib['Target'] for a in rel}
 for i in (29,30,31,33):
  e=list(pres.find('{*}sldIdLst'))[i-1]
  xml=ET.fromstring(z.read(paths[e.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')]))
  title=' '.join(t.text or '' for t in xml.findall('.//{*}t'))[:210]
  buf=io.BytesIO();Image.open(renders/f'{i}.png').convert('RGB').save(buf,format='WEBP',quality=94,method=3)
  section='<section class="slide team" aria-label="Diapositive '+str(i)+'"><img alt="'+html.escape(title,quote=True)+'" src="data:image/webp;base64,'+base64.b64encode(buf.getvalue()).decode()+'"></section>'
  h,n=re.subn(r'<section class="slide team" aria-label="Diapositive '+str(i)+r'">.*?</section>',lambda m:section,h,flags=re.S);assert n==1
(renders/'team.html').write_text(h,encoding='utf8')
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge')
 for file in ['team.html','section.html']:
  page=b.new_page(viewport={'width':1280,'height':720});page.goto((renders/file).as_uri())
  for i in range(31 if file=='team.html' else 5):page.keyboard.press('ArrowRight')
  assert 'exactement 200' in page.locator('#intro').inner_text()
  for i,r in enumerate(data):
   page.locator('[data-case]').nth(i).click()
   for _ in r['pts']:page.keyboard.press('ArrowRight')
   val=page.locator('#plot').inner_text()
   assert '200 générations' in val and 'stagnation' not in val
   page.locator('[data-overview]').click()
  page.close()
 b.close()
for target,stage in ((deck,dest),(deck.with_suffix('.html'),renders/'team.html'),(fr,renders/'section.html')):
 pending=target.with_suffix('.pending'+target.suffix);shutil.copyfile(stage,pending);os.replace(pending,target)
print('Verified and published both team formats and the variation section.')

