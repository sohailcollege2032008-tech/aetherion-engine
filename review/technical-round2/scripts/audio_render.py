#!/usr/bin/env python3
"""Independently render current js/audio.js via the repo's offline harness; save WAVs under review/technical-round2/audio."""
import base64, hashlib, json, time, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[3]; OUT=Path(__file__).resolve().parents[1]; AUD=OUT/"audio"; EV=OUT/"evidence"
AUD.mkdir(exist_ok=True); EV.mkdir(exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
handler=functools.partial(Q, directory=str(ROOT))
class S(socketserver.ThreadingTCPServer): allow_reuse_address=True; daemon_threads=True
srv=S(("127.0.0.1",0), handler); threading.Thread(target=srv.serve_forever, daemon=True).start(); base=f"http://127.0.0.1:{srv.server_address[1]}"
res={"renders":{}, "voice_lines":None}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--autoplay-policy=no-user-gesture-required'])
    pg=b.new_page()
    cons=[]; errs=[]; pg.on("console", lambda m: cons.append({"type":m.type,"text":m.text[:300]})); pg.on("pageerror", lambda e: errs.append(str(e)[:400]))
    pg.goto(base+"/verify/audio-offline.html", wait_until="load", timeout=90000)
    t0=time.time()
    while time.time()-t0<30:
        if pg.evaluate("() => window.verify && window.verify.ready"): break
        time.sleep(.2)
    res["voice_lines"]=pg.evaluate("() => window.verify.voiceLines.map(v=>({act:v.act,start:v.start,duration:v.duration,text:v.text,phonemes:v.phonemes}))")
    jobs=[]
    names=["act0_genesis","act1_awakening","act2_orbit","act3_rift","act4_eternity"]
    for i,n in enumerate(names): jobs.append((f"offline_{n}.wav", {"act":i,"seconds":14,"includeVoice":True,"sampleRate":48000}, f"verify/audio/{n}.wav"))
    for i,n in enumerate(names):
        dur=res["voice_lines"][i]["duration"]; secs=round(float(dur)+1.8,3)
        jobs.append((f"offline_voice_{n}.wav", {"act":i,"seconds":secs,"includeVoice":True,"voiceOnly":True,"sampleRate":48000}, f"verify/audio/voice_{n}.wav"))
    d2=res["voice_lines"][2]["duration"]
    jobs.append(("offline_voice_act2_orbit_dry.wav", {"act":2,"seconds":round(float(d2)+1.6,3),"includeVoice":True,"voiceOnly":True,"voiceDry":True,"sampleRate":48000}, "verify/audio/voice_act2_orbit_dry.wav"))
    jobs.append(("offline_act2_orbit_novoice.wav", {"act":2,"seconds":14,"includeVoice":False,"sampleRate":48000}, "verify/audio/act2_orbit_novoice.wav"))
    for fname, opts, ref in jobs:
        ts=time.time()
        b64=pg.evaluate("(o) => window.verify.renderBase64(o)", opts)
        data=base64.b64decode(b64)
        (AUD/fname).write_bytes(data)
        h=hashlib.sha256(data).hexdigest()
        refh=hashlib.sha256((ROOT/ref).read_bytes()).hexdigest() if (ROOT/ref).exists() else None
        res["renders"][fname]={"opts":opts,"bytes":len(data),"sha256":h,"ref":ref,"ref_sha256":refh,"identical_to_repo_artifact":h==refh,"render_s":round(time.time()-ts,2)}
        print(fname, len(data), "sha", h[:12], "identical", h==refh, "t", res["renders"][fname]["render_s"], flush=True)
    res["console"]=cons; res["page_errors"]=errs
    b.close()
srv.shutdown()
(EV/"audio_renders.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
print("done; console:", cons[:3], "errs:", errs[:3])
