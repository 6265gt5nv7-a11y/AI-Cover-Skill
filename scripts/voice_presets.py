"""Style selection for both preview and full conversion. Explicit flags win."""
import argparse

# Keywords, pitch, protect, index rate, profile, lead gain
PRESETS = {
    "feiyu_v2": (("大肥鱼", "可爱", "憨厚", "萌系", "cute"), 3, .33, .30, "close", 4.5),
    "boyish": (("少年", "正太", "boyish"), -5, .22, 0., "bright", -2.28),
    "juan": (("磁性", "男声", "低沉", "juan"), -8, .22, .32, "close", -2.55),
    "narrator": (("清亮", "明亮", "narrator"), 3, .28, .35, "close", 11.8),
    "quill": (("自然", "温柔", "抒情", "女声", "quill", "soft"), 0, .22, .23, "close", -3.42),
}


def resolve(args, trial=False):
    field = "voices" if trial else "voice"
    voice = getattr(args, field)
    if args.style:
        if voice or getattr(args, "model", None) or getattr(args, "index", None):
            raise SystemExit("--style 与手选音色或模型不能同时使用")
        voice = next((v for v, (keys, *_) in PRESETS.items()
                      if any(k in args.style.lower() for k in keys)), None)
        if not voice:
            raise SystemExit("未匹配风格，请选自然、可爱、少年、磁性或清亮")
        setattr(args, field, voice)
    if not voice and not getattr(args, "model", None):
        raise SystemExit("请指定音色、模型或 --style")
    chosen = PRESETS.get(voice)
    defaults = chosen[1:] if chosen else (7 if trial else 0, .5, .5, "standard", None)
    for key, value in zip(("pitch", "protect", "index_rate", "mix_profile", "lead_gain"), defaults):
        if getattr(args, key) is None:
            setattr(args, key, str(value) if trial and key == "pitch" else value)
    args.eq_flags = []
    if voice in ("quill", "boyish", "juan") and args.mix_profile == chosen[4]:
        args.eq_flags = ["--p", "lead.mud_db=-2.5", "--p", "deesser.threshold_db=-27"]
    if chosen:
        print(f"{args.style or '手选'} -> {voice} | pitch={args.pitch} protect={args.protect} "
              f"index={args.index_rate} profile={args.mix_profile} gain={args.lead_gain}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--style", required=True)
    parser.set_defaults(voice=None, pitch=None, protect=None, index_rate=None,
                        mix_profile=None, lead_gain=None)
    resolve(parser.parse_args())
