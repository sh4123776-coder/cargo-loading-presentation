import io,os,sys,site,base64,re,html,zipfile,shutil
from pathlib import Path
from PIL import Image
from xml.etree import ElementTree as E
tmp=Path(os.environ['TEMP'])/'cargo-merge-preview';lib=tmp/'libs'
site.addsitedir(str(lib));sys.path.extend([str(lib/'win32'),str(lib/'win32/lib'),str(lib/'win32com')]);dll=os.add_dll_directory(str(lib/'pywin32_system32'))
import win32com.client as com
out=Path('outputs');deck=next(out.glob('Fret *quipe.pptx')).resolve();web=deck.with_suffix('.html')
app=com.Dispatch('PowerPoint.Application');p=app.Presentations.Open(str(deck),True,False,False)
edited=tmp/'trimmed26.pptx';png=tmp/'trimmed26.png'
try:
 s=p.Slides(26)
 for name in ('s26_t_18','s26_chart_19','s26_t_20'):s.Shapes(name).Delete()
 for name,left,width in [('s26_b_11',43,380),('s26_t_12',65,337),('s26_c_13',453,54),('s26_t_14',453,54),('s26_b_15',537,380),('s26_t_16',559,337)]:
  sh=s.Shapes(name);sh.Left=left;sh.Width=width
 sh=s.Shapes('s26_tbl_17');tb=sh.Table
 for j,w in enumerate((260,307,307),1):tb.Columns(j).Width=w
 for i in range(1,tb.Rows.Count+1):
  for j in range(1,4):
   tf=tb.Cell(i,j).Shape.TextFrame;tf.TextRange.Font.Size=15;tf.MarginTop=2;tf.MarginBottom=2
  tb.Rows(i).Height=32
 for sh in s.NotesPage.Shapes:
  if sh.Type==14 and sh.PlaceholderFormat.Type==2:
   rng=sh.TextFrame.TextRange;t=rng.Text
   if '[clic]' in t:rng.Text=t.split('[clic]')[0].strip()
 p.SaveAs(str(edited),24)
 s.Export(str(png),'PNG',1600,900)
 assert p.Slides.Count==33 and p.Slides(32).TimeLine.MainSequence.Count==16
finally:p.Close()
with zipfile.ZipFile(edited) as z:
 assert z.testzip() is None
 x=E.fromstring(z.read('ppt/slides/slide26.xml'));texts=' '.join(t.text or '' for t in x.findall('.//{*}t'))
 assert 'D’où viennent' not in texts and '23,24' in texts and '185 fois' in texts and len(x.findall('.//{*}tbl'))==1
h=web.read_text(encoding='utf8');pat=r'<section class="slide team" aria-label="Diapositive 26">.*?</section>'
buf=io.BytesIO();Image.open(png).convert('RGB').save(buf,format='WEBP',quality=94,method=3)
seg='<section class="slide team" aria-label="Diapositive 26"><img alt="'+html.escape(texts,quote=True)+'" src="data:image/webp;base64,'+base64.b64encode(buf.getvalue()).decode()+'"></section>'
new,n=re.subn(pat,lambda m:seg,h,flags=re.S);assert n==1
for dst in [deck,web]:
 staging=dst.with_suffix('.pending'+dst.suffix)
 if dst==deck:shutil.copyfile(edited,staging)
 else:staging.write_text(new,encoding='utf8')
 os.replace(staging,dst)

