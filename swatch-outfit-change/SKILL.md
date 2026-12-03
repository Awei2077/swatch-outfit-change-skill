---
name: swatch-outfit-change
description: >
  一键制作 13.4 秒 60fps「色卡变装（Swatch Outfit Change）」时尚杂志风卡点短视频全流程 Skill。
  涵盖 5 套同脸纯绿幕全身首帧校准、Google Flow（零额外积分首选）及即梦 Seedance/可灵防折返提示词生成、
  旋转相位逐帧标定（自动剔除前 2 秒折返废帧）、两级去绿反光精抠 720° 角度帧库、免版权 108.1 BPM 走秀卡点节拍合成与
  Remotion 四层锯齿棉布色卡精确遮罩渲染。
  触发词：「色卡变装」「用色卡变装 Skill」「做一条色卡变装视频」「复刻色卡变装」「swatch outfit change」「pantone swatch transition」。
---

# 色卡变装（Swatch Outfit Change）全自动制作 Skill · v1.0

本 Skill 引导 AI 与用户协作，用 **4 个清晰步骤** 产出一条 **`1080 × 1920 @ 60fps`、`13.433 秒`（806 帧）** 的高审美时尚杂志风色卡变装大片（支持 **Google Flow 零额外积分** 或 **即梦 Seedance / 可灵**）。

---

## 环境前置检查（首次进入工作目录时自动核对）

在用户的当前工作目录（例如 `my_swatch_video/`）下，先静默确认基础依赖已就绪：
1. `python3`（需安装 `numpy` 与 `pillow`；若缺失提示用户执行 `pip install numpy pillow`）；
2. `ffmpeg` 与 `ffprobe`（用于解码绿幕视频与成片封装；本 Skill 脚本**不依赖 ffmpeg `drawtext` 滤镜**，macOS / Windows 均可直接跑）；
3. `node`（v18+）与 `npm`（用于 Remotion 60fps 渲染）。

> 约定：记本 Skill 所在目录为 `<SKILL_DIR>`，用户当前项目工作目录为 `<WORKDIR>`。所有命令均使用相对路径或在 `<WORKDIR>` 中执行。

---

## 标准 4 步执行规程（严格按顺序推进，每步验收过关再进下一步）

### STEP 1：确定 5 套穿搭主题、准备纯绿幕全身首帧并强制像素级校准

1. **先问用户主题偏好**（一句简洁沟通即可）：
   - **默认推荐**：5 套高审美时尚杂志撞色穿搭（法式粉蓝蕾丝 / 撞色鹅黄梅紫 / 日系复古格纹 / 美式酒红丹宁 / 甜酷红心泡芙袖，详细配色与 15 张 Pantone 色号见 `references/prompts_templates.md`）；
   - **也支持自定义**：用户提供自己的 5 套穿搭想法，或自备人物正面照片作换装基准。
   - **关键提醒**：5 套穿搭尽量**避开纯绿色衣物**（避免和 `#00B140` 绿幕打架；鹅黄色、奶油白、透肉黑丝均完全安全）。
2. **生成或接收 5 张同脸 `9:16` 纯 `#00B140` 绿幕全身摆拍图**放入 `<WORKDIR>/01_raw_looks/`：
   - 若工具具备生图能力，按 `references/prompts_templates.md` 第三节的纯绿幕骨架逐套生成（Look 1 定锚人物长相与棚拍光，Look 2~5 保持同脸一致）；
   - **摆拍硬约束**：双脚务必稳稳平踩地面（严禁踮脚，防止生视频时迈步）、眼睛直视鼻尖正前方、头顶和脚底留出纯绿空间、脚下严禁画圆盘底座。
3. **强制运行校准脚本统一 5 套身高与安全留白**：
   ```bash
   python3 "<SKILL_DIR>/scripts/normalize_looks.py" \
     --input-dir ./01_raw_looks \
     --output-dir ./01_normalized_looks
   ```
   - 脚本会自动把 5 张图精准校准到 **`1080 × 1920` 无损 PNG**（瞳孔/身高对齐、鞋底锁死在 `Y = 86.5%`、上下纯绿安全留白 `≥ 13%`、拉普拉斯调和光场四边零接缝延展）；
   - **验收门禁**：打开查看生成的 `./01_normalized_looks/00_calibration_overview.jpg`，确认 5 套人物头顶未越过 `13%` 红线、鞋底踩在同一条水平线、四周绿幕无接缝，再进入 STEP 2！

---

### STEP 2：定制 5 套 720° 绿幕环绕生视频提示词（Google Flow 首选 / 即梦可灵备选）

1. 读取 `references/prompts_templates.md` 第一、二节骨架，结合用户实际的 5 套穿搭（姿势、手部位置、背面衣领/裙摆/包带结构），**逐套定制输出 5 段完整提示词**：
   - **首选：Google Flow 纯英文防折返提示词**（突出 `ONE SINGLE DIRECTION (strictly clockwise, NEVER reversing)`、`100% frozen mannequin`、`eyes strictly locked straight forward aligned with the tip of her nose`、`NO pedestal/turntable`、`Silent video`）；
   - **备选：即梦 Seedance / 可灵中文提示词**。
2. 在交付提示词的同时，**必须用清晰列表向用户写明 Google Flow 防翻车操作铁律**：
   - 进入 Flow 选择：**视频 → 帧（Frames）**；
   - **只上传「开始帧（Start Frame）」**（用 `./01_normalized_looks/` 里校准好的图），**「结束帧（End Frame）」务必留空**（首尾同传会导致原地不转！）；
   - 参数选：**`9:16` · `Omni 1.2 Flash` · `720p` · `8 秒` · `x1`**；
   - **关掉「智能体 / Agent」开关**（避免系统自动改写提示词破坏防折返）；
   - 生成满意后点免费升级下载 **`1080p`**；
   - 把 5 条绿幕视频放进 `<WORKDIR>/02_green_videos/`，依次命名为 `look1.mp4` ~ `look5.mp4`（不改名也可以，放好后告知 AI）。
3. 暂停等待用户把 5 条绿幕视频放进 `./02_green_videos/` 后继续。

---

### STEP 3：可视化旋转相位标定（防折返）+ 两级去绿精抠 720° 角度帧库 + 200% 抽检

1. **导出带清晰帧号标尺的 5 张旋转检查图**：
   ```bash
   python3 "<SKILL_DIR>/scripts/inspect_rotation.py" \
     --input-dir ./02_green_videos \
     --output-dir ./02_rotation_inspect
   ```
   - 脚本纯 PIL 标注帧号与秒数（零 ffmpeg `drawtext` 依赖），输出 `inspect_look1.jpg ~ inspect_look5.jpg` 与模板 `phase_calibration.template.json`。
2. **AI 必须逐张查看 5 张 `inspect_look*.jpg`，标定 `./phase_calibration.json`**：
   - 核对每条视频的旋转方向与关键角度帧号（`0°正 → 90°右 → 180°纯背 → 270°左 → 360°正 → 450°右 → 540°纯背 → 630°左 → 720°正`）；
   - **重点排查前 2~3 秒反向折返**：如果某条视频前段先往反方向转再折返进入顺时针（Google Flow 常见现象），**切勿让用户重抽浪费时间**！直接在 `phase_calibration.json` 中对该套设置：
     - `"reuse_0_180_from_360_540": true`
     - `"anchors"` 从 `"180"`（单向顺时针起点）填写到 `"720"`（终点）
     - `"valid_range": [start_180_frame, end_720_frame]`
     - 若某套戴高帽子（如贝雷帽）导致五官略偏矮，可用 `"height_scale_adj": 1.01~1.02` 微调齐平！
   - 若个别角度界线模糊，可局部加密步长复看：
     `python3 "<SKILL_DIR>/scripts/inspect_rotation.py" --input-dir ./02_green_videos --output-dir ./02_rotation_inspect --looks 1 --step 1 --range 60:78`
3. **运行两级去绿反光精抠，生成 5 套 × 720 张透明 PNG 并导出 200% 质检图**：
   ```bash
   python3 "<SKILL_DIR>/scripts/process_greenscreen_720.py" \
     --input-dir ./02_green_videos \
     --output-dir ./remotion-swatch/public/frames \
     --phase-json ./phase_calibration.json \
     --qa-dir ./03_keying_qa
   ```
   - 自动执行：两级去绿反光（保护发丝/鹅黄/白蕾丝/黑丝）→ 眨眼跳变平滑 → 躯干水平稳像与脚底对齐 → `0°..719°` 相位帧落盘（同源帧自动硬链省 75% 空间）。
4. **强制质检门禁**：AI 必须查看 `./03_keying_qa/qa_keying_zoom200_white.jpg`（200% 局部放大纯白底图），确认：
   - 黑发丝清晰无绿边/灰白亮边；
   - 浅黄色/白色衣物完整无抠穿；
   - 下半身白裙/白袜/黑丝无地板泛绿、鞋底完整无黑盘；
   - 若局部有微绿残留，微调 `--clip-black` / `--despill-strength` 重跑该套直到 200% 放大部分完全干净！

---

### STEP 4：拷贝 Remotion 模板、定制色卡配色、准备节拍音轨并渲染 60fps 成品

1. **拷贝 Remotion v1.1 渲染模板到工作目录**（若尚不存在）：
   - 将 `<SKILL_DIR>/templates/remotion-swatch/` 完整复制到 `<WORKDIR>/remotion-swatch/`（注意不要覆盖刚刚生成的 `public/frames/`！推荐在 STEP 3 之前先拷贝，或拷贝时保留 `public/frames/`）。
2. **按用户实际的 5 套穿搭更新 `remotion-swatch/src/config/looksConfig.ts`**：
   - 若用户采用默认 5 套杂志穿搭，可直接保留原色卡配置；
   - 若用户自定义了穿搭，提取每套最核心的 3 个视觉主色（上/中/下），更新 `LOOKS_CONFIG` 中对应的 `title`、`hex` 色值与相近的 `PANTONE® XX-XXXX TCX` 色号。
3. **准备卡点音轨（开箱免版权 / 支持自换音乐）**：
   - **默认免版权卡点节拍（零版权风险，开箱即响）**：
     ```bash
     python3 "<SKILL_DIR>/scripts/gen_demo_beat.py" \
       --output ./remotion-swatch/public/audio/bgm.wav
     ```
     生成 `13.433s · 108.1 BPM` 走秀风立体声电子节拍，5 处主重音精准踩在 `2.383s / 4.600s / 6.833s / 9.033s / 11.233s`。
   - **用户替换自定义音乐**：把自己的音频放进 `./remotion-swatch/public/audio/bgm.mp3`，并将 `src/config/looksConfig.ts` 的 `audioSrc` 改为 `'audio/bgm.mp3'`（若音乐 BPM 不同，可同步微调 `cutFrames` 与 `beatFrames`）。
4. **安装依赖、静态检查并渲染 `1080 × 1920 @ 60fps` 成品**：
   ```bash
   cd ./remotion-swatch
   npm install
   npm run typecheck
   npm run render
   ```
5. **成片快速验货交付**：
   - 成片默认输出至 `./remotion-swatch/out/swatch_outfits_1080p60.mp4`；
   - 可抽检关键帧（如 `f=192` Look 1 正脸显色、`f=269` Look 2 背面瞬切、`f=459` Look 3 正脸、`f=740` Look 5 终章收尾）确认：**白头标签严格不显色、锯齿棉布区域实时点亮全彩、转身动态模糊克制通透、底部 48 卡彩虹色轮层次分明、音画严丝合缝卡点**，然后把成品路径交付给用户！

---

## 应急快速排查速查

- **想先跑通整套渲染再拍真实视频？** 可先运行 `python3 "<SKILL_DIR>/scripts/process_greenscreen_720.py" --gen-placeholder --output-dir ./remotion-swatch/public/frames`，一键生成 5 套透明测试人形帧验证 Remotion 环境。
- **Mac 找不到 `npm` 或 `ffmpeg`？** 引导用户通过 Homebrew 安装：`brew install node ffmpeg`。
- **人物切镜瞬间身高忽高忽低？** 在 `phase_calibration.json` 对应套数里微调 `height_scale_adj`（例如 `0.985` 或 `1.015`），只需重跑该套 `--looks 3` 即可 10 秒修复。
