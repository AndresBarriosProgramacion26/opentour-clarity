from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile, ZIP_DEFLATED
root=Path(__file__).resolve().parents[1]
out=root/'dist'/'coach'
out.mkdir(parents=True,exist_ok=True)
files=['index.html','checker.js','writing.js','metric.js','style.css','languages.js','app.js','coach.js','review.js','workspace.js','discovery.js']
for f in files:
    copyfile(root/f,out/f)
for f in ['manifest.json','background.js','panel.js']:
    copyfile(root/'extension'/f,out/f)
    files.append(f)
page=out/'index.html'
page.write_text(page.read_text(encoding='utf8').replace('</body>','<script src="panel.js"></script></body>'),encoding='utf8')
with ZipFile(out.parent/'coach.zip','w',ZIP_DEFLATED) as bundle:
    for f in files:
        bundle.write(out/f,f)
