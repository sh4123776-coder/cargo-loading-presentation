const slides=[...document.querySelectorAll('.slide')];
const bench=slides.findIndex(s=>s.querySelector('#intro'));
const guided=[0,6,8,9];
let slide=0, selected=-1, points=0;
const fmt=(n,d=0)=>n.toLocaleString('fr-FR',{minimumFractionDigits:d,maximumFractionDigits:d});
const money=n=>fmt(n,2)+' $';
const seconds=n=>fmt(n,n<1?4:2)+' s';
const intro=document.querySelector('#intro'),plot=document.querySelector('#plot');
const stressTitle=slides[bench].querySelector('h1');
const read=(s)=>document.querySelector(s);
read('#pick').innerHTML='<div class="sizes" aria-label="Tailles générées">'+runs.map((r,i)=>'<button data-case="'+i+'">'+fmt(r.n)+' lots</button>').join('')+'</div>';
function graph(r) {
  const real=r.pts.slice(0,points),end=r.gt,ref=r.ref;
  const low=(r.pts[0][1]-(ref-r.pts[0][1])*.17)/1e6;
  const high=(ref+(ref-r.pts[0][1])*.22)/1e6;
  const x=t=>100+505*t/end, y=v=>222-(v/1e6-low)*169/(high-low);
  const text=(x,y,v,extra='')=>'<text x="'+x+'" y="'+y+'" '+extra+'>'+v+'</text>';
  let svg='<svg viewBox="0 0 640 287" role="img" aria-label="Meilleur profit réalisable de l’AG en fonction du temps écoulé"><g font-family="Arial" font-size="14" fill="#435e72">'+text(25,20,'Profit (millions de dollars)');
  for(let i=0;i<=3;i++){
    const value=low+(high-low)*i/3,py=y(value*1e6);
    svg+='<path d="M100 '+py+'H605" stroke="#d6e0e4"/>'+text(90,py+4,fmt(value,value<10?3:2),'text-anchor="end"');
  }
  for(let i=0;i<=4;i++)svg+=text(x(end*i/4),248,fmt(end*i/4,end<1?3:2),'text-anchor="middle"');
  const ry=y(ref), col=r.cp?'#234f70':'#677888';
  svg+='<path d="M100 '+ry+'H605" stroke="'+col+'" stroke-width="2.5" stroke-dasharray="8 4"/>'+text(603,ry-7,r.cp?'Optimum certifié par CPLEX':'Optimum certifié séparément','fill="'+col+'" text-anchor="end"');
  if(real.length){
    let path='M'+x(real[0][0])+' '+y(real[0][1]);
    for(const a of real.slice(1))path+=' H'+x(a[0])+' V'+y(a[1]);
    if(real.length===r.pts.length)path+=' H605';
    svg+='<path d="'+path+'" fill="none" stroke="#ad6214" stroke-width="3.5"/>';
    for(const a of real)svg+='<circle cx="'+x(a[0])+'" cy="'+y(a[1])+'" r="4.2" fill="#b26816"><title>'+seconds(a[0])+' · '+money(a[1])+'</title></circle>';
  }
  return svg+text(350,275,'Temps depuis le lancement de l’AG (s)','text-anchor="middle"')+'</g></svg>';
}
function draw(){
  slides.forEach((s,i)=>s.classList.toggle('active',slide===i));
  read('.progress').style.width=100*(slide+1)/slides.length+'%';
  if(slide!==bench)return;
  const r=runs[selected];
  intro.hidden=Boolean(r);plot.hidden=!r;
  stressTitle.textContent=r?fmt(r.n)+' cargaisons : le profit au fil du temps':'Du générateur aux résultats';
  if(!r)return;
  const latest=points?r.pts[points-1]:null,final=points===r.pts.length;
  const phase=latest?(latest[2]==='initialization'?'Population initiale':'Génération '+latest[3]):'';
  const detail=latest?money(latest[1])+' à '+seconds(latest[0]):'Au clic suivant : premier plan réalisable.';
  const compare=latest?fmt(100*(r.ref-latest[1])/r.ref,2)+' %':'—';
  const m=(h,v)=>'<div class="metric"><b>'+h+'</b>'+v+'</div>';
  plot.innerHTML='<div class="plotgrid"><div>'+graph(r)+'</div><aside>'+m('CPLEX',r.cp?money(r.cp)+' en '+seconds(r.ct):'Limite de 900 s atteinte · '+seconds(r.ct)+' mesurées · aucun plan retourné.')+m('Meilleur profit AG',detail)+(latest?m('Écart à l’optimum',compare):'')+(final?m('Arrêt de l’AG',seconds(r.gt)+' · '+r.gen+' générations · stagnation.'):'')+'</aside></div><p class="plot-hint">'+(r.cp?'Le trait bleu indique le profit de référence. L’axe du temps suit uniquement la recherche de l’AG.':'Le trait gris indique un optimum vérifié séparément : un plan équilibré atteint la borne supérieure du profit.')+'</p><div class="plotnav"><button data-overview>Tailles et réglages</button><span>'+points+' / '+r.pts.length+' profits successifs'+(phase?' · '+phase:'')+' · → pour avancer</span></div>';
}
function move(dir){
  if(slide===bench){
    if(dir>0 && selected<0){selected=guided[0];points=0;draw();return}
    if(selected>=0){
      if(dir>0 && points<runs[selected].pts.length){points++;draw();return}
      if(dir<0 && points>0){points--;draw();return}
      const k=guided.indexOf(selected);
      if(dir<0 || k<0 || k<guided.length-1){
        const next=k<0?-1:(guided[k+dir]??-1);
        selected=next;points=dir<0 && next>=0?runs[next].pts.length:0;draw();return;
      }
    }
  }
  const old=slide; slide=Math.max(0,Math.min(slides.length-1,slide+dir));
  if(slide===bench && old!==slide){selected=dir<0?guided.at(-1):-1;points=selected>=0?runs[selected].pts.length:0}
  draw();
}
function fullscreen(){if(document.fullscreenElement)document.exitFullscreen();else document.documentElement.requestFullscreen().catch(()=>{});}
document.addEventListener('click',e=>{
  if(e.target.closest('#full')){fullscreen();return}
  const b=e.target.closest('[data-case]');if(b){selected=Number(b.dataset.case);points=0;draw();return}
  if(e.target.closest('[data-overview]')){selected=-1;points=0;draw();return}
  move(1);
});
document.addEventListener('keydown',e=>{
  if(['ArrowRight','ArrowDown','PageDown',' ','Enter'].includes(e.key)){if(e.key==='Enter' && e.target.closest('button'))return;e.preventDefault();move(1)}
  else if(['ArrowLeft','ArrowUp','PageUp','Backspace'].includes(e.key)){e.preventDefault();move(-1)}
  else if(e.key==='Home'||e.key==='End'){e.preventDefault();slide=e.key==='Home'?0:slides.length-1;draw()}
  else if(e.key.toLowerCase()==='f')fullscreen();
});
draw();
