# Swatch Outfit Change Skill · 阿威「色卡变装」全自动 Skill

> **30 秒看懂效果**：只要准备 5 套纯绿幕全身穿搭图，用 **Google Flow（`Omni Flash 1.2`，下文配置每条 24 积分）** 或 **即梦 Seedance / 可灵** 跑出 5 条绿幕旋转视频，剩下的**相位防折返校准、两级发丝级绿幕精抠、免版权走秀卡点节拍、60 帧四层锯齿色卡遮罩 Remotion 渲染**全部由 AI 自动完成，直接输出一条 **13.4 秒 · 1080×1920 @ 60fps** 的时尚杂志色卡变装大片！

---

## 核心亮点

- **开箱即用 · 多端 AI Agent 通用**：支持 **Google Antigravity（反重力）**、**Codex**、**Claude Code**、**WorkBuddy**，也附带免装 Skill 的 `分步提示词清单.txt`。
- **双视频模型路线**：
  - **首选路线 · Google Flow**（`Omni Flash 1.2` · `9:16` · `720p` · `8 秒`），5 条共 120 积分，不含重试。附防折返、防黑盘、防斜眼的英文提示词模板。
  - **备选路线（国内直连）**：**即梦 Seedance / 可灵**（`9:16` · `10s` · `1080p`），附同款中文提示词模板。
- **全自动后期流水线**：首帧等高留白校准 → 帧号标尺防折返相位标定 → 两级去绿反光精抠（720° 透明角度帧） → 自动合成免版权 108.1 BPM 走秀节拍 → Remotion 60 帧四层色卡精确遮罩成片直出。

---

## 快速安装（支持 Antigravity / Codex / Claude Code / WorkBuddy）

### 方式一：一键克隆安装（推荐）

```bash
git clone https://github.com/Awei2077/swatch-outfit-change-skill.git
```

将仓库里的 **`swatch-outfit-change/`** 文件夹复制到你常用 AI 工具的 Skills 目录即可：

| AI 工具 | Mac / Linux 路径 | Windows 路径 |
| :--- | :--- | :--- |
| **Google Antigravity（反重力）** | `~/.gemini/antigravity/skills/swatch-outfit-change` | `%USERPROFILE%\.gemini\antigravity\skills\swatch-outfit-change` |
| **Codex** | `~/.codex/skills/swatch-outfit-change` | `%USERPROFILE%\.codex\skills\swatch-outfit-change` |
| **Claude Code** | `~/.claude/skills/swatch-outfit-change` | `%USERPROFILE%\.claude\skills\swatch-outfit-change` |
| **WorkBuddy / 项目级通用** | `<你的工作目录>/.agents/skills/swatch-outfit-change` | `<你的工作目录>\.agents\skills\swatch-outfit-change` |

**Mac / Linux 一行复制示例**（按你用的工具任选一行）：

```bash
# Antigravity
mkdir -p ~/.gemini/antigravity/skills && cp -R swatch-outfit-change-skill/swatch-outfit-change ~/.gemini/antigravity/skills/

# Codex
mkdir -p ~/.codex/skills && cp -R swatch-outfit-change-skill/swatch-outfit-change ~/.codex/skills/

# Claude Code
mkdir -p ~/.claude/skills && cp -R swatch-outfit-change-skill/swatch-outfit-change ~/.claude/skills/
```

### 方式二：不想装 Skill？直接复制提示词

直接打开仓库根目录的 [`分步提示词清单.txt`](./分步提示词清单.txt)，把 4 段大白话提示词分步粘贴给任意 AI 编程助手即可跑通。

> **首次基础环境要求**：`Python 3`（`pip install numpy pillow`）、`FFmpeg`、`Node.js`（v18+）。如果本机还没装，直接对 AI 说「帮我检查并安装 Python 的 numpy/pillow、ffmpeg 和 Node.js」即可。

---

## 4 步使用方法

安装完成后，新建一个空文件夹并用你的 AI 工具打开，发一句：

> **「用色卡变装 Skill 帮我做一条变装视频」**

AI 会带你走完以下 4 步：

### 第 1 步：配齐 5 套纯绿幕全身首帧图（自动同高对齐）
- 可直接用内置的 **5 套高审美时尚杂志撞色穿搭**（粉蓝蕾丝 / 鹅黄梅紫 / 日系格纹 / 酒红丹宁 / 红心泡芙袖），也可换成你自己的 5 套衣服或本人照片。
- 避免穿「纯绿色」衣服（会和绿幕融合）；AI 会自动调用 `normalize_looks.py` 将 5 张图拉齐到 `1080×1920` 且上下留足 `≥13%` 纯绿安全区，保证换装不忽大忽小、不切鞋。

### 第 2 步：用 Google Flow 或即梦跑 5 条绿幕旋转视频
AI 会生成 5 套防折返/防黑盘/防斜眼专属提示词（英文给 Flow，中文给即梦/可灵）：

> **用 Google Flow 前先看积分余额**
> - **生成视频**　Omni Flash 1.2 生成 720p 视频，前 10 秒每秒 3 积分。按本教程每次只出 1 条，8 秒用 **24 积分**，5 条共 **120 积分**，不含重试。对效果不满意而重新生成，积分另算。
> - **只用每天的 50 积分**　一天最多做 2 条，余下 2 积分不会累积到第二天。即使每条都一次成功，做完 5 条也至少需要 3 天。
> - **升到 1080p**　Google AI Plus、Pro 或 Ultra 订阅用户把已生成的 1 至 10 秒短片升到 1080p，**这一步额外消耗 0 积分**。
>
> 计费可能调整，详见 [Google Flow 官方积分表](https://support.google.com/flow/answer/16526234?hl=en)。提交前请在 Flow 提示框右上角的设置里核对当前用量。

- **Google Flow（首选）**：
  1. 选 **「视频」→「帧」**；
  2. **只把首帧图传进「开始帧」，「结束帧」务必留空**；
  3. 参数：`9:16` · 模型 **`Omni Flash 1.2`** · `720p` · `8 秒` · `x1`；
  4. **关闭界面上的「智能体 / Agent」开关**；
  5. 粘贴对应的英文提示词，先生成 1 条检查旋转效果。满意后下载视频。有上述订阅的用户可先升到 **`1080p`** 再下载。其余 4 套穿搭依次操作。
- **即梦 Seedance / 可灵（备选）**：
  - 同样**只传首帧、不传尾帧**，选 `9:16`、`10 秒`、`1080p`，粘贴对应中文提示词生成。

### 第 3 步：把 5 条绿幕视频放入 `02_green_videos/`
将下载好的 5 条视频放入工作目录的 `02_green_videos/`，按顺序命名为 `look1.mp4` ~ `look5.mp4`（不改名直接丢进去告诉 AI 顺序也可）。

### 第 4 步：一句话自动校准相位、精抠绿幕、渲染 60 帧成品
在对话框发送：

> **「5 条绿幕视频都放进 02_green_videos 了，帮我检查旋转方向、精抠绿幕并渲染 60 帧成品！」**

全自动依次完成：
1. 导出 5 张带帧号标尺的旋转检查图，生成 `phase_calibration.json`（自动切除前 2 秒反方向折返废片）；
2. 两级去绿反光精抠，导出 5 套 × 720 张透明角度帧并生成 200% 细节放大质检图；
3. 自动合成 13.4 秒 `108.1 BPM` 免版权走秀卡点电子节拍（也可替换为你自己的 `bgm.mp3`）；
4. 执行 `npm install && npm run render`，成品输出至 `remotion-swatch/out/swatch_outfits_1080p60.mp4`。

---

## 常见翻车急救速查

| 现象 | 原因 | 解决方法 |
| :--- | :--- | :--- |
| 人物原地不动或转一半卡住 | 把首帧图同时传进了「结束帧」 | **清空「结束帧」**，只留「开始帧」重新生成 |
| Flow 乱加背景或运镜 | 开启了 Flow 的「智能体 / Agent」开关 | **关闭智能体开关**，原文粘贴英文提示词 |
| 前 2 秒先反向转、后面才顺时针转 | 视频模型起手试探，属正常现象 | **不用重抽！** 只要后面连转够 1.5 圈，AI 会在 `phase_calibration.json` 启用 `reuse_0_180_from_360_540: true` 自动切掉前 2 秒 |
| 脚下长黑圆盘或鞋子被切平 | 提示词写了「转盘」或底部绿幕太窄 | 使用内置防折返提示词，先跑 `normalize_looks.py` 留足上下 13% 绿幕 |
| 模特斜眼偷瞄镜头 | 未锁定眼神方向 | 保留提示词中的 `eyes and pupils stay strictly locked straight forward aligned with the tip of her nose` |
| 想换自定义音乐或色卡配色 | 默认使用免版权电子节拍与 5 套预设配色 | 将 `bgm.mp3` 放进 `remotion-swatch/public/audio/` 并让 AI 更新 `src/config/looksConfig.ts` 与切点帧号 |

---

## 目录结构

```text
swatch-outfit-change-skill/
├── README.md                                  # 项目说明与快速上手指南
├── 分步提示词清单.txt                           # 免装 Skill 也能用的 4 步大白话提示词
└── swatch-outfit-change/                      # 标准 Skill 文件夹（直接安装到 AI 工具）
    ├── SKILL.md                               # 给 AI Agent 看的 4 步全自动执行规范
    ├── references/
    │   └── prompts_templates.md               # Google Flow / 即梦防翻车提示词 + 5 套配色 + 7 大避坑表
    ├── scripts/
    │   ├── normalize_looks.py                 # 5 套首帧等高对齐 + 上下 ≥13% 纯绿安全区校准
    │   ├── inspect_rotation.py                # 导出带帧号标尺的旋转检查图
    │   ├── process_greenscreen_720.py         # 两级去绿反光精抠 + 720° 透明角度帧生成
    │   └── gen_demo_beat.py                   # 自动合成 13.4s 108.1 BPM 免版权走秀节拍
    └── templates/
        └── remotion-swatch/                   # 60fps 四层锯齿色卡遮罩 Remotion 渲染工程模板
            ├── package.json
            ├── remotion.config.ts
            ├── scripts/phase_calibration.example.json
            └── src/
```

---

## 致敬原作与免责声明

- **视觉创意致敬**：本复刻工程的视觉创意与核心动画美学致敬原作者 **[@taoagou_X](https://x.com/taoagou_X)**（`@陶阿狗君`），全流程拆解思路参考 **[@XinWEN2001](https://x.com/XinWEN2001)**（星星 AI）的公开复刻分享。
- **免责声明**：本仓库仅提供开源自动化脚本、提示词模板与 Remotion 代码工程，**不包含任何第三方受版权保护的音视频或肖像素材**；默认脚本仅生成免版权合成电子节拍。请使用者在使用自有或第三方素材及二次分发时自行遵守相关版权与平台规范。
- 本项目由 **阿威AI小工坊** 整理封装并开源分享，欢迎 Star 与二次创作！
