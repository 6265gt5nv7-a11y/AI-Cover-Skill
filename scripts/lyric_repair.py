"""Compare two time-aligned takes against a user-supplied Mandarin transcript.

Only replace whole syllable windows where the alternate has stronger CTC
evidence. No text synthesis. Keep the original outside the supplied windows.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr
from scipy.special import log_softmax


def encode(text, vocab):
    # icefall byte-BPE maps UTF-8 bytes into printable code points.
    def symbol(b):
        return chr(b + 161 + 2*(b >= 145) + 2*(b >= 156) + (b >= 164) + (b >= 217))
    tokens, groups = [], []
    for char in text:
        if not '\u4e00' <= char <= '\u9fff':
            continue
        word = '▁' + ''.join(symbol(b) for b in char.encode())
        start = len(tokens)
        while word:
            n = next((i for i in range(len(word), 0, -1) if word[:i] in vocab), 0)
            if not n:
                raise ValueError('Unsupported token for ' + char)
            tokens.append(vocab[word[:n]])
            word = word[n:]
        groups.append((char, start, len(tokens)))
    if not tokens:
        raise ValueError('Expected Chinese lyrics')
    return np.array(tokens), groups


def align(scores, ids):
    # Viterbi alignment with blank separators and repeated-token constraints.
    seq = np.zeros(2*len(ids)+1, dtype=int)
    seq[1::2] = ids
    best = np.full(len(seq), -np.inf)
    best[0] = 0
    back = []
    for frame in scores:
        prev = np.vstack([best, np.roll(best, 1), np.roll(best, 2)])
        prev[1, 0] = -np.inf
        prev[2, :2] = -np.inf
        prev[2, (seq == 0) | (seq == np.roll(seq, 2))] = -np.inf
        back.append(prev.argmax(axis=0))
        best = prev.max(axis=0) + frame[seq]
    j = len(seq)-2 + best[-2:].argmax()
    if not np.isfinite(best[j]):
        raise ValueError('Transcript too long for this interval')
    path = np.zeros(len(scores), dtype=int)
    for t in reversed(range(len(scores))):
        path[t] = j
        j -= back[t][j]
    return np.array([np.flatnonzero(path == 2*i+1).mean() for i in range(len(ids))])


def emissions(session, audio, rate):
    import torch
    import torchaudio
    x = soxr.resample(audio.mean(axis=1), rate, 16000)
    fbank = torchaudio.compliance.kaldi.fbank(
        torch.from_numpy(x).float()[None], sample_frequency=16000, dither=0,
        num_mel_bins=80, snip_edges=False, high_freq=-400)
    a, b = session.get_inputs()
    lens = np.array([len(fbank)], dtype=np.int64 if '64' in b.type else np.int32)
    out = session.run(None, {a.name: fbank.numpy()[None], b.name: lens})[0][0]
    return log_softmax(out, axis=-1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'base', 'alternate', 'lyrics', 'model-dir', 'out-dir'):
        p.add_argument('--'+name, required=True, type=Path)
    p.add_argument('--margin', type=float, default=1.0)
    p.add_argument('--smooth-until', type=float, default=0,
                   help='Soften weak, buzzy vocal tails before this time in seconds')
    args = p.parse_args()
    import onnxruntime as ort
    options = ort.SessionOptions()
    options.log_severity_level = 3
    options.intra_op_num_threads = 4
    session = ort.InferenceSession(str(args.model_dir/'model.int8.onnx'), options,
                                   providers=['CPUExecutionProvider'])
    vocab = dict((k, int(v)) for k, v in (l.rsplit(' ', 1) for l in
                 (args.model_dir/'tokens.txt').read_text(encoding='utf8').splitlines()))
    def load(path):
        x, sr = sf.read(path, always_2d=True, dtype='float32')
        return x if sr == 44100 else soxr.resample(x, sr, 44100)
    src, base, alt = map(load, (args.source, args.base, args.alternate))
    if alt.shape[1] == 1 and base.shape[1] == 2:
        alt = np.repeat(alt, 2, axis=1)
    if alt.shape[1] != base.shape[1]:
        raise ValueError('Candidate channels must match')
    out = base.copy()
    sr, rows, last = 44100, [], 0
    for line in json.loads(args.lyrics.read_text(encoding='utf-8-sig')):
        i, j = [round(line[k]*sr) for k in ('start', 'end')]
        if not last <= i < j <= min(map(len, (src, base, alt))) or j-i > 30*sr:
            raise ValueError('Expected ordered non-overlapping lines of up to 30 seconds')
        last = j
        ids, groups = encode(line['text'], vocab)
        scores = [emissions(session, x[i:j], sr) for x in (src, base, alt)]
        timing = align(scores[0], ids)
        centers = np.array([timing[a:b].mean()+.5 for _, a, b in groups])
        bounds = np.r_[0, (centers[1:]+centers[:-1])/2, len(scores[0])]
        for k, (ch, a, b) in enumerate(groups):
            l, r = i + np.round(bounds[k:k+2]*(j-i)/len(scores[0])).astype(int)
            def confidence(logp):
                vals = [logp[max(0,round(t)-3):round(t)+4, tok].max()
                        for t, tok in zip(timing[a:b], ids[a:b])]
                return float(np.mean(vals))
            orig, old, new = map(confidence, scores)
            use = orig > -4 and new > -3 and new-old > args.margin and r-l > .075*sr
            rows.append(dict(char=ch, start=round(l/sr,3), end=round(r/sr,3),
                             source=orig, base=old, alternate=new, selected=bool(use)))
            if use:
                x, y = base[l:r], alt[l:r]
                gain = np.clip(np.linalg.norm(x)/(np.linalg.norm(y)+1e-9), .75, 1.32)
                t = np.arange(r-l)
                w = .5-.5*np.cos(np.pi*np.minimum(1, np.minimum(t, r-l-1-t)/(.025*sr)))
                out[l:r] = x + w[:, None]*(gain*y-x)
    if args.smooth_until > 0:
        from scipy.ndimage import uniform_filter1d
        from scipy.signal import butter, sosfiltfilt
        n = min(len(out),len(src),round(args.smooth_until*sr))
        if n < sr//10:
            p.error('Smoothing window too short')
        env = np.sqrt(np.maximum(uniform_filter1d(src[:n].mean(axis=1)**2, int(.045*sr)), 0))
        weak = np.clip((-20*np.log10(env+1e-7)-26)/28, 0, 1)
        weak = uniform_filter1d(weak, int(.035*sr))
        high = sosfiltfilt(butter(2, 4100, fs=sr, btype='highpass', output='sos'), out[:n], axis=0)
        fade = np.clip((n-1-np.arange(n))/(.5*sr), 0, 1)[:,None]
        w = weak[:, None]
        out[:n] -= fade*(.78*w**2*out[:n]+(.13+.48*w)*(1-.78*w**2)*high)
    args.out_dir.mkdir(parents=True, exist_ok=False)
    sf.write(args.out_dir/'lead.wav', out, sr, subtype='FLOAT')
    (args.out_dir/'alignment.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf8')
    print(len(rows), 'characters,', sum(x['selected'] for x in rows), 'candidate edits')


if __name__ == '__main__':
    main()
