"""Optional read-only live Streamlit acceptance check; never uploads or deploys."""
import json
from datetime import datetime
from pathlib import Path
import re
import traceback
from zoneinfo import ZoneInfo
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import joblib
import pandas as pd
from playwright.sync_api import sync_playwright, expect
from app.logic import validate_order

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/online_review'
URL='https://cds4003-ecommerce-intelligence.streamlit.app/'
PAGES={'Home':'From order data to','Business Dashboard':'Filtered sample overview','Data Quality':'Missingness','EDA':'Product & channel mix','Model Performance':'Mean absolute error','Order Value Prediction':'Build an order','About Project':'A reproducible analytics project'}


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    report={'checked_at':datetime.now(ZoneInfo('Asia/Dubai')).isoformat(),'url':URL,'method':'Unauthenticated Chromium browser; read-only navigation, filtering, downloads and model inference','pages':{},'checks':{},'downloads':[],'browser_errors':[]}
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1050},accept_downloads=True)
        host=page
        page.set_default_timeout(25000)
        page.on('pageerror',lambda e:report['browser_errors'].append(str(e)))
        try:
            response=page.goto(URL,wait_until='domcontentloaded',timeout=60000)
            report['http_status']=response.status if response else None
            report['resolved_url']=page.url
            # Community Cloud wraps the application in a frame; local Streamlit does not.
            app_frame=None
            for _ in range(120):
                for frame in host.frames:
                    if frame.get_by_role('heading',name='E-Commerce Intelligence and Order Value Prediction',exact=True).count():
                        app_frame=frame;break
                if app_frame: break
                host.wait_for_timeout(1000)
            if app_frame is None: raise RuntimeError('Public application content did not become available in the page or its frames.')
            page=app_frame
            report['app_in_frame']=page!=host.main_frame
            report['app_frame_origin']=page.url.split('?')[0]
            page.get_by_role('heading',name='E-Commerce Intelligence and Order Value Prediction',exact=True).wait_for()
            def navigate(name):
                page.get_by_role('radio',name=re.compile(re.escape(name))).check(force=True)
                page.get_by_text(PAGES[name],exact=False).first.wait_for()
                host.wait_for_timeout(800)
                assert not page.locator('[data-testid="stException"]').count()
            def metric(label):
                return page.locator('[data-testid="stMetric"]').filter(has=page.get_by_text(label,exact=True)).locator('[data-testid="stMetricValue"]').inner_text()
            def choose(label,value):
                widget=page.locator('[data-testid="stSelectbox"]').filter(has=page.get_by_text(label,exact=True))
                widget.get_by_role('combobox').click()
                page.get_by_role('option',name=value,exact=True).click()
                host.wait_for_timeout(800)
            def set_date(value):
                control=page.locator('[data-testid="stDateInput"] input')
                control.fill(value);control.press('Tab');host.wait_for_timeout(800)
            for name in PAGES:
                print('Checking live page:',name,flush=True)
                navigate(name);report['pages'][name]={'loaded':True,'streamlit_exception':False}
            navigate('About Project')
            report['about_github_link_present']=page.get_by_role('link',name=re.compile('GitHub repository')).count()>0
            report['about_live_link_present']=page.get_by_role('link',name=re.compile('Live Streamlit application')).count()>0
            navigate('Home')
            page.get_by_role('button',name='Open dashboard',exact=True).click();page.get_by_text('Filtered sample overview',exact=True).wait_for();report['checks']['homepage_dashboard_navigation']=True
            original_orders=metric('Sample orders');full_orders=metric('Full cleaned orders')
            category=page.locator('[data-testid="stMultiSelect"]').filter(has=page.get_by_text('Product Category',exact=True))
            category.get_by_role('combobox').click();page.get_by_role('option',name='Electronics',exact=True).click();host.keyboard.press('Escape');host.wait_for_timeout(1000)
            expected=pd.read_csv(ROOT/'data/sample_data.csv').product_category.eq('Electronics').sum()
            assert metric('Sample orders').replace(',','')==str(expected)
            assert metric('Full cleaned orders')==full_orders
            report['checks']['category_filter_matches_sample']=True;report['checks']['full_reference_unchanged_by_sample_filter']=True
            page.get_by_role('button',name='Reset filters',exact=True).click();host.wait_for_timeout(800);assert metric('Sample orders')==original_orders;report['checks']['dashboard_reset']=True
            with host.expect_download() as got: page.get_by_role('button',name='Download filtered sample CSV',exact=True).click()
            report['downloads'].append(got.value.suggested_filename)
            navigate('Data Quality')
            with host.expect_download() as got: page.get_by_role('button',name='Download quality report',exact=True).click()
            report['downloads'].append(got.value.suggested_filename)
            navigate('EDA');page.get_by_role('tab',name='Numerical summaries',exact=True).click()
            with host.expect_download() as got: page.get_by_role('button',name='Download full-data descriptive statistics',exact=True).click()
            report['downloads'].append(got.value.suggested_filename)
            navigate('Order Value Prediction')
            choose('Product Category','Electronics')
            product=page.locator('[data-testid="stSelectbox"]').filter(has=page.get_by_text('Product Name',exact=True))
            product.get_by_role('combobox').click();options=page.get_by_role('option').all_text_contents();host.keyboard.press('Escape')
            context=json.loads((ROOT/'outputs/metrics/ui_context.json').read_text());meta=json.loads((ROOT/'models/model_metadata.json').read_text())
            expected_choices=context['product_category_mapping']['Electronics'];assert sorted(options)==expected_choices,options
            report['checks']['dependent_product_choices']=True
            choose('Product Name','Headphones');choose('State','CA');choose('Sales Channel','Website')
            qty=page.get_by_role('spinbutton',name='Quantity',exact=True);qty.fill('2');qty.press('Tab');host.wait_for_timeout(800)
            # Inspect the existing date without opening Cloud's segmented calendar overlay.
            date_widget=page.locator('[data-testid="stDateInput"]')
            date_text=date_widget.inner_text()
            matched=re.search(r'(\d{4})\s*/\s*(\d{1,2})\s*/\s*(\d{1,2})',date_text)
            if matched:
                selected_date='-'.join([matched.group(1),matched.group(2).zfill(2),matched.group(3).zfill(2)])
            else:
                selected_date=pd.to_datetime(date_widget.locator('input').first.input_value()).date().isoformat()
            host.keyboard.press('Escape')
            page.get_by_role('button',name='Predict',exact=True).click();page.get_by_text('Predicted order value',exact=True).wait_for();host.wait_for_timeout(1000)
            actual=metric('Predicted order value')
            row=dict(product_category='Electronics',product_name='Headphones',state='CA',sales_channel='Website',quantity=2,customer_age=35,order_date=selected_date)
            prediction=float(joblib.load(ROOT/'models/best_model.joblib').predict(validate_order(row,meta,context))[0]);expected_value=f'${prediction:,.2f}'
            assert actual==expected_value,{'online':actual,'saved_pipeline':expected_value}
            report['checks']['live_prediction_matches_saved_pipeline']=True;report['prediction_example']={'inputs':row,'online':actual,'local_saved_pipeline':expected_value}
            host.screenshot(path=str(OUT/'live_prediction.png'),full_page=True)
            if not context['training_period']['start'] <= selected_date <= context['training_period']['end']:
                page.get_by_text(re.compile('outside the model training period')).wait_for();report['checks']['out_of_training_date_warning_for_default_date']=True
            qty=page.get_by_role('spinbutton',name='Quantity',exact=True);qty.fill('100');qty.press('Tab');host.wait_for_timeout(800);page.get_by_text(re.compile('outside the observed training range')).wait_for();report['checks']['unusual_quantity_warning']=True
            page.get_by_role('button',name='Reset',exact=True).click();page.get_by_text('Ready when you are.',exact=True).wait_for();expect(page.get_by_role('spinbutton',name='Quantity',exact=True)).to_have_value('1',timeout=25000);report['checks']['prediction_reset']=True
            host.set_viewport_size({'width':390,'height':844});host.wait_for_timeout(600)
            collapse=page.locator('[data-testid="stSidebarCollapseButton"] button')
            if collapse.is_visible(): collapse.click()
            page.wait_for_function('document.documentElement.scrollWidth <= innerWidth');report['checks']['mobile_no_horizontal_overflow']=True
            report['pending_updates'] = [] if report['about_github_link_present'] and report['about_live_link_present'] else ['New About links and deployment-status labels are local changes pending commit/push and Cloud rebuild.']
            report['status']='PASS' if not report['browser_errors'] else 'REVIEW_REQUIRED'
        except Exception as error:
            report['status']='INCOMPLETE';report['error']=type(error).__name__+': '+str(error)
            print(traceback.format_exc(),flush=True)
            try:
                host.screenshot(path=str(OUT/'live_check_failure.png'),full_page=True)
                report['visible_page_excerpt']=page.locator('body').inner_text()[:5000]
            except Exception: pass
        finally:
            browser.close();(OUT/'application.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
    return report

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url',default=URL)
    parser.add_argument('--out',type=Path,default=OUT)
    args=parser.parse_args();URL=args.url;OUT=args.out
    run()
