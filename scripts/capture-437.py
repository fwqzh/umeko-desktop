import os, sys, time, tempfile
from pathlib import Path
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from PySide6.QtGui import QTextLayout, QFontInfo
import shiboken6
sys.path.insert(0,str(Path.cwd()))
from main import create_application
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
theme=sys.argv[2]; narrow=len(sys.argv)>3
tmp=Path(tempfile.mkdtemp())
os.environ.update(UMEKO_DATA_DIR=str(tmp/'profile'),PI_CODING_AGENT_DIR=str(tmp/'agent'),UMEKO_LANGUAGE='zh')
source="""# 阅读记录 · Reading notes

## 版本 `main` 记录 · **Release** notes

简体：阅读设置。繁體：閱讀設定。

同一段说明可能同时包含中文、English、日本語、한국어和 emoji 🌱。阅读时，标点与字母应落在自然的位置，换行后仍容易找到下一行。

When a paragraph wraps, the next line should be easy to find. Keep technical names like `render_frame` distinct from the surrounding text.

### 核对细节 · Details

- 检查标题、普通正文与 **强调文字**。
- 预览与聊天应能读到同一段 [说明](https://example.org/)。

> 提示：窄窗口也应保留完整的文字。

```python
def render_frame(width, scale=1.25):
    return round(width * scale)
```
"""
app,engine,b=create_application();w=engine.rootObjects()[0]
def find(prefix):
 stack=[w.contentItem()]
 while stack:
  x=stack.pop()
  if x.objectName().startswith(prefix) and x.isVisible():return x
  stack.extend(x.childItems())
def wait(check):
 for _ in range(350):
  QTest.qWait(20)
  if check():return
 raise RuntimeError('UI timeout')
def snap(name):
 QTest.qWait(300)
 assert w.grabWindow().save(str(out/(name+'.png')))
try:
 w.resize(900 if narrow else 1180,790);w.requestActivate();b.setTheme(theme)
 b.newSession();r=b._view
 r.messages=[{'role':'user','text':'排版样张 · Typography sample','error':False},{'role':'assistant','text':source,'timestamp':'2026-01-02T10:15:00Z','error':False}]
 b.chatChanged.emit()
 wait(lambda:find('selectText_1_0'));snap('chat')
 path=tmp/'排版样张.md';path.write_text(source,encoding='utf-8')
 b._handle_pi_event(r,{'type':'tool','id':'type-sample','name':'submit_to_chatbox','state':'done','args':{'items':[{'path':str(path)}]},'media':[{'path':str(path),'kind':'markdown','title':'排版样张'}]})
 wait(lambda: find('documentBlockText_0') and not find('webPane').property('moving'));snap('preview')
 edit=find('documentBlockText_0')
 font=edit.property('font')
 for sample in ('English','简体中文','繁體閱讀','日本語','한국어','🌱'):
  layout=QTextLayout(sample,font);layout.beginLayout();line=layout.createLine();line.setLineWidth(800);layout.endLayout()
  runs=layout.glyphRuns()
  print('GLYPHS',sample,[(run.rawFont().familyName(),run.rawFont().weight(),list(run.glyphIndexes())) for run in runs])
 doc=edit.property('textDocument').textDocument()
 block=doc.begin()
 while block.isValid():
  fragment=block.begin()
  while not fragment.atEnd():
   span=fragment.fragment()
   print('TEXT_ROLE',block.blockFormat().headingLevel(),span.text()[:18],span.charFormat().fontWeight())
   fragment+=1
  block=block.next()
 print('CAPTURE_OK',w.width(),w.height(),'DPR',w.devicePixelRatio(),'font',font.family(),font.pixelSize(),b.documentPreview.state.get('renderNote'))
 assert not b.documentPreview.state.get('renderNote')
 assert abs(w.devicePixelRatio()-float(os.environ.get('QT_SCALE_FACTOR','1'))) < .02
finally:b.close();shiboken6.delete(engine)
