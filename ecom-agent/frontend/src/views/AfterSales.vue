<template>
  <div class="page-container ops-page">
    <div class="content-card ops-head">
      <div>
        <div class="ops-head__title">退货售后原因</div>
        <div class="ops-head__sub">业务日截至 {{ data?.anchor_date || '—' }} · 统计近 {{ days }} 天售后申请（TikTok 退换货类型 / 原因码模型，拟真数据）</div>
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
        <div class="ops-kpi"><div class="ops-kpi__label">售后申请</div><div class="ops-kpi__value">{{ data.kpis.request_count }}<small>单</small></div><div class="ops-kpi__hint">每百单 {{ data.kpis.requests_per_100_orders }} 单售后</div></div>
        <div class="ops-kpi" :class="data.kpis.refund_rate_pct >= 6 ? 'ops-kpi--danger' : ''"><div class="ops-kpi__label">退款金额（USD）</div><div class="ops-kpi__value">${{ money(data.kpis.refund_amount_usd) }}</div><div class="ops-kpi__hint">退款率 {{ data.kpis.refund_rate_pct }}% · 同期 GMV ${{ money(data.kpis.gmv_usd) }}</div></div>
        <div class="ops-kpi"><div class="ops-kpi__label">待处理售后</div><div class="ops-kpi__value">{{ data.kpis.pending_count }}<small>单</small></div><div class="ops-kpi__hint">待审核 / 买家已寄回</div></div>
        <div class="ops-kpi"><div class="ops-kpi__label">售后单 / 订单</div><div class="ops-kpi__value">{{ data.kpis.request_count }}<small>/ {{ data.kpis.order_count }}</small></div><div class="ops-kpi__hint">近 {{ days }} 天订单口径</div></div>
      </div>

      <div class="ops-grid-2">
        <div class="content-card">
          <div class="ops-panel-title"><h3>按原因码分布</h3><span class="ops-text-muted" style="font-size: 12px">售后单量与占比 · 悬停看退款金额</span></div>
          <OpsChart :option="reasonOption" :height="reasonHeight" />
          <div class="ops-notice" style="margin-top: 8px">说明：原因码由买家申请时选择，退款金额按售后单折 USD 汇总。</div>
        </div>
        <div class="content-card">
          <div class="ops-panel-title"><h3>售后退款金额 Top 商品</h3><span class="ops-text-muted" style="font-size: 12px">按退款损失（USD）</span></div>
          <OpsChart :option="productOption" :height="productHeight" />
          <div v-if="!data.by_product.length" class="ops-empty">区间内暂无售后</div>
        </div>
      </div>

      <div class="content-card">
        <div class="ops-panel-title"><h3>每日售后趋势</h3><span class="ops-text-muted" style="font-size: 12px">售后单量（柱）× 退款金额（USD 线）</span></div>
        <OpsChart :option="trendOption" height="260px" />
      </div>

      <div class="content-card">
        <div class="ops-panel-title"><h3>最近售后申请</h3><span class="ops-text-muted" style="font-size: 12px">最近 {{ data.recent.length }} 条</span></div>
        <el-table :data="data.recent" size="small" style="width: 100%">
          <el-table-column prop="after_sale_no" label="售后单号" width="142" />
          <el-table-column prop="created_at" label="申请时间" width="152" />
          <el-table-column label="店铺 / 市场" width="170"><template #default="{ row }">{{ row.shop_name }} · {{ row.market }}</template></el-table-column>
          <el-table-column prop="product_name" label="商品" min-width="130" />
          <el-table-column label="类型" width="92"><template #default="{ row }">{{ row.return_type_label }}</template></el-table-column>
          <el-table-column label="原因" min-width="170">
            <template #default="{ row }">
              <div>{{ row.reason_label }}</div>
              <div class="ops-text-muted" style="font-size: 12px">{{ row.reason_text }}</div>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="110"><template #default="{ row }"><span class="ops-badge" :class="row.status === 'COMPLETED' ? 'ops-badge--good' : row.status === 'REJECTED' ? 'ops-badge--muted' : 'ops-badge--warning'">{{ row.status_label }}</span></template></el-table-column>
          <el-table-column label="退款 (USD)" width="106" align="right"><template #default="{ row }">${{ money(row.refund_amount_usd) }}</template></el-table-column>
        </el-table>
      </div>
    </template>
    <div v-else-if="!loading" class="content-card ops-empty">暂无售后数据</div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { getAfterSales, getOpsShops } from '@/api/ops'
import OpsChart from '@/components/OpsChart.vue'
import {
  CHART_COLORS, TEXT_STYLE, axisCategory, axisValue, tooltip, compactMoney, emptyChartOption
} from '@/utils/chartTheme'
import { themeColor } from '@/utils/chartTheme'

const days = ref(7), shopId = ref(null), shops = ref([])
const data = ref(null), loading = ref(false), error = ref('')
const money = (v) => Number(v || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const reasonHeight = computed(() => Math.max(220, (data.value?.by_reason?.length || 0) * 38 + 36) + 'px')
const productHeight = computed(() => Math.max(220, (data.value?.by_product?.length || 0) * 36 + 36) + 'px')

const reasonOption = computed(() => {
  const rows = (data.value?.by_reason || []).slice().sort((a, b) => a.count - b.count)
  if (!rows.length) return emptyChartOption('区间内暂无售后')
  return {
    textStyle: TEXT_STYLE,
    tooltip: tooltip({
      formatter: p => {
        const r = rows[p[0].dataIndex]
        return `${r.label}<br/>售后 ${r.count} 单（${r.share_pct}%）<br/>退款 $${money(r.refund_usd)}`
      }
    }),
    grid: { left: 8, right: 96, top: 8, bottom: 4, containLabel: true },
    xAxis: axisValue({ minInterval: 1, axisLabel: { show: false }, splitLine: { show: false } }),
    yAxis: axisCategory({ data: rows.map(r => r.label), axisLabel: { color: themeColor('textSoft'), fontSize: 11, width: 130, overflow: 'truncate' } }),
    series: [{
      type: 'bar', barMaxWidth: 16,
      data: rows.map((r, i) => ({ value: r.count, itemStyle: { color: i === rows.length - 1 ? themeColor('danger') : CHART_COLORS[i % CHART_COLORS.length], borderRadius: [0, 4, 4, 0] } })),
      label: { show: true, position: 'right', fontSize: 11, color: themeColor('muted'), formatter: p => `${rows[p.dataIndex].count} 单 · ${rows[p.dataIndex].share_pct}%` }
    }]
  }
})

const productOption = computed(() => {
  const rows = (data.value?.by_product || []).slice().sort((a, b) => a.refund_usd - b.refund_usd)
  if (!rows.length) return emptyChartOption('区间内暂无售后')
  return {
    textStyle: TEXT_STYLE,
    tooltip: tooltip({
      formatter: p => {
        const r = rows[p[0].dataIndex]
        return `${r.product_name}<br/>退款 $${money(r.refund_usd)} · ${r.count} 单`
      }
    }),
    grid: { left: 8, right: 118, top: 8, bottom: 4, containLabel: true },
    xAxis: axisValue({ axisLabel: { show: false }, splitLine: { show: false } }),
    yAxis: axisCategory({ data: rows.map(r => r.product_name), axisLabel: { color: themeColor('textSoft'), fontSize: 11, width: 118, overflow: 'truncate' } }),
    series: [{
      type: 'bar', barMaxWidth: 16,
      data: rows.map(r => ({ value: r.refund_usd, itemStyle: { color: themeColor('dangerSoft'), borderRadius: [0, 4, 4, 0] } })),
      label: { show: true, position: 'right', fontSize: 11, color: themeColor('muted'), formatter: p => `${compactMoney(p.value)} · ${rows[p.dataIndex].count} 单` }
    }]
  }
})

const trendOption = computed(() => {
  const rows = data.value?.trend || []
  if (!rows.length) return emptyChartOption('区间内暂无售后')
  return {
    textStyle: TEXT_STYLE,
    legend: { top: 0, right: 0, itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11, color: themeColor('muted') } },
    tooltip: tooltip({
      formatter: p => {
        const r = rows[p[0].dataIndex]
        return `${r.date}<br/>售后 ${r.count} 单<br/>退款 $${money(r.refund_usd)}`
      }
    }),
    grid: { left: 8, right: 12, top: 34, bottom: 4, containLabel: true },
    xAxis: axisCategory({ data: rows.map(r => r.date.slice(5)) }),
    yAxis: [
      axisValue({ name: '售后单量', nameTextStyle: { color: themeColor('faint'), fontSize: 10 }, minInterval: 1 }),
      axisValue({ name: '退款 USD', nameTextStyle: { color: themeColor('faint'), fontSize: 10 }, splitLine: { show: false }, axisLabel: { color: themeColor('muted'), fontSize: 11, formatter: v => compactMoney(v) } })
    ],
    series: [
      { name: '售后单量', type: 'bar', barMaxWidth: 18, itemStyle: { color: themeColor('primarySoft'), borderRadius: [3, 3, 0, 0] }, data: rows.map(r => r.count) },
      { name: '退款金额', type: 'line', yAxisIndex: 1, smooth: true, symbolSize: 5, lineStyle: { width: 2, color: themeColor('danger') }, itemStyle: { color: themeColor('danger') }, data: rows.map(r => r.refund_usd) }
    ]
  }
})

async function load() {
  loading.value = true
  error.value = ''
  try {
    const params = { days: days.value }
    if (shopId.value) params.shop_id = shopId.value
    const res = await getAfterSales(params)
    if (res.code !== 200) throw new Error(res.message || '售后数据读取失败')
    data.value = res.data
  } catch (err) { error.value = err.message || '售后数据读取失败' }
  finally { loading.value = false }
}
onMounted(async () => {
  try {
    const res = await getOpsShops()
    shops.value = res.data || []
  } catch { /* ignore */ }
  load()
})
</script>
