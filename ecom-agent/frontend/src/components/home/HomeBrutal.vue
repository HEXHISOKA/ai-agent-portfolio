<template>
  <div class="brut">
    <header class="brut-hero">
      <div>
        <div class="brut-eyebrow">● {{ vm.reportDate }} · {{ vm.dataSource }} · 拟真数据</div>
        <h1>MORNING<br /><span>BRIEF</span><i>_</i></h1>
      </div>
      <div class="brut-meta">
        <strong>AGENT ONLINE ↗</strong>
        <span>经营总览 / {{ vm.orders.value }} ORDERS</span>
        <span>业务日 {{ vm.reportDate }} · 金额 USD</span>
      </div>
    </header>

    <div class="brut-ticker" aria-label="关键指标">
      <div class="brut-ticker__track">
        <span>YDAY GMV <b>${{ fmtMoney(vm.gmv.value) }}</b> {{ deltaShort }}</span>
        <span>REFUND RATE <em>{{ vm.refund.value }}%</em></span>
        <span>NEG REVIEWS <em>{{ vm.neg.value }}%</em></span>
        <span>OPEN ALERTS <b>{{ vm.alertSummary.open }}</b></span>
        <span>NET MARGIN <b>{{ vm.ringMargin.value }}%</b></span>
        <span>STOCK RISK <em>{{ vm.inventorySummary.critical }} SKU</em></span>
      </div>
    </div>

    <div class="brut-grid">
      <section class="bbox brut-gmv">
        <div class="brut-sticker">{{ vm.alertSummary.open }}<small>ALERTS OPEN</small></div>
        <div class="bbox-label">YDAY GMV / 昨日成交 · USD</div>
        <div class="brut-val">${{ fmtMoney(vm.gmv.value) }}</div>
        <div class="brut-chips">
          <span class="chip chip--accent">{{ vm.gmv.deltaText }}</span>
          <span class="chip">{{ vm.orders.value }} 单</span>
          <span class="chip chip--light">AOV ${{ fmtMoney(vm.orders.aov) }}</span>
          <span class="chip chip--light">{{ vm.dataSource }}</span>
        </div>
        <svg class="brut-spark" viewBox="0 0 760 82" preserveAspectRatio="none" aria-hidden="true">
          <path v-if="spark.area" :d="spark.area" fill="var(--chart-primary-soft)" opacity="0.55" />
          <path v-if="spark.line" :d="spark.line" fill="none" class="brut-spark-line" stroke-width="4" stroke-linejoin="round" />
        </svg>
      </section>

      <section class="bbox brut-watch">
        <div class="bbox-head">
          <h2>WATCHLIST!</h2>
          <span>OPEN {{ vm.alertSummary.open }} / CRIT {{ vm.alertSummary.critical }}</span>
        </div>
        <button v-for="alert in vm.alerts.slice(0, 4)" :key="alert.id" class="brut-alert" type="button" @click="router.push('/manager/alerts')">
          <span class="sev" :class="{ 'sev--warn': alert.severity !== 'critical' }">{{ alert.severity === 'critical' ? 'CRIT' : 'WARN' }}</span>
          <span class="brut-alert__body">
            <b>{{ alert.title }}</b>
            <small>{{ alert.summary }}</small>
          </span>
        </button>
        <div v-if="!vm.alerts.length" class="brut-empty">暂无待处理预警</div>
      </section>

      <section class="bbox brut-chart">
        <div class="bbox-head">
          <h2>14-DAY GMV &amp; ORDERS</h2>
          <span class="brut-legend"><i></i>GMV <i class="is-orders"></i>订单</span>
        </div>
        <svg viewBox="0 0 760 250" role="img" aria-label="近 14 天 GMV 与订单走势">
          <g class="brut-grid-lines">
            <line v-for="y in [30, 86, 142, 198]" :key="y" x1="24" :y1="y" x2="744" :y2="y" />
          </g>
          <g class="brut-bars">
            <rect
              v-for="(bar, index) in bars"
              :key="index"
              :x="bar.x"
              :y="bar.y"
              :width="bar.width"
              :height="bar.height"
              :class="{ 'is-latest': index === bars.length - 1 }"
            />
          </g>
          <path v-if="ordersLine.line" :d="ordersLine.line" fill="none" class="brut-orders" stroke-width="3" />
          <g class="brut-axis">
            <text x="24" y="238">{{ dateLabel(0) }}</text>
            <text x="384" y="238" text-anchor="middle">{{ dateLabel(Math.floor((vm.trend.length - 1) / 2)) }}</text>
            <text x="744" y="238" text-anchor="end">{{ dateLabel(vm.trend.length - 1) }}</text>
          </g>
        </svg>
      </section>

      <section class="bbox brut-topics">
        <div class="bbox-head">
          <h2>差评主题 / LLM</h2>
          <span>{{ vm.topicsTotal }} NEG</span>
        </div>
        <template v-if="vm.topics.length">
          <div v-for="topic in vm.topics.slice(0, 4)" :key="topic.label" class="brut-topic">
            <div class="brut-topic__head">
              <b>{{ topic.label }}</b>
              <small>占 {{ topic.share }}% · 上期 {{ topic.previous }}</small>
            </div>
            <div class="brut-topic__bar"><i :style="{ width: topicWidth(topic) }"></i></div>
            <div class="brut-topic__val">{{ topic.count }}</div>
          </div>
        </template>
        <div v-else-if="vm.topicsLoading" class="brut-empty">正在聚类近 7 日差评…</div>
        <div v-else class="brut-empty">暂无差评主题数据</div>
      </section>

      <section class="bbox brut-tile">
        <div class="tile-label">REFUND RATE / 7D</div>
        <div class="tile-val">{{ vm.refund.value }}%</div>
        <div class="tile-note">{{ vm.refund.hint }}；退款损失按售后申请口径统计。</div>
      </section>

      <section class="bbox brut-tile brut-tile--accent">
        <div class="tile-label">NET MARGIN / 7D</div>
        <div class="tile-val">{{ vm.ringMargin.value }}%</div>
        <div class="tile-note">近 7 日净利 ${{ fmtMoney(vm.profit.net_profit_usd) }}；{{ vm.profit.below_floor_count || 0 }} 个 SKU 跌破价格底线。</div>
      </section>

      <section class="bbox brut-tile">
        <div class="tile-label">STOCK COVER / RISK</div>
        <div class="tile-val">{{ leadStock ? leadStock.cover.toFixed(1) : '—' }}<small> 天</small></div>
        <div class="tile-note">
          <template v-if="leadStock">{{ leadStock.name }}（{{ leadStock.market }}）可售最短；缺货高风险 {{ vm.inventorySummary.critical }} SKU、积压 {{ vm.inventorySummary.overstock }} SKU。</template>
          <template v-else>暂无库存快照</template>
        </div>
      </section>

      <section class="bbox brut-tile brut-tile--dark">
        <div class="tile-label">ASK THE AGENT</div>
        <div class="tile-val tile-val--sm">直接问数</div>
        <button class="brut-ask" type="button" @click="ask"><span>{{ vm.aiQuestion }}</span><b>GO →</b></button>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { barGeometry, lineGeometry } from '@/utils/homeChart'

const props = defineProps({ vm: { type: Object, required: true } })
const router = useRouter()
const fmtMoney = value => Number(value || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const deltaShort = computed(() => {
  const value = props.vm.gmv.deltaPct
  if (value === null || value === undefined) return ''
  return `${value < 0 ? '↓' : '↑'}${Math.abs(Number(value)).toFixed(1)}%`
})
const spark = computed(() => {
  const geo = lineGeometry(props.vm.trend.map(point => point.gmv), { width: 760, height: 82, padX: 2, padTop: 6, padBottom: 4, zeroBase: true })
  return { ...geo, last: geo.points[geo.points.length - 1] }
})
const bars = computed(() => barGeometry(props.vm.trend.map(point => point.gmv), { width: 720, height: 250, padBottom: 34, padTop: 20, gap: 0.3 }).bars.map(bar => ({ ...bar, x: bar.x + 24 })))
const ordersLine = computed(() => {
  const geo = lineGeometry(props.vm.trend.map(point => point.orders), { width: 720, height: 250, padX: 0, padTop: 20, padBottom: 34, zeroBase: true })
  const line = geo.points.map((point, index) => `${index ? 'L' : 'M'}${(point.x + 24).toFixed(1)},${point.y}`).join(' ')
  return { line }
})
const leadStock = computed(() => props.vm.inventory[0] || null)
const dateLabel = index => (props.vm.trend[index]?.date || '').slice(5)
const topicWidth = topic => `${Math.max(8, Math.round((topic.count / props.vm.maxTopicCount) * 100))}%`
function ask() {
  router.push({ path: '/manager/chat', query: { ask: props.vm.aiQuestion } })
}
</script>

<style scoped>
.brut { display: flex; flex-direction: column; gap: 14px; padding-bottom: 10px; }

.brut-hero { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 16px; padding: 4px 2px 0; }
.brut-eyebrow { display: inline-flex; align-items: center; gap: 6px; margin-bottom: 6px; padding: 4px 10px; border: 2px solid var(--app-border-strong); border-radius: 999px; background: var(--app-card-bg); font-family: var(--font-num); font-size: 10.5px; font-weight: 700; letter-spacing: 0.04em; color: var(--app-text); }
.brut-hero h1 { margin: 0; font-family: var(--font-display); font-size: clamp(44px, 6.2vw, 76px); font-weight: 800; line-height: 0.88; letter-spacing: -0.03em; color: var(--app-text); }
.brut-hero h1 span { color: var(--app-primary); }
.brut-hero h1 i { font-style: normal; color: var(--app-accent); }
.brut-meta { text-align: right; font-family: var(--font-num); font-size: 11px; line-height: 1.7; color: var(--app-text-secondary); }
.brut-meta span { display: block; }
.brut-meta span { display: block; }
.brut-meta strong { display: block; padding: 4px 9px; margin-bottom: 5px; border: 2px solid var(--app-border-strong); background: var(--app-primary); color: var(--app-primary-contrast); font-size: 10.5px; letter-spacing: 0.08em; width: fit-content; margin-left: auto; }

.brut-ticker { border-top: 2px solid var(--app-border-strong); border-bottom: 2px solid var(--app-border-strong); background: var(--app-card-bg); overflow: hidden; }
.brut-ticker__track { display: flex; gap: 26px; padding: 8px 14px; overflow-x: auto; scrollbar-width: none; white-space: nowrap; font-family: var(--font-num); font-size: 11px; font-weight: 600; letter-spacing: 0.02em; color: var(--app-text-secondary); }
.brut-ticker__track::-webkit-scrollbar { display: none; }
.brut-ticker__track b { color: var(--app-text); font-weight: 800; }
.brut-ticker__track em { font-style: normal; font-weight: 800; color: var(--app-accent); }

.brut-grid { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 14px; }
.bbox { position: relative; min-width: 0; padding: 18px 20px; border: 2px solid var(--app-border-strong); border-radius: 6px; background: var(--app-card-bg); box-shadow: 4px 4px 0 color-mix(in srgb, var(--app-border-strong) 46%, transparent); }
.bbox-label { font-family: var(--font-num); font-size: 10.5px; font-weight: 700; letter-spacing: 0.06em; color: var(--app-text-secondary); }
.bbox-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding-bottom: 9px; margin-bottom: 10px; border-bottom: 2px solid var(--app-border-strong); }
.bbox-head h2 { margin: 0; font-family: var(--font-num); font-size: 13px; font-weight: 800; letter-spacing: 0.02em; color: var(--app-text); }
.bbox-head span { font-family: var(--font-num); font-size: 10px; font-weight: 700; letter-spacing: 0.04em; color: var(--app-text-secondary); white-space: nowrap; }

.brut-gmv { grid-column: span 7; display: flex; flex-direction: column; padding: 20px 22px 14px; overflow: hidden; }
.brut-sticker { position: absolute; top: 14px; right: 14px; width: 96px; height: 96px; border-radius: 50%; background: var(--app-text); color: var(--app-bg); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px; transform: rotate(7deg); font-family: var(--font-num); font-size: 26px; font-weight: 800; line-height: 1; box-shadow: 3px 3px 0 var(--app-accent); }
.brut-sticker small { font-size: 8px; font-weight: 700; letter-spacing: 0.08em; text-align: center; line-height: 1.2; max-width: 66px; }
.brut-val { margin: 10px 0 8px; font-family: var(--font-num); font-size: clamp(40px, 4.6vw, 62px); font-weight: 800; line-height: 1; letter-spacing: -0.035em; color: var(--app-text); }
.brut-chips { display: flex; flex-wrap: wrap; gap: 7px; padding-right: 96px; }
.chip { padding: 5px 9px; border: 2px solid var(--app-border-strong); border-radius: 4px; background: var(--app-card-bg); font-family: var(--font-num); font-size: 10.5px; font-weight: 700; color: var(--app-text); }
.chip--accent { background: var(--app-accent); color: var(--app-primary-contrast); border-color: var(--app-accent); }
.chip--light { background: var(--app-surface-soft); }
.brut-spark { display: block; width: 100%; height: 74px; margin-top: auto; padding-top: 10px; }
.brut-spark-line { stroke: var(--chart-primary); }

.brut-watch { grid-column: span 5; display: flex; flex-direction: column; gap: 2px; }
.brut-alert { display: grid; grid-template-columns: 44px minmax(0, 1fr); gap: 10px; align-items: start; padding: 8px 0; border: 0; border-bottom: 1px dashed var(--app-border); background: transparent; text-align: left; cursor: pointer; color: inherit; }
.brut-alert:last-of-type { border-bottom: 0; }
.brut-alert:hover .brut-alert__body b { color: var(--app-primary); }
.sev { display: inline-flex; justify-content: center; padding: 3px 0; border: 2px solid var(--app-border-strong); border-radius: 4px; background: var(--app-danger); color: var(--app-primary-contrast); font-family: var(--font-num); font-size: 9.5px; font-weight: 800; letter-spacing: 0.04em; }
.sev--warn { background: var(--app-warning); color: var(--app-primary-contrast); }
.brut-alert__body b { display: block; font-size: 12px; font-weight: 700; line-height: 1.45; color: var(--app-text); }
.brut-alert__body small { display: -webkit-box; margin-top: 2px; overflow: hidden; font-size: 10.5px; line-height: 1.5; color: var(--app-text-secondary); -webkit-line-clamp: 2; -webkit-box-orient: vertical; }

.brut-chart { grid-column: span 8; }
.brut-chart svg { display: block; width: 100%; height: auto; }
.brut-legend { display: inline-flex; align-items: center; gap: 5px; }
.brut-legend i { display: inline-block; width: 9px; height: 9px; border: 1.5px solid var(--app-border-strong); background: var(--chart-primary); }
.brut-legend i.is-orders { margin-left: 6px; background: var(--chart-warning); }
.brut-grid-lines line { stroke: var(--app-border); stroke-width: 1; stroke-dasharray: 4 5; }
.brut-bars rect { fill: var(--chart-primary); stroke: var(--app-border-strong); stroke-width: 2; }
.brut-bars rect.is-latest { fill: var(--app-accent); }
.brut-orders { stroke: var(--app-text); }
.brut-axis text { fill: var(--app-text-secondary); font-family: var(--font-num); font-size: 10px; font-weight: 600; }

.brut-topics { grid-column: span 4; display: flex; flex-direction: column; gap: 6px; }
.brut-topic { display: grid; grid-template-columns: minmax(0, 1fr) 30px; grid-template-rows: auto auto; column-gap: 10px; padding: 5px 0; }
.brut-topic__head { grid-column: 1 / -1; display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
.brut-topic__head b { overflow: hidden; font-size: 11.5px; font-weight: 700; color: var(--app-text); text-overflow: ellipsis; white-space: nowrap; }
.brut-topic__head small { flex-shrink: 0; font-size: 9.5px; color: var(--app-text-secondary); }
.brut-topic__bar { height: 10px; margin-top: 5px; border: 2px solid var(--app-border-strong); background: var(--app-surface-soft); }
.brut-topic__bar i { display: block; height: 100%; background: var(--chart-primary); }
.brut-topic__val { margin-top: 3px; font-family: var(--font-num); font-size: 13px; font-weight: 800; text-align: right; color: var(--app-text); }

.brut-tile { grid-column: span 3; display: flex; flex-direction: column; gap: 6px; min-height: 132px; }
.tile-label { font-family: var(--font-num); font-size: 10px; font-weight: 800; letter-spacing: 0.05em; color: var(--app-text-secondary); }
.tile-val { font-family: var(--font-num); font-size: clamp(28px, 3vw, 40px); font-weight: 800; line-height: 1.05; letter-spacing: -0.02em; color: var(--app-text); }
.tile-val small { font-family: var(--font-sans); font-size: 12px; font-weight: 600; color: var(--app-text-secondary); }
.tile-val--sm { font-size: clamp(22px, 2.2vw, 28px); }
.tile-note { margin-top: auto; font-size: 10.5px; line-height: 1.6; color: var(--app-text-secondary); }
.brut-tile--accent { background: var(--app-accent); border-color: var(--app-accent); color: var(--app-primary-contrast); }
.brut-tile--accent .tile-label, .brut-tile--accent .tile-val, .brut-tile--accent .tile-note { color: var(--app-primary-contrast); }
.brut-tile--dark { background: var(--app-text); border-color: var(--app-text); }
.brut-tile--dark .tile-label, .brut-tile--dark .tile-val { color: var(--app-bg); }
.brut-tile--dark .tile-label { opacity: 0.72; }
.brut-ask { display: flex; align-items: center; justify-content: space-between; gap: 8px; width: 100%; margin-top: auto; padding: 7px 9px; border: 2px solid var(--app-bg); background: transparent; color: var(--app-bg); font-family: var(--font-num); font-size: 10.5px; font-weight: 700; cursor: pointer; text-align: left; }
.brut-ask:hover { background: var(--app-bg); color: var(--app-text); }
.brut-ask span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.brut-ask b { flex-shrink: 0; }
.brut-empty { padding: 14px 0; font-size: 11.5px; color: var(--app-text-secondary); }

@media (max-width: 1080px) {
  .brut-gmv, .brut-watch, .brut-chart, .brut-topics { grid-column: span 12; }
  .brut-tile { grid-column: span 6; }
}
@media (max-width: 680px) {
  .brut-tile { grid-column: span 12; }
  .brut-meta { text-align: left; }
  .brut-meta strong { margin-left: 0; }
  .brut-chips { padding-right: 0; }
  .brut-sticker { position: static; width: auto; height: auto; flex-direction: row; gap: 6px; border-radius: 4px; padding: 6px 10px; transform: none; margin-bottom: 8px; font-size: 18px; }
  .brut-sticker small { max-width: none; }
  .bbox { padding: 14px; box-shadow: 3px 3px 0 color-mix(in srgb, var(--app-border-strong) 46%, transparent); }
}
</style>
