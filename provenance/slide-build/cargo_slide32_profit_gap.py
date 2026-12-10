from pathlib import Path
import csv, os, site, sys, re, base64
from zipfile import ZipFile

out=Path('outputs').resolve()
deck=next(out.glob('Fret aérien*.pptx'))
tmp=Path(os.environ['TEMP'])/'cargo-slide32-summary'
tmp.mkdir(exist_ok=True)
with (out/'balanced-200gen/comparison.csv').open() as f:
    records=list(csv.DictReader(f))
assert [r['case'] for r in records]==[f'S{i}' for i in range(6,16)]

def fr(n,d=2):
    return f'{float(n):,.{d}f}'.replace(',',' ').replace('.',',')

headers=['Jeu','Cargaisons','CPLEX (s)','Optimum (M$)','AG (s)','Bénéfice AG (M$)','Écart à l’opt. (%)','CPLEX − AG (s)']
rows=[]
for r in records:
    cp=float(r['cplex_solver_wall_s'])
    ga=float(r['ga_elapsed_s'])
    rows.append([r['case'],fr(r['cargoes'],0),fr(cp,3),fr(float(r['cplex_profit'])/1e6,3) if r['cplex_profit'] else 'Limite, sans plan',fr(ga,3),fr(float(r['ga_profit'])/1e6,3),fr(100*(1-float(r["ga_profit"])/float(r["reference_profit"])),2)+(" *" if not r["cplex_profit"] else ""),fr(cp-ga,3)])
lib=Path(os.environ['TEMP'])/'cargo-merge-preview/libs'
site.addsitedir(str(lib))
sys.path.extend(str(lib/x) for x in ('win32','win32/lib','win32com'))
dll=os.add_dll_directory(str(lib/'pywin32_system32'))
import win32com.client
app=win32com.client.Dispatch('PowerPoint.Application')
pres=app.Presentations.Open(str(deck),True,False,False)
try:
    s=pres.Slides(32)
    assert pres.Slides.Count==35
    for j in range(s.TimeLine.MainSequence.Count,0,-1):
        s.TimeLine.MainSequence(j).Delete()
    for j in range(s.Shapes.Count,0,-1):
        s.Shapes(j).Delete()
    def rgb(h):
        return int.from_bytes(bytes.fromhex(h),'little')
    def label(x,y,w,h,t,size=12,bold=False,fill=None,center=False):
        box=s.Shapes.AddShape(1,x,y,w,h)
        box.Line.Visible=0
        if fill:
            box.Fill.Solid()
            box.Fill.ForeColor.RGB=rgb(fill)
        else:
            box.Fill.Visible=0
        frame=box.TextFrame
        frame.AutoSize=0
        frame.MarginLeft=7
        frame.MarginRight=4
        frame.MarginTop=0
        frame.MarginBottom=0
        frame.VerticalAnchor=3
        frame.WordWrap=0
        text=frame.TextRange
        text.Text=t
        text.Font.Name='Calibri'
        text.Font.Size=size
        text.Font.Bold=-1 if bold else 0
        text.Font.Color.RGB=rgb('18324A')
        text.ParagraphFormat.Alignment=2 if center else 1
        assert text.BoundWidth < w and text.BoundHeight <= h+1,(t,text.BoundWidth,w)
    label(37,23,600,20,'5 · VARIATION DES DONNÉES',11,True)
    label(37,51,870,40,'L’écart de temps se creuse sur les grands jeux',26,True)
    label(897,500,32,21,'32',10,center=True)
    label(37,93,879,26,'Temps écoulés sur les mêmes manifestes équilibrés, avec un minimum de 30 % par lot',14)
    widths=[52,109,102,130,95,140,120,130]
    for i,values in enumerate([headers]+rows):
        x=43
        for j,(value,w) in enumerate(zip(values,widths)):
            label(x,128+i*27,w,26,value,13,i==0 or j in (6,7),'DCEAF0' if i==0 else ('F6E8D4' if i==10 else ('F0F5F6' if i%2==0 else None)),True)
            x+=w
    label(37,437,885,22,'À 256 000 lots, l’AG adapté termine 506 s avant CPLEX. À 512 000 lots, CPLEX atteint sa limite sans plan.',14,True)
    label(37,465,885,21,'AG adapté avec 8 plans et 200 générations. * S15 : écart calculé sur un optimum certifié indépendamment de CPLEX.',11)
    s.Export(str(tmp/'slide32.png'),'PNG',1600,900)
    pres.SaveAs(str(tmp/'team.pptx'),24)
finally:
    pres.Close()

encoded=base64.b64encode((tmp/'slide32.png').read_bytes()).decode()
html_file=deck.with_suffix('.html')
html=html_file.read_text(encoding='utf8')
slides=list(re.finditer(r'<section\b.*?</section>',html,re.S))
assert len(slides)==35 and '8 individus' not in slides[31][0] or 'Réglages du test' in slides[31][0]
target=slides[31]
assert 'Comparaison des dix jeux de données' in target[0]
section='<section class="slide team" aria-label="Comparaison des dix jeux de données"><img alt="Temps écoulés, bénéfices et écarts en pourcentage pour S6 à S15" style="width:100%;height:100%;object-fit:contain;margin:0" src="data:image/png;base64,'+encoded+'"></section>'
html=html[:target.start()]+section+html[target.end():]
html=html.replace("slides[bench].classList.toggle('pair-active',selected>=0);","")
html=html.replace("if(slide!==bench)return;","return;",1)
html=re.sub(r" if\(slide===bench && .*?return;\}\n","",html,count=1)
(tmp/'team.html').write_text(html,encoding='utf8')
with ZipFile(tmp/'team.pptx') as z:
    assert z.testzip() is None

