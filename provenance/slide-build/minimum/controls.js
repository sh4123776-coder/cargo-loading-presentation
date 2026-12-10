let minimum='30';
const rateColors=['#376d8b','#a75d10','#47815d','#864e86'];
function showMinimum(group,active){
 const controls=by('minimumControls'),panel=by('minOverlay');
 if(!group){controls.innerHTML='<b>Minimum par cargaison : 30 %</b><span>Les quatre minima ont été testés jusqu’à 64 000 lots.</span>';panel.hidden=true;return;}
 const rates=['0','15','30','45'];
 controls.innerHTML='<b>Minimum de chaque cargaison à charger</b>'+rates.map(p=>'<button data-rate="'+p+'" aria-pressed="'+(p===active)+'">'+p+' %</button>').join('');
 panel.hidden=false;
 const X=j=>50+480*j/199,Y=v=>179-142*v/gapMax,G=(r,j)=>100*(1-r.gen[j][1]/r.ref),label=(x,y,s)=>'<text x="'+x+'" y="'+y+'" font-size="12" fill="#496477">'+s+'</text>';
 let a='<svg viewBox="0 0 555 221" role="img" aria-label="Écart à l’optimum propre à chaque minimum, sur 200 générations">'+label(4,16,'Écart à l’optimum CPLEX (%)');
 for(let v=0;v<=gapMax;v++){a+='<path d="M50 '+Y(v)+'H530" stroke="#d9e3e7"/>'+label(32,Y(v)+3,v);}
 for(let v of [1,50,100,150,200])a+=label(X(v-1)-7,198,v);
 a+=label(260,216,'Génération');
 for(const [i,p] of rates.entries()){
  const r=group[p],color=rateColors[i];let d='M'+X(0)+' '+Y(G(r,0));
  for(let j=1;j<200;j++){d+=' H'+X(j)+' V'+Y(G(r,j));}
  a+='<path data-rate-path="'+p+'" d="'+d+'" fill="none" stroke="'+color+'" stroke-width="'+(p===active?2.5:1.4)+'"/>';
  for(let j=0;j<200;j++)a+='<circle cx="'+X(j)+'" cy="'+Y(G(r,j))+'" r=".8" fill="'+color+'"><title>'+p+' % · Génération '+(j+1)+' · écart '+num(G(r,j),3)+' % · '+money(r.gen[j][1])+'</title></circle>';
 }
 a+='</svg>';
 panel.innerHTML='<h2>Quel effet sur les courbes ?</h2><div class="cmp"><div>'+a+'</div><div><table><thead><tr><th>Minimum</th><th>Optimum CPLEX ($)</th><th>Écart G1</th><th>Écart G200</th></tr></thead><tbody>'+rates.map((p,i)=>'<tr><td><span class="sw" style="background:'+rateColors[i]+'"></span>'+p+' %</td><td>'+num(group[p].ref,2)+'</td><td>'+num(G(group[p],0),2)+' %</td><td>'+num(G(group[p],199),2)+' %</td></tr>').join('')+'</tbody></table><p>Chaque courbe utilise l’optimum de son propre scénario. Seule la part obligatoire change entre les quatre essais.</p></div></div>';
}
by('minimumControls').addEventListener('click',e=>{const b=e.target.closest('[data-rate]');if(b){minimum=b.dataset.rate;show();}});

