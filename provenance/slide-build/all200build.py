from pathlib import Path
import csv,json,re,os,sys,html,math
import numpy as np
out=Path('outputs').resolve(); base=out/'balanced-200gen'; tmp=Path(os.environ['TEMP'])/'cargo-merge-preview'; work=tmp/'all200';work.mkdir(exist_ok=True)
def parse(p):
 d=p.read_text(encoding='utf8')
 return {k:np.fromstring(re.search(k+r'\s*=\s*\[([^\]]+)\]',d)[1],sep=',') for k in ('available','volumePerTonne','profit','weightCapacity','volumeCapacity')}
def fr(x,d=0):return f'{float(x):,.{d}f}'.replace(',',' ').replace('.',',')
def limits(a):return [int(a.min()),int(a.max())]
changes=[];prev=parse(Path('genetic-algorithm/opl/S0.dat'));parent='S0'
for i in range(6,16):
 k='S'+str(i);cur=parse(base/k/(k+'.dat'));n=len(cur['available']);n0=len(prev['available']);start=n0 if i>6 else 0
 if start:assert all(np.array_equal(cur[f][:start],prev[f]) for f in ('available','volumePerTonne','profit'))
 weight=cur['weightCapacity'];vol=cur['volumeCapacity'];total=cur['available'].sum()
 assert np.allclose(weight,[10,16,8]*np.array(total/68)) and np.allclose(vol,np.array([6800,8700,5300])*total/68)
 def vals(ds):return [len(ds['available']),float(ds['available'].sum()),*map(float,ds['weightCapacity']),*map(float,ds['volumeCapacity'])]
 changes.append(dict(id=k,parent=parent,fromVals=vals(prev),toVals=vals(cur),added=n-start,kept=start,attrs=[limits(cur[f][start:]) for f in ('available','volumePerTonne','profit')],factor=float(total/68)))
 prev=cur;parent=k
# Direct comparison page
direct=next(out.glob('Comparaison - 10 stress tests.html'))
h=direct.read_text(encoding='utf8').replace('let ix=0, replay=false;','let ix=0, replay=true;')
h=h.replace('const by=id=>','const manifests='+json.dumps(changes,ensure_ascii=False)+';\nconst by=id=>')
h=h.replace('function chart(data,end,ga,ref,hasOpt){','function chart(data,end,ga,ref,hasOpt){\nconst byGen=ga&&replay;const pos=(v,g)=>byGen?g:v;if(byGen)end=200;')
h=h.replace("for(let j=0;j<3;j++){a+=label(X(j*end/2),215,num(j*end/2,ga?(end<1?3:2):0),'middle');}","for(const t of (byGen?[1,50,100,150,200]:[0,end/2,end])){a+=label(X(t),215,num(t,ga&&!byGen?(end<1?3:2):0),'middle');}")
h=h.replace('X(data[0][0])','X(pos(data[0][0],data[0][2]))').replace('for(const [t,v] of data.slice(1))','for(const [t,v,g] of data.slice(1))').replace("ga?' H'+X(t)","ga?' H'+X(pos(t,g))").replace("cx=\"'+X(t)+'","cx=\"'+X(pos(t,g))+'")
h=h.replace('data.length===200?1.7:3.5','data.length===200?0.97:3.5').replace('stroke-width="2.5"','stroke-width="1.25"').replace("ga?'Temps écoulé (s)':'Itération du solveur'","byGen?'Génération (un point par génération)':ga?'Temps écoulé (s)':'Itération du solveur'")
h=h.replace('class="below"','class="below"').replace('<div class="below">','<section id="var"></section><div class="below">')
h=h.replace('</style>','''#var{background:#edf3f5;border-left:4px solid #28698a;padding:10px 15px;margin:0 0 12px}#var h2{font-size:18px}#var p{margin:.25em 0}.vcols{display:grid;grid-template-columns:1.05fr 1fr;gap:20px}.vcols b{font-size:15px}#var summary{cursor:pointer;color:#20516d}#var table{max-width:830px}#var td:first-child,#var th:first-child{text-align:left}</style>''',1)
h=h.replace("by('records').textContent=r.ev.length+' records mesurés, initialisation comprise';","""by('records').textContent=replay?'200 points : un relevé par génération':r.ev.length+' records mesurés, initialisation comprise';
const v=manifests[ix], fmt=(v,d=0)=>num(v,d), range=a=>a.map(x=>fmt(x)).join('–');
const vr=(lab,indices,unit,d)=>'<tr><td>'+lab+'</td>'+[v.fromVals,v.toVals].map(arr=>'<td>'+indices.map(i=>fmt(arr[i],d)).join(' / ')+' '+unit+'</td>').join('')+'</tr>';
by('var').innerHTML='<h2>Ce qui varie dans '+v.id+' par rapport à '+v.parent+'</h2><div class="vcols"><div><p><b>'+(ix?fmt(v.kept)+' lots conservés + '+fmt(v.added)+' nouveaux lots': 'Premier manifeste généré : '+fmt(v.added)+' nouveaux lots')+'</b></p><p>Nouveaux lots : '+range(v.attrs[0])+' t par lot, '+range(v.attrs[1])+' m³/t, '+range(v.attrs[2])+' $/t.</p></div><div><p>Offre totale : '+fmt(v.fromVals[1])+' → <b>'+fmt(v.toVals[1])+' t</b>.</p><p>Poids et volume des soutes : × '+fmt(v.factor,2)+' par rapport à S0. Trois soutes, équilibre et minimum de 30 % dans tous les essais.</p></div></div><details><summary>Capacités avant / milieu / arrière</summary><table><thead><tr><th>Paramètre</th><th>'+v.parent+'</th><th>'+v.id+'</th></tr></thead><tbody>'+vr('Nombre de lots',[0],'',0)+vr('Capacité en poids',[2,3,4],'t',2)+vr('Capacité en volume',[5,6,7],'m³',2)+'</tbody></table></details>';""")
h=h.replace("by('explain').textContent='Un point", "by('explain').textContent=replay?'Chaque point indique le meilleur bénéfice atteint en fin de génération. Les points alignés à la même hauteur marquent les générations sans nouveau record.':'Un point")
h=h.replace("'200 générations en '+sec(end)","(replay?'Répétition chronométrée : 200 générations en ':'Essai initial : 200 générations en ')+sec(end)")
(work/'direct.html').write_text(h,encoding='utf8')
# Build both deck formats from identical geometry and all the generation measurements.
src=(tmp/'paired.py').read_text(encoding='utf8')
prefix=src[:src.index('deck=next(out.glob(')]
prefix=prefix.replace("preview=tmp/'paired'","preview=tmp/'all200'")
at=' scene=[];scenes.append(scene)'
prefix=prefix.replace(at,""" replay=base/'generation-replay'/r['case']
 records=list(csv.DictReader((replay/'generations.csv').open()))
 assert [int(a['generation']) for a in records]==list(range(1,201))
 ga=[(int(a['generation']),float(a['best_so_far_profit'])) for a in records]
 times=[float(a['elapsed_s']) for a in records];ch=changes[i]
"""+at)
prefix=prefix.replace("text(43,53,850,37,r['case']+'  ·  '+fr(n,0)+' lots',27,ink,True)","text(43,53,850,37,r['case']+'  ·  '+fr(n,0)+' lots',27,ink,True)")
prefix=prefix.replace("end=gt if side else trace[-1][0]","end=200 if side else trace[-1][0]").replace("([0,end/2,end] if not side else [0,end/2,end])","([0,end/2,end] if not side else [1,50,100,150,200])").replace("fr(t,3 if end<1 else 2)","fr(t,0)").replace("'Temps écoulé (s)',12","'Génération (200 points)',12")
prefix=prefix.replace("for t,v in ga:dot(X(t),Y(v),c,secs(t)+' · '+fr(v)+' $')","for t,v in ga:dot(X(t),Y(v),c,'Génération '+str(t)+' · '+secs(times[t-1])+' (répétition) · '+fr(v)+' $')")
prefix=prefix.replace('r="2.1"','r="0.76"').replace('path(coords,c,1.9,False,True)','path(coords,c,.65 if side else 1.9,False,True)')
prefix=prefix.replace("'200 générations terminées en '+secs(gt)","'Essai initial : '+secs(gt)+' · écart de '+fr(r['ga_gap_pct'])+' %'")
start=prefix.index("  if side:\n   text(left,407");stop=prefix.index("def svg(scene):",start)
prefix=prefix[:start]+""" text(43,405,890,20,'Par rapport à '+ch['parent']+' : '+(fr(ch['kept'],0)+' lots conservés + ' if i else 'nouveau manifeste de ')+fr(ch['added'],0)+' lots'+(' supplémentaires' if i else '')+' · offre totale : '+fr(ch['fromVals'][1],0)+' → '+fr(ch['toVals'][1],0)+' t',14,ink,True)
 rg=lambda a:'–'.join(fr(v,0) for v in a)
 text(43,429,895,19,'Nouveaux lots : '+rg(ch['attrs'][0])+' t/lot, '+rg(ch['attrs'][1])+' m³/t, '+rg(ch['attrs'][2])+' $/t. Capacités poids et volume × '+fr(ch['factor'],2)+' par rapport à S0.',12,muted)
 text(43,452,895,18,'Minimum 30 % et équilibre imposés. Courbe AG : meilleur bénéfice en fin de génération. Taille '+str(i+1)+' / 10.',11,muted)
"""+prefix[stop:]
exec(prefix,globals())
for nm,file in [('team',next(out.glob('Fret aérien*.html'))),('section',next(out.glob('Variation des données*.html')))]:
 s=file.read_text(encoding='utf8')
 s,count=re.subn(r'const paired=\[.*?\];\s*function draw\(',lambda m:'const paired='+json.dumps([svg(v) for v in scenes],ensure_ascii=False)+';\nfunction draw(',s,flags=re.S);assert count==1
 (work/(nm+'.html')).write_text(s,encoding='utf8')
deck=next(out.glob('Fret aérien*.pptx'))
code=src[src.index('# Native PowerPoint vectors'):].replace('x-2.1,y-2.1,4.2,4.2','x-.76,y-.76,1.52,1.52')
exec(code,globals())

