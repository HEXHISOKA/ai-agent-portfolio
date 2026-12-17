// 图表统一主题适配：从当前 data-theme 的 CSS 变量取色，切换主题后重挂载页面即生效
const ROLE_MAP = {
  primary: ['--chart-primary', '#0f7465'],
  secondary: ['--chart-secondary', '#16a88e'],
  warning: ['--chart-warning', '#c08a2e'],
  warningText: ['--chart-warning-text', '#8f6113'],
  danger: ['--chart-danger', '#e8563f'],
  dangerSoft: ['--chart-danger-soft', 'rgba(232, 86, 63, 0.45)'],
  good: ['--chart-good', '#0f8a70'],
  goodDark: ['--chart-good-dark', '#0a6653'],
  info: ['--chart-info', '#4b8a94'],
  muted: ['--chart-muted', '#557b71'],
  faint: ['--chart-faint', '#8aa69e'],
  axis: ['--chart-axis', 'rgba(11, 59, 52, 0.2)'],
  grid: ['--chart-grid', 'rgba(11, 59, 52, 0.08)'],
  gridSoft: ['--chart-grid-soft', 'rgba(11, 59, 52, 0.13)'],
  text: ['--chart-text', '#0b3b34'],
  textSoft: ['--chart-text-soft', '#2f5a50'],
  surface: ['--chart-surface', 'rgba(255, 255, 255, 0.55)'],
  tooltipBg: ['--chart-tooltip-bg', 'rgba(255, 255, 255, 0.96)'],
  tooltipBorder: ['--chart-tooltip-border', 'rgba(11, 59, 52, 0.15)'],
  tooltipText: ['--chart-tooltip-text', '#153f38'],
  neutral: ['--chart-neutral', '#8aa69e'],
  brass: ['--chart-brass', '#e6bd85'],
  primarySoft: ['--chart-primary-soft', '#9fd2c6'],
  series5: ['--chart-5', '#5b8fa8'],
  series6: ['--chart-6', '#e6bd85'],
  series7: ['--chart-7', '#6e8f7d'],
  series8: ['--chart-8', '#c98a7a'],
  series9: ['--chart-9', '#7c8a84']
}

export function cssVar(name, fallback = '') {
  if (typeof window === 'undefined' || !document?.documentElement) return fallback
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim()
  return value || fallback
}

/** 取当前主题下的语义图表色 */
export function themeColor(role) {
  const item = ROLE_MAP[role]
  if (!item) return role
  return cssVar(item[0], item[1])
}

// 数组代理：每次索引访问都读取当前主题变量，兼容 CHART_COLORS[i]、.length 与遍历
const BASE_COLORS = new Array(9).fill('')
export const CHART_COLORS = new Proxy(BASE_COLORS, {
  get(target, prop, receiver) {
    if (prop === 'length') return 9
    if (typeof prop === 'string' && /^\d+$/.test(prop)) {
      const idx = Number(prop)
      if (idx >= 0 && idx < 9) return themeColor(`series${idx + 1}`) || cssVar(`--chart-${idx + 1}`, '#0f7465')
    }
    return Reflect.get(target, prop, receiver)
  },
  has(target, prop) {
    if (prop === 'length') return true
    if (typeof prop === 'string' && /^\d+$/.test(prop)) return Number(prop) >= 0 && Number(prop) < 9
    return Reflect.has(target, prop)
  }
})
// series1..series4 不在 ROLE_MAP 里，补进按编号映射
for (let i = 1; i <= 9; i += 1) {
  ROLE_MAP[`series${i}`] = [`--chart-${i}`, ['#0f7465', '#16a88e', '#f2b55e', '#e8563f', '#5b8fa8', '#e6bd85', '#6e8f7d', '#c98a7a', '#7c8a84'][i - 1]]
}

const RISK_MAP = {
  critical: ['--chart-danger', '#e8563f'],
  warning: ['--chart-warning', '#c08a2e'],
  overstock: ['--chart-neutral', '#8aa69e'],
  healthy: ['--chart-good', '#0f8a70']
}
export const RISK_COLORS = new Proxy({}, {
  get(_, prop) {
    const item = RISK_MAP[prop]
    return item ? cssVar(item[0], item[1]) : undefined
  }
})

export const TEXT_STYLE = {
  get color() { return themeColor('muted') },
  fontFamily: 'inherit'
}

export function money(v) {
  return Number(v || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}
export function compactMoney(v) {
  const n = Number(v || 0)
  const abs = Math.abs(n)
  if (abs >= 1000000) return `$${(n / 1000000).toFixed(1)}M`
  if (abs >= 1000) return `$${(n / 1000).toFixed(1)}k`
  return `$${n.toFixed(0)}`
}
export function axisCategory(extra = {}) {
  return {
    type: 'category',
    axisLine: { lineStyle: { color: themeColor('axis') } },
    axisTick: { show: false },
    axisLabel: { color: themeColor('muted'), fontSize: 11 },
    ...extra
  }
}
export function axisValue(extra = {}) {
  return {
    type: 'value',
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: { color: themeColor('muted'), fontSize: 11 },
    splitLine: { lineStyle: { color: themeColor('grid') } },
    ...extra
  }
}
export function tooltip(extra = {}) {
  return {
    trigger: 'axis',
    confine: true,
    backgroundColor: themeColor('tooltipBg'),
    borderColor: themeColor('tooltipBorder'),
    textStyle: { color: themeColor('tooltipText'), fontSize: 12 },
    ...extra
  }
}
// 空数据占位：明确展示业务维度但不编造任何数值
export function emptyChartOption(title, categories = []) {
  return {
    graphic: [{
      type: 'text', left: 'center', top: 'middle',
      style: { text: title || '暂无数据', fill: themeColor('faint'), fontSize: 13, fontFamily: 'inherit' }
    }],
    xAxis: { type: 'category', data: categories, show: false },
    yAxis: { type: 'value', show: false },
    series: [{ type: 'bar', data: [] }]
  }
}
