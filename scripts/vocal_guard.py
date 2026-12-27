"""Flag acoustic risks on an isolated vocal. Restore only from a trusted aligned take."""
import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf


def features(audio, sr):
    n = round(.05 * sr)
    rows = []
    for pos in range(0, len(audio), 100*n):
        part = audio[pos:pos+100*n]
        block = np.pad(part, ((0, -len(part) % n), (0, 0))).reshape(-1, n, audio.shape[1])
        mono = block.mean(axis=2)
        power = abs(np.fft.rfft(mono*np.hanning(n), 2*n))**2
        corr = np.fft.irfft(power, 2*n)
        periodic = corr[:, int(sr/700):int(sr/90)].max(1)/(corr[:, 0]+1e-12)
        high = 10*np.log10(1e-10 + power[:, round(4500*2*n/sr):].sum(1)/(power.sum(1)+1e-12))
        level = 10*np.log10(1e-12 + (mono**2).mean(1))
        clipped = (abs(block) >= .999).sum(1).max(1) >= 3
        rows.append(np.column_stack((level, periodic, high, clipped)))
    return np.vstack(rows), n


def inspect(audio, sr, safe=None):
    if sr < 16000 or not len(audio) or not np.isfinite(audio).all():
        raise ValueError("Need finite audio at >=16 kHz")
    a, n = features(audio, sr)
    level, tone, high, clip = a.T
    active = level > -50
    flags = {"clipping": clip > 0}
    if safe is not None:
        if safe.shape != audio.shape or not np.isfinite(safe).all():
            raise ValueError("Reference length/channels or samples invalid")
        b, _ = features(safe, sr)
        db, ref_tone, ref_high, ref_clip = b.T
        common = active & (db > -50)
        if common.sum() < 10 or ref_clip.any():
            raise ValueError("Insufficient common vocal or clipped reference")
        offset = float(np.median(level[common]-db[common]))
        if abs(offset) > 4 or np.mean(abs(level[common]-db[common]-offset) > 8) > .25:
            raise ValueError("Check reference timing and gain")
        voiced = common & (ref_tone > .6)
        flags.update(
            dropout=(db > -38) & (level-db-offset < -15),
            periodicity_loss=voiced & (ref_tone-tone > .20),
            harshness=common & (high-ref_high > 4) & (high > -18),
        )
    else:
        flags["weak_periodicity"] = (level > -35) & (tone < .35) & (high > -12)
        flags["abrupt_gap"] = (~active) & (np.r_[-120, level[:-1]] > -32) & (np.r_[level[1:], -120] > -32)

    spans = []
    for i in range(0, len(a), 10):
        sl = slice(i, i+10)
        reasons = {}
        for key, mask in flags.items():
            hits = int(mask[sl].sum())
            if hits >= {"weak_periodicity": 6, "harshness": 2}.get(key, 1):
                reasons[key] = hits
        if not reasons:
            continue
        left, right = max(0, (i-3)*n), min(len(audio), (i+13)*n)
        if spans and left <= spans[-1][1]:
            left, _, prev = spans.pop()
            for k, v in prev.items():
                reasons[k] = reasons.get(k, 0)+v
        spans.append((left, right, reasons))
    result = audio.copy()
    events = []
    for start, end, reasons in spans:
        if safe is not None:
            t = np.arange(end-start)
            edge = np.minimum(t if start else sr, end-start-1-t if end<len(audio) else sr)
            fade = (.5-.5*np.cos(np.pi*np.minimum(1, edge/(.04*sr))))
            w = np.broadcast_to(fade, t.shape)[:, None]
            result[start:end] = (1-w)*audio[start:end]+w*safe[start:end]*10**(offset/20)
        events.append(dict(start=round(start/sr,4), end=round(end/sr,4),
                           frames=reasons, action="restore" if safe is not None else "review"))
    return result, events


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lead", required=True, type=Path)
    ap.add_argument("--safe-lead", type=Path)
    ap.add_argument("--out-dir", required=True, type=Path)
    args = ap.parse_args()
    audio, sr = sf.read(args.lead, always_2d=True, dtype="float32")
    safe = None
    if args.safe_lead:
        safe, rate = sf.read(args.safe_lead, always_2d=True, dtype="float32")
        if rate != sr:
            ap.error("Reference sample rate mismatch")
    out, events = inspect(audio, sr, safe)
    dest = args.out_dir
    dest.mkdir(parents=True, exist_ok=True)
    if (dest/"lead.wav").resolve() in [p.resolve() for p in (args.lead, args.safe_lead) if p]:
        ap.error("Use a separate output directory")
    if safe is not None:
        sf.write(dest/"lead.wav", out, sr, subtype="FLOAT")
    report = dict(source=str(args.lead), reference=str(args.safe_lead) if safe is not None else None,
                  frame_ms=50, events=events)
    (dest/"guard.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8")
    print(len(events), "vocal regions:", "restored" if safe is not None else "review only")


if __name__ == "__main__":
    main()
