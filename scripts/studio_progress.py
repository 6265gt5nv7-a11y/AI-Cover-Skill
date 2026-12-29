"""Progress from observed pipeline boundaries, not a timer-driven percentage."""
import re
import time

STEPS = {
    "audio_prepare": (2, "准备音频"),
    "separate_lite": (5, "加载本地分离模型"),
    "separate": (5, "分离人声与伴奏"),
    "denoise": (32, "处理人声底噪"),
    "rvc_convert": (35, "转换音色"),
    "audio_post": (77, "对齐人声"),
    "vocal_guard": (80, "检查人声"),
    "shift": (83, "调整音高"),
    "finish": (86, "柔化伴奏"),
    "mix_master": (90, "混音与母带"),
    "verify_mix": (95, "检查成品"),
}
COMMAND = re.compile(r"^\s*\$ .*? -B .*?[\\/]scripts[\\/](\w+)\.py(?:\s|$)")
PERCENT = re.compile(r"^\s*(\d{1,3})%\|")


def initial(key, task):
    now = time.monotonic()
    return dict(id=key, action=task.action, state="running", stage="正在准备",
                started=now, changed=now, activity=now, mode=task.mode,
                seconds=task.duration if task.action=="preview" else task.seconds,
                percent=0 if task.action in ("preview","full") else None)


def advance(job, percent, label):
    if label != job["stage"]:
        job.update(stage=label, changed=time.monotonic())
    if job["percent"] is not None:
        job["percent"] = max(job["percent"], percent)


def begin(job, label, script):
    value = {"vocal_guard": 96, "verify_mix": 98}.get(script, 0)
    advance(job, value, label)


def observe(job, line):
    job["activity"] = time.monotonic()
    if job["percent"] is None:
        if line.startswith("[retry-index] "):
            source = "PyTorch" if "PyTorch" in line else "PyPI"
            advance(job, 0, "默认源安装失败，正在通过 " + source + " 官方源重试")
        elif line.startswith("$ ") and " -r " in line and "mirrors.aliyun.com" in line:
            advance(job, 0, "正在安装翻唱组件")
        return
    if line.startswith("[decode-retry]"):
        advance(job, 2, "正在用 FFmpeg 重新读取 MP3")
        return
    if line.startswith("[decode-ok]"):
        advance(job, 2, "准备音频")
        return
    match = COMMAND.match(line)
    if match and match[1] in STEPS:
        if match[1] == "separate" and " karaoke " in line:
            advance(job, 22, "分离主唱与和声")
        else:
            advance(job, *STEPS[match[1]])
    elif job["mode"] == "lite" and 5 <= job["percent"] < 35:
        part = PERCENT.match(line)
        if part:
            advance(job, 8 + min(100,int(part[1]))//4, "分离人声与伴奏")
        elif line.startswith("Separating track"):
            advance(job, 8, "分离人声与伴奏")


def snapshot(job):
    data = job.copy()
    if not data:
        return {}
    now = data.pop("ended", time.monotonic())
    for field, key in (("started","elapsed"),("changed","stageSeconds"),("activity","quiet")):
        data[key] = max(0, int(now-data.pop(field)))
    return data
