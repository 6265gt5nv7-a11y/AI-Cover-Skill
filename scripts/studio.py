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
from install import MODES, studio_dir
import studio_env
import studio_library
from voice_presets import PRESETS
import studio_progress as progress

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


worker = threading.local()


def runtime(mode):
    py, missing_deps = studio_env.discover()[mode]
    if not py or missing_deps:
        raise ValueError("所选模式缺少组件，请先在环境设置中安装")
    return py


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
def asset(name: Literal["app.js", "library.js", "style.css", "library.css", "icon.svg"]):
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
    choices = studio_env.discover()
    ff = shutil.which("ffmpeg")
    try:
        rubber = bool(ff and b"rubberband" in subprocess.check_output(
            [ff, "-hide_banner", "-filters"], stderr=subprocess.DEVNULL, timeout=5))
    except (OSError, subprocess.SubprocessError):
        rubber = False
    modes = {}
    for mode in ("lite", "standard", "pro"):
        modes[mode] = dict(deps=choices[mode][1],
                           bytes=sum(missing(k) for k in MODES[mode]["models"]))
    return dict(gpu=GPU, modes=modes, ffmpeg=bool(ff), rubber=rubber,
                python=".".join(map(str, sys.version_info[:2])), lyrics=missing("lyrics-zh"),
                onnx=any("onnxruntime" not in deps for _, deps in choices.values()), disk=round(shutil.disk_usage(DATA).free/1e9, 1),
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
    seconds: float = Field(0, ge=0, le=1801)
    duration: float = Field(20, ge=15, le=30)
    pitch: int = Field(0, ge=-12, le=12)
    soft: bool = True
    text: str = Field("", max_length=120)


def run(folder, label, script, *args, py=None):
    progress.begin(job, label, script)
    cmd = [py or worker.python, "-B", str(ROOT/"scripts"/(script+".py")), *map(str,args)]
    with (folder/"run.log").open("a", encoding="utf8") as log:
        with subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, encoding="utf8", errors="replace") as proc:
            decoder_error = None
            for line in proc.stdout:
                if line.startswith("[decode-error] "):
                    decoder_error = line.split(" ", 1)[1].strip()
                log.write(line)
                log.flush()
                progress.observe(job, line)
            if proc.wait():
                if decoder_error:
                    raise ValueError(decoder_error)
                if script in ("trial", "pipeline"):
                    label = job.get("stage") or label
                if script == "install" and args[0] == "deps":
                    raise ValueError("依赖安装失败，未切换环境。请检查网络和可用空间后重试，详情见运行记录")
                if script == "install":
                    raise ValueError("模型下载或校验失败。请检查网络后重试，已通过校验的文件会保留")
                raise ValueError(label+"未完成，请查看运行记录")


def song_file(key):
    d = locate(key)
    return d/read(d/"song.json")["file"]


def convert(folder, t):
    preview = t.action == "preview"
    out = folder/"output"
    mode = t.mode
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
        sep/stem/"vocals.wav" if preview and mode=="standard" and not t.soft else sep/"kara/vocals/Vocals.wav")
    report = read(out/("trial_report.json" if preview else "report.json"))
    denoise = report.get("denoise") if preview else report["params"].get("denoise")
    if report["mode"] != mode or (mode == "pro" and not denoise):
        raise ValueError("实际处理模式与所选模式不一致，请检查运行记录")
    tracks = d/"finish" if t.soft else mix
    paths = dict(lead=tracks/"lead.wav", inst=(tracks if t.soft else backing)/"inst.wav",
                 harm=backing/"harm.wav", source=source, audio=d/("preview.wav" if preview else "master.wav"))
    info = {k:str(v.relative_to(DATA)) for k,v in paths.items()}
    info.update(flags=report["eq_flags"], profile=report["mix_profile"] if preview else report["params"]["mix_profile"],
                kind=t.action, start=t.start if preview else 0, soft=t.soft, mode=report["mode"], denoise=denoise, pitch=t.pitch,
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


def install_components(folder, t):
    py = None
    if t.action == "install":
        py, deps = studio_env.discover()[t.mode]
        if deps:
            slot = studio_env.pending_slot(t.mode)
            run(folder, "在独立目录安装依赖", "install", "deps", "--mode", t.mode,
                "--studio-slot", slot, py=sys.executable)
            py = venv_python_path(studio_dir(t.mode, slot))
            if not py:
                raise ValueError("未找到新环境，请重试")
        progress.begin(job, "检查组件能否加载", "install")
        with (folder/"run.log").open("a", encoding="utf8") as log:
            studio_env.verify(py, t.mode, log, GPU)
        args = ["--mode", t.mode, "--voice", t.voice]
        keys = MODES[t.mode]["models"] + ["voice-" + t.voice]
    else:
        args = ["--ids", "lyrics-zh"]
        keys = ["lyrics-zh"]
    run(folder, "下载并校验模型", "install", "models", "--prefer-mirror", *args, py=sys.executable)
    if any(missing(k) for k in keys):
        raise ValueError("仍有模型缺失，请查看运行记录")
    if py:
        path = Path(py)
        if path.is_relative_to(ROOT):
            path = path.relative_to(ROOT)
        save(studio_env.record(t.mode), {"python": str(path)})


def execute(folder,t):
    try:
        if t.action in ("install","lyrics_model"):
            install_components(folder, t)
        else:
            mode = t.mode if t.action in ("preview", "full") else read(locate(t.parent)/"result.json")["mode"]
            worker.python = runtime(mode)
            info = convert(folder,t) if t.action in ("preview","full") else refine(folder,t)
            run(folder,"复查人声","vocal_guard","--lead",DATA/info["lead"],"--out-dir",folder/"check")
            run(folder,"测量响度","verify_mix",DATA/info["audio"],"--target-lufs",-14,"--json",folder/"verify.json")
            stats = read(folder/"verify.json")["target"]
            info.update(id=folder.name,created=int(time.time()),action=t.action,
                        events=read(folder/"check/guard.json")["events"],
                        seconds=stats["seconds"],lufs=stats["lufs"],peak=stats["true_peak_db"])
            info["runtime_s"] = round(time.monotonic()-job["started"], 1)
            save(folder/"result.json",info)
        job.update(state="done",stage="完成", percent=100)
    except Exception as e:
        job.update(state="error",stage=str(e)[:260])
    finally:
        job["ended"] = time.monotonic()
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
        job.update(progress.initial(folder.name, t), voice=t.voice)
        threading.Thread(target=execute,args=(folder,t),daemon=True).start()
        return progress.snapshot(job)
    except Exception:
        lock.release()
        raise


@app.get("/api/job")
def current():
    return progress.snapshot(job)


@app.get("/api/history")
def history(include_trash: bool = False):
    return studio_library.history(DATA, include_trash)


@app.post("/api/works")
def manage_works(cmd: studio_library.Change):
    if cmd.action != "purge":
        return studio_library.change(DATA, cmd)
    if not lock.acquire(False):
        raise HTTPException(409, "等当前任务结束后再彻底删除")
    try:
        return studio_library.change(DATA, cmd)
    finally:
        lock.release()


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
