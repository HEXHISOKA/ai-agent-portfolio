import { computed, ref } from 'vue'
import { getBriefing, getFulfillment, getReviewTopics } from '@/api/ops'
import { useUser } from '@/utils/user'

const RISK_ORDER = { critical: 0, warning: 1, overstock: 2, healthy: 3 }
const round = (value, digits = 2) => Math.round(Number(value || 0) * 10 ** digits) / 10 ** digits
const money = value => Number(value || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const weekday = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六']

function dayOfYear(dateText) {
  if (!dateText) return 1
  const date = new Date(`${dateText}T00:00:00`)
  if (Number.isNaN(date.getTime())) return 1
  const start = new Date(date.getFullYear(), 0, 0)
  return Math.round((date - start) / 86400000)
}

/** 首页统一数据视图模型：读取运营台同一套 briefing / fulfillment / review-topics */
export function useHomeData() {
  const { userInfo } = useUser()
  const briefing = ref(null)
  const fulfillment = ref(null)
  const topicsData = ref(null)
  const loading = ref(false)
  const topicsLoading = ref(false)
  const error = ref('')
  const topicsError = ref(false)
  const updatedAt = ref('')

  async function loadTopics(refresh = false) {
    if (topicsLoading.value) return
    topicsLoading.value = true
    topicsError.value = false
    try {
      const res = await getReviewTopics({ days: 7, refresh })
      if (res.code === 200) topicsData.value = res.data
      else topicsError.value = true
    } catch {
      topicsError.value = true
    } finally {
      topicsLoading.value = false
    }
  }

  async function load(options = {}) {
    if (loading.value) return
    loading.value = true
    error.value = ''
    try {
      const [briefRes, fulfillRes] = await Promise.all([getBriefing(), getFulfillment({ days: 7 })])
      if (briefRes.code !== 200) throw new Error(briefRes.message || '读取晨报失败')
      if (fulfillRes.code !== 200) throw new Error(fulfillRes.message || '读取履约数据失败')
      briefing.value = briefRes.data
      fulfillment.value = fulfillRes.data
      updatedAt.value = new Date().toLocaleTimeString('zh-CN', { hour12: false })
      loadTopics(Boolean(options.refreshTopics))
    } catch (err) {
      error.value = err.message || '首页数据读取失败'
    } finally {
      loading.value = false
    }
  }

  const vm = computed(() => {
    const b = briefing.value
    if (!b) return null
    const f = fulfillment.value
    const kpi = Object.fromEntries((b.kpis || []).map(item => [item.key, item]))
    const ps = b.profit_summary || {}
    const asum = b.alert_summary || {}
    const gmv = kpi.gmv || { value: 0, delta_pct: null, hint: '' }
    const orders = kpi.orders || { value: 0, hint: '' }
    const refund = kpi.refund_rate || { value: 0, hint: '' }
    const neg = kpi.negative_rate || { value: 0, hint: '' }
    const onTime = kpi.on_time || { value: 0, hint: '' }
    const netKpi = kpi.net_profit || { value: ps.net_profit_usd || 0, hint: '' }
    const gmvDelta = gmv.delta_pct
    const gmvDirection = gmvDelta === null || gmvDelta === undefined ? 'flat' : gmvDelta > 0 ? 'up' : gmvDelta < 0 ? 'down' : 'flat'
    const trend = (b.sales_trend || []).map(row => ({
      date: row.date,
      gmv: Number(row.gmv_usd || 0),
      orders: Number(row.orders || 0)
    }))
    const reviewTrend = (b.review_trend || []).map(row => ({
      date: row.date,
      total: Number(row.total || 0),
      negative: Number(row.negative || 0),
      rate: Number(row.negative_rate_pct || 0)
    }))
    const alerts = (b.top_alerts || []).map(item => ({
      id: item.id,
      title: item.title,
      summary: item.summary,
      severity: item.severity,
      severityLabel: item.severity === 'critical' ? '严重' : item.severity === 'warning' ? '预警' : '提示',
      productName: item.product_name,
      shopName: item.shop_name,
      alertType: item.alert_type,
      alertTypeLabel: item.alert_type_label,
      alertDate: item.alert_date,
      status: item.status,
      statusLabel: item.status_label
    }))
    const topics = (topicsData.value?.topics || []).slice(0, 5).map(topic => ({
      label: topic.label,
      description: topic.description,
      count: Number(topic.count || 0),
      previous: Number(topic.previous_count || 0),
      share: Number(topic.share_pct || 0),
      severity: topic.severity,
      action: topic.suggested_action
    }))
    const maxTopicCount = Math.max(1, ...topics.map(topic => topic.count))
    const topicDenominator = Number(topicsData.value?.total_negative_current || 0)
    const inventoryRows = (f?.inventory || []).slice().sort((a, c2) => {
      const riskDiff = (RISK_ORDER[a.risk_level] ?? 9) - (RISK_ORDER[c2.risk_level] ?? 9)
      return riskDiff || Number(a.cover_days || 999) - Number(c2.cover_days || 999)
    })
    const inventory = inventoryRows.slice(0, 4).map(item => ({
      name: item.product_name,
      shop: item.shop_name,
      market: item.market,
      cover: Number(item.cover_days || 0),
      available: Number(item.available || 0),
      daily: Number(item.daily_sales_7d || 0),
      risk: item.risk_level,
      riskLabel: item.risk_label,
      lead: item.lead_time_days,
      eta: item.in_transit_eta,
      reorder: item.reorder_qty
    }))
    const fk = f?.kpis || {}
    const ringRefund = {
      label: '近 7 日退款率',
      value: Number(refund.value || 0),
      pct: Math.min(100, Math.round((Number(refund.value || 0) / 10) * 100)),
      sub: `占 10% 警戒线 ${Math.min(100, Math.round((Number(refund.value || 0) / 10) * 100))}%${refund.hint ? ` · ${refund.hint}` : ''}`,
      color: 'var(--chart-danger)',
      tone: Number(refund.value || 0) >= 10 ? 'danger' : 'warning'
    }
    const marginTarget = 15
    const ringMargin = {
      label: '近 7 日净利率',
      value: Number(ps.net_margin_pct ?? 0),
      pct: Math.min(100, Math.round((Number(ps.net_margin_pct ?? 0) / marginTarget) * 100)),
      sub: `净利 $${money(ps.net_profit_usd)} · 目标 ${marginTarget}%`,
      color: 'var(--chart-good)',
      tone: 'good'
    }
    const reportDate = b.report_date || ''
    const reportWeekday = reportDate ? weekday[new Date(`${reportDate}T00:00:00`).getDay()] : ''
    const sections = Object.fromEntries((b.sections || []).map(section => [section.key, section.points || []]))
    const primaryShop = (b.shop_split || [])[0]?.shop_name || '本店'
    const topicLead = topics[0]
    const headlineMain = gmvDirection === 'down'
      ? `昨日 GMV 回落 ${Math.abs(Number(gmvDelta || 0)).toFixed(1)}%，${topicLead ? `「${topicLead.label}」差评仍在高位` : '售后与负评仍需关注'}`
      : gmvDirection === 'up'
        ? `昨日 GMV 增长 ${Number(gmvDelta || 0).toFixed(1)}%，${topicLead ? `「${topicLead.label}」仍需跟进` : '售后与口碑保持关注'}`
        : `昨日 GMV 与近 7 日均值持平，${topicLead ? `「${topicLead.label}」差评需关注` : '售后与口碑保持关注'}`
    const aov = orders.value && gmv.value ? Number(gmv.value) / Number(orders.value) : 0
    const gmvValues = trend.map(point => point.gmv)
    const maxGmv = gmvValues.length ? Math.max(...gmvValues) : 0
    const minGmv = gmvValues.length ? Math.min(...gmvValues) : 0
    const lastAlertAction = (b.actions || []).find(item => item.alert_type === 'margin_breach') || (b.actions || [])[0]
    const profileName = userInfo.value?.name || userInfo.value?.username || '同学'
    return {
      profileName,
      reportDate,
      reportWeekday,
      issueNo: String(dayOfYear(reportDate)).padStart(3, '0'),
      primaryShop,
      dataSource: '本店业务库',
      headline: b.headline || '',
      headlineMain,
      sections,
      generatedAt: b.generated_at || '',
      gmv: {
        value: Number(gmv.value || 0),
        direction: gmvDirection,
        deltaPct: gmvDelta,
        deltaText: gmvDelta === null || gmvDelta === undefined ? '较 7 日均值持平' : `${gmvDelta < 0 ? '↓' : '↑'} ${Math.abs(Number(gmvDelta)).toFixed(1)}% vs 7 日均值`,
        hint: gmv.hint || ''
      },
      orders: { value: Number(orders.value || 0), hint: orders.hint || '', aov: round(aov) },
      refund,
      neg,
      onTime,
      netKpi,
      stockKpi: kpi.stock_risk || { value: 0, hint: '' },
      profit: ps,
      alertSummary: {
        open: Number(asum.open ?? 0),
        critical: Number(asum.critical_open ?? 0),
        warning: Number(asum.warning_open ?? 0),
        total: Number(asum.total ?? 0)
      },
      alerts,
      topics,
      topicsLoading: topicsLoading.value,
      topicsError: topicsError.value,
      topicsTotal: topicDenominator,
      maxTopicCount,
      inventory,
      inventorySummary: {
        critical: Number(fk.inventory_critical ?? 0),
        warning: Number(fk.inventory_warning ?? 0),
        overstock: Number(fk.inventory_overstock ?? 0),
        overdueUnshipped: Number(fk.overdue_unshipped ?? 0),
        onTimeRate: Number(fk.on_time_rate_pct ?? 0)
      },
      trend,
      reviewTrend,
      maxGmv,
      minGmv,
      ringRefund,
      ringMargin,
      shopSplit: b.shop_split || [],
      pullQuote: lastAlertAction?.action || '优先处理跌破价格底线与差评集中的商品，再评估广告与折扣放量。',
      aiQuestion: `${topicLead && topicLead.label.length <= 8 ? topicLead.label : '跑鞋开胶'}是普遍问题吗`
    }
  })

  return { briefing, fulfillment, topicsData, loading, topicsLoading, topicsError, error, updatedAt, vm, load, loadTopics }
}
