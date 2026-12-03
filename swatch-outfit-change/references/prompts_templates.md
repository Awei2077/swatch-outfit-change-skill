# 色卡变装 · 提示词模板、5 套杂志配色配方与 7 大实测避坑总表

> 本参考手册供 `swatch-outfit-change` Skill 及用户直接取用。所有提示词均经过实机验证，支持直接替换角色外观与穿搭描述。

---

## 一、Google Flow（首选 · 零额外积分）纯英文防折返提示词骨架

### Flow 网页端推荐参数（出片最稳、最省积分）
- 模式：**视频（Video）→ 帧（Frames）**
- 输入图：**只上传「开始帧（Start Frame）」，「结束帧（End Frame）」务必留空！**
- 比例：**`9:16`**
- 模型：**`Omni 1.2 Flash`**（或同类 Veo 图生视频模型）
- 分辨率与时长：生成选 **`720p · 8 秒 · x1`**，出片满意后直接点免费升级下载 **`1080p`**
- 开关：**关掉「智能体 / Agent」自动改写功能**（防止系统擅自把你的防折返/静默约束改坏！）

### 通用纯英文骨架（把 `[...]` 替换为你的当套穿搭与姿势）

```text
Vertical 9:16 fashion editorial studio video. Bullet-time 720-degree smooth orbital camera movement continuously orbiting in ONE SINGLE DIRECTION (strictly clockwise, NEVER reversing, NEVER bouncing back at the back view, NEVER pendulum-swinging) around the model for two full uninterrupted 360-degree rotations over 8 seconds (0s front -> 2s pure back -> 4s front -> 6s pure back -> 8s front) at a constant steady angular speed and fixed camera distance. The model stays 100% frozen like a time-stopped mannequin in her exact starting pose ([POSE_DESCRIPTION]): zero blinking, zero breathing sway, zero foot movement, no hair or fabric fluttering. CRITICAL EYE GAZE: her eyes and pupils stay strictly locked straight forward aligned with the tip of her nose, never side-eyeing or tracking the camera as it orbits. Accurate 360-degree garment continuity on the back view: [BACK_VIEW_GARMENT_DETAILS]. Flat even diffused studio lighting on a seamless pure chroma-key green (#00B140) background and completely flat green floor, NO shadows, NO platform, NO pedestal, NO circular base under her shoes. Keep generous pure green margin above her head and below both shoe soles so her shoes remain 100% intact and uncropped. Silent video, no audio.
```

### 5 套推荐时尚穿搭 Google Flow 完整英文提示词（开箱直用）

#### Look 1（法式粉蓝蕾丝）
```text
Vertical 9:16 fashion editorial studio video. Bullet-time 720-degree smooth orbital camera movement continuously orbiting in ONE SINGLE DIRECTION (strictly clockwise, NEVER reversing, NEVER bouncing back at the back view, NEVER pendulum-swinging) around the model for two full uninterrupted 360-degree rotations over 8 seconds (0s front -> 2s pure back -> 4s front -> 6s pure back -> 8s front) at a constant steady angular speed and fixed camera distance. The model stays 100% frozen like a time-stopped mannequin in her exact starting pose (right hand lightly holding the mocha-brown leather shoulder bag strap near collarbone, left arm relaxed beside the cream lace long skirt, both glossy black Mary Jane shoes planted flat on the floor): zero blinking, zero breathing sway, zero foot movement, no hair or skirt fluttering. CRITICAL EYE GAZE: her eyes and pupils stay strictly locked straight forward aligned with the tip of her nose, never side-eyeing or tracking the camera as it orbits. Accurate 360-degree garment continuity on the back view: neat dark wavy bob hairline with cream oval sunglasses perched on top of her head, clean dusty powder-blue cropped knit cardigan back, continuous tiered cream-white eyelet-lace A-line long skirt back, structured mocha-brown leather bag back on shoulder, cream crew socks. Flat even diffused studio lighting on a seamless pure chroma-key green (#00B140) background and completely flat green floor, NO shadows, NO platform, NO pedestal, NO circular base under her shoes. Keep generous pure green margin above her head and below both shoe soles so her shoes remain 100% intact and uncropped. Silent video, no audio.
```

#### Look 2（撞色鹅黄梅紫）
```text
Vertical 9:16 fashion editorial studio video. Bullet-time 720-degree smooth orbital camera movement continuously orbiting in ONE SINGLE DIRECTION (strictly clockwise, NEVER reversing, NEVER bouncing back at the back view, NEVER pendulum-swinging) around the model for two full uninterrupted 360-degree rotations over 8 seconds (0s front -> 2s pure back -> 4s front -> 6s pure back -> 8s front) at a constant steady angular speed and fixed camera distance. The model stays 100% frozen like a time-stopped mannequin in her exact starting pose (right hand holding the mini deep-plum leather box bag, left hand resting on her hip, left leg stepped subtly out through the deep-plum skirt slit): zero blinking, zero breathing sway, zero foot movement, no hair or fabric fluttering. CRITICAL EYE GAZE: her eyes and pupils stay strictly locked straight forward aligned with the tip of her nose, never side-eyeing or tracking the camera as it orbits. Accurate 360-degree garment continuity on the back view: clean bright butter-yellow cropped knit vest back over soft lilac shirt, smooth deep plum-purple tailored midi skirt back, neat dark bob hairline with pearl-white camellia clip on her left temple. Flat even diffused studio lighting on a seamless pure chroma-key green (#00B140) background and completely flat green floor, NO shadows, NO platform, NO pedestal, NO circular base under her shoes. Keep generous pure green margin above her head and below both plum Mary Jane shoe soles so her shoes remain 100% intact and uncropped. Silent video, no audio.
```

#### Look 3（日系复古格纹）
```text
Vertical 9:16 fashion editorial studio video. Bullet-time 720-degree smooth orbital camera movement continuously orbiting in ONE SINGLE DIRECTION (strictly clockwise, NEVER reversing, NEVER bouncing back at the back view, NEVER pendulum-swinging) around the model for two full uninterrupted 360-degree rotations over 8 seconds (0s front -> 2s pure back -> 4s front -> 6s pure back -> 8s front) at a constant steady angular speed and fixed camera distance. The model stays 100% frozen like a time-stopped mannequin in her exact starting pose (both hands gently curved and resting lightly on the front of her caramel suede mini crossbody satchel bag, feet poised slightly angled inward): zero blinking, zero breathing sway, zero foot movement, no hair or skirt fluttering. CRITICAL EYE GAZE: her eyes behind the thin gold round glasses stay strictly locked straight forward aligned with the tip of her nose, never side-eyeing or tracking the camera as it orbits. Accurate 360-degree garment continuity on the back view: warm cream knit beret with pearl camellia clip, dusty rose-pink vintage patterned knit vest back over cream blouse, continuous caramel-pink-cream plaid wool A-line midi skirt back, brown crossbody strap smoothly crossing her back, neat dark bob hair beneath the beret. Flat even diffused studio lighting on a seamless pure chroma-key green (#00B140) background and completely flat green floor, NO shadows, NO platform, NO pedestal, NO circular base under her shoes. Keep generous pure green margin above her beret and below both caramel suede loafer soles so her shoes remain 100% intact and uncropped. Silent video, no audio.
```

#### Look 4（美式酒红丹宁）
```text
Vertical 9:16 fashion editorial studio video. Bullet-time 720-degree smooth orbital camera movement continuously orbiting in ONE SINGLE DIRECTION (strictly clockwise, NEVER reversing, NEVER bouncing back at the back view, NEVER pendulum-swinging) around the model for two full uninterrupted 360-degree rotations over 8 seconds (0s front -> 2s pure back -> 4s front -> 6s pure back -> 8s front) at a constant steady angular speed and fixed camera distance. The model stays 100% frozen like a time-stopped mannequin in her exact starting pose (radiant confident toothy smile, right hand holding the deep-navy shoulder bag strap, left hand casually tucked into the front pocket of her washed denim Bermuda shorts, both dark brown Derby shoes planted flat on the floor): zero blinking, zero breathing sway, zero foot movement, no hair or clothing fluttering. CRITICAL EYE GAZE: her eyes and pupils stay strictly locked straight forward aligned with the tip of her nose, never side-eyeing or tracking the camera as it orbits. Accurate 360-degree garment continuity on the back view: clean rich burgundy-wine collared zip knit cardigan back, folded light blue-and-white striped cuffs, classic washed indigo denim knee-length shorts back with brown leather belt, neat dark bob hairline with pearl-white camellia clip. Flat even diffused studio lighting on a seamless pure chroma-key green (#00B140) background and completely flat green floor, NO shadows, NO platform, NO pedestal, NO circular base under her shoes. Keep generous pure green margin above her head and below both Derby shoe soles so her shoes remain 100% intact and uncropped. Silent video, no audio.
```

#### Look 5（甜酷红心泡芙袖）
```text
Vertical 9:16 fashion editorial studio video. Bullet-time 720-degree smooth orbital camera movement continuously orbiting in ONE SINGLE DIRECTION (strictly clockwise, NEVER reversing, NEVER bouncing back at the back view, NEVER pendulum-swinging) around the model for two full uninterrupted 360-degree rotations over 8 seconds (0s front -> 2s pure back -> 4s front -> 6s pure back -> 8s front) at a constant steady angular speed and fixed camera distance. The model stays 100% frozen like a time-stopped mannequin in her exact starting pose (left hand gracefully raised lightly touching her dark bob hair beside her ear, right hand holding the orchid-purple mini vanity case, legs poised in a subtle crossover stance with both black platform shoes planted on the floor): zero blinking, zero breathing sway, zero foot movement, no hair or scarf fluttering. CRITICAL EYE GAZE: even with her slight editorial head tilt, her eyes and pupils stay strictly locked straight forward aligned with the tip of her nose, never side-eyeing or tracking the camera as it orbits. Accurate 360-degree garment continuity on the back view: cream puff-shoulder and black-and-white houndstooth forearm sweater back, butter-yellow silk neck kerchief neat around the back collar, clean structured black A-line mini skirt back, sheer black tights, neat dark bob hairline with pearl-white camellia clip. Flat even diffused studio lighting on a seamless pure chroma-key green (#00B140) background and completely flat green floor, NO shadows, NO platform, NO pedestal, NO circular base under her shoes. Keep generous pure green margin above her head and below both black platform Mary Jane soles so her shoes remain 100% intact and uncropped. Silent video, no audio.
```

---

## 二、即梦 Seedance / 可灵（备选）中文防翻车提示词骨架

### 平台参数建议
- 模式：**图生视频** → 只上传「首帧图」（**严禁把同一张正脸图同时塞进「尾帧」**）
- 比例：**`9:16`** · 时长：**`10 秒`**（或 `8 秒`）· 分辨率：**`1080p`**

### 通用中文骨架（替换 `【...】` 即可）

```text
单人全身时尚大片「子弹时间 720° 环绕运镜（Bullet-time 720° orbital camera）」展示，9:16 竖屏全身构图，严格保持首帧图中的模特长相、发型发饰与全身穿搭四面一致性，绝不分屏拼图。
1. 正面定格姿态锁死：模特严格保持首帧时尚杂志摆拍动作（【填入当套专属姿势与手持包袋/微笑细节】），双脚稳稳平踩地面；全程像按下暂停键的时间静止雕塑一样 100% 定格，10 秒内零眨眼、零换动作、零迈步挪脚、衣摆发丝静止不乱飘。
2. 鼻尖视线严格锁定：她的眼球与目光始终严格锁死在自己鼻尖正前方，绝不斜眼偷瞄镜头，绝不随摄像机转动——身体相对镜头转到哪个角度，视线就自然朝向哪个角度。
3. 180° 背面服装与发尾自然结构：转到背面时，【填入当套背面发型、衣领、裙摆/裤装及包带走向，确保背后干净合理不多出正脸或错位装饰】。
4. 顺时针匀速连转两整圈（720°）与纯平绿幕：摄像机围绕静止模特匀速顺时针连续环绕两整圈（0s 正面 → 2.5s 纯背面 → 5.0s 正面 → 7.5s 纯背面 → 10.0s 正面），全程单一方向不停顿、不反向折返；均匀平柔影棚漫射光，标准纯平绿幕背景与平整纯绿地面（#00B140），脚下空无一物严禁出现黑圆盘或旋转底座，头顶上方与鞋底下方全程保留充足纯绿空白边距，确保鞋尖鞋底 100% 完整不裁切。
```

---

## 三、5 套高审美时尚穿搭配色配方与 15 张 Pantone TCX 色号表

> 以下 5 套撞色配方已内置在 `templates/remotion-swatch/src/config/looksConfig.ts` 中，且经过「绿幕零冲突」校验（全身不含绿色系衣物，避开与 `#00B140` 绿幕打架；鹅黄因 `R > G` 在本套精抠脚本下 100% 免疫不抠穿）。

| 套数 | 主题风格 | 核心单品与摆拍记忆点 | 上卡 Pantone & Hex | 中卡 Pantone & Hex | 下卡 Pantone & Hex |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Look 1** | 法式粉蓝蕾丝 | 雾霾粉蓝针织开衫 + 奶油白镂空蕾丝长裙 + 摩卡棕腋下包 + 头顶米白墨镜；右手轻握包带 | `15-4020 TCX`<br>`#9BB5D0` | `11-0604 TCX`<br>`#F0E4D1` | `17-1227 TCX`<br>`#9C7557` |
| **Look 2** | 撞色鹅黄梅紫 | 明亮鹅黄针织马甲 + 丁香浅紫衬衫 + 深梅子紫高开叉裙 + 深紫方包；左手叉腰、左腿微迈 | `12-0643 TCX`<br>`#E3DF64` | `14-3812 TCX`<br>`#C1B6D8` | `19-3526 TCX`<br>`#70457D` |
| **Look 3** | 日系复古格纹 | 奶油白针织贝雷帽 + 金丝圆眼镜 + 茱萸粉提花背心 + 棕粉格纹毛呢裙 + 焦糖斜挎包 | `14-1511 TCX`<br>`#DEAEB9` | `11-0105 TCX`<br>`#EEE5D4` | `16-1330 TCX`<br>`#AE8058` |
| **Look 4** | 美式酒红丹宁 | 勃艮第酒红拉链开衫 + 冰蓝细条纹衬衫 + 水洗丹宁五分裤 + 德比鞋；**灿烂露齿笑、单手插兜** | `19-1625 TCX`<br>`#6C2535` | `14-4115 TCX`<br>`#B1C1D8` | `18-4026 TCX`<br>`#556E8C` |
| **Look 5** | 甜酷红心泡芙袖 | 奶油白泡芙袖 + 胸前深绯红立体爱心 + 黑白千鸟格袖 + 黑短裙 + 透肉黑丝 + 兰紫手提箱；**单手轻抚耳侧发丝** | `19-1763 TCX`<br>`#AA243C` | `12-0738 TCX`<br>`#ECDE7D` | `17-3628 TCX`<br>`#876AA4` |

### 配套 5 套纯绿幕全身首帧生图英文骨架（先定 Look 1 锁脸，Look 2~5 传 Look 1 作人物一致性参考）

```text
Vertical 9:16 full-body high-fashion editorial studio photograph on a pure flat chroma-key green screen (#00B140). [MODEL_IDENTITY: e.g. A 23-year-old East Asian female fashion model, 8-head proportions, cool porcelain skin, chin-length dark wavy bob with wispy bangs, pearl-white camellia hair clip above left temple]. Wearing [OUTFIT_AND_SHOES_DESCRIPTION, avoiding green clothing]. Frozen editorial pose: [POSE_DESCRIPTION], both shoes planted flat on the floor (NO tiptoe), eyes and gaze locked straight ahead. Flat even softbox studio lighting, seamless #00B140 green background and completely flat green floor, NO pedestal, NO turntable, NO circular base, NO hard shadow, generous >=13% pure green margin above head and below shoes. Single full-body subject centered, no split screen, no text.
```

---

## 四、7 大实测踩坑与排雷避坑总表

| # | 踩坑现象 | 根因分析 | 亲测有效排雷方案 |
| :--- | :--- | :--- | :--- |
| **1** | **画面原地站桩不转圈**（或只晃 10° 就回去） | 图生视频时把同一张正脸首帧图同时塞进了「结束帧（End Frame）」 | **只挂「开始帧」，「结束帧」100% 留空！**让模型自由沿单方向环绕两整圈。 |
| **2** | **Flow 出片风格跑偏 / 乱加运镜或背景** | Google Flow 开启了「智能体 / Agent」自动润色，篡改了严格的绿幕与防折返指令 | 生成前务必**关掉 Flow 智能体开关**，原文直投英文防折返提示词。 |
| **3** | **部分视频前 2~3 秒先反向转再折返** | AI 环绕视频（尤其 Flow `Omni 1.2 Flash`）偶发在前 2.5 秒先往左试探再顺时针发力，若直接线性抽帧会导致 5 套转动方向打架 | 先跑 `scripts/inspect_rotation.py` 看帧号标尺图；在 `phase_calibration.json` 里把折返套数设 `reuse_0_180_from_360_540: true` 并只填后半段单向帧号（`180°..720°`），脚本自动剔除前段废帧并锁死 5 套 100% 同向顺时针！ |
| **4** | **脚下长出黑圆盘切平鞋底 / 人物突然迈步** | 提示词写了 `turntable / 旋转底座`，或首帧摆拍脚跟微踮 | ① 提示词严禁出现转盘词，改写 **`Bullet-time 720° orbital camera`** 并强调 `NO pedestal / NO circular base`；② 首帧双脚务必**稳稳平踩地面（别踮脚）**，且跑 `normalize_looks.py` 留足上下 `≥13%` 纯绿安全区。 |
| **5** | **模特眼球一直斜眼追着镜头看（恐怖谷效应）** | 默认视频模型会让人物保持“眼神看镜头”，环绕到侧面时眼球剧烈斜视 | 提示词强制加入救命咒语：**`CRITICAL EYE GAZE: her eyes and pupils stay strictly locked straight forward aligned with the tip of her nose, never side-eyeing or tracking the camera as it orbits`**。 |
| **6** | **白蕾丝裙摆、白袜、半透明黑丝发绿，或鹅黄衣服被抠穿** | 绿幕地面强烈反光染绿下半身浅色/半透明材质，普通一键抠像拉太狠又会抠穿浅黄色衣物 | 运行 `scripts/process_greenscreen_720.py` 内置的**两级去绿反光算法**：① 全域清除 `G > max(R,B)`（鹅黄因 `R>G` 100% 免疫）；② 下半身地板反光区（`y > 56%`）定向中和黄绿反光，并强制导出 200% 局部放大图肉眼复检！ |
| **7** | **换装瞬间人物糊成灰雾，底部彩虹色轮糊成一整条死红** | ① 旋转动态模糊给得太重（10~15px）；② 彩虹色轮首尾红橙色带挤太密 | 模板已封板 **`v1.1` 克制模糊参数**：人物快门柔边收轻至峰值 `2.1px`（仅 `>260°/s` 极窄窗口介入）、三卡纵向模糊峰值 `4.8px`、底部 48 卡色轮改用严格 `7.5°` 均匀全光谱 + 小角度光学同心圆弧残影，高速甩切依然清晰拉丝！ |
