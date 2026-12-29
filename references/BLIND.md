# 独立盲测与返工手册

主 Agent 管理版本和答案，审片子 Agent 每人只看一个匿名视频。先读 [SKILL.md 第 05A 节](../SKILL.md)。备片工具只处理本机文件，不会调用任何在线模型、自动上传或替你作出审美判断。

## 1　选样并去掉来源线索

假设工作目录中已有按原计划编号的片段。把下面内容保存到 work/samples.json，改成你真实的文件名和帧区间。file 相对清单目录，first 为换算到 24 fps 后从 1 开始的文件内帧号，frames 取连续画面长度。输入需要为允许处理的无字工作底片。画面里的字、软件界面、文件夹名、片头动画和先前上下文都可能泄题。

```json
[
  {"shot":"S06-v1","file":"clips/S06.mp4","first":79,"frames":60,"truth":"渲染"},
  {"shot":"S09-v1","file":"clips/S09.mp4","first":50,"frames":72,"truth":"渲染"},
  {"shot":"S19-v1","file":"clips/S19.mp4","first":24,"frames":96,"truth":"渲染"}
]
```

有合法可用的实拍素材时，加入相近光照、运动和清晰度的片段，truth 填“摄影”。未知来源填“未知”，不用于正确率。示例只有渲染片，适合查缺陷。不能用来证明分辨能力与随机猜测相同。

```sh
python scripts/blind.py prepare work/review/r01 work/samples.json --copies 2
```

运行需 FFmpeg 和 libx264。默认对每段生成两份匿名任务，输出静音 1080p24 并逐个解码核帧。随机码与真实来源的映射在 private/key.json，绝不能发给审片者。检查输出是否还带可见提示。准备失败时保留日志，换新目录重跑。

## 2　启动独立审片

主 Agent 依随机顺序逐个启动独立子 Agent。工具支持时选择不继承上下文，例如 fork_turns="none"。在各自的新目录中只提供 packets/随机码 下的 clip.mp4 与 prompt.txt。不能让对方浏览原项目、其他任务或看见你的解释。若无法隔离，如实记录限制。只在有权限时调用外部模型。

保存每位的原始 JSON 首答。以下示例中把 CODE 换成实际随机码，把 R01A 换成独立子 Agent 的匿名代号。answers 目录由主 Agent 管理，先自行创建。不要把示例判断填进去。

```sh
python scripts/blind.py record work/review/r01 CODE R01A first work/answers/R01A-first.json
```

首答保存后，只把 private/second.txt 里的中性追问发给同一位审片者，保存新的 JSON。原始首答不能被覆盖。若模型返回的内容格式有问题，保留原文，要求它仅修正格式。不要按主 Agent 自己的意见替换判断。

```sh
python scripts/blind.py record work/review/r01 CODE R01A detail work/answers/R01A-detail.json
python scripts/blind.py report work/review/r01 > work/review/r01/private/results.jsonl
```

report 每行一个任务。空白记录为未回收，无法观看不计入有效判断，抽帧单列。confidence 为个人主观信心，不能相加当准确率。编号不同不保证评审独立，主 Agent 还要核实实际上下文。

## 3　揭盲，给每个缺陷一个可复现的位置

影片位置从片段内第 0 秒开始。24 fps 时，文件局部帧 = first + floor(second × 24)。如果底片做过变速、叠化或拼接，按成片到分景的帧映射回查。记录示例字段如下。

|镜头版本|帧区间|首看与复看|坐标和现象|核查依据|修改与副作用|重渲范围|下一轮状态|
|---|---|---|---|---|---|---|---|
|分景名、版本号|本地帧号|逐人保留|描述具体区域|资料、几何或连续帧|只记录已实施的动作|同一机位|未复核、仍可复现或已消除|

- 指出“太整齐”时，先核对当地建筑是否本来就成排。指出“穿模”时，查物体相交、遮挡关系和连续帧。不要拿加噪、过度景深或压低清晰度掩盖错误。
- 重渲后把修正版和旧版保存在主 Agent 一侧。为下一轮建立新清单和 r02，选择全新的评审者，不能把修前修后一起展示给他们。逐镜报告有证据的异议，不能靠选取有利片段宣布过关。
- 最终母版仍须单独查音画同步、片尾、接缝和缺帧。把可公开的去标识结论与工程一同交付，内部任务编号和私有媒体不随仓库发布。
