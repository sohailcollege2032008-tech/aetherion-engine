import json, time
from playwright.sync_api import sync_playwright
ARGS = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required','--disable-dev-shm-usage']
URL='https://aetherion.sohail-remote.top/?quality=low&adaptive=0'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
    ctx=b.new_context(viewport={'width':1440,'height':900})
    pg=ctx.new_page()
    reqs=[]; ext=[]; con=[]; errs=[]
    pg.on('request', lambda r: reqs.append({'url':r.url,'type':r.resource_type,'method':r.method}))
    pg.on('requestfailed', lambda r: errs.append({'url':r.url,'failure':r.failure}))
    pg.on('console', lambda m: con.append({'type':m.type,'text':m.text}))
    pg.on('pageerror', lambda e: errs.append({'pageerror':str(e)}))
    def route(r):
        if not r.request.url.startswith('https://aetherion.sohail-remote.top/'):
            ext.append(r.request.url); r.abort()
        else: r.continue_()
    pg.route('**/*', route)
    t0=time.time()
    pg.goto(URL, wait_until='domcontentloaded', timeout=120000)
    print('domcontentloaded', round(time.time()-t0,2))
    pg.wait_for_function("document.body.classList.contains('is-ready')", timeout=120000)
    print('is-ready', round(time.time()-t0,2))
    info=pg.evaluate("""() => {
      const a=window.__AETHERION__, gl=a.gl, dbg=gl.getExtension('WEBGL_debug_renderer_info');
      return {frame:a.frameCount, quality:a.quality, renderScale:a.renderScale, canvas:[a.canvas.width,a.canvas.height], scene:[a.sceneW,a.sceneH], hdr:a.hdr,
        renderer: dbg?gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER), version:gl.getParameter(gl.VERSION), hdrExts:[!!gl.getExtension('EXT_color_buffer_float'),!!gl.getExtension('EXT_color_buffer_half_float')],
        dpr:devicePixelRatio, timer:(()=>{const t=performance.getEntriesByType('navigation')[0]; return {dcl:t.domContentLoadedEventEnd, load:t.loadEventEnd};})()};
    }""")
    print('info', json.dumps(info))
    # fps sample wall 5s using frameCount
    f0=pg.evaluate("window.__AETHERION__.frameCount"); t1=time.time(); pg.wait_for_timeout(5000); f1=pg.evaluate("window.__AETHERION__.frameCount"); dt=time.time()-t1
    print('fps', round((f1-f0)/dt,2), 'frames', f1-f0, 'in', round(dt,2), 'renderScale', pg.evaluate("window.__AETHERION__.renderScale"))
    print('reqs', len(reqs), reqs)
    print('ext attempted', ext)
    print('console', con)
    print('errors', errs)
    pg.screenshot(path='review/technical/screenshots/quick-intro.png')
    b.close()
