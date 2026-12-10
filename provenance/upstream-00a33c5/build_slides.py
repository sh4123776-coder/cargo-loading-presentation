from pathlib import Path
import os,re,csv,base64,sys,json,math,subprocess
import numpy as np
import matplotlib.pyplot as plt
from io import BytesIO
tmp=Path(os.environ['TEMP'])/'cargo-fr-00a33'
repo=tmp/'GA_with_balance'
sys.path.insert(0,str(repo))
from datasets import DATASETS
base=Path('outputs/Cargo Loading - Presentation.html').read_text(encoding='utf8')
style=re.search(r'<style>(.*?)</style>',base,re.S)[1]
logo=re.search(r'<img class="logos"[^>]*src="([^"]+)"',base)[1]
# Use the commit's recorded measurements; verify objectives and allocations against new runs.
def published(file):
 raw=subprocess.check_output(['git','-C',str(tmp),'show','HEAD:GA_with_balance/results/'+file]).decode('utf-8-sig')
 return {r['Dataset']:r for r in csv.DictReader(raw.splitlines())}
cp=published('cplex_results.csv');ga=published('all_scenarios_results.csv')
def fr(x,n=2):return f'{float(x):,.{n}f}'.replace(',',' ').replace('.',',')
def money(x):return fr(x)+' $'
def vec(a,unit=''):return ' / '.join(fr(x,0) for x in a)+(' '+unit if unit else '')
def table(cols,rows):
 return '<table><thead><tr>'+''.join('<th>'+x+'</th>' for x in cols)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table>'
def tile(t,v):return '<div class="tile"><strong>'+t+'</strong><small>'+v+'</small></div>'
def tiles(*items):return '<div class="tiles">' + ''.join(items)+'</div>'
def band(t):return '<p class="take">'+t+'</p>'
slides=[]
def add(label,title,body,source=''):slides.append((label,title,body,source))
vals={}
for k,d in DATASETS.items():
 fresh=next(csv.DictReader((repo/'results'/f'{k}_results.csv').open(encoding='utf8')))
 status,_,obj=re.search('TIMED,'+k+',([^,]+),([^,]+),([^\n]+)',(tmp/(k+'-cplex.log')).read_text())[1:4] if False else re.search('TIMED,'+k+',([^,]+),([^,]+),([^\n]+)',(tmp/(k+'-cplex.log')).read_text()).groups()
 assert (status=='3')==(ga[k]['Status']=='Infeasible')==(fresh['Status']=='Infeasible')
 if status=='1':
  optimal=float(obj);profit=float(ga[k]['Best Profit']);assert abs(float(cp[k]['CPLEX Profit'])-optimal)<.0051 and abs(float(fresh['Best Profit'])-profit)<.005
  m=np.load(repo/'results'/f'{k}_best_solution.npy')
  assert abs((m.sum(axis=0)@d['PROFIT'])-profit)<.005 and np.max(np.abs((m.sum(axis=1)/d['balance_weights'])-(m.sum(axis=1)/d['balance_weights'])[0]))<1e-6
  assert (m>=-1e-6).all() and (m.sum(axis=0)<=d['D']+1e-6).all() and (m.sum(axis=0)>=d['D']*d['min_percentage']-1e-6).all() and (m.sum(axis=1)<=d['W']+1e-6).all() and (m@d['VOL']<=d['V']+1e-6).all()
  vals[k]=(optimal,profit,max(0,100*(optimal-profit)/optimal))
 else:vals[k]=None
add('1MR Ideas · Projet 1','Chargement aérien<br><span class="accent">Variation des données</span>',f'<img class="logos" alt="Université de Tunis · ISG Tunis" src="{logo}"><div class="coverline">CPLEX ET ALGORITHME GÉNÉTIQUE</div><div class="author">Sept scénarios · avion équilibré</div>')
d=DATASETS['S0']
add('Point de départ · S0','Une même mission pour les deux méthodes','<div class="twos">'+table(['Cargaison','Offre (t)','m³/t','$/t'],[[f'C{j+1}',*[fr(d[x][j],0) for x in ['D','VOL','PROFIT']]] for j in range(4)])+table(['Soute','Poids (t)','Volume (m³)','Coef. équilibre'],[[n,fr(d['W'][j],0),fr(d['V'][j],0),fr(d['balance_weights'][j],0)] for j,n in enumerate(['Avant','Milieu','Arrière'])])+'</div>'+band('Au moins 30 % de chaque cargaison. Les charges des trois soutes doivent être proportionnelles aux coefficients 10 / 16 / 8.'))
add('Protocole','Un seul paramètre change à la fois',tiles(tile('S1–S2','Réduire le poids ou le volume disponible dans les soutes.'),tile('S3–S4','Changer l’offre de fret ou le volume occupé par tonne.'),tile('S5–S6','Relever le minimum de transport ou modifier la répartition des charges.'))+band('Chaque scénario repart de S0. Les quatre cargaisons, les trois soutes et les profits par tonne sont identiques dans les sept essais.'))
add('Réglages communs','Comment les résultats sont obtenus',tiles(tile('CPLEX','Programme linéaire continu · 12 quantités à choisir · équilibre imposé.'),tile('Algorithme génétique','100 individus · 200 générations · graine 42 · croisement 80 % · mutation 10 %.'),tile('Sélection et contrôle','Tournoi de 3 · 2 élites · tolérance 10⁻⁶ · pénalité 10⁶.'))+band('Un test de faisabilité linéaire précède l’AG. Si le problème est irréalisable, aucune génération ne démarre. Les temps CPU affichés sont ceux publiés dans le dépôt.'))
def results(k):
 r=vals[k];a=ga[k];c=cp[k]
 return table(['Méthode','Résultat','Profit','Temps CPU'],[['CPLEX','Optimal' if r else 'Irréalisable',money(r[0]) if r else '—',fr(c['CPLEX CPU Time'],6)+' s'],['AG équilibré','Réalisable' if r else 'Arrêt au prétest',money(r[1]) if r else '—',fr(a['CPU Time'])+' s' if r else '—']])
add('Référence · S0','Le résultat à comparer',results('S0')+band('Écart initial : 23,24 $ sur 11 900 $, soit 0,195 %. Cette référence sert à interpréter chaque modification.'))
cases=[
 ('S1','La capacité de poids devient insuffisante','Poids maximal des soutes','10 / 16 / 8 t','5 / 8 / 6 t','Il faut embarquer au moins 20,4 t. Les trois soutes ne peuvent porter que 19 t : il manque au moins 1,4 t.'),
 ('S2','Le volume devient insuffisant','Capacité en volume des soutes','6 800 / 8 700 / 5 300 m³','3 000 / 4 000 / 3 000 m³','Les quantités minimales occupent 10 923 m³. L’avion offre 10 000 m³ : il manque au moins 923 m³.'),
 ('S3','Toute l’offre peut être embarquée','Disponibilité de C1 / C2 / C3 / C4','18 / 15 / 23 / 12 t','8 / 6 / 10 / 5 t','L’offre passe de 68 à 29 t. Charger les 29 t rapporte 9 685 $ ; les deux méthodes atteignent ce montant.'),
 ('S4','Chaque tonne occupe plus de place','Volume par tonne de C1 / C2 / C3 / C4','480 / 650 / 580 / 390 m³/t','700 / 850 / 750 / 600 m³/t','Avec les mêmes soutes, le profit optimal descend à 9 601,67 $. L’AG termine à environ 19,21 $ de cet optimum.'),
 ('S5','Une part plus grande doit voyager','Minimum chargé pour chaque cargaison','30 %','45 %','Le minimum total passe de 20,4 à 30,6 t. Il reste au plus 3,4 t de capacité à répartir librement.'),
 ('S6','La règle de répartition change','Coefficients d’équilibre avant / milieu / arrière','10 / 16 / 8','10 / 12 / 6','Les capacités physiques restent 10 / 16 / 8 t. Lorsque l’avant porte 10 t, le milieu doit porter 12 t et l’arrière 6 t : au plus 28 t au total.')]
for k,title,param,before,after,why in cases:
 add(k+' · '+param,title,'<div class="change"><div><small>Référence S0</small><b>'+before+'</b></div><span>→</span><div><small>'+k+'</small><b>'+after+'</b></div></div>'+results(k)+band(why))
# Plot all five archived incumbent histories in their own panels.
fig,axes=plt.subplots(1,5,figsize=(13.5,3.2),layout='constrained',sharey=True)
for ax,(k,r) in zip(axes,[(k,r) for k,r in vals.items() if r]):
 hist=np.load(repo/'results'/f'{k}_best_profit_history.npy'); gap=np.maximum(0,(r[0]-np.maximum.accumulate(hist))/r[0]*100)
 ax.step(np.arange(1,len(hist)+1),gap,color='#285771',where='post',lw=2);ax.set_title(k,fontweight='bold');ax.set_xticks([1,100,200]);ax.set_ylim(bottom=-.1);ax.grid(axis='y',alpha=.25);ax.spines[['top','right']].set_visible(False)
axes[0].set_ylabel('Écart à l’optimum (%)');fig.supxlabel('Génération');buf=BytesIO();fig.savefig(buf,format='png',dpi=145);plt.close(fig)
add('Évolution de la recherche','Quand l’AG se rapproche-t-il de l’optimum ?','<img class="chart" alt="Écart relatif du meilleur profit génétique à l’optimum par génération pour S0, S3, S4, S5 et S6" src="data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()+'">'+band('Une courbe proche de zéro indique un profit proche de l’optimum. S1 et S2 sont écartés avant la première génération.'),'Historique de l’AG équilibré · 200 générations par scénario réalisable.')
rows=[]
for k,r in vals.items():
 a=ga[k];c=cp[k]
 rows.append([k,money(r[0]) if r else 'Irréalisable',money(r[1]) if r else 'AG non lancé',fr(r[2],6)+' %' if r else '—',fr(c['CPLEX CPU Time'],6),fr(a['CPU Time']) if r else '—',fr(a['Wall Time']) if r else '—'])
add('Comparaison finale','Profit, précision et temps de calcul',table(['Cas','Optimum CPLEX','Meilleur AG','Écart relatif','CPU CPLEX (s)','CPU AG (s)','Durée AG (s)'],rows)+band('Écart = (optimum − profit AG) / optimum. S6 : l’écart est inférieur à un centime ; les profits affichés coïncident après arrondi.'),'Mesures publiées dans cplex_results.csv et all_scenarios_results.csv · profits vérifiés localement.')
add('Conclusion','Que montrent les variations ?',tiles(tile('Deux seuils dépassés','S1 et S2 rendent le minimum de transport impossible, par manque de poids disponible ou de volume.'),tile('Cinq cas réalisables','CPLEX certifie les optima. L’AG les approche à 0,21 % près sur ces cinq essais.'),tile('Sur ces petites instances','CPLEX utilise moins de 0,08 s de CPU par cas. L’AG utilise de 9,67 à 12,00 s de CPU sur les cas réalisables.'))+band('Source : elve011/genetic-algorithm · version 00a33c5 · GA_with_balance : données, configuration et résultats.'))
extra='''
.frslide .eyebrow{font-size:1.43cqw}.frslide h1{font-size:4.35cqw}.frbody{margin-top:.2cqw;margin-bottom:4.5%;font-size:1.7cqw;line-height:1.3}.frbody .tiles{min-height:13cqw}.frbody .tile{padding:1.65cqw;gap:.9cqw}.frbody .tile strong{font-size:2.35cqw}.frbody .tile small{font-size:1.55cqw}.twos{display:grid;grid-template-columns:1fr 1fr;gap:2.4cqw}.frbody table{font-size:1.52cqw}.frbody td,.frbody th{padding:.52em .55em}.frbody .take{border-left:.36cqw solid #dc8d1d;background:#f6efdf;padding:.8em 1em;margin:1.15em 0 0;font-size:1.65cqw;line-height:1.35}.change{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:2.5cqw;margin:0 0 1.3cqw}.change>div{background:#eaf3f6;padding:1.12cqw 1.5cqw;border-radius:.9cqw}.change small,.change b{display:block}.change small{font-size:1.25cqw;color:#466275}.change b{font-size:2.24cqw}.change>span{font-size:3cqw;color:#b57318}.chart{display:block;width:100%;height:21cqw;object-fit:contain}.frslide .source{font-size:1cqw}.frslide.cover h1{font-size:6.6cqw}.slide.frslide:not(.cover)>.eyebrow{margin-top:4.3%}
'''
out=Path('outputs/Variation des données - CPLEX et AG.html')
pieces=[]
for i,(label,title,body,source) in enumerate(slides,1):
 cl='cover' if i==1 else ''
 pieces.append(f'<section class="slide frslide {cl}"><div class="eyebrow">{label}</div><h1>{title}</h1>'+ (body if i==1 else '<div class="frbody">'+body+'</div>')+('<div class="source">'+source+'</div>' if source else '')+f'<div class="number">{i:02} / {len(slides):02}</div></section>')
script=re.search(r'<script>(.*?)</script>',base,re.S)[1].replace('Aircraft cargo optimization','Variation des données')
out.write_text('<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Variation des données · 1MR Ideas</title><style>'+style+extra+'</style><main id="stage">'+''.join(pieces)+'</main><div class="progress"></div><button id="full" class="fullscreen" aria-label="Plein écran">⛶</button><script>'+script+'</script></html>',encoding='utf8')
print(len(slides),out)

