/** 首页卡片里的迷你 SVG 图表计算：只做几何，不引入图表库 */
export function lineGeometry(values, { width = 640, height = 150, padX = 4, padTop = 12, padBottom = 8, zeroBase = true } = {}) {
  const nums = (values || []).map(value => Number(value) || 0)
  if (!nums.length) return { points: [], line: '', area: '', hi: 0, lo: 0, width, height }
  const rawHi = Math.max(...nums)
  const rawLo = Math.min(...nums)
  const hi = rawHi === rawLo ? rawHi + 1 : rawHi
  const lo = zeroBase ? Math.min(0, rawLo) : rawLo
  const innerW = width - padX * 2
  const innerH = height - padTop - padBottom
  const span = hi - lo || 1
  const lastIndex = Math.max(nums.length - 1, 1)
  const points = nums.map((value, index) => ({
    x: Number((padX + (index / lastIndex) * innerW).toFixed(2)),
    y: Number((padTop + (1 - (value - lo) / span) * innerH).toFixed(2)),
    value
  }))
  const line = points.map((point, index) => `${index ? 'L' : 'M'}${point.x},${point.y}`).join(' ')
  const area = points.length
    ? `${line} L${points[points.length - 1].x},${height - padBottom} L${points[0].x},${height - padBottom} Z`
    : ''
  return { points, line, area, hi, lo, width, height }
}

export function barGeometry(values, { width = 640, height = 180, padBottom = 20, padTop = 14, gap = 0.34 } = {}) {
  const nums = (values || []).map(value => Number(value) || 0)
  if (!nums.length) return { bars: [], baseline: height - padBottom }
  const hi = Math.max(...nums, 1)
  const slot = width / nums.length
  const barWidth = Math.max(slot * (1 - gap), 2)
  const innerH = height - padBottom - padTop
  const bars = nums.map((value, index) => {
    const barHeight = Math.max((value / hi) * innerH, 1)
    return {
      x: Number((slot * index + (slot - barWidth) / 2).toFixed(2)),
      y: Number((height - padBottom - barHeight).toFixed(2)),
      width: Number(barWidth.toFixed(2)),
      height: Number(barHeight.toFixed(2)),
      value,
      index
    }
  })
  return { bars, baseline: height - padBottom, hi }
}

export function pctDelta(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return null
  return `${Number(value) > 0 ? '+' : ''}${Number(value).toFixed(1)}%`
}
