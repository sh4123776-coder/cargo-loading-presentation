from pathlib import Path
import re,os,html
from playwright.sync_api import sync_playwright
p=Path(os.environ['TEMP'])/'cargo-html-materials'
dst=Path('outputs/Cargo Loading - Presentation.html')
ref=Path('C:/Users/ts/Downloads/Benchmark_Contamination_Offline (1).html').read_text(encoding='utf8')
logo=re.search(r'<img class="logos" src="([^"]+)"',ref)[1]
css=re.search(r'<style>(.*?)</style>',ref,re.S)[1]
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge')
 q=b.new_page();q.goto(dst.resolve().as_uri())
 rows=q.locator('article').evaluate_all("""es=>es.map(e=>{let h=e.querySelector('h1'),s=e.querySelector('.source'),r=document.createRange();r.setStartAfter(h);r.setEndBefore(s);let d=document.createElement('div');d.append(r.cloneContents());return [h.textContent,d.innerHTML,s.innerHTML]})""")
 b.close()
assert len(rows)==13
titles=['','Three holds. Two limits.','Which cargo should fly?','Twelve loading decisions.','CPLEX certifies $11,900.','What is a tonne of C2 worth?','How the GA builds a plan.','How close does the GA get?','Same rules. Different cargo.','Six datasets, side by side.','The largest gap is 0.45%.','How long did each method take?','What should the airline use?']
labels=['','THE AIRCRAFT','THE MANIFEST','THE LINEAR MODEL','THE OPTIMAL PLAN','SENSITIVITY','THE GENETIC ALGORITHM','THE ORIGINAL FLIGHT','THE EXPERIMENT','THE RESULTS','SOLUTION QUALITY','ELAPSED TIME','CONCLUSION AND REFERENCES']
body=['<section class="slide cover"><div class="eyebrow">1MR Ideas · Project 1</div><h1>Aircraft cargo<br><span class="accent">optimization</span></h1><img class="logos" alt="Université de Tunis · Institut Supérieur de Gestion de Tunis" src="'+logo+'"><div class="coverline">CPLEX AND THE GENETIC ALGORITHM</div><div class="author">Maher Maamouri</div><div class="number">01 / 13</div></section>']
for i in range(1,13):
 h,content,src=rows[i]
 if i==1:content=re.search(r'<svg.*?</svg>',content,re.S)[0]+'<div class="claim">68 tonnes offered. <span class="accent">34 tonnes can fly.</span></div>'
 if i==6:content=content.replace('Loading matrices','Create loading plans').replace('Tournament parents','Select parents by tournament')
 if i==12:content=content.replace('<h3>References</h3>','<h3 class="refhead">References</h3>')
 content=re.sub(r'<details><summary>(.*?)</summary>(.*?)</details>',r'<button class="inspect">\1 ↗</button><template>\2</template>',content,flags=re.S)
 body.append(f'<section class="slide cargo"><div class="eyebrow">{labels[i]}</div><h1>{titles[i]}</h1><div class="visualbody">{content}</div><div class="source">{src}</div><div class="number">{i+1:02} / 13</div></section>')
extra="""
#stage{container-type:size}.slide{padding:0;width:min(100vw,177.77778vh);height:min(100vh,56.25vw);container-type:inline-size}.slide>*:not(.number):not(.source){margin-left:6.6%;margin-right:6.6%}.slide>.eyebrow{margin-top:5.4%;margin-bottom:1.5%;font-size:1.55cqw}.slide h1{font-size:5.15cqw;margin-bottom:2%}.cover h1{font-size:7.4cqw}.cover .coverline{font-size:2.8cqw}.cover .author{font-size:2cqw}.visualbody{flex:1;min-height:0;overflow:auto;margin-bottom:5.5%;font-size:1.8cqw;line-height:1.32}.visualbody svg{width:100%;max-height:26cqw}.claim{font-size:3cqw;font-weight:bold;text-align:center}.pair{display:grid;grid-template-columns:1fr 1fr;gap:2.8cqw;align-items:start}.pair>div{background:var(--blue);border-radius:1.25cqw;padding:1.5cqw}.pair:has(figure)>div{background:transparent;padding:0}.stat{font-size:3.5cqw;color:#aa6611;line-height:1.1}.visualbody p{margin:.55em 0}.visualbody h3{font-size:2cqw;margin:.3em 0 .55em}.mini,figcaption{font-size:1.15cqw;color:#516779}figure{margin:.4em 0;text-align:center}figure img{max-width:100%;max-height:24cqw;object-fit:contain}table{width:100%;border-collapse:collapse;font-size:1.55cqw;font-variant-numeric:tabular-nums}td,th{text-align:right;padding:.47em .55em;border-bottom:1px solid #cedbe2}th{background:#e4edf2}th:first-child,td:first-child{text-align:left}.pair table{font-size:1.35cqw}.band{margin-top:1em;background:#f8eedc;border-left:4px solid var(--orange);padding:.7em;font-size:1.5cqw}.flow{display:flex;gap:1cqw}.flow>div{flex:1;background:var(--blue);padding:1.2cqw;border-radius:1cqw}.flow p{font-size:1.4cqw}.refs{display:flex;gap:1.6cqw;flex-wrap:wrap;font-size:1.25cqw}.refs a,.inspect{color:#265673}.inspect{margin-top:1em;background:transparent;border:0;text-decoration:underline;cursor:pointer;font-size:1.25cqw}.source{font-size:1cqw}.number{font-size:1.5cqw}pre{font-size:1.35cqw;background:var(--blue);padding:1em;white-space:pre-wrap}mark{background:#f8dbaa}.refhead{padding-top:.3em}dialog{color:var(--ink);border:0;border-radius:12px;max-height:85vh;max-width:90vw;padding:22px}dialog table{font-size:15px}dialog::backdrop{background:#18324aaa}dialog button{padding:8px 16px;margin-top:12px}
"""
js="""
const slides=[...document.querySelectorAll('.slide')],dialog=document.querySelector('dialog');let index=0;
function show(n){index=Math.max(0,Math.min(slides.length-1,n));slides.forEach((s,i)=>s.classList.toggle('active',i===index));document.querySelector('.progress').style.width=100*(index+1)/slides.length+'%';document.title='Aircraft cargo optimization · '+(index+1)+' / '+slides.length}
function full(){document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()}
document.querySelector('#full').onclick=full;document.querySelector('#close').onclick=()=>dialog.close();
document.addEventListener('click',e=>{if(e.target.closest('.inspect')){dialog.querySelector('div').replaceChildren(e.target.closest('.inspect').nextElementSibling.content.cloneNode(true));dialog.showModal();return}if(dialog.open||e.target.closest('button,a,dialog')||String(getSelection()))return;show(index+1)});
document.addEventListener('contextmenu',e=>{if(dialog.open||e.target.closest('a'))return;e.preventDefault();show(index-1)});
document.addEventListener('keydown',e=>{if(dialog.open||e.target.closest('a,button')&&e.key==='Enter')return;if(['ArrowRight','ArrowDown','PageDown',' ','Enter'].includes(e.key)){e.preventDefault();show(index+1)}else if(['ArrowLeft','ArrowUp','PageUp','Backspace'].includes(e.key)){e.preventDefault();show(index-1)}else if(e.key==='Home')show(0);else if(e.key==='End')show(slides.length-1);else if(e.key.toLowerCase()==='f')full()});show(0);
"""
out='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Aircraft cargo optimization</title><style>'+css+extra+'</style><main id="stage">'+''.join(body)+'</main><div class="progress"></div><button class="fullscreen" id="full" aria-label="Full screen">⛶</button><dialog><div></div><button id="close">Close</button></dialog><script>'+js+'</script></html>'
temp=dst.with_suffix('.preview.html');temp.write_text(out,encoding='utf8')
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge');q=b.new_page(viewport={'width':1280,'height':720});q.goto(temp.resolve().as_uri());q.evaluate("Promise.all([...document.images].map(x=>x.decode()))")
 for j in range(13):
  assert q.locator('.active .number').inner_text().startswith(f'{j+1:02}')
  if j:print(j+1,q.locator('.active .visualbody').evaluate('e=>e.scrollHeight-e.clientHeight'))
  if j==5:q.locator('.active .inspect').click();assert q.locator('dialog table').count()==2;q.locator('#close').click()
  if j==0:q.mouse.click(260,250)
  else:q.keyboard.press('ArrowRight')
 q.keyboard.press('ArrowLeft');assert q.locator('.active .number').inner_text().startswith('12')
 b.close()
temp.replace(dst)

