# 飞越你的城市 · City Film

把《飞越金陵》的制作流程交给能操作本地电脑的 AI。填一个城市名，目标是约两分钟的三维漫游电影、分景工程、可修改的时间线和声音分轨。

**[单独拿走 AI 任务书](https://raw.githubusercontent.com/gycodex/city-film/main/SKILL.md)**　·　[下载完整工具包](https://github.com/gycodex/city-film/archive/refs/heads/main.zip)　·　[查看原片节奏表](references/edit.csv)　·　[脚本说明](references/RUN.md)

## 直接把这段发给 AI

> 城市是杭州。请读取 https://github.com/gycodex/city-film 的 SKILL.md，按整片流程在新项目里实际制作一部约两分钟的电影级三维漫游视频。从清晨拍到入夜，想看到城市天际线、穿过一条老街的第一视角和一个本地生活细节。你自主查证地点、选机位、建模、渲染、剪辑、配乐和审片。白模只用于预演，继续到交付完整 MP4、Blender 工程、声音分轨和资料来源。仅使用获授权资源，遇到实质阻碍时写清恢复步骤。

把“杭州”换成你的城市即可。AI 无法访问链接时，把 SKILL.md 直接附给它。使用 Codex 等能联网、运行命令、读写文件和看图的助手，并给它可写的项目目录。仅打开聊天网页不会自动操作 Blender。语音、音乐与云计算需要相应工具和使用权限。

## 包里有什么

- [SKILL.md](SKILL.md) 是可独立读取的完整任务书。整部电影的取材、路线、模型、镜头、声音和审片都由执行助手结合当地资料完成。
- [19 段剪辑节奏](references/edit.csv) 来自南京原片。默认 126 秒、24 fps、3,024 帧。脚本只把节奏与叙事功能写入新项目，不复制南京的地点。
- [三个辅助脚本](scripts) 用于创建时间线计划、按指定范围渲染已有 Cycles 场景、断点复用、组装可编辑剪辑、混音、完整解码和抽查帧。请先审阅再运行。
- [制作笔记](ARTICLE.md) 讲解片头、城市识别、镜头细节和夜航转场。

## 验证范围

Mac 和 Blender 5.3.1。用《飞越金陵》蘸墨场景试渲三个低采样帧并复测断点复用。用已有母版截出的 19 个 640×360 测试片段和原项目两条声音分轨重建剪辑，复开工程检查链接，整段解码 3,024 帧并抽取 57 张图。杭州仅为输入示例。尚未对另一座城市跑完从取材到整片的全过程。

这里开源制作方法与辅助工具。工具没有内置任何城市的完整资产、原片工程、音乐或声音模型。没有预先建好的场景时，执行助手需要编写城市专用的地理处理、建模和动画脚本。可达到的画质和成本取决于素材、模型、设备与迭代。

## 许可与致谢

代码和配置按 [MIT](LICENSE) 许可，原创文字、提示词及剪辑节奏表按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 分享，转载请注明 gycodex / City Film、附上本仓库链接并标明修改。第三方资料及新生成作品各自遵守适用许可。原项目创作灵感来自 B 站[倾城Blue 的大理作品](https://www.bilibili.com/video/BV1m8UvzJEVu/)。原项目地图资料含 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 和 [Copernicus DEM](https://registry.opendata.aws/copernicus-dem/)。库内未分发地图数据或参考片素材。
