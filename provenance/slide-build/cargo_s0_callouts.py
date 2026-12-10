from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from html import escape
import os, re, copy

deck = next(p for p in Path('outputs').glob('Fret aérien*.pptx') if not p.name.endswith('.s0-preview.pptx'))
temp = deck.with_suffix('.s0-preview.pptx')
messages = {
    29: ('Par rapport à S0 (11 900 $), ajouter des lots peut faire monter ou baisser le bénéfice',
         'À 6 lots, +71 $. À 8 lots, −213,50 $ avec 33,6 t obligatoires. À 9 lots, les 39 t exigées dépassent les 34 t disponibles.'),
    30: ('Par rapport à S0 (11 900 $), le bénéfice suit la capacité des soutes',
         'À 4 lots, +2 380 $ avec +20 % de capacité et −2 491 $ avec −20 %. À 6 lots, +1 223 $ avec le nouveau manifeste et les soutes agrandies.'),
    31: ('Par rapport à S0 (11 900 $), les quatre variations réalisables réduisent le bénéfice',
         'Offre réduite −2 215 $, volume par tonne accru −2 298,33 $, minimum à 45 % −370,50 $, nouvel équilibre −2 187 $. S1 et S2 sont irréalisables.'),
}
pattern = re.compile(r'<p:sp>.*?</p:sp>', re.S)

def shape_id(shape):
    return int(re.search(r'<p:cNvPr id="(\d+)"', shape)[1])

def write_text(shape, text, size):
    counter = [0]
    def replace(match):
        counter[0] += 1
        return '<a:t>' + (escape(text) if counter[0] == 1 else '') + '</a:t>'
    changed = re.sub(r'<a:t>.*?</a:t>', replace, shape, flags=re.S)
    assert counter[0]
    return re.sub(r'(?<= sz=")\d+',str(size),changed)

with ZipFile(deck) as source:
    names = {n:f'ppt/slides/slide{n}.xml' for n in messages}
    slides = {n:source.read(key).decode('utf-8') for n,key in names.items()}
    template = [m[0] for m in pattern.finditer(slides[30]) if shape_id(m[0]) in (25,26,27,28)]
    assert len(template)==4
    inserted = []
    for shape in template:
        ident = shape_id(shape)
        if ident in (27,28):
            shape = write_text(shape,messages[29][ident-27],1750 if ident==27 else 1350)
        inserted.append(shape)
    slides[29] = slides[29].replace('</p:spTree>',''.join(inserted)+'</p:spTree>',1)
    for number, ids in [(30,(27,28)),(31,(26,27))]:
        def change(match):
            ident=shape_id(match[0])
            if ident not in ids:return match[0]
            idx=ids.index(ident)
            return write_text(match[0],messages[number][idx],1750 if idx==0 else 1350)
        slides[number] = pattern.sub(change,slides[number])
    updated = {names[n]:value.encode('utf-8') for n,value in slides.items()}
    for n,value in slides.items():
        assert all(msg in value for msg in messages[n])
        ET.fromstring(value)
    with ZipFile(temp,'w') as output:
        for info in source.infolist():
            output.writestr(copy.copy(info),updated.get(info.filename) or source.read(info))
    with ZipFile(temp) as output:
        assert output.testzip() is None
        assert {name for name in output.namelist() if output.read(name)!=source.read(name)} == set(updated)

# Open PowerPoint to render the three changed slides and verify the callout fits.
import site,sys
lib=Path(os.environ['TEMP'])/'cargo-merge-preview/libs'
site.addsitedir(str(lib))
sys.path.extend(str(lib/x) for x in ('win32','win32/lib','win32com'))
dll=os.add_dll_directory(str(lib/'pywin32_system32'))
import win32com.client
app=win32com.client.Dispatch('PowerPoint.Application')
pres=app.Presentations.Open(str(temp.resolve()),True,False,False)
try:
    for n in messages:
        slide=pres.Slides(n)
        for shape in slide.Shapes:
            if not shape.HasTextFrame: continue
            text=shape.TextFrame.TextRange
            if text.Text in messages[n]:
                print(n, round(text.BoundWidth,1),round(shape.Width,1),round(text.BoundHeight,1),round(shape.Height,1))
                assert text.BoundWidth <= shape.Width + 1 and text.BoundHeight <= shape.Height + 1
        slide.Export(str(Path(os.environ['TEMP'])/f'cargo-s0-slide-{n}.png'),'PNG',1280,720)
finally:
    pres.Close()
os.replace(temp,deck)


