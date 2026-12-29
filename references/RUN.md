# 执行助手的工具手册

从仓库根目录执行，先阅读脚本。Python 3.10+、Blender 5.3.1、FFmpeg（含 libx264 和 AAC）。命令中的 blender 替换成本机真实程序路径。FFmpeg 不在 PATH 时可用环境变量 FFMPEG 指定文件路径。示例用新项目 work，主脚本会拒绝覆盖，重剪时先保存旧版本并使用新的输出目录。

### 创建时间线

```sh
python scripts/film.py init work --city 杭州
```

只有第一次运行 init。按 SKILL.md 取材、建模、预演。film.json 的每行填写 place 地点、source 参考资料、camera 机位、scene 相对工程路径及本地帧范围，notes 记录不确定项。允许增删镜头，编号 S 加两至四位数字，不重复。frames 相加应等于 total。24 fps，16:9。默认 1920×1080，按项目可用 --width 3840。每个时间线段可以由多个分景拼合。

### 分景与渲染

先由执行助手为当地实际制作 Cycles 分景并检查外部依赖。以下以本地 1–78 帧为例。首尾都渲。另起低分辨率目录试帧，不能与终渲混用。

```sh
blender -b work/scenes/S01.blend --python-exit-code 1 -P scripts/render.py -- work/frames/test/S01 1 3 --width 640 --samples 4
blender -b work/scenes/S01.blend --python-exit-code 1 -P scripts/render.py -- work/frames/v1/S01 1 78 --width 1920
```

按实际设备配置 GPU 后再用 --device GPU。显式设置 24 fps、16:9、方形像素和正确的镜头裁剪。脚本沿用场景的色彩管理，渲染已应用视图变换的 16 位 PNG。外部材质、灯光库、色彩配置有变化要换目录，哈希只覆盖 blend 文件及少数参数。不同设备不要并发写同一目录。做线性合成时由助手另写 EXR 工作流。

### 调色与底片

每段独立处理，统一 SDR、尺寸、时间基、帧率、像素格式、编码选项和色彩管理。复核序列中没有缺帧。以下示范将已经完成调色的第一个镜头转为工作用片段。

```sh
ffmpeg -n -framerate 24 -start_number 1 -i work/frames/v1/S01/%06d.png -frames:v 78 -an -vf scale=out_color_matrix=bt709,format=yuv420p -colorspace bt709 -c:v libx264 -crf 15 -video_track_timescale 24000 work/clips/S01.mp4
```

用同样的规格完成全部镜头。把已经平衡音量、同起点同长度的 48 kHz 双声道 PCM WAV 分别放在 work/audio/score.wav 与 ambience.wav。每轨采样数为帧数 × 2000。音乐与环境声由助手另行制作或使用已授权音源。不能拿一条带混音的声音和它的分轨再叠加。

### 组装、编辑与验收

```sh
python scripts/film.py check work
blender -b --factory-startup --python-exit-code 1 -P scripts/edit.py -- work
python scripts/film.py master work
```

check 检查清单、文件和声音长度。edit.py 读取工作片段，检查帧数、帧率，建立 edit.blend 的画面轨、音乐轨、环境轨和切点标记。master 从 film.json 指示的统一规格底片和两条 WAV 直接混流输出 exports/film.mp4，逐帧解码并在 review/film 存放预览图和帧号。master 不读取此后手动修改的 VSE 轨道、字幕、转场或调色！若在 Blender 里新增这些内容，必须从编辑后的工程另行导出正式版本，再核对净帧数和切点并执行下列命令。不要将直拼检查版误交给用户。

```sh
python scripts/film.py verify work --video work/exports/final.mp4
```

verify 需要有声视频和未占用的 review/文件名 目录。若有变速或叠化，先按最终剪辑调整 film.json 的净帧数与总时长。要用媒体检查工具另核分辨率、声音采样率、音画同步和峰值。脚本不判断镜头美学或授权，必须按任务书实际看图、听音与复开工程。
