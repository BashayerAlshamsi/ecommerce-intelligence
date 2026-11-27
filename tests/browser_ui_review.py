"""Optional local browser acceptance checks; requires Playwright + Chromium.
Run against the app on port 8502. No external publication is performed.
"""
import json
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/ui_review'
PAGES={'Home':'From order data to','Business Dashboard':'Filtered sample overview','Data Quality':'Missingness','EDA':'Product & channel mix','Model Performance':'Mean absolute error','Order Value Prediction':'Build an order','About Project':'A reproducible analytics project'}


def run():
    errors=[]; report={'url':'http://127.0.0.1:8502','pages':{},'downloads':[]}
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1050},device_scale_factor=1)
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(report['url'],wait_until='networkidle')
        page.get_by_role('heading',name='E-Commerce Intelligence and Order Value Prediction',exact=True).wait_for()
        report['style_checks'] = page.evaluate("""() => ({
            styleRefreshed: [...document.querySelectorAll('style')].some(s=>s.textContent.includes('padding:4.6rem')),
            contentPadding: getComputedStyle(document.querySelector('[data-testid="stMainBlockContainer"]')).paddingTop,
            cardTestIds: [...new Set([...document.querySelectorAll('[data-testid]')].filter(e=>getComputedStyle(e).borderTopStyle==='solid' && parseFloat(getComputedStyle(e).borderTopWidth)>0).map(e=>e.getAttribute('data-testid')))]
        })""")
        def navigate(name):
            page.get_by_role('radio',name=re.compile(re.escape(name))).check(force=True)
            page.get_by_text(PAGES[name],exact=False).first.wait_for()
            page.wait_for_timeout(650)
            assert page.locator('[data-testid="stException"]').count()==0
        for name in PAGES:
            print('Checking',name,flush=True)
            navigate(name)
            slug=name.lower().replace(' ','_')
            page.screenshot(path=str(OUT/f'{slug}_desktop.png'),full_page=True)
            overflow=page.evaluate('document.documentElement.scrollWidth > window.innerWidth')
            assert not overflow, name+' has horizontal page overflow'
            report['pages'][name]={'loaded':True,'desktop_horizontal_overflow':overflow}
        navigate('Home')
        page.get_by_role('button',name='Open dashboard',exact=True).click()
        page.get_by_text('Filtered sample overview',exact=True).wait_for()
        page.get_by_role('button',name='Reset filters',exact=True).click()
        with page.expect_download() as download:
            page.get_by_role('button',name='Download filtered sample CSV',exact=True).click()
        report['downloads'].append(download.value.suggested_filename)
        print('Downloaded',download.value.suggested_filename,flush=True)
        navigate('Data Quality')
        with page.expect_download() as download:
            page.get_by_role('button',name='Download quality report',exact=True).click()
        report['downloads'].append(download.value.suggested_filename)
        print('Downloaded',download.value.suggested_filename,flush=True)
        with page.expect_download() as download:
            page.get_by_role('button',name='Download product mapping evidence',exact=True).click()
        report['downloads'].append(download.value.suggested_filename)
        print('Downloaded',download.value.suggested_filename,flush=True)
        navigate('EDA')
        page.get_by_role('tab',name='Numerical summaries',exact=True).click()
        with page.expect_download() as download:
            page.get_by_role('button',name='Download full-data descriptive statistics',exact=True).click()
        report['downloads'].append(download.value.suggested_filename)
        print('Downloaded',download.value.suggested_filename,flush=True)
        navigate('Order Value Prediction')
        page.get_by_role('button',name='Predict',exact=True).click()
        page.get_by_text('Predicted order value',exact=True).wait_for()
        assert page.locator('[data-testid="stException"]').count()==0
        page.screenshot(path=str(OUT/'prediction_result_desktop.png'),full_page=True)
        page.get_by_role('button',name='Reset',exact=True).click()
        page.get_by_text('Ready when you are.',exact=True).wait_for()
        navigate('About Project')
        page.get_by_role('tab',name='Student review',exact=True).click()
        with page.expect_download() as download:
            page.get_by_role('button',name='Download student review checklist',exact=True).click()
        report['downloads'].append(download.value.suggested_filename)
        print('Downloaded',download.value.suggested_filename,flush=True)
        for name in PAGES:
            print('Mobile check',name,flush=True)
            mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1)
            mobile.goto(report['url'],wait_until='networkidle')
            mobile.get_by_role('heading',name='E-Commerce Intelligence and Order Value Prediction',exact=True).wait_for()
            mobile.get_by_role('radio',name=re.compile(re.escape(name))).check(force=True)
            mobile.get_by_text(PAGES[name],exact=False).first.wait_for()
            mobile.wait_for_timeout(500)
            collapse=mobile.locator('[data-testid="stSidebarCollapseButton"] button')
            if collapse.is_visible(): collapse.click()
            mobile.wait_for_timeout(400)
            mobile.screenshot(path=str(OUT/f"{name.lower().replace(' ','_')}_mobile.png"),full_page=True)
            assert not mobile.evaluate('document.documentElement.scrollWidth > window.innerWidth'),name+' mobile horizontal overflow'
            assert mobile.locator('[data-testid="stException"]').count()==0
            report['pages'][name]['mobile_horizontal_overflow']=False
            mobile.close()
        browser.close()
    report['browser_errors']=errors
    assert not errors,errors
    (OUT/'browser_results.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))

if __name__=='__main__': run()
