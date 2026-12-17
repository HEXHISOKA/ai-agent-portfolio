<template>
  <div class="page-container ops-page">
    <div class="content-card ops-head">
      <div>
        <div class="ops-head__title">履约与库存风险</div>
        <div class="ops-head__sub">业务日截至 {{ data?.anchor_date || '—' }} · 近 {{ days }} 天发货 SLA（付款后 24h 内发货）与当前库存覆盖（近 7 日日均销量、采购交期）</div>
      </div>
      <div class="ops-head__actions">
        <el-select v-model="days" style="width: 120px" @change="load">
          <el-option label="近 7 天" :value="7" />
          <el-option label="近 14 天" :value="14" />
          <el-option label="近 30 天" :value="30" />
        </el-select>
        <el-select v-model="shopId" clearable placeholder="全部店铺" style="width: 180px" @change="load">
          <el-option v-for="s in shops" :key="s.id" :label="s.name" :value="s.id" />
        </el-select>
        <el-button :loading="loading" @click="load">刷新</el-button>
      </div>
    </div>

    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />

    <template v-if="data">
      <div class="ops-kpi-grid">
        <div class="ops-kpi" :class="data.kpis.on_time_rate_pct < 90 ? 'ops-kpi--warning' : ''"><div class="ops-kpi__label">及时发货率</div><div class="ops-kpi__value">{{ data.kpis.on_time_rate_pct }}<small>%</small></div><div class="ops-kpi__hint">{{ data.kpis.on_time_count }} / {{ data.kpis.due_count }} 到期单</div></div>
        <div class="ops-kpi" :class="data.kpis.overdue_unshipped >= 10 ? 'ops-kpi--danger' : data.kpis.overdue_unshipped ? 'ops-kpi--warning' : ''"><div class="ops-kpi__label">超 SLA 未发货</div><div class="ops-kpi__value">{{ data.kpis.overdue_unshipped }}<small>单</small></div><div class="ops-kpi__hint">延迟发货 {{ data.kpis.late_count - data.kpis.overdue_unshipped }} 单</div></div>
        <div class="ops-kpi"><div class="ops-kpi__label">平均发货时长</div><div class="ops-kpi__value">{{ data.kpis.avg_ship_hours }}<small>小时</small></div><div class="ops-kpi__hint">付款 → 揽收</div></div>
        <div class="ops-kpi"><div class="ops-kpi__label">平均签收天数</div><div class="ops-kpi__value">{{ data.kpis.avg_delivery_days }}<small>天</small></div><div class="ops-kpi__hint">发货 → 签收</div></div>
        <div class="ops-kpi"><div class="ops-kpi__label">取消率</div><div class="ops-kpi__value">{{ data.kpis.cancel_rate_pct }}<small>%</small></div><div class="ops-kpi__hint">{{ data.kpis.cancelled_count }} 单取消，多因买家取消/缺货</div></div>
        <div class="ops-kpi" :class="data.kpis.inventory_critical ? 'ops-kpi--danger' : ''"><div class="ops-kpi__label">库存风险 SKU</div><div class="ops-kpi__value">{{ data.kpis.inventory_critical + data.kpis.inventory_warning }}<small>个</small></div><div class="ops-kpi__hint">缺货高风险 {{ data.kpis.inventory_critical }} · 积压 {{ data.kpis.inventory_overstock }}</div></div>
      </div>

      <div class="ops-grid-2">
        <div class="content-card">
          <div class="ops-panel-title"><h3>每日及时发货率</h3><span class="ops-text-muted" style="font-size: 12px">到期订单口径 · 目标 90%</span></div>
          <OpsChart :option="trendOption" height="260px" />
        </div>
        <div class="content-card">
          <div class="ops-panel-title"><h3>风险说明</h3><span class="ops-badge ops-badge--warning">待处理</span></div>
          <ul class="ops-points">
            <li>及时发货率低于 90% 说明仓库或承运商揽收存在瓶颈；超 SLA 未发货订单需优先清理。</li>
            <li>库存风险按「可用库存 ÷ 近 7 日日均销量」计算可售天数；低于采购交期 + 5 天预警，低于交期一半为缺货高风险。</li>
            <li>需求基于拟真订单与库存快照，尚未接入 TikTok Shop 实时接口；补货建议需人工复核 MOQ 与在途 ETA。</li>
          </ul>
        </div>
      </div>

      <div class="ops-grid-2">
        <div class="content-card">
          <div class="ops-panel-title"><h3>库存风险分布</h3><span class="ops-text-muted" style="font-size: 12px">共 {{ data.kpis.inventory_critical + data.kpis.inventory_warning + data.kpis.inventory_overstock + data.kpis.inventory_healthy }} 个 SKU·店铺</span></div>
          <OpsChart :option="riskOption" height="260px" />
        </div>
        <div class="content-card">
          <div class="ops-panel-title"><h3>可售天数 vs 采购交期</h3><span class="ops-text-muted" style="font-size: 12px">最紧急的 12 个 SKU（店铺·市场）</span></div>
          <OpsChart :option="coverOption" height="340px" />
        </div>
      </div>

      <div class="content-card">
        <div class="ops-panel-title"><h3>发货例外（超 SLA / 延迟发货）</h3><span class="ops-text-muted" style="font-size: 12px">近 {{ days }} 天 · 最多显示 20 条</span></div>
        <el-table v-if="data.exceptions.length" :data="data.exceptions" size="small" style="width: 100%">
          <el-table-column prop="order_no" label="订单号" width="150" />
          <el-table-column prop="shop_name" label="店铺" width="160" />
          <el-table-column prop="product_name" label="商品" width="140" />
          <el-table-column label="异常" width="126"><template #default="{ row }"><span class="ops-badge" :class="row.issue === '超 SLA 未发货' ? 'ops-badge--danger' : 'ops-badge--warning'">{{ row.issue }}</span></template></el-table-column>
          <el-table-column prop="order_time" label="下单时间" width="150" />
          <el-table-column prop="ship_by_time" label="SLA 截止" width="150" />
          <el-table-column prop="warehouse" label="仓库" width="150" />
          <el-table-column label="已超时" width="92" align="right"><template #default="{ row }"><span class="ops-text-danger ops-mono">{{ row.late_hours }} h</span></template></el-table-column>
        </el-table>
        <div v-else class="ops-empty">没有发货例外</div>
      </div>

      <div class="content-card">
        <div class="ops-panel-title">
          <h3>库存与补货风险</h3>
          <el-checkbox v-model="onlyRisk" style="margin-left: auto; margin-right: 8px">只看风险项</el-checkbox>
        </div>
        <el-table :data="filteredInventory" size="small" style="width: 100%" :row-class-name="rowClass">
          <el-table-column label="店铺 / 市场" width="160"><template #default="{ row }">{{ row.shop_name }} · {{ row.market }}</template></el-table-column>
          <el-table-column label="商品 / SKU" min-width="170"><template #default="{ row }"><div>{{ row.product_name }}</div><div class="ops-text-muted" style="font-size: 12px">{{ row.sku }} · {{ row.warehouse }}</div></template></el-table-column>
          <el-table-column prop="on_hand" label="在库" width="64" align="right" />
          <el-table-column prop="available" label="可用" width="64" align="right" />
          <el-table-column prop="in_transit" label="在途" width="64" align="right" />
          <el-table-column prop="daily_sales_7d" label="日均7日" width="76" align="right" />
          <el-table-column label="可售天数" width="88" align="right"><template #default="{ row }"><span class="ops-mono" :class="row.risk_level === 'critical' ? 'ops-text-danger' : row.risk_level === 'overstock' ? 'ops-text-warning' : ''">{{ row.cover_days }}</span></template></el-table-column>
          <el-table-column label="采购交期" width="80" align="right"><template #default="{ row }">{{ row.lead_time_days }} 天</template></el-table-column>
          <el-table-column label="风险" width="98"><template #default="{ row }"><span class="ops-badge" :class="riskClass(row.risk_level)">{{ row.risk_label }}</span></template></el-table-column>
          <el-table-column prop="suggestion" label="建议动作" min-width="180" />
        </el-table>
      </div>
    </template>
    <div v-else-if="!loading" class="content-card ops-empty">暂无履约数据</div>
  </div>
</template>

<script setup>
import { themeColor } from '@/utils/chartTheme'
import { computed, onMounted, ref } from 'vue'
import { getFulfillment, getOpsShops } from '@/api/ops'
import OpsChart from '@/components/OpsChart.vue'
import {
  RISK_COLORS, TEXT_STYLE, axisCategory, axisValue, tooltip, emptyChartOption
} from '@/utils/chartTheme'

const days = ref(7), shopId = ref(null), shops = ref([])
const data = ref(null), loading = ref(false), error = ref(''), onlyRisk = ref(false)
const filteredInventory = computed(() => {
  const rows = data.value?.inventory || []
  return onlyRisk.value ? rows.filter(r => r.risk_level !== 'healthy') : rows
})
const riskClass = (lvl) => lvl === 'critical' ? 'ops-badge--danger' : lvl === 'warning' ? 'ops-badge--warning' : lvl === 'overstock' ? 'ops-badge--muted' : 'ops-badge--good'
const rowClass = ({ row }) => row.risk_level === 'critical' ? 'row-critical' : row.risk_level === 'warning' ? 'row-warning' : ''

const trendOption = computed(() => {
  const rows = data.value?.trend || []
  if (!rows.length) return emptyChartOption('暂无履约趋势数据')
  return {
    textStyle: TEXT_STYLE,
    tooltip: tooltip({
      formatter: p => {
        const r = rows[p[0].dataIndex]
        return `${r.date}<br/>到期 ${r.due} 单 · 及时 ${r.on_time} 单<br/>延迟或未发 ${r.late} 单 · 及时率 ${r.on_time_rate}%`
      }
    }),
    grid: { left: 8, right: 12, top: 14, bottom: 4, containLabel: true },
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

const riskOption = computed(() => {
  const k = data.value?.kpis
  if (!k) return emptyChartOption('暂无库存数据')
  const rows = [
    { name: '缺货高风险', value: k.inventory_critical || 0, color: RISK_COLORS.critical },
    { name: '补货预警', value: k.inventory_warning || 0, color: RISK_COLORS.warning },
    { name: '库存积压', value: k.inventory_overstock || 0, color: RISK_COLORS.overstock },
    { name: '库存健康', value: k.inventory_healthy || 0, color: RISK_COLORS.healthy }
  ].filter(r => r.value > 0)
  if (!rows.length) return emptyChartOption('暂无库存数据')
  return {
    textStyle: TEXT_STYLE,
    tooltip: tooltip({ trigger: 'item', formatter: p => `${p.name}：${p.value} 个（${p.percent}%）` }),
    legend: { type: 'scroll', orient: 'vertical', right: 0, top: 'center', itemWidth: 10, itemHeight: 8, textStyle: { fontSize: 11, color: themeColor('textSoft') } },
    series: [{
      type: 'pie', radius: ['46%', '70%'], center: ['32%', '52%'],
      itemStyle: { borderColor: themeColor('surface'), borderWidth: 2, borderRadius: 3 },
      label: { show: false },
      emphasis: { label: { show: true, formatter: '{b}\n{c} 个', fontSize: 11, color: themeColor('text') } },
      data: rows.map(r => ({ name: r.name, value: r.value, itemStyle: { color: r.color } }))
    }]
  }
})

const coverOption = computed(() => {
  const all = data.value?.inventory || []
  if (!all.length) return emptyChartOption('暂无库存数据')
  // 取可售天数最低的 12 个 SKU·店铺；倒序让最紧急的排在最上方
  const picked = all.slice().sort((a, b) => a.cover_days - b.cover_days).slice(0, 12).reverse()
  const names = picked.map(r => `${r.product_name}·${r.market}`)
  return {
    textStyle: TEXT_STYLE,
    legend: { top: 0, right: 0, itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11, color: themeColor('muted') } },
    tooltip: tooltip({
      formatter: params => {
        const row = picked[params[0].dataIndex]
        return `${row.product_name}（${row.shop_name}·${row.market}）<br/>可售 ${row.cover_days} 天 · 采购交期 ${row.lead_time_days} 天<br/>可用 ${row.available} 件 · 在途 ${row.in_transit} 件 · 日均 ${row.daily_sales_7d} 件<br/>${row.risk_label}：${row.suggestion}`
      }
    }),
    grid: { left: 8, right: 28, top: 30, bottom: 4, containLabel: true },
    xAxis: axisValue({ name: '天', nameTextStyle: { color: themeColor('faint'), fontSize: 10 } }),
    yAxis: axisCategory({ data: names, axisLabel: { color: themeColor('textSoft'), fontSize: 10, width: 124, overflow: 'truncate' } }),
    series: [
      {
        name: '可售天数', type: 'bar', barMaxWidth: 10,
        data: picked.map(r => ({ value: r.cover_days, itemStyle: { color: RISK_COLORS[r.risk_level] || themeColor('secondary'), borderRadius: [0, 3, 3, 0] } }))
      },
      {
        name: '采购交期', type: 'bar', barMaxWidth: 10,
        data: picked.map(r => ({ value: r.lead_time_days, itemStyle: { color: themeColor('neutral'), borderRadius: [0, 3, 3, 0] } }))
      }
    ]
  }
})

async function load() {
  loading.value = true; error.value = ''
  try {
    const params = { days: days.value }
    if (shopId.value) params.shop_id = shopId.value
    const res = await getFulfillment(params)
    if (res.code !== 200) throw new Error(res.message || '履约数据读取失败')
    data.value = res.data
  } catch (err) { error.value = err.message || '履约数据读取失败' }
  finally { loading.value = false }
}
onMounted(async () => {
  try { const res = await getOpsShops(); shops.value = res.data || [] } catch { /* ignore */ }
  load()
})
</script>

<style scoped>
:deep(.row-critical) { --el-table-tr-bg-color: var(--app-row-danger-bg); }
:deep(.row-warning) { --el-table-tr-bg-color: var(--app-row-warning-bg); }
</style>
