from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import csv
from playwright.sync_api import sync_playwright
root=Path('outputs/balanced-900s')
rows=list(csv.DictReader((root/'comparison.csv').open()))
assert (rows[-1]['cplex_status']=='Time limit' or rows[-1]['cargoes']=='512000') and all(r['cplex_status']=='Optimal' for r in rows[:-1])
with ZipFile(root/'Screenshots and graphs.zip','w',compression=ZIP_DEFLATED) as z:
 for r in rows:
  c=r['case']
  for f in ['ga-progress.png','cplex-result.png','improvements.csv']:
   z.write(root/c/f,c+'/'+f)
 z.write(root/'comparison.csv','comparison.csv')
with ZipFile(root/'Screenshots and graphs.zip') as z:
 assert z.testzip() is None and len(z.namelist())==3*len(rows)+1
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge')
 q=b.new_page()
 q.goto((root/'Results.html').resolve().as_uri())
 q.evaluate("Promise.all([...document.images].map(i=>i.decode()))")
 assert q.locator('img').count()==len(rows)*2
 b.close()
print('Packaged and verified',len(rows),'screen captures and',len(rows),'graphs')

