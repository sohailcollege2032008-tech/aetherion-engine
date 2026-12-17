import json, time
from pathlib import Path
from playwright.sync_api import sync_playwright
ARGS=['--autoplay-policy=no-user-gesture-required']
out={}
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=ARGS)
 pg=b.new_page(); pg.goto('about:blank')
 out=pg.evaluate("""async () => {
   const ctx = new (window.AudioContext||window.webkitAudioContext)();
   const osc = ctx.createOscillator(); const g=ctx.createGain(); g.gain.value=0.0001; osc.connect(g); g.connect(ctx.destination); osc.start();
   await ctx.resume();
   const samples=[]; const w0=performance.now(), c0=ctx.currentTime;
   for(let i=0;i<12;i++){ await new Promise(r=>setTimeout(r,500)); samples.push({wall:+((performance.now()-w0)/1000).toFixed(2), ctx:+(ctx.currentTime-c0).toFixed(2), state:ctx.state, sr:ctx.sampleRate}); }
   ctx.close(); return {samples, wall_total:+((performance.now()-w0)/1000).toFixed(2)};
 }""")
 b.close()
print(json.dumps(out, indent=1)[:2500])
Path('review/technical-round2/evidence/audioclock_probe.json').write_text(json.dumps(out, indent=2))
