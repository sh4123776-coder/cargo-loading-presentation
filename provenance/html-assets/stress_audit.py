import re,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
root=Path.cwd()
sys.path.insert(0,str(root/'genetic-algorithm'))
from benchmark_academic import verify_allocation
from benchmark_scaling import make_dataset
bench=root/'outputs/balanced-900s'
for f in sorted(bench.glob('S*/result.json')):
 r=json.loads(f.read_text());case=f.parent
 d=make_dataset(r['cargoes'])
 text=(case/(case.name+'.dat')).read_text()
 for field,key in [('available','available'),('volumePerTonne','volume_per_ton'),('profit','profit'),('weightCapacity','weight_capacity'),('volumeCapacity','volume_capacity')]:
  m=re.search(r'^'+field+r' = \[([^\]]+)\]',text,re.M)
  parsed=np.fromstring(m[1],sep=',')
  assert np.allclose(parsed,d[key],rtol=5e-15,atol=1e-8)
  d[key]=parsed
 for file,val in [('ga-allocation.npy','ga_profit'),('cplex-automatic-allocation.npy','cplex_profit')]:
  if r[val] is not None:
   assert np.isclose(verify_allocation(np.load(case/file),d,balance=True),r[val],rtol=1e-12,atol=.0001)
 for name in ['cplex-result.png','ga-progress.png']:
  with Image.open(case/name) as im:im.verify()
 if r['cplex_status']=='Time limit':
  assert r['cplex_status_code']==11
  if r['reference_method']=='Independently certified optimum':
   assert np.isclose(verify_allocation(np.load(case/'reference-allocation.npy'),d,balance=True),r['reference_profit'])
 print(case.name,'verified')

