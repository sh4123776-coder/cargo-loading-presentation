import csv, os, sys, json, shutil, tempfile, subprocess, io
from contextlib import redirect_stdout
from pathlib import Path
from time import perf_counter, process_time
root=Path.cwd()
repo=root/"genetic-algorithm"
if len(sys.argv)==1:
    from datetime import datetime
    out=root/"outputs"/"ga-timing-reruns"/datetime.now().strftime("%Y%m%d-%H%M%S")
    out.mkdir(parents=True)
    rows=[]
    for rep in (1,2,3):
        for name in ("baseline-4","stress-4","stress-1000"):
            run=out/f"{rep}-{name}"
            run.mkdir()
            subprocess.run([sys.executable,__file__,name,str(rep),str(run)],check=True)
            rows.append(json.loads((run/"timing.json").read_text()))
            print(rows[-1],flush=True)
    with (out/"results.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print(out)
    sys.exit()
name,rep,run=sys.argv[1:];run=Path(run)
import numpy as np
n=int(name.split("-")[1])
if name=="baseline-4":
    temp=tempfile.TemporaryDirectory(); src=Path(temp.name)
    for p in (repo/"GA_with_balance").glob("*.py"): shutil.copyfile(p,src/p.name)
    cfg=src/"config.py";s=cfg.read_text(encoding="utf-8");assert 'SELECTED_DATASET = "S5"' in s
    cfg.write_text(s.replace('SELECTED_DATASET = "S5"','SELECTED_DATASET = "S0"'),encoding="utf-8")
    sys.path.insert(0,str(src));import main,operators
    main.RESULTS_DIR=str(run)
    library_lp=operators.linprog;lp_calls=0
    def count_calls(*args,**kwargs):
        global lp_calls
        lp_calls+=1
        return library_lp(*args,**kwargs)
    operators.linprog=count_calls
    with (run/"ga.log").open("w",encoding="utf-8") as f,redirect_stdout(f):
        t,c=perf_counter(),process_time()
        r=main.run_genetic_algorithm()
        wall,cpu=perf_counter()-t,process_time()-c
    generations=len(r["best_history"]);profit=r["best_profit"]; population=main.POPULATION_SIZE
    assert main.is_feasible(r["best_solution"]) and abs(profit-11876.757013882489)<1e-5
    internal=r["wall_time"];seed=42
else:
    sys.path.insert(0,str(repo))
    import stress_balanced as stress
    data=stress.make_dataset(n)
    assert data["min_percentage"]==0.3
    source=repo/"opl"/"S0.dat" if n==4 else root/"outputs"/"balanced-200gen"/"S6"/"S6.dat"
    key=source.stem
    stress.write_dat(run/"manifest.dat",key,data)
    assert (run/"manifest.dat").read_text()==source.read_text()
    t,c=perf_counter(),process_time()
    r=stress.balanced_ga(run,data)
    wall,cpu=perf_counter()-t,process_time()-c
    profit=stress.verify_allocation(np.load(run/"ga-allocation.npy"),data,balance=True)
    assert abs(profit-r["ga_profit"])<1e-6
    generations=r["generations"];population=stress.POPULATION;lp_calls=0;internal=r["ga_elapsed_s"];seed=stress.GA_SEED
assert generations==200
row=dict(run=rep,implementation=name.split("-")[0],cargoes=n,population=population,seed=seed,generations=generations,elapsed_s=wall,cpu_s=cpu,internal_search_elapsed_s=internal,lp_calls=lp_calls,profit=profit)
(run/"timing.json").write_text(json.dumps(row,indent=2))
