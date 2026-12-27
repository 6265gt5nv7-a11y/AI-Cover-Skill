"""Run v2.3.0 pipeline through the separation stages only, from the project root.
Python with psutil and NVIDIA NVML. Input is a local audio file of at least 60 s.
"""
import ctypes as ct, os, time, sys, subprocess, json, hashlib, argparse
from pathlib import Path
import psutil
root=Path.cwd()
sys.path.insert(0,str(root/'scripts'))
import pipeline
ap=argparse.ArgumentParser()
ap.add_argument('source',type=Path)
ap.add_argument('output',type=Path)
ap.add_argument('--mode',choices=['lite','standard','both'],default='both')
opt=ap.parse_args()
dest=opt.output.resolve()
dest.mkdir(exist_ok=True,parents=True)
clip=dest/'clip.wav'
nv=ct.CDLL('nvml.dll' if os.name=='nt' else 'libnvidia-ml.so.1')
def check(code):
    if code: raise RuntimeError('NVML error '+str(code))
check(nv.nvmlInit_v2())
gpu=ct.c_void_p()
check(nv.nvmlDeviceGetHandleByIndex_v2(0,ct.byref(gpu)))
class Mem(ct.Structure):
    _fields_=[(n,ct.c_ulonglong) for n in ('total','free','used')]
def vram():
    m=Mem()
    check(nv.nvmlDeviceGetMemoryInfo(gpu,ct.byref(m)))
    return round(m.used/2**20,2)
if not clip.exists():
    subprocess.run([sys.executable,'scripts/audio_prepare.py','--in',str(opt.source),'--out',str(clip),'--start','42.25','--duration','17'],check=True)
print('source hash',hashlib.sha256(clip.read_bytes()).hexdigest(), 'physical RAM GiB',round(psutil.virtual_memory().total/2**30,2))
class Done(Exception): pass
def execute(cmd,dry,retries):
    script=Path(cmd[2]).stem
    if script=='audio_prepare':
        subprocess.run(cmd,check=True)
        print('song hash',hashlib.sha256((dest/mode/'work/song.wav').read_bytes()).hexdigest())
        return 0.
    if script not in ('separate','separate_lite'): raise Done()
    stage=mode+'_'+('demucs' if script=='separate_lite' else cmd[3])
    base=vram()
    samples=[]
    print(stage,'start',base)
    with (dest/(stage+'.log')).open('w',encoding='utf8') as log:
        t=time.perf_counter()
        proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT)
        parent=psutil.Process(proc.pid)
        while proc.poll() is None:
            rss=0
            try:
                for p in [parent]+parent.children(recursive=True):
                    try: rss+=p.memory_info().rss
                    except psutil.Error: pass
            except psutil.Error: pass
            samples.append([round(time.perf_counter()-t,4),round(rss/2**20,2),vram()])
            try: proc.wait(timeout=.10)
            except subprocess.TimeoutExpired: pass
        elapsed=time.perf_counter()-t
    if proc.returncode:
        print((dest/(stage+'.log')).read_text(encoding='utf8',errors='replace')[-1800:])
        raise SystemExit(proc.returncode)
    peak=max(row[2] for row in samples)
    row=dict(stage=stage,seconds=round(elapsed,3),rss_peak_MiB=max(i[1] for i in samples),gpu_before_MiB=base,gpu_peak_MiB=peak,gpu_delta_MiB=round(peak-base,2),sample_count=len(samples))
    print(row)
    (dest/(stage+'.json')).write_text(json.dumps(row,indent=2))
    (dest/(stage+'.csv')).write_text('elapsed_s,tree_rss_MiB,device_used_MiB\n'+''.join(','.join(map(str,s))+'\n' for s in samples))
    return elapsed
pipeline.run=execute
for mode in (['lite','standard'] if opt.mode=='both' else [opt.mode]):
    sys.argv=['pipeline.py','--mode',mode,'--input',str(clip),'--out-dir',str(dest/mode),'--voice','quill','--retries','0']
    try: pipeline.main()
    except Done: pass
    time.sleep(1)
nv.nvmlShutdown()

