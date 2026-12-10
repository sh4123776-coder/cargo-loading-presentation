import csv,os,sys,tempfile,shutil,subprocess,time,json
from pathlib import Path
import numpy as np
root=Path.cwd().resolve(); out=root/'outputs/balanced-200gen/small-cases';out.mkdir(parents=True,exist_ok=True)
while not (out.parent/'S15/result.json').exists():time.sleep(2)
repo=Path(os.environ['TEMP'])/'cargo-fr-00a33/GA_with_balance'
legacy=root/'local-runs/academic-all-300s'
rows=[]
for group,ids in [('team',range(6)),('github',range(7))]:
 for index in ids:
  k=f'S{index}';case=out/group/k;case.mkdir(parents=True,exist_ok=True)
  src=repo if group=='github' else legacy/(k+'-with-balance')/'ga'
  with tempfile.TemporaryDirectory() as d:
   work=Path(d)
   for file in src.glob('*.py'):shutil.copyfile(file,work/file.name)
   (work/'results').mkdir()
   wrapper="""import main,operators,time,csv
from constraints import is_feasible
best=float('-inf');g=-1;history=[]
init=main.initialize_population
ev=main.evaluate_population
score=operators.fitness
def initialize():
 global start
 start=time.perf_counter()
 return init()
def evaluate(p):
 global g
 g+=1
 return ev(p)
def record(x):
 global best
 v=score(x)
 if v>best and is_feasible(x):
  best=v;history.append((time.perf_counter()-start,v,g))
 return v
main.initialize_population=initialize
main.evaluate_population=evaluate
operators.fitness=record
main.run_genetic_algorithm()
with open('results/improvements.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['elapsed_s','profit','generation']);w.writerows(history)
"""
   (work/'rerun.py').write_text(wrapper)
   with (case/'ga.log').open('w',encoding='utf8') as log:
    subprocess.run([sys.executable,'rerun.py'],cwd=work,env={**os.environ,'GA_DATASET':k,'PYTHONIOENCODING':'utf8'},stdout=log,stderr=subprocess.STDOUT,check=True)
   for f in (work/'results').glob('*'):shutil.copyfile(f,case/f.name)
  result=next(csv.DictReader((case/(k+'_results.csv')).open()))
  hist=case/(k+'_best_profit_history.npy');n=len(np.load(hist)) if hist.exists() else 0
  feasible=result['Feasible']=='True'
  assert n==(200 if feasible else 0),(group,k,n)
  row=dict(series=group,case=k,feasible=feasible,generations=n,ga_profit=result['Best Profit'],ga_wall_s=result['Wall Time'],ga_cpu_s=result['CPU Time'])
  rows.append(row)
  with (out/'comparison.csv').open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=row);w.writeheader();w.writerows(rows)
  print(group,k,n,result['Best Profit'],flush=True)

