"""Local-only, single worker web studio for AI-Cover-Skill."""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field
from _paths import PKG_ROOT as ROOT, models_dir, manifest, physical_nvidia_gpu, venv_python_path
from install import MODES
from voice_presets import PRESETS

DATA = ROOT / ".studio"
DATA.mkdir(exist_ok=True)
MODELS = {m["id"]: m["files"] for m in manifest()["models"]}
HOST = "127.0.0.1:7865"
GPU = physical_nvidia_gpu()
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
lock = threading.Lock()
job = {}
env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1",
           OMP_NUM_THREADS="4", MKL_NUM_THREADS="4")
env.pop("AI_COVER_SELFTEST", None)


def runtime():
    path = ROOT / ".studio-python"
    return venv_python_path() or (path.read_text(encoding="utf-8-sig").strip()
                                  if path.is_file() else sys.executable)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf8")
    tmp.replace(path)


def locate(key):
    if not re.fullmatch("[a-f0-9]{32}", key) or not (DATA/key).is_dir():
        raise HTTPException(404, "找不到这条本地记录")
    return DATA/key


@app.middleware("http")
async def local_only(req: Request, call_next):
    if (req.headers.get("host") != HOST or req.headers.get("origin", "http://"+HOST) != "http://"+HOST
            or req.headers.get("sec-fetch-site") == "cross-site"
            or (req.method == "POST" and req.headers.get("x-studio") != "1")):
        return PlainTextResponse("Local requests only", 403)
    resp = await call_next(req)
    resp.headers.update({"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                         "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; media-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'"})
    return resp


@app.get("/")
def home():
    return FileResponse(ROOT/"web/index.html")


@app.get("/assets/{name}")
def asset(name: Literal["app.js", "style.css", "icon.svg"]):
    return FileResponse(ROOT/"web"/name, media_type="text/javascript" if name.endswith("js") else "text/css" if name.endswith("css") else "image/svg+xml")


def missing(key):
    total = 0
    for f in MODELS[key]:
        path = models_dir()/f["path"]
        if not path.is_file() or path.stat().st_size != f["size_bytes"]:
            total += f["size_bytes"]
    return total


@app.get("/api/status")
def status():
    mods = "torch torchaudio faiss transformers librosa torchcrepe torchfcpe pedalboard pyloudnorm soundfile soxr demucs omegaconf ml_collections rotary_embedding_torch beartype noisereduce onnxruntime numpy scipy click einops"
    have = []
    try:
        probe = subprocess.check_output([runtime(), "-c",
            "from importlib.util import find_spec;print(' '.join(i for i in '"+mods+"'.split() if find_spec(i)))"],
            timeout=10, cwd=ROOT)
        have = probe.decode().split()
    except (OSError, subprocess.SubprocessError):
        pass
    ff = shutil.which("ffmpeg")
    try:
        rubber = bool(ff and b"rubberband" in subprocess.check_output(
            [ff, "-hide_banner", "-filters"], stderr=subprocess.DEVNULL, timeout=5))
    except (OSError, subprocess.SubprocessError):
        rubber = False
    modes = {}
    for mode in ("lite", "standard", "pro"):
        required = mods.split()[:11] + ["numpy","scipy","click","einops","onnxruntime"] + (["demucs"] if mode == "lite" else mods.split()[12:16])
        if mode == "pro":
            required.append("noisereduce")
        modes[mode] = dict(deps=sorted(set(required)-set(have)),
                           bytes=sum(missing(k) for k in MODES[mode]["models"]))
    return dict(gpu=GPU, modes=modes, ffmpeg=bool(ff), rubber=rubber,
                python=".".join(map(str, sys.version_info[:2])), lyrics=missing("lyrics-zh"),
                onnx="onnxruntime" in have, disk=round(shutil.disk_usage(DATA).free/1e9, 1),
                voices={k:dict(bytes=missing("voice-"+k), pitch=v[1]) for k,v in PRESETS.items()})


@app.post("/api/upload")
async def upload(request: Request, name: str):
    ext = Path(name).suffix.lower()
    limit = 150*1024**2
    if ext not in (".wav", ".flac", ".mp3") or not 0 < int(request.headers.get("content-length",0)) <= limit:
        raise HTTPException(400, "请选择 150 MB 以内的 MP3、WAV 或 FLAC")
    folder = DATA/uuid.uuid4().hex
    folder.mkdir()
    file = folder/("song"+ext)
    try:
        with file.open("xb") as out:
            async for chunk in request.stream():
                if out.tell()+len(chunk) > limit:
                    raise HTTPException(413, "文件过大")
                out.write(chunk)
        with file.open("rb") as stream:
            head = stream.read(12)
        if not (head.startswith((b"ID3", b"fLaC")) or head[8:12] == b"WAVE"
                or (len(head)>1 and head[0]==255 and head[1]&224==224)):
            raise HTTPException(400, "无法识别音频格式，请重新导出")
        save(folder/"song.json", dict(name=Path(name).name[:150], file=file.name))
    except BaseException:
        file.unlink(missing_ok=True)
        raise
    return {"id":folder.name}


class Task(BaseModel):
    action: Literal["install","lyrics_model","preview","full","legato","soften","sustain","restore","lyrics"]
    mode: Literal["lite","standard","pro"] = "lite"
    voice: str = "quill"
    song: str = ""
    parent: str = ""
    reference: str = ""
    start: float = Field(0, ge=0, le=1800)
    end: float = Field(0, ge=0, le=1800)
    stable: float = Field(0, ge=0, le=1800)
    duration: float = Field(20, ge=15, le=30)
    pitch: int = Field(0, ge=-12, le=12)
    soft: bool = True
    text: str = Field("", max_length=120)


def run(folder, label, script, *args, py=None):
    job.update(stage=label)
    cmd = [py or runtime(), "-B", str(ROOT/"scripts"/(script+".py")), *map(str,args)]
    with (folder/"run.log").open("a", encoding="utf8") as log:
        with subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, encoding="utf8", errors="replace") as proc:
            for line in proc.stdout:
                log.write(line)
                log.flush()
                for token,stage in [("separate", "分离人声与伴奏"), ("rvc_convert", "转换音色"),
                                    ("audio_post", "对齐人声"), ("shift.py", "调整音高"),
                                    ("finish.py","柔化伴奏"), ("mix_master","混音与母带"), ("verify_mix","检查成品")]:
                    if token in line and ".py" in line and script in ("trial","pipeline"):
                        job.update(stage=stage)
            if proc.wait():
                raise ValueError(label+"未完成，请查看运行记录")


def song_file(key):
    d = locate(key)
    return d/read(d/"song.json")["file"]


def convert(folder, t):
    preview = t.action == "preview"
    out = folder/"output"
    mode = "standard" if preview and t.mode=="pro" else t.mode
    args = ["--input",song_file(t.song),"--mode",mode,"--pitch",t.pitch,
            "--out-dir",out,"--retries",0,"--voices" if preview else "--voice",t.voice]
    if preview:
        args += ["--start",t.start,"--duration",t.duration]
    if t.soft:
        args += ["--finish","k"]
    run(folder, "准备音频", "trial" if preview else "pipeline", *args)
    d = out/f"{t.voice}_p{t.pitch:+d}" if preview else out
    work = out/"work"
    mix = d/"mix" if preview else work/"mix"
    backing = (d/"shift" if preview else work/"mix_shift") if t.pitch%12 else mix
    sep = work/"sep" if preview else out/"sep"
    stem = "clip" if preview else "song"
    source = sep/"htdemucs"/stem/"vocals.wav" if mode=="lite" else (
        sep/stem/"vocals.wav" if preview and not t.soft else sep/"kara/vocals/Vocals.wav")
    report = read(out/("trial_report.json" if preview else "report.json"))
    tracks = d/"finish" if t.soft else mix
    paths = dict(lead=tracks/"lead.wav", inst=(tracks if t.soft else backing)/"inst.wav",
                 harm=backing/"harm.wav", source=source, audio=d/("preview.wav" if preview else "master.wav"))
    info = {k:str(v.relative_to(DATA)) for k,v in paths.items()}
    info.update(flags=report["eq_flags"], profile=report["mix_profile"] if preview else report["params"]["mix_profile"],
                kind=t.action, start=t.start if preview else 0, soft=t.soft, mode=t.mode, pitch=t.pitch,
                voice=t.voice, song=t.song, name=read(locate(t.song)/"song.json")["name"])
    return info


def refine(folder, t):
    info = read(locate(t.parent)/"result.json")
    lead,inst,harm,source = [DATA/info[k] for k in ("lead","inst","harm","source")]
    dest = folder/"edit"
    if t.action in ("lyrics","restore"):
        ref_dir = locate(t.reference)
        if (ref_dir/"result.json").is_file():
            other = read(ref_dir/"result.json")
            if t.parent == t.reference or any(other[k] != info[k] for k in
                    ("song","voice","pitch","start","seconds")):
                raise ValueError("请使用同一首歌、同一音色、同一音高和相同时间范围的版本")
            ref = DATA/other["lead"]
        else:
            ref = song_file(t.reference)
        if t.action=="restore":
            run(folder,"检查并回退异常片段","vocal_guard","--lead",lead,"--safe-lead",ref,"--out-dir",dest)
        else:
            lines = folder/"lyrics.json"
            save(lines,[dict(start=t.start,end=t.end,text=t.text)])
            run(folder,"对齐中文歌词","lyric_repair","--source",source,"--base",lead,
                "--alternate",ref,"--lyrics",lines,"--model-dir",models_dir()/"lyrics","--out-dir",dest)
    else:
        times = [t.start,t.stable,t.end] if t.action=="sustain" else [t.start,t.end]
        run(folder,"精修选区","finish","--local-only","--lead",lead,"--inst",inst,"--source",source,
            "--pitch",info["pitch"],"--out-dir",dest,"--"+t.action,":".join(map(str,times)))
    changes = None
    if t.action=="restore":
        changes = len(read(dest/"guard.json")["events"])
    if t.action=="lyrics":
        changes = sum(row["selected"] for row in read(dest/"alignment.json"))
    info["changes"] = changes
    audio = folder/"master.wav"
    run(folder,"重新混音","mix_master","--profile",info["profile"],*info["flags"],
        "--p","lead.gain_db="+str(PRESETS[info["voice"]][-1]),"--out",audio,
        "--set","inst="+str(inst),"--set","harm="+str(harm),"--set","lead="+str(dest/"lead.wav"))
    info.update(parent=t.parent,lead=str((dest/"lead.wav").relative_to(DATA)),audio=str(audio.relative_to(DATA)))
    return info


def execute(folder,t):
    try:
        if t.action in ("install","lyrics_model"):
            if t.action=="install":
                if status()["modes"][t.mode]["deps"]:
                    run(folder,"安装翻唱环境","install","deps","--mode",t.mode,py=sys.executable)
                args = ["--mode",t.mode,"--voice",t.voice]
            else:
                args = ["--ids","lyrics-zh"]
            run(folder,"下载并校验模型","install","models","--prefer-mirror",*args)
            keys = ["lyrics-zh"] if t.action=="lyrics_model" else MODES[t.mode]["models"]+["voice-"+t.voice]
            if any(missing(k) for k in keys):
                raise ValueError("仍有模型缺失，请查看运行记录")
        else:
            info = convert(folder,t) if t.action in ("preview","full") else refine(folder,t)
            run(folder,"复查人声","vocal_guard","--lead",DATA/info["lead"],"--out-dir",folder/"check")
            run(folder,"测量响度","verify_mix",DATA/info["audio"],"--target-lufs",-14,"--json",folder/"verify.json")
            stats = read(folder/"verify.json")["target"]
            info.update(id=folder.name,created=int(time.time()),action=t.action,
                        events=read(folder/"check/guard.json")["events"],
                        seconds=stats["seconds"],lufs=stats["lufs"],peak=stats["true_peak_db"])
            save(folder/"result.json",info)
        job.update(state="done",stage="完成")
    except Exception as e:
        job.update(state="error",stage=str(e)[:260])
    finally:
        lock.release()


@app.post("/api/task")
def submit(t:Task):
    if t.voice not in PRESETS:
        raise HTTPException(400,"未知音色")
    if not lock.acquire(False):
        raise HTTPException(409,"请等待当前任务结束")
    folder = DATA/uuid.uuid4().hex
    try:
        folder.mkdir()
        job.clear()
        job.update(id=folder.name,action=t.action,state="running",stage="正在准备")
        threading.Thread(target=execute,args=(folder,t),daemon=True).start()
        return dict(job)
    except Exception:
        lock.release()
        raise


@app.get("/api/job")
def current():
    return dict(job)


@app.get("/api/history")
def history():
    fields = ("id","name","voice","created","seconds","action","kind","parent","events",
              "start","mode","song","pitch","soft","lufs","peak","changes")
    rows = [read(f) for f in DATA.glob("*/result.json")]
    return [{k:row.get(k) for k in fields} for row in sorted(rows,key=lambda x:-x["created"])]


@app.get("/api/log/{key}")
def log(key:str):
    path = locate(key)/"run.log"
    return PlainTextResponse(path.read_text(encoding="utf8")[-4000:] if path.exists() else "暂无记录")


@app.get("/api/audio/{key}")
def audio(key:str):
    folder = locate(key)
    if (folder/"result.json").is_file():
        return FileResponse(DATA/read(folder/"result.json")["audio"],media_type="audio/wav")
    return FileResponse(song_file(key))


if __name__ == "__main__":
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        for port in range(7865, 7876):
            try:
                listener.bind(("127.0.0.1", port))
                break
            except OSError:
                if port == 7875:
                    raise
        HOST = f"127.0.0.1:{port}"
        url = "http://" + HOST + "/"
        print("本次工作室地址", url, flush=True)
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, access_log=False))
        if "--open" in sys.argv:
            def open_ready():
                for _ in range(200):
                    if server.started:
                        webbrowser.open(url)
                        return
                    time.sleep(.1)
            threading.Thread(target=open_ready, daemon=True).start()
        server.run(sockets=[listener])
