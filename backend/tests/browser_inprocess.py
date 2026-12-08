"""Real Chromium DOM + real FastAPI via in-process transport (no network navigation).
Use where Chromium policy blocks localhost. Does not test real network/origin/storage.
"""
import os, tempfile, uuid, base64, sys
from pathlib import Path
os.environ['DATABASE_URL']='sqlite:///'+str(Path(tempfile.mkdtemp())/'browser.db')
os.environ['JWT_SECRET']='inprocess-browser-test-only-secret-123456789'
os.environ['AUTO_CREATE_SCHEMA']='1'
os.environ['LLM_PROVIDER']='none'; os.environ['EMBEDDING_MODE']='hash'; os.environ['WORKFLOW_ENGINE']='native'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from app.main import app
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[2]/'frontend'/'public'
with TestClient(app) as client, sync_playwright() as p:
    opts={'headless':True,'args':['--no-sandbox']}
    if os.getenv('CHROMIUM_PATH'): opts['executable_path']=os.environ['CHROMIUM_PATH']
    browser=p.chromium.launch(**opts)
    page=browser.new_page(viewport={'width':1440,'height':900},accept_downloads=True)
    errors=[]; page.on('pageerror',lambda e:errors.append(str(e))); page.on('dialog',lambda d:d.accept())
    page.set_default_timeout(5000)
    def request(data):
        print(data["method"],data["path"],flush=True)
        r=client.request(data['method'],data['path'],headers=data['headers'],content=base64.b64decode(data['body']))
        return {'status':r.status_code,'headers':dict(r.headers),'body':base64.b64encode(r.content).decode()}
    page.expose_function('apiBridge',request)
    page.set_content('<html><head></head><body><div id="app"></div></body></html>')
    page.add_style_tag(content=(ROOT/'style.css').read_text())
    page.evaluate('''() => {
      for(const name of ['sessionStorage','localStorage']) {const m=new Map();Object.defineProperty(window,name,{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v)),removeItem:k=>m.delete(k)}})}
      window.fetch=async(path,opts={})=>{const req=new Request(new URL(path,'http://incidentiq.test'),opts);const bytes=new Uint8Array(await req.arrayBuffer());let raw='';for(const b of bytes)raw+=String.fromCharCode(b);const r=await apiBridge({path:new URL(req.url).pathname+new URL(req.url).search,method:req.method,headers:Object.fromEntries(req.headers),body:btoa(raw)});return new Response(Uint8Array.from(atob(r.body),c=>c.charCodeAt(0)),{status:r.status,headers:r.headers})};
      window.downloads=[];const original=URL.createObjectURL.bind(URL);URL.createObjectURL=(blob)=>{window.downloads.push({type:blob.type,size:blob.size});return original(blob)};
    }''')
    page.add_script_tag(content=(ROOT/'app.js').read_text())
    def nav(name):
        print("NAV",name,flush=True)
        page.get_by_role('button',name=name,exact=True).click();expect(page.get_by_role('heading',name=name,exact=True)).to_be_visible()
    page.get_by_role('button',name='Create account').click()
    page.locator('input[name=email]').fill(f'browser-{uuid.uuid4().hex}@example.test');page.locator('input[name=password]').fill('browser-test-password')
    page.get_by_role('button',name='Create account').click();expect(page.get_by_role('heading',name='Overview')).to_be_visible()
    assert page.locator('main').bounding_box()['y']<10
    nav('Dependencies');page.get_by_role('button',name='Show payment dependencies').click();expect(page.locator('#dependency-detail')).to_contain_text('database')
    nav('Incidents');expect(page.get_by_text('No incidents yet.',exact=False)).to_be_visible();assert page.locator('main').bounding_box()['y']<10
    nav('Simulation');page.get_by_role('button',name='Trigger incident').click();expect(page.get_by_role('heading',name='Investigation',exact=True)).to_be_visible()
    page.get_by_role('button',name='Run investigation').click();expect(page.get_by_text('Database connection pool exhaustion',exact=False).first).to_be_visible()
    nav('Overview');page.locator('#metric-select').select_option('latency_ms');expect(page.get_by_role('img',name='Response latency (ms) by service')).to_be_visible()
    if os.getenv('IQ_SCREENSHOT'): page.screenshot(path=os.environ['IQ_SCREENSHOT'],full_page=True)
    nav('Logs');page.locator('select[name=level]').select_option('ERROR');page.locator('select[name=service]').select_option('payment');page.get_by_role('button',name='Filter',exact=True).click();expect(page.locator('#log-results')).to_contain_text('ConnectionPoolTimeout');assert page.locator('#log-results').get_by_text('INFO',exact=True).count()==0
    nav('Assistant');page.locator('input[name=question]').fill('Which logs support this?');page.get_by_role('button',name='Ask',exact=True).click();expect(page.locator('#answer')).to_contain_text('Evidence from this investigation');assert page.locator('#answer a').count()>0
    nav('Knowledge');page.locator('input[name=file]').set_input_files({'name':'browser.txt','mimeType':'text/plain','buffer':b'unique browser test evidence'});page.get_by_role('button',name='Upload private document').click();expect(page.get_by_text('browser.txt',exact=True)).to_be_visible();page.locator('input[name=q]').fill('unique browser test evidence');page.get_by_role('button',name='Retrieve',exact=True).click();expect(page.locator('#search-results')).to_contain_text('unique browser test evidence');page.locator('#search-results').get_by_role('button',name='Open source').first.click();expect(page.get_by_role('dialog')).to_be_visible();page.get_by_role('dialog').get_by_role('button',name='Close').click()
    nav('Investigation');page.get_by_role('button',name='Propose sandbox action').click();expect(page.get_by_role('heading',name='Approvals',exact=True)).to_be_visible();page.get_by_role('button',name='Approve',exact=True).click();expect(page.get_by_text('executed',exact=True)).to_be_visible()
    nav('Reports');page.get_by_role('button',name='PDF',exact=True).click();page.wait_for_function('window.downloads.length===1');assert page.evaluate('window.downloads[0].type')=='application/pdf'
    nav('Evaluation');page.get_by_role('button',name='Run 50-scenario benchmark').click();expect(page.get_by_text('agentic',exact=True)).to_be_visible(timeout=20000)
    nav('Settings');expect(page.get_by_text('registered',exact=True)).to_be_visible()
    page.get_by_role('button',name='Sign out').click();expect(page.get_by_role('heading',name='Sign in')).to_be_visible();assert not errors,errors
    browser.close();print('Chromium in-process workflow: PASS (real DOM, real API, no network/origin verification)')
