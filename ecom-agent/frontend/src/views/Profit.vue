<template>
  <div class="page-container ops-page">
    <div class="content-card ops-head">
      <div>
        <div class="ops-head__title">真实利润与价格底线</div>
        <div class="ops-head__sub">
          统计近 {{ days }} 天 · 业务日截至 {{ data?.anchor_date || '—' }} · 成本含采购/头程/包装/履约/平台/支付/达人佣金/广告/退款；{{ data?.notice }}
        </div>
      </div>
      <div class="ops-head__actions">
        <el-select v-model="days" style="width: 120px" @change="load">
          <el-option label="近 7 天" :value="7" />
          <el-option label="近 30 天" :value="30" />
          <el-option label="近 90 天" :value="90" />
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
        <div class="ops-kpi"><div class="ops-kpi__label">GMV（USD）</div><div class="ops-kpi__value">${{ money(data.summary.gmv_usd) }}</div><div class="ops-kpi__hint">{{ data.summary.orders }} 单 · {{ data.summary.units }} 件</div></div>
        <div class="ops-kpi" :class="data.summary.net_profit_usd < 0 ? 'ops-kpi--danger' : ''"><div class="ops-kpi__label">估算净利（USD）</div><div class="ops-kpi__value">${{ money(data.summary.net_profit_usd) }}</div><div class="ops-kpi__hint">净利率 {{ data.summary.net_margin_pct }}%</div></div>
        <div class="ops-kpi" :class="data.summary.below_floor_count ? 'ops-kpi--danger' : ''"><div class="ops-kpi__label">低于价格底线 SKU</div><div class="ops-kpi__value">{{ data.summary.below_floor_count }}<small>个</small></div><div class="ops-kpi__hint">另有 {{ data.summary.below_target_count }} 个低于目标利润</div></div>
        <div class="ops-kpi"><div class="ops-kpi__label">退款损失（USD）</div><div class="ops-kpi__value">${{ money(data.summary.refund_usd) }}</div><div class="ops-kpi__hint">广告花费 ${{ money(data.summary.ad_spend_usd) }}</div></div>
        <div class="ops-kpi"><div class="ops-kpi__label">达人佣金（USD）</div><div class="ops-kpi__value">${{ money(data.summary.affiliate_fee_usd) }}</div><div class="ops-kpi__hint">按实际联盟订单汇总</div></div>
        <div class="ops-kpi"><div class="ops-kpi__label">平台佣金（USD）</div><div class="ops-kpi__value">${{ money(data.summary.platform_fee_usd) }}</div><div class="ops-kpi__hint">支付手续费 ${{ money(data.summary.payment_fee_usd) }}</div></div>
      </div>

      <div class="content-card">
        <div class="ops-panel-title">
          <h3>GMV 到净利的利润穿透</h3>
          <span class="ops-text-muted" style="font-size: 12px">近 {{ days }} 天 · USD · 悬停看每项扣减与累计剩余</span>
        </div>
        <OpsChart :option="waterfallOption" height="280px" />
      </div>

      <div class="ops-grid-2">
        <div class="content-card">
          <div class="ops-panel-title"><h3>成本结构（近 {{ days }} 天）</h3><span class="ops-text-muted" style="font-size: 12px">USD 口径 · 合计 ${{ money(totalCost) }}（{{ costShareOfGmv }}% GMV）</span></div>
          <OpsChart :option="costOption" height="280px" />
          <div class="ops-notice" style="margin-top: 10px">
            成本按当前 SKU 成本表与拟真广告账单归集；退款为售后申请金额（含处理中）。
          </div>
        </div>

        <div class="content-card">
          <div class="ops-panel-title"><h3>价格底线试算器</h3><span class="ops-badge ops-badge--info">不写回 · 仅测算</span></div>
          <div class="ops-toolbar" style="margin-bottom: 10px">
            <el-select v-model="trial.product_id" placeholder="选择商品" style="width: 190px" @change="onTrialProduct">
              <el-option v-for="p in data.products" :key="p.product_id" :label="p.product_name" :value="p.product_id" />
            </el-select>
            <el-input-number v-model="trial.price_usd" :min="0.01" :max="100000" :step="0.5" :precision="2" controls-position="right" style="width: 140px" />
            <el-button type="primary" :loading="checking" @click="runCheck">测算</el-button>
          </div>
          <div v-if="calc" class="calc-result">
            <div class="calc-result__verdict">
              <span class="ops-badge" :class="calc.verdict === 'healthy' ? 'ops-badge--good' : calc.verdict === 'below_floor' ? 'ops-badge--danger' : 'ops-badge--warning'">{{ calc.verdict_label }}</span>
              <strong>单件净利 ${{ money(calc.unit_profit_usd) }} · 净利率 {{ calc.margin_pct }}%</strong>
            </div>
            <div class="calc-grid">
              <div><span>当前试算价</span><b>${{ money(calc.price_usd) }}</b></div>
              <div><span>保本价（覆盖变动成本+平台/支付）</span><b>${{ money(calc.break_even_price_usd) }}</b></div>
              <div><span>价格底线（含达人佣金+最低利润）</span><b>${{ money(calc.floor_price_usd) }}</b></div>
              <div><span>目标利润价（含目标利润率）</span><b>${{ money(calc.target_price_usd) }}</b></div>
            </div>
            <div class="calc-fees">
              <span>变动成本 ${{ money(calc.breakdown.variable_cost_usd) }}</span>
              <span>平台费 ${{ money(calc.breakdown.platform_fee_usd) }}</span>
              <span>支付费 ${{ money(calc.breakdown.payment_fee_usd) }}</span>
              <span>达人佣金 ${{ money(calc.breakdown.affiliate_fee_usd) }}</span>
            </div>
            <div class="ops-notice">{{ calc.note }}</div>
          </div>
          <div v-else class="ops-empty">选择商品并输入价格后点击「测算」</div>
        </div>
      </div>

      <div class="content-card">
        <div class="ops-panel-title">
          <h3>SKU 净利率排行（低于目标 / 跌破底线）</h3>
          <span class="ops-text-muted" style="font-size: 12px">红色=跌破底线 · 橙色=低于目标 · 仅展示风险 SKU，全部明细见下表</span>
        </div>
        <OpsChart :option="skuMarginOption" :height="skuMarginHeight" />
        <div v-if="!riskProducts.length" class="ops-empty">当前区间内所有 SKU 净利率均达到目标</div>
      </div>

      <div class="content-card">
        <div class="ops-panel-title">
          <h3>商品利润明细（{{ data.products.length }} 个 SKU）</h3>
          <span class="ops-text-muted" style="font-size: 12px">近 {{ days }} 天 · 按风险优先排序 · {{ data.notice }}</span>
        </div>
        <el-table :data="data.products" size="small" style="width: 100%" :row-class-name="rowClass">
          <el-table-column label="商品 / SKU" min-width="190">
            <template #default="{ row }">
              <div style="font-weight: 500">{{ row.product_name }}</div>
              <div class="ops-text-muted" style="font-size: 12px">{{ row.sku }} · {{ row.supplier }}</div>
            </template>
          </el-table-column>
          <el-table-column label="均价" width="82" align="right"><template #default="{ row }">${{ money(row.avg_price_usd) }}</template></el-table-column>
          <el-table-column label="变动成本" width="88" align="right"><template #default="{ row }">${{ money(row.variable_cost_usd) }}</template></el-table-column>
          <el-table-column label="保本价" width="82" align="right"><template #default="{ row }">${{ money(row.break_even_price_usd) }}</template></el-table-column>
          <el-table-column label="价格底线" width="88" align="right"><template #default="{ row }">${{ money(row.floor_price_usd) }}</template></el-table-column>
          <el-table-column label="目标价" width="82" align="right"><template #default="{ row }">${{ money(row.target_price_usd) }}</template></el-table-column>
          <el-table-column label="净利 (USD)" width="96" align="right"><template #default="{ row }"><span :class="row.net_profit_usd < 0 ? 'ops-text-danger' : ''">${{ money(row.net_profit_usd) }}</span></template></el-table-column>
          <el-table-column label="净利率" width="86" align="right"><template #default="{ row }"><span :class="row.net_margin_pct < 0 ? 'ops-text-danger' : row.net_margin_pct < row.min_margin_pct * 100 ? 'ops-text-warning' : ''">{{ row.net_margin_pct }}%</span></template></el-table-column>
          <el-table-column label="广告/退款" width="126" align="right">
            <template #default="{ row }"><span class="ops-text-muted" style="font-size: 12px">${{ money(row.ad_spend_usd) }} / ${{ money(row.refund_usd) }}</span></template>
          </el-table-column>
          <el-table-column label="状态" width="94"><template #default="{ row }"><span class="ops-badge" :class="row.status === 'healthy' ? 'ops-badge--good' : row.status === 'critical' ? 'ops-badge--danger' : 'ops-badge--warning'">{{ row.status_label }}</span></template></el-table-column>
          <el-table-column label="操作" width="66" fixed="right"><template #default="{ row }"><el-button type="primary" link @click="trialRow(row)">试算</el-button></template></el-table-column>
        </el-table>
      </div>

      <div class="content-card">
        <div class="ops-panel-title"><h3>口径与假设</h3></div>
        <ul class="ops-points"><li v-for="(a, i) in data.assumptions" :key="i">{{ a }}</li></ul>
      </div>
    </template>
    <div v-else-if="!loading" class="content-card ops-empty">暂无利润数据</div>
  </div>
</template>

<script setup>
import { themeColor } from '@/utils/chartTheme'
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getProfit, checkPrice, getOpsShops } from '@/api/ops'
import OpsChart from '@/components/OpsChart.vue'
import {
  CHART_COLORS, TEXT_STYLE, axisCategory, axisValue, tooltip, compactMoney, emptyChartOption
} from '@/utils/chartTheme'

const days = ref(30), shopId = ref(null), shops = ref([])
const data = ref(null), loading = ref(false), error = ref('')
const trial = reactive({ product_id: null, price_usd: 0 })
const calc = ref(null), checking = ref(false)

const money = (v) => Number(v || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const totalCost = computed(() => (data.value?.cost_breakdown || []).reduce((s, x) => s + Number(x.value || 0), 0))
const costShareOfGmv = computed(() => data.value?.summary?.gmv_usd ? (totalCost.value / data.value.summary.gmv_usd * 100).toFixed(1) : '0.0')
const riskProducts = computed(() => (data.value?.products || []).filter(p => p.status !== 'healthy').slice().sort((a, b) => a.net_margin_pct - b.net_margin_pct))
const skuMarginHeight = computed(() => Math.max(200, riskProducts.value.length * 34 + 40) + 'px')
const rowClass = ({ row }) => row.status === 'critical' ? 'row-critical' : row.status === 'warning' ? 'row-warning' : ''

const waterfallOption = computed(() => {
  const s = data.value?.summary
  if (!s) return emptyChartOption('暂无利润数据')
  const steps = [
    { name: 'GMV', amount: Number(s.gmv_usd || 0), kind: 'total' },
    { name: '退款损失', amount: -Number(s.refund_usd || 0), kind: 'cost' },
    { name: '货品成本', amount: -Number(s.cogs_usd || 0), kind: 'cost' },
    { name: '履约配送', amount: -Number(s.fulfillment_cost_usd || 0), kind: 'cost' },
    { name: '平台佣金', amount: -Number(s.platform_fee_usd || 0), kind: 'cost' },
    { name: '支付手续费', amount: -Number(s.payment_fee_usd || 0), kind: 'cost' },
    { name: '达人佣金', amount: -Number(s.affiliate_fee_usd || 0), kind: 'cost' },
    { name: '广告花费', amount: -Number(s.ad_spend_usd || 0), kind: 'cost' },
    { name: '净利', amount: Number(s.net_profit_usd || 0), kind: 'net' }
  ]
  const base = [], bars = [], colors = [], after = []
  let running = 0
  for (const st of steps) {
    if (st.kind === 'total') {
      running = st.amount
      base.push(0); bars.push(st.amount); colors.push(themeColor('secondary'))
    } else if (st.kind === 'net') {
      base.push(0); bars.push(Math.max(st.amount, 0)); colors.push(st.amount >= 0 ? themeColor('good') : themeColor('danger'))
    } else {
      running = Number((running + st.amount).toFixed(2))
      base.push(Math.max(running, 0)); bars.push(Math.max(-st.amount, 0)); colors.push(themeColor('warning'))
    }
    after.push(running)
  }
  return {
    textStyle: TEXT_STYLE,
    tooltip: tooltip({
      formatter: params => {
        const i = params[0].dataIndex
        const st = steps[i]
        const impact = st.kind === 'cost' ? `-$${money(Math.abs(st.amount))}` : `$${money(st.amount)}`
        return `${st.name}<br/>${st.kind === 'cost' ? '扣减' : '金额'}：${impact}<br/>累计剩余：$${money(after[i])}`
      }
    }),
    grid: { left: 8, right: 12, top: 24, bottom: 4, containLabel: true },
    xAxis: axisCategory({ data: steps.map(s => s.name), axisLabel: { color: themeColor('textSoft'), fontSize: 11, interval: 0 } }),
    yAxis: axisValue({ axisLabel: { color: themeColor('muted'), fontSize: 11, formatter: v => compactMoney(v) } }),
    series: [
      { name: '占位', type: 'bar', stack: 'wf', silent: true, itemStyle: { color: 'transparent' }, emphasis: { disabled: true }, data: base, tooltip: { show: false } },
      {
        name: '金额', type: 'bar', stack: 'wf', barMaxWidth: 34,
        data: bars.map((v, i) => ({ value: v, itemStyle: { color: colors[i], borderRadius: steps[i].kind === 'cost' ? 0 : [4, 4, 0, 0] } }))
      }
    ]
  }
})

const costOption = computed(() => {
  const rows = (data.value?.cost_breakdown || []).map(r => ({ name: r.label, value: Number(r.value || 0) }))
  if (!rows.length) return emptyChartOption('暂无成本数据')
  return {
    color: CHART_COLORS,
    textStyle: TEXT_STYLE,
    tooltip: tooltip({ trigger: 'item', formatter: p => `${p.name}<br/>$${money(p.value)}（占成本 ${p.percent}%）` }),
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

const skuMarginOption = computed(() => {
  const rows = riskProducts.value.slice().sort((a, b) => b.net_margin_pct - a.net_margin_pct)
  if (!rows.length) return emptyChartOption('全部 SKU 净利率达到目标')
  return {
    textStyle: TEXT_STYLE,
    tooltip: tooltip({
      formatter: p => {
        const r = rows[p[0].dataIndex]
        return `${r.product_name}<br/>净利率 ${r.net_margin_pct}%（目标 ${r.target_margin_pct}% / 最低 ${r.min_margin_pct}%）<br/>净利 $${money(r.net_profit_usd)} · 均价 $${money(r.avg_price_usd)}<br/>价格底线 $${money(r.floor_price_usd)}`
      }
    }),
    grid: { left: 8, right: 62, top: 8, bottom: 4, containLabel: true },
    xAxis: axisValue({ axisLabel: { color: themeColor('muted'), fontSize: 11, formatter: v => v + '%' } }),
    yAxis: axisCategory({ data: rows.map(r => r.product_name), axisLabel: { color: themeColor('textSoft'), fontSize: 11, width: 128, overflow: 'truncate' } }),
    series: [{
      type: 'bar', barMaxWidth: 16,
      data: rows.map(r => ({
        value: r.net_margin_pct,
        itemStyle: {
          color: r.status === 'critical' ? themeColor('danger') : r.status === 'warning' ? themeColor('warning') : themeColor('good'),
          borderRadius: r.net_margin_pct >= 0 ? [0, 4, 4, 0] : [4, 0, 0, 4]
        }
      })),
      label: { show: true, position: 'right', fontSize: 11, color: themeColor('muted'), formatter: p => p.value + '%' }
    }]
  }
})

async function runCheck() {
  if (!trial.product_id || !trial.price_usd) { ElMessage.warning('请选择商品并输入有效价格'); return }
  checking.value = true
  try {
    const res = await checkPrice({ product_id: trial.product_id, price_usd: trial.price_usd })
    if (res.code !== 200) throw new Error(res.message || '测算失败')
    calc.value = res.data
  } catch (err) { ElMessage.error(err.message || '测算失败') }
  finally { checking.value = false }
}
function onTrialProduct(id) {
  const p = data.value?.products.find(x => x.product_id === id)
  if (p) trial.price_usd = Number(p.avg_price_usd)
  calc.value = null
}
function trialRow(row) {
  trial.product_id = row.product_id
  trial.price_usd = Number(row.avg_price_usd)
  runCheck()
  window.scrollTo({ top: 260, behavior: 'smooth' })
}
async function initTrial() {
  if (!data.value?.products?.length) return
  const p = data.value.products.find(x => x.status === 'critical') || data.value.products[0]
  trial.product_id = p.product_id
  trial.price_usd = Number(p.avg_price_usd)
  await runCheck()
}
async function load() {
  loading.value = true; error.value = ''
  try {
    const params = { days: days.value }
    if (shopId.value) params.shop_id = shopId.value
    const res = await getProfit(params)
    if (res.code !== 200) throw new Error(res.message || '利润数据读取失败')
    data.value = res.data
    if (!trial.product_id) initTrial()
    else {
      const still = data.value.products.find(x => x.product_id === trial.product_id)
      if (!still) { trial.product_id = null; calc.value = null; initTrial() }
    }
  } catch (err) { error.value = err.message || '利润数据读取失败' }
  finally { loading.value = false }
}
onMounted(async () => {
  try { const res = await getOpsShops(); shops.value = res.data || [] } catch { /* ignore */ }
  load()
})
</script>

<style scoped>
.calc-result { border: 1px solid var(--app-border); border-radius: 8px; padding: 12px; background: var(--app-surface-soft); }
.calc-result__verdict { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 13px; }
.calc-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; margin: 10px 0; }
.calc-grid div { background: var(--app-input-bg); border: 1px solid var(--app-border); border-radius: 6px; padding: 8px 10px; display: flex; flex-direction: column; gap: 3px; font-size: 12px; color: var(--app-text-secondary); }
.calc-grid b { font-size: 14px; color: var(--app-text); font-variant-numeric: tabular-nums; }
.calc-fees { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 6px; font-size: 12px; color: var(--app-text-secondary); }
.calc-fees span { background: var(--app-input-bg); border: 1px solid var(--app-border); border-radius: 999px; padding: 2px 8px; }
:deep(.row-critical) { --el-table-tr-bg-color: var(--app-row-danger-bg); }
:deep(.row-warning) { --el-table-tr-bg-color: var(--app-row-warning-bg); }
</style>
