from pathlib import Path
import os, sys, csv, tempfile,shutil
from time import perf_counter
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
base=Path(os.environ['TEMP'])/'cargo-fr-00a33/GA_with_balance'
out=Path('outputs/S0-timed-replay').resolve()
out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as d:
    work=Path(d)
    for file in base.glob('*.py'):shutil.copy(file,work)
    (work/'results').mkdir()
    sys.path.insert(0,d)
    os.environ['GA_DATASET']='S0'
    import main,operators
    from constraints import is_feasible
    records=[]
    best=-np.inf
    original_init=main.initialize_population
    original_eval=main.evaluate_population
    original_score=operators.fitness
    generation=-1
    def init():
        global start
        start=perf_counter()
        return original_init()
    def evaluate(pop):
        global generation, individual
        generation+=1
        individual=0
        return original_eval(pop)
    def score(plan):
        global best, individual
        value=original_score(plan)
        t=perf_counter()-start
        individual+=1
        # All population members in this run passed the model's own feasibility check.
        if not is_feasible(plan):raise ValueError('Unexpected infeasible evaluation')
        improved=value>best
        best=max(value,best)
        records.append((len(records)+1,generation,individual,t,value,best,improved))
        return value
    main.initialize_population=init
    main.evaluate_population=evaluate
    operators.fitness=score
    run=main.run_genetic_algorithm()
h=np.load(base/'results/S0_best_profit_history.npy')
assert np.allclose(h,run['best_history'],atol=1e-7,rtol=0)
assert len(records)==20100
improved=[r for r in records if r[-1]]
for name,rows in [('evaluations',records),('improvements',improved)]:
    with (out/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        writer=csv.writer(f);writer.writerow(['evaluation','generation','individual','elapsed_wall_s','feasible_profit_usd','best_so_far_usd','new_best']);writer.writerows(rows)
t=[r[3] for r in improved];v=[r[5] for r in improved]
end=run['wall_time']
fig,ax=plt.subplots(figsize=(10,5.4),layout='constrained')
fig.patch.set_facecolor('#fffdf8');ax.set_facecolor('#fffdf8')
ax.step(t+[end],v+[v[-1]],where='post',color='#ab5d09',lw=2,label='Meilleur bénéfice réalisable de l’AG')
ax.scatter(t,v,s=15,color='#ab5d09',zorder=3)
ax.axhline(11900,color='#224f70',ls='--',lw=1.6,label='Optimum CPLEX de référence (11 900 $)')
ax.set(xlabel='Temps écoulé depuis le début de l’initialisation (s)',ylabel='Bénéfice ($)',xlim=(0,end*1.025))
ax.set_title('S0 · Évolution du meilleur bénéfice au cours du temps',loc='left',fontweight='bold',fontsize=17,pad=15)
ax.grid(axis='y',alpha=.22);ax.spines[['top','right']].set_visible(False);ax.legend(loc='lower right');ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_:format(v,',.0f').replace(',',' ')))
fig.text(.995,.002,'Nouvelle exécution chronométrée · graine 42 · 100 individus · 200 générations',ha='right',fontsize=8,color='#4f6371')
fig.savefig(out/'profit-par-temps.png',dpi=165)
print('MEASURED',len(improved),improved[0],improved[-1],end,run['best_profit'])

