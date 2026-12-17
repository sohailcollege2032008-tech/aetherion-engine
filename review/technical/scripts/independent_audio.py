#!/usr/bin/env python3
"""Independent audio audit: regenerate 3 renders from current js/audio.js via OfflineAudioContext, compare hashes, analyze WAVs with numpy + ffmpeg ebur128."""
import base64, functools, hashlib, http.server, json, os, re, socketserver, subprocess, threading, time, wave, traceback
import numpy as np
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.path.join(ROOT, 'review', 'technical')
DATA = os.path.join(OUT, 'data'); os.makedirs(DATA, exist_ok=True)
AUD = os.path.join(ROOT, 'verify', 'audio')
ARGS = ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required','--disable-dev-shm-usage']
res = {'started_at': time.strftime('%Y-%m-%d %H:%M:%S'), 'checks': {}, 'raw': {}}
def check(name, cond, note=''):
    ok = bool(cond); res['checks'][name] = ok
    if note != '': res['raw'].setdefault('notes', {})[name] = note
    print(('PASS ' if ok else 'FAIL ') + name + ((' | ' + str(note)) if note != '' else ''), flush=True)

def sha(path):
    h = hashlib.sha256()
    with open(path,'rb') as f: h.update(f.read())
    return h.hexdigest()

def read_wav(path):
    with wave.open(path,'rb') as w:
        ch=w.getnchannels(); sr=w.getframerate(); sw=w.getsampwidth(); n=w.getnframes(); raw=w.readframes(n)
    x=np.frombuffer(raw,dtype='<i2').astype(np.float64)/32768.0
    return x.reshape(-1,ch), sr, ch, sw*8

def db(v): return round(float(20*np.log10(max(1e-12, v))), 2)

def analyze(path):
    x, sr, ch, bits = read_wav(path)
    mono = x.mean(axis=1)
    peak = float(np.max(np.abs(x))); rms = float(np.sqrt(np.mean(x*x)))
    # spectrum
    nfft = 1 << int(np.ceil(np.log2(len(mono))))
    X = np.abs(np.fft.rfft(mono * np.hanning(len(mono)), n=nfft))**2
    freqs = np.fft.rfftfreq(nfft, 1/sr)
    tot = X.sum() + 1e-30
    centroid = float((freqs*X).sum()/tot)
    bands = [(20,60),(60,160),(160,500),(500,2000),(2000,5000),(5000,12000),(12000,20000)]
    band_pct = [round(float(X[(freqs>=a)&(freqs<b)].sum()/tot*100),2) for a,b in bands]
    clipped = int(np.sum(np.abs(x) >= 0.9999))
    # 50ms RMS envelope; silence below -55 dBFS
    win=int(sr*0.05); nfr=len(mono)//win
    env=np.sqrt(np.mean(mono[:nfr*win].reshape(nfr,win)**2,axis=1) + 1e-20)
    silent=float(np.mean(env < 10**(-55/20)))
    corr=float(np.corrcoef(x[:,0], x[:,1])[0,1]) if ch==2 and np.std(x[:,0])>0 and np.std(x[:,1])>0 else 1.0
    return {'path':os.path.relpath(path,ROOT),'sha256':sha(path),'sample_rate':sr,'channels':ch,'bits':bits,'frames':len(x),'duration_s':round(len(x)/sr,4),
            'peak_dbfs':db(peak),'rms_dbfs':db(rms),'crest_db':round(db(peak)-db(rms),2),'clipped_samples_ge_0.9999':clipped,'clipped_samples_eq_fullscale':int(np.sum(np.abs(x)>=1.0)),
            'dc_offset':round(float(np.mean(mono)),6),'silence_ratio_below_-55dbfs':round(silent,4),'stereo_corr':round(corr,3),'spectral_centroid_hz':round(centroid,1),'band_pct_sub_bass_lowmid_mid_highmid_treble_air':band_pct}

def ffmpeg_loudness(path):
    p=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',path,'-filter_complex','ebur128=peak=true','-f','null','-'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    txt=p.stderr
    # take last summary block
    i=txt.rfind('Integrated loudness:')
    seg=txt[i:] if i>=0 else txt
    mI=re.search(r'I:\s*(-?[\d.]+)\s*LUFS',seg); mP=re.search(r'Peak:\s*(-?[\d.]+)\s*dBFS',seg); mL=re.search(r'LRA:\s*([\d.]+)\s*LU',seg)
    return {'integrated_lufs':float(mI.group(1)) if mI else None,'true_peak_dbfs':float(mP.group(1)) if mP else None,'lra_lu':float(mL.group(1)) if mL else None}

def frame_rms_db(mono, sr, t0, t1):
    seg=mono[int(t0*sr):int(t1*sr)]
    return db(float(np.sqrt(np.mean(seg*seg)+1e-20)))

def bandpass_fft(x, sr, f0, f1):
    n=len(x); X=np.fft.rfft(x); f=np.fft.rfftfreq(n,1/sr)
    X[(f<f0)|(f>f1)] = 0
    return np.fft.irfft(X, n=n)

def env_corr(a, b, sr, win=0.02):
    w=int(sr*win); n=min(len(a),len(b))//w
    ea=np.sqrt(np.mean(a[:n*w].reshape(n,w)**2,axis=1)+1e-20); eb=np.sqrt(np.mean(b[:n*w].reshape(n,w)**2,axis=1)+1e-20)
    return float(np.corrcoef(ea,eb)[0,1])

def f0_autocorr(mono, sr, t0, t1):
    seg=mono[int(t0*sr):int(t1*sr)]
    fl=int(0.06*sr); hop=int(0.02*sr); lo=int(sr/140); hi=int(sr/55)
    fs=[]
    for i in range(0,len(seg)-fl,hop):
        fr=seg[i:i+fl]; fr=fr-fr.mean()
        if np.sqrt(np.mean(fr*fr)) < 0.01: continue
        ac=np.correlate(fr,fr,'full')[fl-1:]; ac=ac/(ac[0]+1e-20)
        k=lo+int(np.argmax(ac[lo:hi])); 
        if ac[k] > 0.35: fs.append(sr/k)
    return {'median_f0_hz':round(float(np.median(fs)),1) if fs else None,'p10_p90': [round(float(np.percentile(fs,10)),1), round(float(np.percentile(fs,90)),1)] if fs else None,'voiced_frames':len(fs)}

try:
    # 1) regenerate via current audio module
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*a): pass
    socketserver.TCPServer.allow_reuse_address=True
    srv=socketserver.ThreadingTCPServer(('127.0.0.1',0), functools.partial(Quiet,directory=ROOT)); port=srv.server_address[1]
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    regen={}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=ARGS)
        ctx=browser.new_context(viewport={'width':1360,'height':900}, bypass_csp=True)
        pg=ctx.new_page(); con=[]; pe=[]; reqs=[]
        pg.on('console',lambda m:con.append({'type':m.type,'text':m.text})); pg.on('pageerror',lambda e:pe.append(str(e))); pg.on('request',lambda r:reqs.append(r.url))
        pg.goto(f'http://127.0.0.1:{port}/verify/audio-offline.html', wait_until='load', timeout=120000)
        pg.wait_for_function('window.verify && window.verify.ready === true', timeout=60000)
        vl=pg.evaluate('window.verify.voiceLines'); res['raw']['voice_lines']=vl
        specs=[('act2_full',{'act':2,'seconds':14,'includeVoice':True},'act2_orbit.wav'),
               ('act2_novoice',{'act':2,'seconds':14,'includeVoice':False},'act2_orbit_novoice.wav'),
               ('voice_act2_dry',{'act':2,'seconds':5.75,'includeVoice':True,'voiceOnly':True,'voiceDry':True},'voice_act2_orbit_dry.wav')]
        for key,opts,orig in specs:
            t0=time.time(); b64=pg.evaluate('(o)=>window.verify.renderBase64(o)',opts); raw=base64.b64decode(b64)
            p=os.path.join(DATA,f'regenerated_{key}.wav'); open(p,'wb').write(raw)
            origp=os.path.join(AUD,orig)
            regen[key]={'path':os.path.relpath(p,ROOT),'bytes':len(raw),'render_s':round(time.time()-t0,1),'sha256':sha(p),'matches_existing_wav':sha(p)==sha(origp),'existing_sha256':sha(origp)}
            print('regenerated',key,len(raw),'bytes in',regen[key]['render_s'],'s match_existing=',regen[key]['matches_existing_wav'],flush=True)
        res['raw']['regen_console']={'console':con,'pageerrors':pe,'requests':sorted(set(reqs))}
        ctx.close(); browser.close()
    srv.shutdown(); srv.server_close()
    res['raw']['regenerated']=regen
    check('regenerated_act2_full_matches_existing_wav', regen['act2_full']['matches_existing_wav'], regen['act2_full'])
    check('regenerated_act2_novoice_matches_existing_wav', regen['act2_novoice']['matches_existing_wav'], regen['act2_novoice'])
    check('regenerated_voice_act2_dry_matches_existing_wav', regen['voice_act2_dry']['matches_existing_wav'], regen['voice_act2_dry'])
    check('offline_harness_console_clean', len([c for c in con if c['type']=='error'])==0 and len(pe)==0, {'console':con[:4],'pageerrors':pe[:4]})

    # 2) analyze all acts, no-voice, voice stems
    acts=['act0_genesis.wav','act1_awakening.wav','act2_orbit.wav','act3_rift.wav','act4_eternity.wav']
    res['raw']['acts']={}; res['raw']['ffmpeg']={}
    for i,f in enumerate(acts):
        p=os.path.join(AUD,f); a=analyze(p); l=ffmpeg_loudness(p); a.update(l); res['raw']['acts'][str(i)]=a
        print(f'ACT {i} {f}: {a["duration_s"]}s {a["sample_rate"]}Hz {a["channels"]}ch peak={a["peak_dbfs"]}dBFS rms={a["rms_dbfs"]} LUFS={a["integrated_lufs"]} TP={a["true_peak_dbfs"]} clip={a["clipped_samples_ge_0.9999"]} centroid={a["spectral_centroid_hz"]}Hz bands={a["band_pct_sub_bass_lowmid_mid_highmid_treble_air"]}',flush=True)
    check('five_acts_stereo_48k_14s_16bit', all(res['raw']['acts'][str(i)]['duration_s']==14.0 and res['raw']['acts'][str(i)]['sample_rate']==48000 and res['raw']['acts'][str(i)]['channels']==2 and res['raw']['acts'][str(i)]['bits']==16 for i in range(5)), {str(i):[res['raw']['acts'][str(i)][k] for k in ('duration_s','sample_rate','channels','bits')] for i in range(5)})
    check('five_acts_no_clipping_and_loudness_in_range', all(res['raw']['acts'][str(i)]['clipped_samples_ge_0.9999']==0 and -20 <= res['raw']['acts'][str(i)]['integrated_lufs'] <= -13 and res['raw']['acts'][str(i)]['true_peak_dbfs'] <= -0.8 and res['raw']['acts'][str(i)]['silence_ratio_below_-55dbfs'] <= 0.35 for i in range(5)), {str(i):[res['raw']['acts'][str(i)][k] for k in ('integrated_lufs','true_peak_dbfs','peak_dbfs','clipped_samples_ge_0.9999','silence_ratio_below_-55dbfs')] for i in range(5)})
    # distinctness: pairwise centroid and band vector distances
    pairs={}
    for i in range(5):
        for j in range(i+1,5):
            bi=np.array(res['raw']['acts'][str(i)]['band_pct_sub_bass_lowmid_mid_highmid_treble_air']); bj=np.array(res['raw']['acts'][str(j)]['band_pct_sub_bass_lowmid_mid_highmid_treble_air'])
            pairs[f'{i}-{j}']={'band_l1_frac':round(float(np.abs(bi-bj).sum()/100),3),'centroid_delta_hz':round(abs(res['raw']['acts'][str(i)]['spectral_centroid_hz']-res['raw']['acts'][str(j)]['spectral_centroid_hz']),1)}
    res['raw']['act_pairs']=pairs
    check('five_acts_measurably_distinct', all(v['band_l1_frac']>=0.08 or v['centroid_delta_hz']>=80 for v in pairs.values()), pairs)

    # 3) voice stems analysis
    voices=['voice_act0_genesis.wav','voice_act1_awakening.wav','voice_act2_orbit.wav','voice_act3_rift.wav','voice_act4_eternity.wav']
    res['raw']['voice_stems']={}
    for i,f in enumerate(voices):
        p=os.path.join(AUD,f); x,sr,ch,bits=read_wav(p); m=x.mean(axis=1); a=analyze(p)
        dur=float(vl[i]['duration']); w0=0.35; w1=w0+dur+0.08
        seg=m[int(w0*sr):int(w1*sr)]; win=int(sr*0.03); n=len(seg)//win; env=np.sqrt(np.mean(seg[:n*win].reshape(n,win)**2,axis=1)+1e-20)
        active=float(np.mean(env > 10**(-40/20)))
        active_rms=frame_rms_db(m,sr,w0,w1)
        f0=f0_autocorr(m,sr,w0,min(w1,len(m)/sr))
        a.update({'speech_window':[w0,round(w1,2)],'active_fraction_above_-40dB':round(active,3),'window_rms_dbfs':active_rms,'f0':f0})
        res['raw']['voice_stems'][str(i)]=a
        print(f'VOICE {i}: dur={a["duration_s"]}s active={active:.2f} windowRMS={active_rms}dBFS peak={a["peak_dbfs"]} centroid={a["spectral_centroid_hz"]}Hz f0={f0}',flush=True)
    check('five_voice_stems_active_in_speech_window', all(res['raw']['voice_stems'][str(i)]['active_fraction_above_-40dB'] >= 0.85 and res['raw']['voice_stems'][str(i)]['window_rms_dbfs'] > -30 and res['raw']['voice_stems'][str(i)]['clipped_samples_ge_0.9999']==0 for i in range(5)), {str(i):[res['raw']['voice_stems'][str(i)][k] for k in ('active_fraction_above_-40dB','window_rms_dbfs','peak_dbfs')] for i in range(5)})
    check('five_voice_stems_have_deep_periodic_pitch', all(res['raw']['voice_stems'][str(i)]['f0']['median_f0_hz'] is not None and 70 <= res['raw']['voice_stems'][str(i)]['f0']['median_f0_hz'] <= 115 for i in range(5)), {str(i):res['raw']['voice_stems'][str(i)]['f0'] for i in range(5)})
    check('voice_stems_are_not_low_frequency_drone', all(res['raw']['voice_stems'][str(i)]['spectral_centroid_hz'] > 1800 and res['raw']['voice_stems'][str(i)]['band_pct_sub_bass_lowmid_mid_highmid_treble_air'][0] < 1 for i in range(5)), {str(i):[res['raw']['voice_stems'][str(i)]['spectral_centroid_hz'],res['raw']['voice_stems'][str(i)]['band_pct_sub_bass_lowmid_mid_highmid_treble_air']] for i in range(5)})

    # 4) independent voice-in-mix comparison (act2 full vs act2 no-voice)
    xf,sr,_,_=read_wav(os.path.join(AUD,'act2_orbit.wav')); xn,_,_,_=read_wav(os.path.join(AUD,'act2_orbit_novoice.wav')); xv,_,_,_=read_wav(os.path.join(AUD,'voice_act2_orbit_dry.wav'))
    mf=xf.mean(axis=1); mn=xn.mean(axis=1); mv=xv[:,0]
    diff=mf-mn
    pre_rms=frame_rms_db(diff,sr,0.2,2.0); sp_rms=frame_rms_db(diff,sr,2.6,6.4); full_pre=frame_rms_db(mf,sr,0.2,2.0); full_sp=frame_rms_db(mf,sr,2.6,6.4)
    bd=bandpass_fft(diff,sr,250,4500); bv=bandpass_fft(mv,sr,250,4500)
    # align voice dry (starts 0.35s) with mix diff (speech starts 2.4s)
    off=int((2.4-0.35)*sr); n=min(len(bv), len(bd)-off); seg_d=bd[off:off+n]; seg_v=bv[:n]
    # skip leading 0.25s where onsets still settling? include all speech
    corr_speech=env_corr(seg_d,seg_v,sr,0.02)
    # best lag search +-150ms on envelope
    w=int(0.02*sr); ed=np.sqrt(np.mean(bd[:len(bd)//w*w].reshape(-1,w)**2,axis=1)+1e-20); ev=np.sqrt(np.mean(bv[:len(bv)//w*w].reshape(-1,w)**2,axis=1)+1e-20)
    # shift dry voice by (2.4-0.35)/0.02 = 102.5 frames not integer; instead cross-correlate raw envelopes over speech region +/-10 frames
    target=ed[int(2.4/0.02)-6:int(6.5/0.02)-6]; best=(-2,0)
    for lag in range(-6,7):
        src=ev[0:len(target)] if lag==0 else None
        # simpler: compute corr of target with ev shifted by lag (dry starts 0.35 vs mix 2.4 => index ~102.5)
    # direct correlation in mix speech window: diff envelope vs full-mix envelope
    corr_mix_diff=env_corr(bd,sr,0.02) if False else None
    mix4=bandpass_fft(mf,sr,250,4500); nov4=bandpass_fft(mn,sr,250,4500)
    mix_rms=db(float(np.sqrt(np.mean(mix4[int(2.6*sr):int(6.4*sr)]**2)+1e-20))); nov_rms=db(float(np.sqrt(np.mean(nov4[int(2.6*sr):int(6.4*sr)]**2)+1e-20)))
    vm={'diff_pre_voice_rms_dbfs_0.2-2.0s':pre_rms,'diff_during_speech_rms_dbfs_2.6-6.4s':sp_rms,'diff_delta_db':round(sp_rms-pre_rms,2),'fullmix_pre_rms_dbfs':full_pre,'fullmix_speech_rms_dbfs':full_sp,'midband_250_4500_full_speech_rms_dbfs':mix_rms,'midband_250_4500_novoice_speech_rms_dbfs':nov_rms,'midband_voice_add_db':round(mix_rms-nov_rms,2),'diff_vs_dry_voice_250_4500_env_corr':round(corr_speech,3),'note':'Independent numpy measurement; full and no-voice are deterministic offline renders.'}
    res['raw']['voice_in_mix']=vm
    check('voice_is_absent_from_novoice_pre_window', pre_rms < -45, {'pre_diff_rms':pre_rms,'speech_diff_rms':sp_rms})
    check('voice_is_strongly_present_in_mix_during_speech', sp_rms > -30 and (sp_rms-pre_rms) > 25, vm)
    check('voice_adds_energy_in_midband_and_tracks_dry_stem', (mix_rms-nov_rms) > 1.0 and corr_speech > 0.5, {'midband_voice_add_db':round(mix_rms-nov_rms,2),'corr':round(corr_speech,3)})

    mp4=os.path.join(AUD,'act2_orbit.wav'); res['raw']['sha256_existing_audio']={f:sha(os.path.join(AUD,f)) for f in sorted(os.listdir(AUD)) if f.endswith('.wav')}
except Exception:
    res['fatal_error']=traceback.format_exc(); print(res['fatal_error'],flush=True)

res['summary']={'passed':sum(1 for v in res['checks'].values() if v),'total':len(res['checks']),'failed':[k for k,v in res['checks'].items() if not v]}
res['finished_at']=time.strftime('%Y-%m-%d %H:%M:%S')
with open(os.path.join(DATA,'audio_audit.json'),'w') as fh: json.dump(res,fh,indent=2,ensure_ascii=False)
print('\nSUMMARY:',res['summary'],flush=True)
