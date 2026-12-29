"""Blender 5.3: render a contiguous range to a versioned, resumable PNG sequence."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy

p = argparse.ArgumentParser()
p.add_argument("out", type=Path)
p.add_argument("first", type=int)
p.add_argument("last", type=int)
p.add_argument("--width", type=int, default=1920)
p.add_argument("--samples", type=int)
p.add_argument("--device", choices=("CPU", "GPU"))
args = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
s = bpy.context.scene
if not s.camera or not bpy.data.filepath or args.last < args.first:
    p.error("Load a camera scene and select an inclusive local frame range")
if args.width < 16 or args.width % 16 or (args.samples is not None and args.samples < 1):
    p.error("Width must be a positive multiple of 16, samples >=1")
if s.frame_start > args.first or s.frame_end < args.last:
    p.error("Outside the local timeline")
r = s.render
if abs(r.fps / r.fps_base - 24) > 0.001:
    p.error("Retiming needed: use a 24 fps scene")
if r.engine != 'CYCLES':
    p.error("Prepare a Cycles scene with real lighting and materials")
if args.samples:
    s.cycles.samples = args.samples
if args.device:
    s.cycles.device = args.device
r.resolution_percentage = 100
r.resolution_x, r.resolution_y = args.width, args.width * 9 // 16
r.image_settings.media_type = 'IMAGE'
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGB'
r.image_settings.color_depth = '16'
r.use_file_extension = True
r.use_border = False
r.use_sequencer = False
root = args.out.resolve()
root.mkdir(exist_ok=True, parents=True)
sha = hashlib.sha256()
with open(bpy.data.filepath,'rb') as src:
    for b in iter(lambda: src.read(2**20), b''):
        sha.update(b)
info = dict(scene=s.name, blend=sha.hexdigest(), samples=s.cycles.samples,
            width=r.resolution_x, height=r.resolution_y, blender=bpy.app.version_string)
cfg = root / 'render.json'
if cfg.exists():
    if json.loads(cfg.read_text(encoding="utf8")) != info:
        p.error("Render inputs changed. Use a new version directory")
else:
    if any(root.glob('*.png')):
        p.error("Untracked frames. Use a new directory")
    cfg.write_text(json.dumps(info, indent=2), encoding="utf8")

def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

for k in range(args.first, args.last + 1):
    dst = root / f"{k:06}.png"
    tag = dst.with_suffix('.sha256')
    if dst.exists() and tag.exists() and digest(dst) == tag.read_text().strip():
        print("REUSE", k)
        continue
    if dst.exists():
        backup = dst.with_suffix('.invalid')
        if backup.exists():
            p.error("Repeated corrupt output, inspect before retrying")
        dst.rename(backup)
    s.frame_set(k)
    tmp = root / f".{k:06}.partial.png"
    r.filepath = str(tmp)
    if 'FINISHED' not in bpy.ops.render.render(write_still=True) or not tmp.exists():
        raise RuntimeError(f"Failed frame {k}")
    tmp.replace(dst)
    tag.write_text(digest(dst))
    print("RENDER", k)
