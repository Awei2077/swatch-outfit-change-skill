export type HeaderSide = 'left' | 'right' | 'top' | 'bottom';

export interface SwatchItemConfig {
  /** Pantone TCX 色号（不含 PANTONE® 前缀，组件自动双行排版） */
  code: string;
  /** 实测棉布 Hex 色值 */
  hex: string;
  /** 白色纸质标签条所在边（三张卡错开朝向，绝不同向呆板排列） */
  headerSide: HeaderSide;
  /** 正脸缓漂中心时刻卡片质心 X (1080 画幅基准) */
  anchorX: number;
  /** 正脸缓漂中心时刻卡片质心 Y (1920 画幅基准) */
  anchorY: number;
  /** 正脸缓漂中心时刻卡片倾角（度） */
  midAngle: number;
  /** 入场/离场自旋方向 (+1 顺时针 / -1 逆时针) */
  spinDir: 1 | -1;
}

export interface LookItemConfig {
  id: 1 | 2 | 3 | 4 | 5;
  title: string;
  /** public/frames/ 下的子目录名 */
  framesDir: string;
  /** 上 / 中 / 下 3 张锯齿边棉布色卡配置 */
  swatches: [SwatchItemConfig, SwatchItemConfig, SwatchItemConfig];
}

export const VIDEO_SPEC = {
  width: 1080,
  height: 1920,
  fps: 60,
  durationInFrames: 806, // 13.433s @ 60fps
  canvasBg: '#FDFDFD',
  /** 默认免版权卡点节拍（由 gen_demo_beat.py 生成）；若改用自己的音乐，可替换为 'audio/bgm.mp3' */
  audioSrc: 'audio/bgm.wav',
  /** 5 个小节 180° 纯背面峰值角速度瞬切帧（严格领先主重音鼓点 5~7 帧） */
  cutFrames: [136, 269, 402, 536, 669] as const,
  /** 5 处主重音鼓点帧号（对应 2.383s / 4.600s / 6.833s / 9.033s / 11.233s） */
  beatFrames: [143, 276, 410, 542, 674] as const,
};

/**
 * 5 套穿搭 × 3 张锯齿棉布色卡完整参数表（支持在此文件一键改色/改号）
 */
export const LOOKS_CONFIG: LookItemConfig[] = [
  {
    id: 1,
    title: 'Look 1 · 法式粉蓝蕾丝',
    framesDir: 'frames/look1',
    swatches: [
      {
        code: '15-4020 TCX',
        hex: '#9BB5D0',
        headerSide: 'left',
        anchorX: 558,
        anchorY: 455,
        midAngle: -31,
        spinDir: -1,
      },
      {
        code: '11-0604 TCX',
        hex: '#F0E4D1',
        headerSide: 'right',
        anchorX: 512,
        anchorY: 905,
        midAngle: 13,
        spinDir: 1,
      },
      {
        code: '17-1227 TCX',
        hex: '#9C7557',
        headerSide: 'left',
        anchorX: 556,
        anchorY: 1345,
        midAngle: -29,
        spinDir: -1,
      },
    ],
  },
  {
    id: 2,
    title: 'Look 2 · 撞色鹅黄梅子紫',
    framesDir: 'frames/look2',
    swatches: [
      {
        code: '12-0643 TCX',
        hex: '#E3DF64',
        headerSide: 'right',
        anchorX: 522,
        anchorY: 460,
        midAngle: 26,
        spinDir: 1,
      },
      {
        code: '14-3812 TCX',
        hex: '#C1B6D8',
        headerSide: 'left',
        anchorX: 566,
        anchorY: 900,
        midAngle: -16,
        spinDir: -1,
      },
      {
        code: '19-3526 TCX',
        hex: '#70457D',
        headerSide: 'bottom',
        anchorX: 518,
        anchorY: 1340,
        midAngle: 29,
        spinDir: 1,
      },
    ],
  },
  {
    id: 3,
    title: 'Look 3 · 日系复古格纹学院',
    framesDir: 'frames/look3',
    swatches: [
      {
        code: '14-1511 TCX',
        hex: '#DEAEB9',
        headerSide: 'left',
        anchorX: 556,
        anchorY: 455,
        midAngle: -28,
        spinDir: -1,
      },
      {
        code: '11-0105 TCX',
        hex: '#EEE5D4',
        headerSide: 'right',
        anchorX: 486,
        anchorY: 900,
        midAngle: 15,
        spinDir: 1,
      },
      {
        code: '16-1330 TCX',
        hex: '#AE8058',
        headerSide: 'bottom',
        anchorX: 552,
        anchorY: 1340,
        midAngle: -27,
        spinDir: -1,
      },
    ],
  },
  {
    id: 4,
    title: 'Look 4 · 美式复古酒红丹宁',
    framesDir: 'frames/look4',
    swatches: [
      {
        code: '19-1625 TCX',
        hex: '#6C2535',
        headerSide: 'right',
        anchorX: 516,
        anchorY: 455,
        midAngle: 26,
        spinDir: 1,
      },
      {
        code: '14-4115 TCX',
        hex: '#B1C1D8',
        headerSide: 'left',
        anchorX: 562,
        anchorY: 895,
        midAngle: -16,
        spinDir: -1,
      },
      {
        code: '18-4026 TCX',
        hex: '#556E8C',
        headerSide: 'bottom',
        anchorX: 530,
        anchorY: 1335,
        midAngle: 28,
        spinDir: 1,
      },
    ],
  },
  {
    id: 5,
    title: 'Look 5 · 甜酷红心泡芙袖',
    framesDir: 'frames/look5',
    swatches: [
      {
        code: '19-1763 TCX',
        hex: '#AA243C',
        headerSide: 'right',
        anchorX: 522,
        anchorY: 455,
        midAngle: -22,
        spinDir: -1,
      },
      {
        code: '12-0738 TCX',
        hex: '#ECDE7D',
        headerSide: 'left',
        anchorX: 552,
        anchorY: 905,
        midAngle: 6,
        spinDir: 1,
      },
      {
        code: '17-3628 TCX',
        hex: '#876AA4',
        headerSide: 'bottom',
        anchorX: 546,
        anchorY: 1345,
        midAngle: -26,
        spinDir: -1,
      },
    ],
  },
];

export interface WheelBladeSpec {
  code: string;
  hex: string;
}

/**
 * 底部 48 卡全光谱 HSV 彩虹色轮序列（首尾无缝闭环，对齐原片实测 Pantone 号段）
 */
export const WHEEL_48_SWATCHES: WheelBladeSpec[] = [
  { code: '18-1662 TCX', hex: '#E2324A' },
  { code: '18-1761 TCX', hex: '#E0315F' },
  { code: '18-2043 TCX', hex: '#DE3173' },
  { code: '18-2140 TCX', hex: '#DD3188' },
  { code: '18-2336 TCX', hex: '#DA319C' },
  { code: '18-2527 TCX', hex: '#D931B0' },
  { code: '18-2929 TCX', hex: '#D731C3' },
  { code: '18-3230 TCX', hex: '#D332D5' },
  { code: '18-3331 TCX', hex: '#BE33D3' },
  { code: '18-3531 TCX', hex: '#A934D1' },
  { code: '18-3633 TCX', hex: '#9435D0' },
  { code: '18-3737 TCX', hex: '#8136CF' },
  { code: '18-3838 TCX', hex: '#6E37CE' },
  { code: '18-3945 TCX', hex: '#5C38CD' },
  { code: '18-3949 TCX', hex: '#4B3ACC' },
  { code: '19-3952 TCX', hex: '#3B3DCC' },
  { code: '18-4043 TCX', hex: '#3D50CC' },
  { code: '18-4051 TCX', hex: '#3E63CC' },
  { code: '17-4041 TCX', hex: '#4076CD' },
  { code: '17-4139 TCX', hex: '#4289CD' },
  { code: '16-4134 TCX', hex: '#439BCE' },
  { code: '16-4529 TCX', hex: '#44AED0' },
  { code: '15-4722 TCX', hex: '#50C2D1' },
  { code: '15-4825 TCX', hex: '#51D3D2' },
  { code: '14-5020 TCX', hex: '#53D4C3' },
  { code: '14-5125 TCX', hex: '#53D6B4' },
  { code: '15-5217 TCX', hex: '#54D8A6' },
  { code: '15-5516 TCX', hex: '#55DA96' },
  { code: '15-5534 TCX', hex: '#55DC87' },
  { code: '14-6017 TCX', hex: '#55DE76' },
  { code: '14-6327 TCX', hex: '#55E065' },
  { code: '15-6437 TCX', hex: '#56E255' },
  { code: '14-0156 TCX', hex: '#67E454' },
  { code: '14-0244 TCX', hex: '#79E553' },
  { code: '14-0445 TCX', hex: '#84E747' },
  { code: '13-0550 TCX', hex: '#98E846' },
  { code: '13-0648 TCX', hex: '#ADE944' },
  { code: '13-0643 TCX', hex: '#C1EA43' },
  { code: '13-0752 TCX', hex: '#D7EA41' },
  { code: '13-0758 TCX', hex: '#EBE93F' },
  { code: '13-0859 TCX', hex: '#EBD33D' },
  { code: '14-0952 TCX', hex: '#EABD3C' },
  { code: '15-1054 TCX', hex: '#EAA63A' },
  { code: '15-1153 TCX', hex: '#E98F38' },
  { code: '16-1255 TCX', hex: '#E87837' },
  { code: '16-1356 TCX', hex: '#E76035' },
  { code: '17-1456 TCX', hex: '#E64934' },
  { code: '17-1663 TCX', hex: '#E43334' },
];
