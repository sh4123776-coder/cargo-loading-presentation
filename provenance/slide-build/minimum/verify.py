from pathlib import Path
import csv,os,shutil,json,zipfile,re
import numpy as np
from playwright.sync_api import sync_playwright
out=Path('outputs').resolve();root=out/'minimum-load-sweep';w=Path(os.environ['TEMP'])/'cargo-merge-preview/minimum'
r=list(csv.DictReader((root/'comparison.csv').open()))
assert len(r)==28
for i in range(7):
 group=r[4*i:4*i+4];assert [a['minimum_pct'] for a in group]==['0','15','30','45']
 assert len({a['cargoes'] for a in group})==1
 for a in group:
  cp_folder=out/'balanced-200gen'/a['case'] if a['minimum_pct']=='30' else out/a['history_dir']
  data=(root/f"minimum-{int(a['minimum_pct']):02}"/a['case']/(a['case']+'.dat')).read_text()
  def get(field):
   return np.fromstring(re.search(r'^'+field+r' = \[([^\]]+)\];',data,re.M)[1],sep=',')
  avail=get('available');unit=get('profit');space=get('volumePerTonne');weight=get('weightCapacity');volume=get('volumeCapacity')
  for fld,name,profit in [(cp_folder,'cplex-automatic-allocation.npy','cplex_optimum'),(out/a['history_dir'],'ga-allocation.npy','ga_gen200')]:
   x=np.load(fld/name);q=x.sum(axis=0);u=x.sum(axis=1)/weight
   assert np.min(x)>-1e-6 and (q+1e-6>=float(a['minimum_pct'])/100*avail).all()
   assert (q<=avail+1e-6).all() and max(u)-min(u)<1e-7 and max(u)<1+1e-7 and (x@space<=volume+.001).all()
   assert np.isclose(q@unit,float(a[profit]),rtol=0,atol=.05)
 assert all(float(a['cplex_optimum'])>=float(b['cplex_optimum']) for a,b in zip(group,group[1:]))
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge');p=b.new_page(viewport={'width':1280,'height':850});errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.goto((w/'direct.html').as_uri())
 for i in range(10):
  p.locator('[data-n]').nth(i).click()
  if i>6:assert p.locator('#minOverlay').is_hidden() and '30 %' in p.locator('#heading').inner_text();continue
  for a in r[4*i:4*i+4]:
   pct=a['minimum_pct'];p.locator(f'[data-rate="{pct}"]').click()
   assert p.locator('#ga circle').count()==200 and p.locator('#minOverlay circle').count()==800
   assert p.locator('#details tr').count()==200 and float(a['cplex_optimum'])>0
   assert 'minimum '+pct+' %' in p.locator('#heading').inner_text()
   displayed=p.locator('#gval').inner_text().replace('\u202f','').replace('\xa0','').replace('$','').replace(',','.').strip()
   assert abs(float(displayed)-float(a['ga_gen200']))<.006
   p.locator('#original').click();assert p.locator('#details tr').count()>0;p.locator('#replay').click()
 p.locator('[data-n]').nth(6).click();p.locator('[data-rate="30"]').click();p.locator('#minOverlay').screenshot(path=str(w/'overlay.png'))
 assert not errors,errors;p.close()
 for name,idx,count in [('team',32,34),('section',6,8)]:
  p=b.new_page();p.goto((w/(name+'.html')).as_uri());assert p.locator('section.slide').count()==count
  p.keyboard.press('End');p.keyboard.press('ArrowLeft');assert p.evaluate('slide')==idx and p.locator('.active img').first.is_visible()
  p.keyboard.press('ArrowLeft');assert p.evaluate('selected')==9
  p.close()
 b.close()
with zipfile.ZipFile(w/'team.pptx') as z:assert z.testzip() is None
with zipfile.ZipFile(w/'evidence.zip') as z:assert len(z.namelist())==57 and z.testzip() is None
for src,dst in [('direct.html',next(out.glob('Comparaison - 10*.html'))),('team.html',next(out.glob('Fret aérien*.html'))),('section.html',next(out.glob('Variation des données*.html'))),('team.pptx',next(out.glob('Fret aérien*.pptx'))),('evidence.zip',root/'Historiques - 28 essais.zip')]:
 temp=dst.with_suffix('.pending'+dst.suffix);shutil.copyfile(w/src,temp);os.replace(temp,dst)
print('Verified and published all 28 comparisons.')

