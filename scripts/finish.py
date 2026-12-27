"""Shared CLI for optional K backing and L phrase edits. No audio imports at startup."""
import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path

SR = 44100
MIX = {
    "lead.mud_db": -0.4, "lead.presence_db": 0.6, "lead.comp_ratio": 1.7,
    "inst.air_db": -2.6, "inst.air_hz": 6800, "inst.air_q": 0.7,
    "inst.carve_db": -3.1, "inst.carve_hz": 3650, "inst.carve_q": 1.05,
    "harm.lpf_hz": 7600, "harm.gain_db": -0.8,
}


def add_options(parser):
    parser.add_argument("--finish", choices=["k", "l"], help="k 柔和混音，l 另加指定乐句连音")
    for name, spec in [("legato", "START:END"), ("soften", "START:END"),
                       ("sustain", "START:STABLE_END:END")]:
        parser.add_argument("--"+name, metavar=spec, action="append", default=[],
                            help="单位秒，试听时相对于片段起点，可重复")


def plan(args, duration=None):
    edits = []
    for kind in ("legato", "soften", "sustain"):
        for value in getattr(args, kind):
            times = list(map(float, value.split(":")))
            if (len(times) != (3 if kind == "sustain" else 2)
                    or not all(math.isfinite(t) for t in times) or times[0] < 0
                    or any(b-a < .08-1e-8 for a,b in zip(times, times[1:]))
                    or (duration is not None and times[-1] > duration+1e-6)):
                raise ValueError(f"Invalid {kind} range {value}, duration={duration}")
            if kind == "legato" and not .5 <= times[-1]-times[0] <= 30:
                raise ValueError("Each legato phrase must be 0.5 to 30 seconds")
            if kind == "sustain" and (times[-1]-times[0] > 6 or times[1]-times[0] < .15):
                raise ValueError("Select at least 0.15 s of stable vowel, total <=6 s")
            edits.append(dict(kind=kind, times=times))
    edits.sort(key=lambda e:e["times"][0])
    if any(a["times"][-1] > b["times"][0] for a,b in zip(edits,edits[1:])):
        raise ValueError("Edit ranges must not overlap")
    if args.finish == "l" and not args.legato:
        raise ValueError("--finish l requires at least one --legato START:END")
    if args.finish == "k" and args.legato:
        raise ValueError("Use --finish l for legato")
    return {"finish":args.finish or ("l" if args.legato else "k" if edits else None), "edits":edits}


def configure(args, parser):
    try:
        args.finish_plan = plan(args, getattr(args,"duration",None))
    except ValueError as exc:
        parser.error(str(exc))
    args.finish = args.finish_plan["finish"]
    if args.finish:
        if args.mix_profile not in (None, "close"):
            parser.error("K/L use the close profile")
        args.mix_profile = "close"


def prepare_command(args, folder, source, lead, inst, pitch):
    cmd = [args.python, "-B", str(Path(__file__).resolve()), "--lead", str(lead),
           "--inst", str(inst), "--source", str(source), "--out-dir", str(folder),
           "--pitch", str(pitch), "--finish", args.finish]
    for kind in ("legato","soften","sustain"):
        for value in getattr(args,kind):
            cmd.extend(["--"+kind,value])
    return cmd


def mix_flags(args):
    return [v for key,val in MIX.items() for v in ("--p",f"{key}={val}")] if args.finish else args.eq_flags


def soften_tracks(lead, inst):
    import numpy as np
    from scipy.ndimage import uniform_filter1d
    from scipy.signal import butter, sosfiltfilt

    def high(x,hz):
        return sosfiltfilt(butter(2,hz,fs=SR,btype="highpass",output="sos"),x,axis=0)
    vocal = lead + (10**(-2.2/20)-1)*high(lead,4500)
    air = high(inst,4900)
    power = uniform_filter1d(np.mean(air**2,axis=1),round(.025*SR))
    db = 10*np.log10(np.maximum(1e-10,power))
    mask = uniform_filter1d(np.clip((db+36)/13,0,1),round(.04*SR))
    backing = (inst+air*(10**(-2.6*mask[:,None]/20)-1))*10**(-1.2/20)
    return vocal,backing


def spectral_match(src, target):
    """Keep aligned source phase and dynamics, transfer broad timbre from RVC."""
    import numpy as np
    from scipy.ndimage import gaussian_filter1d as smooth
    from scipy.signal import stft,istft

    def rms(x):
        return np.sqrt(np.mean(x*x))
    if min(rms(src),rms(target)) < 1e-6:
        raise ValueError("No usable voice in selected phrase")
    opts = dict(fs=SR,nperseg=1764,noverlap=1544)
    f,_,a = stft(src*(rms(target)/rms(src)),**opts)
    b = stft(target,**opts)[2]
    def envelope(z):
        power = smooth(abs(z)**2,7,axis=0)
        return 10*np.log10(smooth(power,2.4,axis=1)+1e-11)
    def level(z):
        return 10*np.log10(np.sum(abs(z)**2,axis=0)+1e-11)
    delta = smooth(level(b)-level(a),3)
    strength = np.clip((smooth(level(a),2)+47)/20,.1,1)
    shape = np.clip(envelope(b)-envelope(a)-delta,-13,13)*.84*strength
    shape += np.interp(f,[0,1800,4500,9000,20000],[0,0,-.65,-1.4,-2])[:,None]
    c = a*10**(shape/20)
    gain = smooth(level(a)-level(c),1.6)+.32*np.clip(delta,-4,4)
    c *= 10**((gain-.45)/20)
    return istft(c,**opts)[1][:len(src)]


def phrase(source, vocal, lo, hi, pitch):
    import numpy as np
    import soundfile as sf
    # Supply context on both sides, then discard the edges of the shifted signal.
    left = max(0,lo-3*SR)
    right = min(len(vocal),hi+2*SR)
    with sf.SoundFile(source) as stream:
        if stream.samplerate != SR or len(stream) < hi:
            raise ValueError("Use an aligned 44100 Hz source lead covering the phrase")
        stream.seek(left)
        raw = stream.read(right-left,always_2d=True).mean(1)
    right = left+len(raw)
    if pitch:
        exe = shutil.which("ffmpeg")
        if not exe:
            raise ValueError("Pitch-shifted legato needs FFmpeg with rubberband")
        filt = f"rubberband=pitch={2**(pitch/12):.10f}:window=standard:pitchq=quality:channels=together"
        result = subprocess.run([exe,"-v","error","-f","f32le","-ar",str(SR),"-ac","1",
                                 "-i","pipe:0","-af",filt,"-f","f32le","pipe:1"],
                                input=raw.astype("<f4").tobytes(),capture_output=True)
        if result.returncode:
            raise ValueError("FFmpeg rubberband failed: "+result.stderr.decode(errors="replace")[-500:])
        raw = np.frombuffer(result.stdout,dtype="<f4").astype(float)
    right = min(right,left+len(raw))
    if right < hi:
        raise ValueError("Shifted source too short for requested interval")
    z = spectral_match(raw[:right-left],vocal[left:right].mean(1))
    t = np.arange(hi-lo)/SR
    fade = np.minimum(t/.27,((hi-lo-1)/SR-t)/.18)
    w = np.sin(np.pi/2*np.clip(fade,0,1))[:,None]**2
    return vocal[lo:hi]+w*(z[lo-left:hi-left,None]-vocal[lo:hi])


def sustain(x, stable):
    """Lengthen a steady vowel with pitch-synchronous overlap and a tapered release."""
    import numpy as np
    from scipy.signal import correlate,find_peaks
    v = x[:stable].mean(1)
    corr = correlate(v,v,mode="full")[len(v)-1:]
    peaks = find_peaks(corr)[0]
    peaks = peaks[(peaks>SR/850)&(peaks<SR/75)]
    if not len(peaks) or corr[0]<1e-6 or max(corr[peaks])<.5*corr[0]:
        raise ValueError("Choose a steadier voiced part of the vowel for sustain")
    period = peaks[np.argmax(corr[peaks])]
    # Align each short grain to the prior overlap while traversing the vowel slowly.
    hop = max(2,round(.032*SR/period))*period
    y = np.zeros_like(x)
    y[:2*hop] = x[:2*hop]
    for i in range(hop,len(x)-hop,hop):
        j = round(i*(stable-2*hop)/(len(x)-hop))
        lo,hi = max(0,j-period),min(stable-2*hop,j+period)
        seg = v[lo:hi+hop]
        score = correlate(seg,y[i:i+hop].mean(1),mode="valid")
        energy = np.cumsum(np.r_[0,seg**2])
        j = lo+np.argmax(score/np.sqrt(np.maximum(1e-12,energy[hop:]-energy[:-hop])))
        w = np.sin(np.linspace(0,np.pi/2,hop))[:,None]**2
        y[i:i+hop] += w*(x[j:j+hop]-y[i:i+hop])
        n = min(hop,len(x)-i-hop)
        y[i+hop:i+hop+n] = x[j+hop:j+hop+n]
    gain = np.interp(np.linspace(0,1,len(x)),[0,.55,.8,1],[1,.92,.65,0])
    blend = np.minimum(1,np.arange(len(x))[::-1]/(.04*SR))
    return x+blend[:,None]*(y*gain[:,None]-x)


def main():
    import numpy as np
    import soundfile as sf
    from scipy.signal import butter,sosfiltfilt
    ap = argparse.ArgumentParser(description=__doc__)
    add_options(ap)
    for key in ("lead","inst","out-dir"):
        ap.add_argument("--"+key,type=Path,required=True)
    ap.add_argument("--source",type=Path)
    ap.add_argument("--local-only", action="store_true", help="Edit a previously mixed pair without repeating K processing")
    ap.add_argument("--pitch",type=int,default=0)
    args = ap.parse_args()
    lead,s = sf.read(args.lead,always_2d=True)
    inst,r = sf.read(args.inst,always_2d=True)
    if s!=SR or r!=SR or len(lead)!=len(inst) or len(lead)<SR//10:
        ap.error("Expected synchronized 44.1 kHz stems")
    info = plan(args,len(lead)/SR)
    info.update(finish=info["finish"] or "k",pitch=args.pitch,mix=MIX)
    y,back = (lead,inst) if args.local_only else soften_tracks(lead,inst)
    for edit in info["edits"]:
        times = edit["times"]
        i,j = round(times[0]*SR),round(times[-1]*SR)
        x = y[i:j]
        if edit["kind"]=="legato":
            if not args.source:
                ap.error("--legato needs --source")
            y[i:j] = phrase(args.source,y,i,j,args.pitch)
        elif edit["kind"]=="sustain":
            y[i:j] = sustain(x,round(times[1]*SR)-i)
        else:
            w = np.sin(np.linspace(0,np.pi,len(x)))[:,None]**2
            high = sosfiltfilt(butter(2,2700,fs=SR,btype="highpass",output="sos"),x,axis=0)
            y[i:j] = (x+high*(10**(-1.65*w/20)-1))*10**(-1.15*w/20)
    if not np.isfinite(y).all() or not np.isfinite(back).all():
        ap.error("Invalid samples")
    folder = args.out_dir
    if any((folder/name).resolve()==src.resolve() for name in ("lead.wav","inst.wav")
           for src in (args.lead,args.inst,args.source) if src):
        ap.error("Use a separate output directory")
    folder.mkdir(exist_ok=True,parents=True)
    sf.write(folder/"lead.wav",y,SR,subtype="FLOAT")
    sf.write(folder/"inst.wav",back,SR,subtype="FLOAT")
    (folder/"finish.json").write_text(json.dumps(info,indent=2),encoding="utf8")


if __name__=="__main__":
    main()
