from pathlib import Path
import re,html,zipfile,base64,io,os
from xml.etree import ElementTree as E
from PIL import Image,ImageOps,ImageDraw
out=Path('outputs');tmp=Path(os.environ['TEMP'])/'cargo-merge-preview/final'
ppt=next(out.glob('Fret aérien*.pptx'))
orig=next(out.glob('Variation des données*.html')).read_text(encoding='utf8')
h,rest=orig.split('<main id="stage">',1);_,foot=rest.split('</main>',1)
stress=next(s for s in re.findall(r'<section\b.*?</section>',orig,re.S) if 'id="intro"' in s)
stress=stress.replace('06 / 07','31 / 32').replace('Test de taille · avion équilibré','5 · Variation des données').replace('cargaisons','lots')
h=h.replace('Variation des données · Chargement aérien','Optimisation du fret aérien · Présentation équipe').replace('</style>','.slide.team img{width:100%;height:100%;margin:0!important;object-fit:contain}.slide.team{padding:0!important}.team img{max-width:none!important}.slide .frbody{font-family:Calibri,Arial,sans-serif}</style>')
imgs=[]; thumb=Image.new('RGB',(800, (5//2+1)*230),'white')
with zipfile.ZipFile(ppt) as z:
 ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
 pres=E.fromstring(z.read('ppt/presentation.xml')); rel=E.fromstring(z.read('ppt/_rels/presentation.xml.rels'))
 paths={a.attrib['Id']:'ppt/'+a.attrib['Target'] for a in rel}
 for i,e in enumerate(pres.findall('p:sldIdLst/p:sldId',ns),1):
  if i==31:imgs.append(stress);continue
  xml=E.fromstring(z.read(paths[e.get('{'+ns['r']+'}id')]))
  title=' '.join(t.text or '' for t in xml.findall('.//{*}t'))[:220]
  im=Image.open(tmp/f'{i}.png').convert('RGB')
  if i>=27:
   th=im.copy();th.thumbnail((395,218));idx=i-27;thumb.paste(th,((idx%2)*400,(idx//2)*230))
  buf=io.BytesIO();im.save(buf,format='WEBP',quality=94,method=3)
  imgs.append('<section class="slide team" aria-label="Diapositive '+str(i)+'"><img alt="'+html.escape(title,quote=True)+'" src="data:image/webp;base64,'+base64.b64encode(buf.getvalue()).decode()+'"></section>')
thumb.save(tmp/'contact.png')
target=out/'Fret aérien - Présentation équipe.html'
target.write_text(h+'<main id="stage">'+''.join(imgs)+'</main>'+foot,encoding='utf8')
print(target,target.stat().st_size,len(imgs))

