"""Build the editable timeline, with separate music and ambience tracks, using Blender 5.3."""
import bpy
import json
import sys
from pathlib import Path

root = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
cfg = json.loads((root / 'film.json').read_text(encoding='utf8'))
dest = root / 'edit.blend'
if dest.exists():
    raise FileExistsError(dest)
s = bpy.context.scene
s.name = 'CITY FILM'
s.render.fps, s.render.fps_base = 24, 1
s.render.resolution_x, s.render.resolution_y = cfg['width'], cfg['height']
s.render.resolution_percentage = 100
s.render.use_sequencer = True
s.view_settings.view_transform = 'Standard'
s.render.filepath = '//exports/edit_'
s.render.image_settings.media_type = 'VIDEO'
s.render.image_settings.file_format = 'FFMPEG'
s.render.ffmpeg.format = 'MPEG4'
s.render.ffmpeg.codec = 'H264'
s.render.ffmpeg.audio_codec = 'AAC'
s.render.ffmpeg.audio_mixrate = 48000
strips = s.sequence_editor_create().strips
start = 1
for shot in cfg['shots']:
    key = shot['id']
    if not key.isalnum():
        raise ValueError(key)
    strip = strips.new_movie(key, str(root/'clips'/(key+'.mp4')), 3, start)
    if strip.frame_duration != shot['frames'] or abs(strip.fps - 24) > 0.001:
        raise ValueError('Duration or frame rate mismatch: '+key)
    s.timeline_markers.new(key+' '+shot['place'], frame=start)
    start += strip.frame_duration
s.frame_start, s.frame_end = 1, start - 1
for channel, key in enumerate(['score','ambience'], 1):
    strip = strips.new_sound(key, str(root/'audio'/(key+'.wav')), channel, 1)
    if abs(strip.frame_duration-s.frame_end) > 1:
        raise ValueError('Audio duration: '+key)
s.frame_set(1)
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.type = 'SEQUENCE_EDITOR'
        area.spaces.active.view_type = 'SEQUENCER_PREVIEW'
bpy.ops.wm.save_as_mainfile(filepath=str(dest), relative_remap=False)
bpy.ops.file.make_paths_relative()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
print('EDIT',len(strips),s.frame_end)
