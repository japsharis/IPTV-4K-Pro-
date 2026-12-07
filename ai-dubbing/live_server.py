"""Private, bounded, experimental VOD dubbing service. Never expose directly."""
import os, time, secrets, tempfile, threading, subprocess, math, shutil, hmac, re
from pathlib import Path
from urllib.parse import urlsplit
from dataclasses import dataclass, field
import requests
from flask import Flask, request, jsonify, Response, send_file, abort
import numpy as np
import soundfile as sf

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16384
KEY = os.environ.get("SARVAM_API_KEY", "")
TOKEN = os.environ.get("JAPZ_DUB_TOKEN", "")
PORT = int(os.environ.get("JAPZ_DUB_PORT", "8765"))
ORIGINS = {x.strip().rstrip("/") for x in os.environ.get("JAPZ_SOURCE_ORIGINS", "").split(",") if x.strip()}
MAX_SECONDS = min(14400, max(12, int(os.environ.get("JAPZ_MAX_DUB_SECONDS", "600"))))
CHUNK = 12
LANGS = {"ta-IN","en-IN","hi-IN","ml-IN","te-IN","kn-IN","bn-IN","mr-IN","gu-IN","pa-IN"}
jobs = {}
lock = threading.RLock()
model = None

@dataclass
class Job:
    id: str
    source: str
    start: float
    end: float
    target: str
    folder: Path
    internal: str = field(default_factory=lambda: secrets.token_urlsafe(32))
    segments: list = field(default_factory=list)
    consumed: int = -1
    touch: float = field(default_factory=time.monotonic)
    stop: bool = False
    done: bool = False
    error: str = ""
    translated: int = 0
    silent: int = 0
    worker_done: bool = False

def auth():
    if not TOKEN or not hmac.compare_digest(request.headers.get("Authorization",""), "Bearer "+TOKEN):
        abort(401)

def getjob(sid):
    with lock:
        job=jobs.get(sid)
        if not job or job.stop: abort(404)
        job.touch=time.monotonic()
        return job

def origin(url):
    u=urlsplit(url)
    if u.scheme not in ("http","https") or not u.hostname or u.username or u.password or u.fragment:
        raise ValueError("source")
    return u.scheme+"://"+u.netloc

def run(args, timeout=180):
    subprocess.run(args, check=True, timeout=timeout, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def ff(*args):
    run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y",*map(str,args)])

def api(path, **kwargs):
    response=requests.post("https://api.sarvam.ai"+path,headers={"api-subscription-key":KEY},timeout=(10,75),**kwargs)
    response.raise_for_status()
    return response

def separate(wav):
    global model
    import torch
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    device=os.environ.get("JAPZ_DUB_DEVICE","cuda" if torch.cuda.is_available() else "cpu")
    if model is None:
        model=get_model("htdemucs").to(device).eval()
    x,sr=sf.read(wav,dtype="float32",always_2d=True)
    if sr!=44100 or x.shape[1]!=2: raise ValueError("audio format")
    t=torch.from_numpy(x.T.copy()).to(device)
    ref=t.mean(0); mu=ref.mean(); sigma=ref.std().clamp(min=1e-5)
    with torch.inference_mode():
        stems=apply_model(model,((t-mu)/sigma)[None],device=device,shifts=0,split=True,progress=False)[0]
    vocal=(stems[model.sources.index("vocals")]*sigma+mu).detach().cpu().numpy().T
    return x, vocal

def synthesize(job, folder, vocals, duration):
    voice=folder/"voice.wav"
    sf.write(voice,vocals,44100)
    asr=folder/"asr.wav"
    ff("-i",voice,"-ac",1,"-ar",16000,asr)
    with asr.open("rb") as f:
        info=api("/speech-to-text",files={"file":("voice.wav",f,"audio/wav")},data={"model":"saaras:v3","language_code":"unknown","with_timestamps":"true","mode":"verbatim"}).json()
    text=info.get("transcript","").strip()
    if not text: return None
    lang=info.get("language_code")
    if lang==job.target: return None
    ts=info.get("timestamps") or {}
    words=ts.get("words") or []
    starts=ts.get("start_time_seconds") or []
    ends=ts.get("end_time_seconds") or []
    if not words or not (len(words)==len(starts)==len(ends)): raise ValueError("No aligned phrases")
    mixed=np.zeros((len(vocals),2),dtype=np.float32)
    for n,(phrase,start,end) in enumerate(zip(words,starts,ends)):
        if job.stop: raise InterruptedError()
        start=max(0,float(start));end=min(duration,float(end));span=end-start
        if not str(phrase).strip() or span<.25: continue
        if len(phrase)>1000: raise ValueError("phrase too long")
        result=api("/translate",json={"input":phrase,"source_language_code":lang if lang in LANGS else "auto","target_language_code":job.target,"model":"mayura:v1","mode":"modern-colloquial"}).json()
        translated=result["translated_text"].strip()
        if not translated: raise ValueError("empty translation")
        # Reference is the same separated utterance, not a fixed stock voice.
        # No diarization guarantee; overlapping/very short voices may be inaccurate.
        ref=folder/"reference.wav"
        sf.write(ref,vocals[int(start*44100):int(end*44100)],44100)
        output=folder/"clone.mp3"
        with ref.open("rb") as f, api("/voices/clone/stream",files={"ref_audio":("reference.wav",f,"audio/wav")},data={"text":translated,"language_code":job.target,"output_audio_codec":"mp3"},stream=True) as response:
            count=0
            with output.open("wb") as out:
                for part in response.iter_content(65536):
                    if job.stop: raise InterruptedError()
                    count+=len(part)
                    if count>5*1024*1024: raise ValueError("oversize voice")
                    out.write(part)
        raw=folder/"clone.wav"
        ff("-i",output,"-ac",2,"-ar",44100,raw)
        speech,sr=sf.read(raw,dtype="float32",always_2d=True)
        ratio=len(speech)/(44100*span)
        if ratio>1:
            # Match the original phrase slot without shifting subsequent scenes.
            if ratio>3: raise ValueError("translation too long")
            fitted=folder/"fit.wav"
            ff("-i",raw,"-af","atempo="+str(ratio),fitted)
            speech,sr=sf.read(fitted,dtype="float32",always_2d=True)
        first=int(start*44100);last=min(len(mixed),int(end*44100),first+len(speech))
        if last>first: mixed[first:last]+=speech[:last-first]
    if not np.any(mixed): raise ValueError("empty synthesized dialogue")
    return mixed

def make_segment(job, i, start, duration):
    folder=job.folder
    video=folder/"part.mkv";wav=folder/"original.wav";mix=folder/"mixed.wav"
    proxy=f"http://127.0.0.1:{PORT}/internal/{job.id}/{job.internal}"
    # Only the local range proxy can contact the allowlisted remote file.
    ff("-protocol_whitelist","http,tcp","-format_whitelist","mov,matroska,webm,avi","-rw_timeout","20000000","-ss",f"{start:.3f}","-i",proxy,"-t",f"{duration:.3f}","-map","0:v:0","-map","0:a:0","-vf","scale=w='min(1280,iw)':h=-2","-c:v","libx264","-preset","veryfast","-crf",23,"-pix_fmt","yuv420p","-c:a","pcm_s16le","-ar",44100,"-ac",2,video)
    ff("-i",video,"-vn","-ac",2,"-ar",44100,wav)
    original,vocals=separate(wav)
    actual=min(duration,len(original)/44100)
    if actual<.15: raise ValueError("source ended")
    generated=synthesize(job,folder,vocals,actual)
    if generated is None:
        sf.write(mix,original,44100)
    else:
        background=original-vocals
        sf.write(mix,np.clip(background+generated,-.99,.99),44100)
    if job.stop: raise InterruptedError()
    segment=folder/f"{i:06d}.ts"
    ff("-i",video,"-i",mix,"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","192k","-ar",48000,"-t",f"{actual:.3f}","-f","mpegts",segment)
    if segment.stat().st_size==0: raise ValueError("empty segment")
    with lock:
        job.segments.append((actual,segment.name))
        if generated is None: job.silent+=1
        else: job.translated+=1
    return actual

def process(job):
    pos=job.start
    try:
        while pos<job.end-.1:
            with lock:
                if job.stop or time.monotonic()-job.touch>180: break
                i=len(job.segments)
                allowed=i<=job.consumed+3
            if not allowed:
                time.sleep(.4);continue
            actual=make_segment(job,i,pos,min(CHUNK,job.end-pos))
            pos+=actual
            if actual<CHUNK-.2: break
        with lock: job.done=True
    except Exception:
        with lock:
            if not job.stop:job.error="Dubbing processing failed. Return to original audio; check server setup and provider access."
            job.done=True
    finally:
        with lock:job.worker_done=True

@app.post("/v1/session")
def start():
    auth()
    if not KEY: return jsonify(error="AI API key not configured"),503
    data=request.get_json(silent=True) or {}
    try:
        src=data["source"]; target=data["target"]; offset=float(data["position_ms"])/1000; duration=float(data["duration_ms"])/1000
        if data.get("authorized") is not True or not isinstance(src,str) or len(src)>4096 or origin(src) not in ORIGINS or target not in LANGS or not math.isfinite(offset) or not math.isfinite(duration) or not 0<=offset<duration<=43200: raise ValueError()
        if not urlsplit(src).path.lower().endswith((".mp4",".mkv",".webm",".avi",".mov",".m4v")): raise ValueError()
    except (ValueError,TypeError,KeyError):
        return jsonify(error="Use an authorized, allowlisted progressive movie or episode. HLS/DRM and live TV are not supported."),400
    with lock:
        if any(not j.worker_done for j in jobs.values()): return jsonify(error="AI server busy"),409
        sid=secrets.token_urlsafe(32)
        j=Job(sid,src,offset,min(duration,offset+MAX_SECONDS),target,Path(tempfile.mkdtemp(prefix="japz-dub-")))
        jobs[sid]=j
        threading.Thread(target=process,args=(j,),daemon=True).start()
    return jsonify(id=sid,limit_seconds=MAX_SECONDS)

@app.get("/v1/session/<sid>")
def status(sid):
    auth();j=getjob(sid)
    with lock:return jsonify(ready=len(j.segments)>=2 or (j.done and len(j.segments)>0),segments=len(j.segments),translated=j.translated,original=j.silent,done=j.done,error=j.error)

@app.delete("/v1/session/<sid>")
def cancel(sid):
    auth()
    with lock:
        j=jobs.get(sid)
        if j:j.stop=True
    return jsonify(ok=True)

@app.get("/media/<sid>/index.m3u8")
def playlist(sid):
    j=getjob(sid)
    with lock:
        rows=list(j.segments);done=j.done
    if not rows:abort(503)
    # EVENT is append-only; each independently encoded segment resets timestamps.
    lines=["#EXTM3U","#EXT-X-VERSION:3","#EXT-X-TARGETDURATION:14","#EXT-X-MEDIA-SEQUENCE:0","#EXT-X-PLAYLIST-TYPE:EVENT","#EXT-X-START:TIME-OFFSET=0,PRECISE=YES"]
    for i,(duration,name) in enumerate(rows):
        if i:lines.append("#EXT-X-DISCONTINUITY")
        lines.extend([f"#EXTINF:{duration:.3f},",name])
    if done:lines.append("#EXT-X-ENDLIST")
    return Response("\n".join(lines)+"\n",mimetype="application/vnd.apple.mpegurl",headers={"Cache-Control":"no-store"})

@app.get("/media/<sid>/<name>")
def segment(sid,name):
    j=getjob(sid)
    if not re.fullmatch(r"[0-9]{6}\.ts",name):abort(404)
    with lock:
        i=int(name[:-3])
        if i>=len(j.segments) or j.segments[i][1]!=name:abort(404)
        j.consumed=max(j.consumed,i)
    return send_file(j.folder/name,mimetype="video/mp2t",max_age=0)

@app.route("/internal/<sid>/<secret>",methods=["GET","HEAD"])
def internal(sid,secret):
    # Never route /internal through the HTTPS reverse proxy. The per-job token
    # is independent of the public media capability. No redirect following.
    if request.remote_addr not in ("127.0.0.1","::1"):abort(403)
    with lock:
        j=jobs.get(sid)
        if not j or j.stop or not hmac.compare_digest(j.internal,secret):abort(404)
        src=j.source
    session=requests.Session();session.trust_env=False
    headers={"Accept-Encoding":"identity"}
    if request.headers.get("Range"):headers["Range"]=request.headers["Range"]
    try:
        resp=session.request(request.method,src,headers=headers,allow_redirects=False,stream=True,timeout=(10,30))
        if resp.status_code not in (200,206,416):
            resp.close();session.close();abort(502)
    except requests.RequestException:
        session.close();abort(502)
    def body():
        try:
            if request.method!="HEAD":
                for chunk in resp.iter_content(65536):
                    if j.stop:break
                    yield chunk
        finally:resp.close();session.close()
    from flask import stream_with_context
    return Response(stream_with_context(body()),status=resp.status_code,headers={k:v for k,v in resp.headers.items() if k.lower() in ("content-length","content-range","content-type","accept-ranges")})

def cleanup():
    while True:
        time.sleep(10)
        with lock:
            for sid,j in list(jobs.items()):
                if time.monotonic()-j.touch>180:j.stop=True
                if j.stop and j.worker_done:
                    shutil.rmtree(j.folder,ignore_errors=True);jobs.pop(sid,None)

if __name__=="__main__":
    if not KEY or len(TOKEN)<32 or not ORIGINS:raise SystemExit("Configure SARVAM_API_KEY, JAPZ_DUB_TOKEN (32+ chars), JAPZ_SOURCE_ORIGINS")
    import logging
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    threading.Thread(target=cleanup,daemon=True).start()
    app.run(host="127.0.0.1",port=PORT,threaded=True,debug=False,use_reloader=False)
