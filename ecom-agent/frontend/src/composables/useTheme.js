import { computed, ref } from 'vue'

/** 主题偏好持久化 key：存于浏览器本地，与业务数据无关 */
export const THEME_STORAGE_KEY = 'ecom_ui_theme'

export const THEMES = [
  {
    key: 'tide',
    name: '潮汐玻璃',
    en: 'TIDAL GLASS',
    mood: '柔和 · 空间感 · AI 助手',
    desc: '海雾薄荷底上叠珊瑚橙与奶油黄光斑，半透明磨砂卡片与悬浮胶囊式侧栏；默认主题，轻盈但有层次。',
    tags: ['磨砂玻璃', 'Sora + Manrope', '珊瑚 / 海玻璃青'],
    palette: ['#eef8f5', '#0b3b34', '#ff6b57', '#16a88e', '#f2b55e'],
    swatches: [
      { name: '海雾薄荷', value: '#eef8f5' },
      { name: '深潮青', value: '#0b3b34' },
      { name: '珊瑚橙', value: '#ff6b57' },
      { name: '海玻璃青', value: '#16a88e' },
      { name: '奶油黄', value: '#f2b55e' }
    ],
    default: true
  },
  {
    key: 'night',
    name: '夜间指挥舱',
    en: 'NIGHT TELEMETRY',
    mood: '深色 · 遥测 · 盯盘',
    desc: '墨黑仪表盘配荧光黄绿与朱橙告警，等宽数字和细线网格；适合夜间盯盘与异常频发的运营节奏。',
    tags: ['深色仪表盘', 'Chakra Petch + JetBrains Mono', '荧光黄绿 / 朱橙'],
    palette: ['#060a09', '#0b1210', '#cbfb5a', '#ff6a3d', '#6fe3ff'],
    swatches: [
      { name: '墨黑底', value: '#060a09' },
      { name: '面板墨', value: '#0b1210' },
      { name: '荧光黄绿', value: '#cbfb5a' },
      { name: '朱橙告警', value: '#ff6a3d' },
      { name: '冰蓝', value: '#6fe3ff' }
    ]
  },
  {
    key: 'editorial',
    name: '商户日报',
    en: "THE MERCHANT'S DAILY",
    mood: '报刊 · 编辑感 · 晨读',
    desc: '把每日晨报做成一张财经报纸：宋体与衬线大字、细线分栏、朱红印章和报刊图表；适合每天两分钟读完经营全貌。',
    tags: ['报刊排版', 'DM Serif + 宋体', '米黄纸 / 朱红'],
    palette: ['#f1e9d8', '#1b1814', '#b43a24', '#2f6b52', '#b7aa91'],
    swatches: [
      { name: '报纸米黄', value: '#f1e9d8' },
      { name: '墨黑', value: '#1b1814' },
      { name: '朱红印章', value: '#b43a24' },
      { name: '报刊墨绿', value: '#2f6b52' },
      { name: '纸线', value: '#b7aa91' }
    ]
  },
  {
    key: 'hyper',
    name: 'HYPERSELL 酸系粗野',
    en: 'HYPERSELL BRUTAL',
    mood: '高能 · 撞色 · 新粗野',
    desc: '奶油底 + 克莱因蓝大色块 + 荧光酸绿，粗黑描边与硬投影；像 TikTok 内容生意本身一样直接、响亮。',
    tags: ['新粗野主义', 'Bricolage Grotesque', '克莱因蓝 / 酸绿 / 橙'],
    palette: ['#fff3d6', '#2845ff', '#ff5c21', '#d9ff3f', '#111111'],
    swatches: [
      { name: '奶油底', value: '#fff3d6' },
      { name: '克莱因蓝', value: '#2845ff' },
      { name: '朱橙', value: '#ff5c21' },
      { name: '荧光酸绿', value: '#d9ff3f' },
      { name: '粗黑', value: '#111111' }
    ]
  },
  {
    key: 'maison',
    name: '黑金商行',
    en: 'MAISON LIYUN',
    mood: '奢华 · 装饰艺术 · 对外演示',
    desc: '深漆侧栏配黄铜细线、羊皮纸画布与宋体/Cormorant 大字，卡片带金线内框；面向老板与高客单品牌的对外汇报。',
    tags: ['Art Deco', 'Cormorant Garamond + 宋体', '黑漆 / 黄铜金'],
    palette: ['#16110d', '#f0e6d2', '#c8a15a', '#a6402b', '#245c4b'],
    swatches: [
      { name: '黑漆', value: '#16110d' },
      { name: '羊皮纸', value: '#f0e6d2' },
      { name: '黄铜金', value: '#c8a15a' },
      { name: '朱印红', value: '#a6402b' },
      { name: '墨玉绿', value: '#245c4b' }
    ]
  }
]

const VALID_KEYS = THEMES.map(t => t.key)

function normalizeTheme(key) {
  return VALID_KEYS.includes(key) ? key : 'tide'
}

function readSavedTheme() {
  try {
    return normalizeTheme(localStorage.getItem(THEME_STORAGE_KEY))
  } catch {
    return 'tide'
  }
}

const theme = ref(readSavedTheme())

/** 立即应用主题：只改根节点 data-theme 与本地存储，不触碰业务数据 */
export function applyTheme(key, { persist = true } = {}) {
  const normalized = normalizeTheme(key)
  theme.value = normalized
  if (typeof document !== 'undefined') {
    document.documentElement.setAttribute('data-theme', normalized)
  }
  if (persist) {
    try {
      localStorage.setItem(THEME_STORAGE_KEY, normalized)
    } catch {
      /* 隐私模式写入失败时仍保证本次会话可切换 */
    }
  }
  return normalized
}

/** 应用启动时调用一次：读取已保存偏好，缺省为潮汐玻璃 */
export function initTheme() {
  const saved = readSavedTheme()
  applyTheme(saved, { persist: false })
  return saved
}

export function setTheme(key) {
  return applyTheme(key)
}

export function useTheme() {
  const activeTheme = computed(() => THEMES.find(t => t.key === theme.value) || THEMES[0])
  return {
    theme,
    themes: THEMES,
    activeTheme,
    setTheme,
    resetTheme: () => applyTheme('tide')
  }
}
