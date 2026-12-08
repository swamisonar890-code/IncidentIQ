"""Run against a started local application; isolated account per execution."""
import os,uuid
from playwright.sync_api import sync_playwright,expect
with sync_playwright() as p:
    opts={'headless':True,'args':['--no-sandbox']}
    if os.getenv('CHROMIUM_PATH'): opts['executable_path']=os.environ['CHROMIUM_PATH']
    browser=p.chromium.launch(**opts); page=browser.new_page(accept_downloads=True); errors=[]; page.on('pageerror',lambda e:errors.append(str(e))); page.on('dialog',lambda d:d.accept())
    page.goto(os.getenv('TEST_URL','http://127.0.0.1:8765')); page.get_by_role('button',name='Create account').click(); page.locator('input[name=email]').fill(f'browser-{uuid.uuid4().hex}@example.test'); page.locator('input[name=password]').fill('browser-test-password'); page.get_by_role('button',name='Create account').click(); expect(page.get_by_role('heading',name='Overview')).to_be_visible()
    page.get_by_role('button',name='Simulation',exact=True).click(); page.get_by_role('button',name='Trigger incident').click(); expect(page.get_by_role('heading',name='Investigation',exact=True)).to_be_visible(); page.get_by_role('button',name='Run investigation').click(); expect(page.get_by_text('Database connection pool exhaustion',exact=False).first).to_be_visible(); page.get_by_role('button',name='Propose sandbox action').click(); page.get_by_role('button',name='Approve',exact=True).click(); expect(page.get_by_text('executed',exact=True)).to_be_visible(); page.get_by_role('button',name='Reports',exact=True).click();
    with page.expect_download() as download: page.get_by_role('button',name='PDF',exact=True).click()
    assert download.value.suggested_filename.endswith('.pdf'); page.get_by_role('button',name='Evaluation',exact=True).click(); page.get_by_role('button',name='Run 50-scenario benchmark').click(); expect(page.get_by_text('agentic',exact=True)).to_be_visible(); page.get_by_role('button',name='Sign out').click(); expect(page.get_by_role('heading',name='Sign in')).to_be_visible(); assert not errors,errors; browser.close(); print('Browser end-to-end: PASS')
