"""Optional local Chromium test with a disposable classroom and synthetic draft."""
import sys,threading,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from classroom import server as s
from playwright.sync_api import sync_playwright
import uvicorn


def check(browser,teacher,student):
    errors=[]
    def page(width):
        p=browser.new_page(viewport={'width':width,'height':850})
        p.set_default_timeout(3500)
        p.on('pageerror',lambda e: errors.append(str(e)))
        return p
    mobile=page(360)
    mobile.goto((s.ROOT/'index.html').as_uri())
    mobile.click('#example')
    assert mobile.inner_text('#score')=='53.3%'
    assert mobile.evaluate('document.documentElement.scrollWidth')<=360
    assert mobile.locator('#report').evaluate('(el)=>el===document.activeElement')
    mobile.click('#showMatches')
    assert mobile.locator('#categories li').count()>0
    mobile.click('#findRelated')
    mobile.locator('#relatedRows article').first.wait_for()
    mobile.click('#viewMode')
    assert not mobile.locator('#lab').is_visible()
    mobile.click('#viewMode')
    mobile.fill('#s','pаper\u200b citation (Jones, 2010)')
    assert 'Cyrillic' in mobile.inner_text('#docFlags')
    assert 'Jones' in mobile.inner_text('#hints')
    mobile.locator('#practice summary').click()
    mobile.click('#begin')
    mobile.fill('#answer','First answer')
    mobile.reload()
    mobile.locator('#practice summary').click()
    mobile.click('#resume')
    assert mobile.input_value('#answer')=='First answer'
    mobile.close()
    def join(key,width):
        p=page(width)
        p.goto(s.ORIGIN)
        p.locator('#classroom input[type=password]').fill(key)
        p.get_by_role('button',name='Join',exact=True).click()
        p.get_by_text('Assignment workspace').wait_for()
        return p
    t=join(teacher,1280)
    t.get_by_text('Assignment settings and extensions').click()
    t.get_by_label('Blind marking until release').check()
    t.get_by_text('Save settings').click()
    t.locator('#classroom p').filter(has_text='Blind marking').first.wait_for()
    a=join(student,390)
    a.on('dialog',lambda d:d.accept())
    a.fill('#s','This is an original example for a test.')
    a.get_by_text('Submit final',exact=True).click()
    a.get_by_text('Download receipt').wait_for()
    assert a.evaluate('document.documentElement.scrollWidth')<=390
    t.get_by_text('Refresh',exact=True).click()
    t.get_by_text('Grade final',exact=True).click()
    for item in t.locator('#rubric select').all():
        item.select_option('3')
    t.on('dialog',lambda d:d.accept())
    t.get_by_text('Save independent review for',exact=False).click()
    t.get_by_text('you graded this paper',exact=False).wait_for()
    t.get_by_text('Close and release grades').click()
    t.locator('#classroom').get_by_text('Read feedback ·',exact=False).wait_for()
    a.get_by_text('Refresh',exact=True).click()
    a.get_by_text('Read feedback · 75/100').click()
    assert a.inner_text('#grade')=='75 / 100'
    assert not errors,errors
    print('Chromium mobile and desktop editor, practice restore, classroom submission, hidden grader and release passed')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
        s.DB=Path(tmp)/'browser.db'
        with s.connection() as db:
            teacher=s.session(db,'test','teacher',True)
            student=s.session(db,'test','Student 1',False)
        server=uvicorn.Server(uvicorn.Config(s.app,host='127.0.0.1',port=8787,log_level='error'))
        worker=threading.Thread(target=server.run,daemon=True)
        worker.start()
        for _ in range(80):
            if server.started:break
            time.sleep(.05)
        assert server.started
        try:
            browser=pw.chromium.launch()
            check(browser,teacher,student)
            browser.close()
        finally:
            server.should_exit=True
            worker.join(4)
