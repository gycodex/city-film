"""Prepare visually blind review packets. Run with Python 3.10+ and FFmpeg.
The orchestrating assistant launches isolated reviewers and records their replies.
This tool neither runs agents nor certifies the quality of a film.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess

FIRST = """独自观看同目录的短片。只依据画面，不看文件属性、不查外部信息、不和其他人讨论。
先按正常速度看一遍，暂时不逐帧放大。它更像摄影、渲染，还是仅凭画面难判断？给出最主要的视觉依据和信心。不要默认某种答案。如果不能实际播放，请如实说明，不能猜测。
用 JSON 回答。字段 verdict 为 摄影、渲染、难判断 或 无法观看 之一，confidence 为 0 到 100 的整数，reason 为具体依据，mode 为 连续播放、抽帧 或 未观看。"""
DETAIL = """现在可以复看并检查细节。只看这个片段，找最有说服力的证据，再找一个相反的解释。
继续按上一轮四个字段返回 JSON，并补充 evidence 数组。每一条提供秒数 second（从片头零秒开始）、画面位置 region、观察到的现象 observation 和可能的其他解释 alternative。如未找到证据，给空数组并说明。独立报告你的复看结论，不要改写第一份答案。"""
FF = os.environ.get("FFMPEG", "ffmpeg")
rng = secrets.SystemRandom()

def save(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def prepare(a):
    if not 2 <= a.copies <= 10:
        raise ValueError("Use 2–10 independent viewings per source")
    rows = load(a.manifest)
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a non-empty JSON array")
    for row in rows:
        src = a.manifest.parent / row["file"]
        if not src.is_file() or not row["shot"].strip():
            raise ValueError(str(src))
        if row["truth"] not in ("摄影", "渲染", "未知"):
            raise ValueError("Unknown truth label")
    if len({r["shot"] for r in rows}) != len(rows):
        raise ValueError("Duplicate shot identifier")
    a.root.mkdir(parents=True, exist_ok=False)
    private = a.root / "private"
    private.mkdir(mode=0o700)
    mapping = {}
    rng.shuffle(rows)
    for row in rows:
        src = (a.manifest.parent / row["file"]).resolve()
        start = int(row["first"])
        frames = int(row["frames"])
        if start < 1 or not 1 <= frames <= 720:
            raise ValueError("first starts at 1. Choose 1–720 frames at 24 fps")
        temp = private / "temp.mp4"
        # Count frame positions after 24 fps conversion. Use the same encode on controls.
        vf = (f"fps=24,trim=start_frame={start-1}:end_frame={start-1+frames},"
              "setpts=PTS-STARTPTS,scale=1920:1080:force_original_aspect_ratio=decrease:"
              "force_divisible_by=2,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1")
        subprocess.run([FF,"-nostdin","-v","error","-xerror","-n","-i",str(src),
                        "-map","0:v:0","-an","-sn","-dn","-map_metadata","-1","-map_chapters","-1",
                        "-vf",vf,"-c:v","libx264","-crf","15","-pix_fmt","yuv420p",
                        "-movflags","+faststart",str(temp)],check=True)
        progress = subprocess.check_output([FF,"-nostdin","-v","error","-xerror","-i",str(temp),
                                            "-progress","pipe:1","-f","null","-"], text=True)
        counts = [int(s.split("=")[1]) for s in progress.splitlines() if s.startswith("frame=")]
        if not counts or counts[-1] != frames:
            raise ValueError(f"Short source: {row['shot']}. Use a new output directory.")
        data = temp.read_bytes()
        temp.unlink()
        for _ in range(a.copies):
            code = secrets.token_hex(5)
            dest = a.root / "packets" / code
            dest.mkdir(parents=True)
            (dest / "clip.mp4").write_bytes(data)
            (dest / "prompt.txt").write_text(FIRST,encoding="utf-8")
            mapping[code] = dict(shot=row["shot"],truth=row["truth"],first=start,frames=frames,
                                 sha256=hashlib.sha256(data).hexdigest())
    ids = list(mapping)
    rng.shuffle(ids)
    save(private / "key.json",{k:mapping[k] for k in ids})
    (private / "second.txt").write_text(DETAIL,encoding="utf-8")
    print("Ready. Share only the contents of ONE packet per fresh reviewer.")
    print(" ".join(ids))

def record(a):
    private = a.root / "private"
    key = load(private / "key.json")
    if a.code not in key:
        raise ValueError("Unknown packet")
    if digest(a.root / "packets" / a.code / "clip.mp4") != key[a.code]["sha256"]:
        raise ValueError("Clip changed")
    raw = a.reply.read_text(encoding="utf-8-sig")
    ans = json.loads(raw)
    if ans["verdict"] not in ("摄影","渲染","难判断","无法观看") or not ans["reason"].strip():
        raise ValueError("Verdict and specific reason required")
    if type(ans["confidence"]) is not int or not 0 <= ans["confidence"] <= 100:
        raise ValueError("Expected integer confidence 0–100")
    if ans["mode"] not in ("连续播放","抽帧","未观看"):
        raise ValueError("Record actual observation mode")
    if (ans["mode"] == "未观看") != (ans["verdict"] == "无法观看"):
        raise ValueError("Do not classify unseen footage")
    reviewer = a.reviewer.strip()
    if not reviewer:
        raise ValueError("Use a unique pseudonym")
    if a.stage == "first":
        if any(load(f)["reviewer"] == reviewer for f in private.glob("*.first.json")):
            raise ValueError("Use a new independent reviewer for each packet")
    else:
        first = load(private / (a.code+".first.json"))
        if first["reviewer"] != reviewer:
            raise ValueError("Wrong reviewer for this follow-up")
        if not isinstance(ans["evidence"],list):
            raise ValueError("Expected evidence array")
        for entry in ans["evidence"]:
            if not 0 <= entry["second"] < key[a.code]["frames"]/24:
                raise ValueError("Check the timestamp")
            if any(not entry[k].strip() for k in ("region","observation","alternative")):
                raise ValueError("Provide position, observation and alternative")
    save(private / f"{a.code}.{a.stage}.json",dict(reviewer=reviewer,answer=ans,original=raw))
    print("Recorded",a.code,a.stage)

def report(a):
    private = a.root / "private"
    key = load(private / "key.json")
    for code, item in sorted(key.items(), key=lambda pair:pair[1]["shot"]):
        row = dict(code=code,**item)
        for stage in ("first","detail"):
            path = private / f"{code}.{stage}.json"
            row[stage] = load(path) if path.exists() else None
        print(json.dumps(row,ensure_ascii=False))

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="command",required=True)
    for name,fn in (("prepare",prepare),("record",record),("report",report)):
        p=commands.add_parser(name)
        p.set_defaults(run=fn)
        p.add_argument("root",type=Path)
        if name=="prepare":
            p.add_argument("manifest",type=Path)
            p.add_argument("--copies",type=int,default=2)
        elif name=="record":
            p.add_argument("code")
            p.add_argument("reviewer")
            p.add_argument("stage",choices=["first","detail"])
            p.add_argument("reply",type=Path)
    args=parser.parse_args()
    args.run(args)
