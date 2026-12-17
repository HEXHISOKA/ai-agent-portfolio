<template>
  <div class="page-container ops-page">
    <div class="content-card ops-head">
      <div>
        <div class="ops-head__title">每日晨报</div>
        <div class="ops-head__sub">
          业务日 {{ briefing?.report_date || '—' }} · 数据源：{{ briefing?.data_source || '拟真数据集' }}
          <span class="ops-badge ops-badge--muted" style="margin-left: 6px">TikTok Shop API 未接入</span>
          <span class="ops-badge ops-badge--muted" style="margin-left: 4px">{{ feishuStatus }}</span>
        </div>
      </div>
      <div class="ops-head__actions">
        <el-date-picker v-model="date" type="date" value-format="YYYY-MM-DD" placeholder="选择业务日" style="width: 150px" @change="load(false)" />
        <el-button :loading="loading" @click="load(true)">刷新</el-button>
        <el-button type="primary" :loading="generating" @click="regenerate">重新生成</el-button>
        <el-button :loading="pushing" @click="push">推送飞书</el-button>
      </div>
    </div>

    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />
    <el-alert v-if="pushNote" :title="pushNote" type="warning" :closable="false" show-icon />

    <div v-loading="loading" class="ops-page">
      <template v-if="briefing">
        <div class="content-card">
          <div class="ops-head__title" style="font-size: 16px">{{ briefing.headline }}</div>
          <div class="ops-notice" style="margin-top: 8px">
            晨报按规则从本店拟真数据自动汇总（订单 / 售后 / 评价 / 广告 / 库存）；异常项已生成到「异常预警」并保留处理闭环。
          </div>
        </div>

        <div class="content-card">
          <div class="ops-panel-title">
            <h3>近 14 天销售趋势</h3>
            <span class="ops-text-muted" style="font-size: 12px">GMV (USD) 柱 × 订单量线 × GMV 7 日均线</span>
          </div>
          <OpsChart :option="salesTrendOption" height="280px" />
        </div>

        <div class="ops-grid-2">
          <div class="content-card">
            <div class="ops-panel-title">
              <h3>近 7 天售后原因分布</h3>
              <span class="ops-text-muted" style="font-size: 12px">售后单量 · 悬停看退款金额</span>
            </div>
            <OpsChart :option="reasonOption" height="260px" />
          </div>
          <div class="content-card">
            <div class="ops-panel-title">
              <h3>近 7 天成本结构</h3>
              <span class="ops-text-muted" style="font-size: 12px">USD · 成本合计 ${{ money(totalCost) }}</span>
            </div>
            <OpsChart :option="costOption" height="260px" />
          </div>
        </div>

        <div class="ops-grid-2">
          <div class="content-card">
            <div class="ops-panel-title">
              <h3>近 14 天负评率趋势</h3>
              <span class="ops-text-muted" style="font-size: 12px">1–2 星条数 × 占当日新增评价</span>
            </div>
            <OpsChart :option="reviewTrendOption" height="250px" />
          </div>
          <div class="content-card">
            <div class="ops-panel-title">
              <h3>近 7 天每日及时发货率</h3>
              <span class="ops-text-muted" style="font-size: 12px">到期订单口径 · 目标 90%</span>
            </div>
            <OpsChart :option="fulfillmentOption" height="250px" />
          </div>
        </div>

        <div class="ops-kpi-grid">
          <div v-for="k in briefing.kpis" :key="k.key" class="ops-kpi" :class="kpiTone(k)">
            <div class="ops-kpi__label">{{ k.label }}</div>
            <div class="ops-kpi__value">
              {{ kpiDisplay(k) }}
            </div>
            <div class="ops-kpi__hint">
              <span v-if="k.delta_pct !== null && k.delta_pct !== undefined" :class="deltaClass(k.delta_pct)">
                {{ k.key === 'refund_rate' || k.key === 'negative_rate' ? '较上期 ' : '较前7日 ' }}{{ signed(k.delta_pct) }}{{ k.key === 'refund_rate' || k.key === 'negative_rate' ? ' 个百分点' : '%' }}
              </span>
              <span v-if="k.delta_pct !== null && k.delta_pct !== undefined"> · </span>
              {{ k.hint }}
            </div>
          </div>
        </div>

        <div class="ops-grid-2">
          <div v-for="sec in briefing.sections" :key="sec.key" class="content-card">
            <div class="ops-panel-title">
              <h3>{{ sec.title }}</h3>
              <span class="ops-badge" :class="toneBadge(sec.tone)">{{ toneLabel(sec.tone) }}</span>
            </div>
            <ul class="ops-points">
              <li v-for="(p, i) in sec.points" :key="i">{{ p }}</li>
            </ul>
          </div>
        </div>

        <div class="ops-grid-2">
          <div class="content-card">
            <div class="ops-panel-title">
              <h3>今日建议动作</h3>
              <button class="ops-link-btn" @click="router.push('/manager/alerts')">进入预警中心 →</button>
            </div>
            <div class="ops-list">
              <div v-for="(a, i) in briefing.actions" :key="i" class="ops-list__item">
                <div class="ops-list__head">
                  <span class="ops-badge" :class="a.severity === 'critical' ? 'ops-badge--danger' : a.severity === 'warning' ? 'ops-badge--warning' : 'ops-badge--muted'">
                    {{ a.severity === 'critical' ? '优先' : a.severity === 'warning' ? '跟进' : '常规' }}
                  </span>
                  <strong>{{ a.title }}</strong>
                </div>
                <div class="ops-list__body">{{ a.action }}</div>
              </div>
            </div>
          </div>
          <div class="content-card">
            <div class="ops-panel-title">
              <h3>待处理预警</h3>
              <span class="ops-badge ops-badge--danger" v-if="briefing.alert_summary?.critical_open">
                {{ briefing.alert_summary.critical_open }} 条严重未解决
              </span>
            </div>
            <div v-if="briefing.top_alerts?.length" class="ops-list">
              <div v-for="a in briefing.top_alerts" :key="a.id" class="ops-list__item" style="cursor: pointer" @click="openAlert(a.id)">
                <div class="ops-list__head">
                  <span class="ops-badge" :class="a.severity === 'critical' ? 'ops-badge--danger' : 'ops-badge--warning'">{{ a.severity_label }}</span>
                  <span class="ops-badge ops-badge--muted">{{ a.alert_type_label }}</span>
                  <span class="ops-badge" :class="a.status === 'resolved' ? 'ops-badge--good' : 'ops-badge--info'">{{ a.status_label }}</span>
                </div>
                <div class="ops-list__body"><strong>{{ a.title }}</strong> · {{ a.shop_name }}<span v-if="a.product_name"> · {{ a.product_name }}</span></div>
              </div>
            </div>
            <div v-else class="ops-empty">暂无待处理预警</div>
          </div>
        </div>

        <div v-if="briefing.top_products?.length" class="content-card">
          <div class="ops-panel-title"><h3>近 7 日商品 Top</h3><span class="ops-text-muted" style="font-size: 12px">按 GMV（USD）</span></div>
          <el-table :data="briefing.top_products" size="small">
            <el-table-column prop="product_name" label="商品" min-width="160" />
            <el-table-column prop="units" label="件数" width="80" />
            <el-table-column prop="orders" label="订单数" width="90" />
            <el-table-column label="GMV (USD)" width="130"><template #default="{ row }">${{ money(row.gmv_usd) }}</template></el-table-column>
            <el-table-column label="其中退款损失 (USD)" width="150"><template #default="{ row }">${{ money(row.refund_usd) }}</template></el-table-column>
          </el-table>
        </div>
      </template>
      <el-empty v-else-if="!loading" description="暂无晨报数据" />
    </div>
  </div>
</template>

<script setup>
import { themeColor } from '@/utils/chartTheme'
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import request from '@/utils/request'
import { getBriefing, regenerateBriefing, pushFeishu, getOpsIntegrations } from '@/api/ops'
import OpsChart from '@/components/OpsChart.vue'
import {
  CHART_COLORS, TEXT_STYLE, axisCategory, axisValue, tooltip,
  compactMoney, emptyChartOption
} from '@/utils/chartTheme'

const router = useRouter()
const briefing = ref(null), loading = ref(false), generating = ref(false), pushing = ref(false)
const date = ref(''), error = ref(''), pushNote = ref(''), integrations = ref([])

const feishuStatus = computed(() => integrations.value.find(i => i.key === 'feishu')?.status_label || '飞书授权未接入')
const money = (v) => Number(v || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const kpiDisplay = (k) => {
  if (k.format === 'money') return `$${money(k.value)}`
  if (k.format === 'pct') return `${k.value}%`
  return Number(k.value).toLocaleString('en-US')
}
const signed = (v) => `${Number(v) > 0 ? '+' : ''}${Number(v)}`
const deltaClass = (v) => Number(v) > 0 ? 'ops-delta--up' : Number(v) < 0 ? 'ops-delta--down' : 'ops-delta--flat'
const kpiTone = (k) => k.tone === 'danger' ? 'ops-kpi--danger' : k.tone === 'warning' ? 'ops-kpi--warning' : ''
const toneBadge = (tone) => tone === 'danger' ? 'ops-badge--danger' : tone === 'warning' ? 'ops-badge--warning' : 'ops-badge--muted'
const toneLabel = (tone) => tone === 'danger' ? '需优先处理' : tone === 'warning' ? '需关注' : '常规'
const totalCost = computed(() => (briefing.value?.cost_breakdown || []).reduce((s, x) => s + Number(x.value || 0), 0))

const salesTrendOption = computed(() => {
  const rows = briefing.value?.sales_trend || []
  if (!rows.length) return emptyChartOption('暂无销售趋势数据')
  const dates = rows.map(r => r.date.slice(5))
  const gmv = rows.map(r => Number(r.gmv_usd || 0))
  const orders = rows.map(r => Number(r.orders || 0))
  // 7 日移动平均：从第 7 天起才有值，用来判断昨日是否偏离常态
  const ma7 = rows.map((_, i) => {
    if (i < 6) return null
    const seg = rows.slice(i - 6, i + 1)
    return Number((seg.reduce((s, r) => s + Number(r.gmv_usd || 0), 0) / 7).toFixed(2))
  })
  return {
    textStyle: TEXT_STYLE,
    legend: { top: 0, right: 0, itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11, color: themeColor('muted') } },
    tooltip: tooltip({
      formatter: params => {
        const idx = params[0]?.dataIndex
        const r = rows[idx]
        const lines = [r.date, `GMV：$${money(r.gmv_usd)}`, `订单：${r.orders} 单`]
        if (ma7[idx] !== null) lines.push(`GMV 7 日均：$${money(ma7[idx])}`)
        return lines.join('<br/>')
      }
    }),
    grid: { left: 8, right: 12, top: 36, bottom: 4, containLabel: true },
    xAxis: axisCategory({ data: dates }),
    yAxis: [
      axisValue({ name: 'GMV (USD)', nameTextStyle: { color: themeColor('faint'), fontSize: 10 }, axisLabel: { color: themeColor('muted'), fontSize: 11, formatter: v => compactMoney(v) } }),
      axisValue({ name: '订单', nameTextStyle: { color: themeColor('faint'), fontSize: 10 }, splitLine: { show: false }, minInterval: 1 })
    ],
    series: [
      { name: 'GMV', type: 'bar', barMaxWidth: 18, itemStyle: { color: themeColor('primarySoft'), borderRadius: [3, 3, 0, 0] }, data: gmv },
      { name: 'GMV 7日均线', type: 'line', smooth: true, symbol: 'none', lineStyle: { width: 2, color: themeColor('primary') }, itemStyle: { color: themeColor('primary') }, data: ma7 },
      { name: '订单量', type: 'line', yAxisIndex: 1, smooth: true, symbolSize: 5, lineStyle: { width: 2, color: themeColor('warning') }, itemStyle: { color: themeColor('warning') }, data: orders }
    ]
  }
})

const reasonOption = computed(() => {
  const rows = (briefing.value?.after_sales_top_reasons || []).slice().sort((a, b) => a.count - b.count)
  if (!rows.length) return emptyChartOption('近 7 天暂无售后申请')
  return {
    textStyle: TEXT_STYLE,
    tooltip: tooltip({
      formatter: p => {
        const r = rows[p[0].dataIndex]
        return `${r.label}<br/>售后 ${r.count} 单（${r.share_pct}%）<br/>退款 $${money(r.refund_usd)}`
      }
    }),
    grid: { left: 8, right: 92, top: 8, bottom: 4, containLabel: true },
    xAxis: axisValue({ minInterval: 1, axisLabel: { show: false }, splitLine: { show: false } }),
    yAxis: axisCategory({ data: rows.map(r => r.label), axisLabel: { color: themeColor('textSoft'), fontSize: 11, width: 118, overflow: 'truncate' } }),
    series: [{
      type: 'bar', barMaxWidth: 16,
      data: rows.map((r, i) => ({ value: r.count, itemStyle: { color: i === rows.length - 1 ? themeColor('danger') : CHART_COLORS[i % CHART_COLORS.length], borderRadius: [0, 4, 4, 0] } })),
      label: { show: true, position: 'right', fontSize: 11, color: themeColor('muted'), formatter: p => `${rows[p.dataIndex].count} 单 · ${rows[p.dataIndex].share_pct}%` }
    }]
  }
})

const costOption = computed(() => {
  const rows = (briefing.value?.cost_breakdown || []).map(r => ({ name: r.label, value: Number(r.value || 0) }))
  if (!rows.length) return emptyChartOption('暂无成本数据')
  return {
    color: CHART_COLORS,
    textStyle: TEXT_STYLE,
    tooltip: tooltip({ trigger: 'item', formatter: p => `${p.name}<br/>$${money(p.value)}（${p.percent}%）` }),
    legend: { type: 'scroll', orient: 'vertical', right: 0, top: 'center', itemWidth: 10, itemHeight: 8, textStyle: { fontSize: 11, color: themeColor('textSoft') } },
    series: [{
      type: 'pie', radius: ['46%', '70%'], center: ['30%', '52%'], avoidLabelOverlap: true,
      itemStyle: { borderColor: themeColor('surface'), borderWidth: 2, borderRadius: 3 },
      label: { show: false },
      emphasis: { label: { show: true, formatter: '{b}\n{d}%', fontSize: 11, color: themeColor('text') } },
      data: rows
    }]
  }
})

const reviewTrendOption = computed(() => {
  const rows = briefing.value?.review_trend || []
  if (!rows.length) return emptyChartOption('暂无评价趋势')
  return {
    textStyle: TEXT_STYLE,
    legend: { top: 0, right: 0, itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11, color: themeColor('muted') } },
    tooltip: tooltip({
      formatter: p => {
        const r = rows[p[0].dataIndex]
        return `${r.date}<br/>评价 ${r.total} 条 · 负评 ${r.negative} 条<br/>负评率 ${r.total ? r.negative_rate_pct + '%' : '—'}`
      }
    }),
    grid: { left: 8, right: 12, top: 34, bottom: 4, containLabel: true },
    xAxis: axisCategory({ data: rows.map(r => r.date.slice(5)) }),
    yAxis: [
      axisValue({ name: '负评条数', nameTextStyle: { color: themeColor('faint'), fontSize: 10 }, minInterval: 1 }),
      axisValue({ name: '负评率', nameTextStyle: { color: themeColor('faint'), fontSize: 10 }, splitLine: { show: false }, axisLabel: { color: themeColor('muted'), fontSize: 11, formatter: v => v + '%' } })
    ],
    series: [
      { name: '负评条数', type: 'bar', barMaxWidth: 16, itemStyle: { color: themeColor('dangerSoft'), borderRadius: [3, 3, 0, 0] }, data: rows.map(r => r.negative) },
      { name: '负评率', type: 'line', yAxisIndex: 1, smooth: true, connectNulls: false, symbolSize: 5, lineStyle: { width: 2, color: themeColor('danger') }, itemStyle: { color: themeColor('danger') }, data: rows.map(r => r.total ? r.negative_rate_pct : null) }
    ]
  }
})

const fulfillmentOption = computed(() => {
  const rows = briefing.value?.fulfillment_trend || []
  if (!rows.length) return emptyChartOption('暂无履约数据')
  return {
    textStyle: TEXT_STYLE,
    legend: { top: 0, right: 0, itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11, color: themeColor('muted') } },
    tooltip: tooltip({
      formatter: p => {
        const r = rows[p[0].dataIndex]
        return `${r.date}<br/>到期 ${r.due} 单 · 及时 ${r.on_time} 单<br/>延迟或未发 ${r.late} 单 · 及时率 ${r.on_time_rate}%`
      }
    }),
    grid: { left: 8, right: 12, top: 34, bottom: 4, containLabel: true },
    xAxis: axisCategory({ data: rows.map(r => r.date.slice(5)) }),
    yAxis: axisValue({ min: 0, max: 100, axisLabel: { color: themeColor('muted'), fontSize: 11, formatter: v => v + '%' } }),
    series: [{
      name: '及时发货率', type: 'line', smooth: true, symbolSize: 5,
      itemStyle: { color: themeColor('good') }, lineStyle: { width: 2, color: themeColor('good') },
      areaStyle: { color: 'rgba(16,185,129,0.10)' },
      data: rows.map(r => r.on_time_rate),
      markLine: { symbol: 'none', silent: true, lineStyle: { type: 'dashed', color: themeColor('warning') }, label: { formatter: '目标 90%', fontSize: 10, color: themeColor('warningText') }, data: [{ yAxis: 90 }] }
    }]
  }
})

async function loadIntegrations() {
  try {
    const res = await getOpsIntegrations()
    integrations.value = res.data?.items || []
  } catch { /* 状态读取失败不阻断晨报 */ }
}
async function load(refresh) {
  if (loading.value) return
  loading.value = true
  error.value = ''
  try {
    const res = await getBriefing({ date: date.value || undefined, refresh: refresh ? true : undefined })
    if (res.code !== 200) throw new Error(res.message || '晨报读取失败')
    briefing.value = res.data
    if (!date.value) date.value = res.data.report_date
  } catch (err) {
    error.value = err.message || '晨报读取失败'
  } finally {
    loading.value = false
  }
}
async function regenerate() {
  generating.value = true
  error.value = ''
  try {
    const res = await regenerateBriefing({ date: briefing.value?.report_date || date.value || undefined })
    if (res.code !== 200) throw new Error(res.message || '生成失败')
    briefing.value = res.data
    ElMessage.success('晨报已按当前数据重新生成')
  } catch (err) {
    error.value = err.message || '重新生成失败'
  } finally {
    generating.value = false
  }
}
async function push() {
  pushing.value = true
  pushNote.value = ''
  try {
    const res = await pushFeishu({ target_type: 'briefing', briefing_date: briefing.value?.report_date || date.value || undefined })
    const msg = res.data?.message || res.message || '飞书授权未接入'
    pushNote.value = `${msg}（未发送任何外部消息）`
  } catch (err) {
    pushNote.value = err.message || '推送请求失败'
  } finally {
    pushing.value = false
  }
}
function openAlert(id) {
  router.push({ path: '/manager/alerts', query: { alert_id: id } })
}
onMounted(() => {
  loadIntegrations()
  load(false)
})
</script>

<style scoped>
.ops-head__title { font-size: 18px; }
</style>
