import re, os, csv, site, sys
from pathlib import Path
from collections import defaultdict
from playwright.sync_api import sync_playwright

out = Path('outputs').resolve()
folder = out / 'ga-population-sweep'
rows = defaultdict(list)
with (folder / 'comparison.csv').open() as f:
    for row in csv.DictReader(f):
        rows[row['cargoes']].append(row)

def fr(value, digits=2):
    return f'{float(value):,.{digits}f}'.replace(',', ' ').replace('.', ',')

titles = ''.join(f'<th scope="col" colspan="2">{plans} plans</th>' for plans in (8,16,32))
metrics = '<th>Temps (s)</th><th>Écart (%)</th>' * 3
body = ''.join(f'<tr><th scope="row">{fr(n,0)}</th>' + ''.join(
    f'<td>{fr(r["elapsed_s"])}</td><td>{fr(r["gap_pct"],3)}</td>' for r in group) + '</tr>'
    for n, group in rows.items())
base, _, wide = rows['64000']
ratio = float(wide['elapsed_s']) / float(base['elapsed_s'])
gain = float(base['gap_pct']) - float(wide['gap_pct'])
if abs(gain) < 0.0005:
    takeaway = f'À 64 000 lots, 32 plans multiplient le temps par {fr(ratio,1)}. L’écart médian reste à {fr(base["gap_pct"],3)} %.'
else:
    verb = 'réduisant' if gain > 0 else 'augmentant'
    takeaway = f'À 64 000 lots, 32 plans multiplient le temps par {fr(ratio,1)} en {verb} l’écart de {fr(abs(gain),3)} point.'

def section(page,total):
    return f"""<section class="slide population-study" aria-label="Effet de la taille de la population">
<div class="eyebrow">5 · Variation des données</div>
<h2>Quel gain avec 8, 16 ou 32 plans ?</h2>
<p class="pop-intro">Avec 8 plans par génération, l’AG adapté limite le nombre de plans évalués sur les grands jeux.</p>
<table><thead><tr><th rowspan="2" scope="col">Cargaisons</th>{titles}</tr><tr>{metrics}</tr></thead><tbody>{body}</tbody></table>
<p class="pop-point">{takeaway}</p>
<p class="pop-note">Médianes de 3 exécutions par réglage. Temps écoulé et écart à l’optimum CPLEX.<br>200 générations, 30 % minimum par lot et équilibrage actif pour chaque essai.</p>
<div class="number">{page:02} / {total:02}</div>
</section>"""

style = """
.population-study{{padding:4.7% 5.7% 3.6%;font-family:Arial,sans-serif}}
.population-study .eyebrow{{margin:0 0 1%;font-size:1.15vw}}
.population-study h2{{font-size:3.15vw;margin:0;letter-spacing:-.03em;line-height:1.12}}
.population-study .pop-intro{{font-size:1.65vw;margin:1.4% 0 2.8%}}
.slide.population-study table{{border-collapse:collapse;width:100%;font-size:1.65vw;table-layout:fixed;text-align:center;margin:0 6.6% !important;width:86.8% !important;min-width:0}}
.population-study th,.population-study td{{text-align:center;padding:.65em .2em;border:0;border-bottom:1px solid #d4dfe4}}
.population-study thead{{background:#eaf3f6}}
.population-study thead tr:nth-child(2){{font-size:1.2vw;color:#395770}}
.population-study .pop-point{{font-weight:bold;font-size:1.65vw;margin:2.9% 0 1%}}
.population-study .pop-note{{font-size:1.08vw;color:#496579;line-height:1.35;margin:0}}
""".replace('{{','{').replace('}}','}')
team = next(out.glob('Fret*.html'))
solo = next(out.glob('Variation*.html'))
for file, page, total in [(team,34,35),(solo,8,9)]:
    html = file.read_text(encoding='utf8')
    assert 'class="slide population-study"' not in html
    final = list(re.finditer(r'<section\b',html))[-1].start()
    html = html[:final]+section(page,total)+html[final:]
    if file==team:
        html = html.replace('aria-label="Conclusion et références"><img','aria-label="Conclusion et références"><span style="position:absolute;z-index:1;right:4.65%;bottom:4.65%;background:#fcfbf6;color:#577087;padding:0 .25%;font-size:1vw">35</span><img',1)
    html = html.replace('</style>',style+'</style>',1)
    html = re.sub(r'(class="number"[^>]*>)(\d+) / '+f'{total-1:02}'+r'(<)',lambda m:m[1]+f'{(total if int(m[2])==total-1 else int(m[2])):02} / {total:02}'+m[3],html)
    with_reason = 'AG équilibré adapté · 8 individus · tournoi de 3 · 1 élite · croisement 80 % · mutation 20 %.'
    html = html.replace(with_reason,'AG adapté : 8 plans par génération pour limiter le temps de calcul aux grandes tailles. Tournoi de 3, 1 élite, croisement 80 %, mutation 20 %.')
    temp = folder / ('section.html' if file==solo else 'team.html')
    temp.write_text(html,encoding='utf8')
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge')
        tab = browser.new_page(viewport={'width':1600,'height':900})
        tab.goto(temp.as_uri())
        tab.keyboard.press('End')
        tab.keyboard.press('ArrowLeft')
        slide = tab.locator('.slide.active')
        assert slide.locator('tbody tr').count()==3
        assert tab.locator('.slide').count()==total
        if file==team:
            tab.add_style_tag(content='#full,.progress{visibility:hidden}.slide.active{animation:none}')
            slide.screenshot(path=str(folder/'population-slide.png'))
        browser.close()

lib = Path(os.environ['TEMP']) / 'cargo-merge-preview/libs'
site.addsitedir(str(lib))
sys.path.extend(str(lib / p) for p in ('win32','win32/lib','win32com'))
dll = os.add_dll_directory(str(lib/'pywin32_system32'))
import win32com.client as com
deck=team.with_suffix('.pptx')
powerpoint=com.Dispatch('PowerPoint.Application')
presentation=powerpoint.Presentations.Open(str(deck),True,False,False)
try:
    slide=presentation.Slides.Add(34,12)
    slide.Shapes.AddPicture(str(folder/'population-slide.png'),False,True,0,0,
                            presentation.PageSetup.SlideWidth,presentation.PageSetup.SlideHeight)
    for shape in presentation.Slides(35).Shapes:
        if shape.HasTextFrame and shape.TextFrame.TextRange.Text.strip() == '34':
            shape.TextFrame.TextRange.Text = '35'
    for shape in presentation.Slides(32).Shapes:
        if shape.HasTextFrame:
            text = shape.TextFrame.TextRange
            if 'AG adapté : 8 individus' in text.Text:
                target = text.Find('AG adapté : 8 individus')
                if target is not None:
                    target.Text = 'AG adapté : 8 plans pour limiter le calcul'
    assert presentation.Slides.Count==35
    presentation.SaveAs(str(folder/'team.pptx'),24)
finally:
    presentation.Close()



