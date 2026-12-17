<template>
  <div class="maison">
    <div class="maison-top">
      <div class="maison-crumb">MAISON LIYUN <b>·</b> 经营总览 <b>·</b> RAPPORT QUOTIDIEN</div>
      <div class="maison-top__right">
        <span class="maison-date">{{ vm.reportDate }} · {{ vm.reportWeekday }} · USD</span>
        <button class="maison-askbtn" type="button" @click="ask"><i></i>问 AI 账房 →</button>
      </div>
    </div>

    <section class="maison-hero">
      <div class="m-hero__main">
        <span class="m-eyebrow">昨日成交 · YESTERDAY'S GMV</span>
        <h1>${{ fmtMoney(vm.gmv.value) }} <small>USD</small></h1>
        <div class="m-delta">
          {{ vm.gmv.deltaText }}
          <span>{{ vm.orders.value }} 单 · AOV ${{ fmtMoney(vm.orders.aov) }}{{ vm.gmv.hint ? ` · ${vm.gmv.hint}` : '' }}</span>
        </div>
        <div class="m-meta">
          <div class="m-cell"><span>REFUND · 近 7 日退款率</span><b>{{ vm.refund.value }}%</b></div>
          <div class="m-cell"><span>MARGIN · 近 7 日净利率</span><b>{{ vm.ringMargin.value }}%</b></div>
          <div class="m-cell"><span>NET PROFIT · 近 7 日净利</span><b>${{ fmtMoney(vm.profit.net_profit_usd) }}</b></div>
          <div class="m-cell"><span>ON-TIME · 及时发货率</span><b>{{ vm.onTime.value }}%</b></div>
        </div>
      </div>

      <aside class="m-hero__aside">
        <div class="m-aside__top"><span>MAISON · 待处理预警</span><span>OPEN {{ vm.alertSummary.open }}</span></div>
        <div class="m-aside__num">{{ vm.alertSummary.open }}<small>条待办</small></div>
        <div class="m-aside__sub">其中 <b>{{ vm.alertSummary.critical }} 条为严重级别</b>：差评、利润跌破底线与库存告急需要优先处理。</div>
        <div class="m-aside__rule"></div>
        <div class="m-aside__mini">
          <div>严重<b>{{ vm.alertSummary.critical }}</b></div>
          <div>预警<b>{{ vm.alertSummary.warning }}</b></div>
          <div>超时未发货<b>{{ vm.inventorySummary.overdueUnshipped }} 单</b></div>
        </div>
      </aside>
    </section>

    <section class="maison-row">
      <div class="m-chart-panel">
        <div class="m-panel-head">
          <h2>近十四日 · 成交走势</h2>
          <span>GMV / ORDERS · {{ dateRange }}</span>
        </div>
        <svg viewBox="0 0 760 240" role="img" aria-label="近 14 天 GMV 与订单走势">
          <defs>
            <linearGradient id="maisonArea" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" style="stop-color: var(--chart-primary); stop-opacity: 0.26" />
              <stop offset="1" style="stop-color: var(--chart-primary); stop-opacity: 0" />
            </linearGradient>
          </defs>
          <g class="m-grid">
            <line x1="26" y1="28" x2="734" y2="28" />
            <line x1="26" y1="86" x2="734" y2="86" />
            <line x1="26" y1="144" x2="734" y2="144" />
            <line x1="26" y1="202" x2="734" y2="202" />
          </g>
          <path v-if="gmvGeo.area" :d="gmvGeo.area" fill="url(#maisonArea)" />
          <path v-if="gmvGeo.line" :d="gmvGeo.line" fill="none" class="m-gmv-line" stroke-width="2.2" stroke-linecap="round" />
          <path v-if="orderGeo.line" :d="orderGeo.line" fill="none" class="m-order-line" stroke-width="1.4" stroke-dasharray="3 5" />
          <g class="m-dots">
            <circle v-for="(point, index) in gmvGeo.points" :key="index" :cx="point.x" :cy="point.y" r="2.6" />
          </g>
          <circle v-if="gmvLast" :cx="gmvLast.x" :cy="gmvLast.y" r="5" class="m-last-dot" />
          <g class="m-axis">
            <text x="26" y="228">{{ dateLabel(0) }}</text>
            <text x="380" y="228" text-anchor="middle">{{ dateLabel(Math.floor((vm.trend.length - 1) / 2)) }}</text>
            <text x="734" y="228" text-anchor="end">{{ dateLabel(vm.trend.length - 1) }}</text>
          </g>
        </svg>
        <div class="m-chart-foot">
          <span>YESTERDAY <b>${{ fmtMoney(vm.gmv.value) }}</b></span>
          <span>14D AVG <b>${{ fmtMoney(avgGmv) }}</b></span>
          <span>RANGE HIGH <b>${{ fmtMoney(vm.maxGmv) }}</b></span>
          <span>RANGE LOW <b>${{ fmtMoney(vm.minGmv) }}</b></span>
          <span>ORDERS · {{ vm.orders.value }} <b>AOV ${{ fmtMoney(vm.orders.aov) }}</b></span>
        </div>
      </div>

      <aside class="m-brief-panel">
        <div class="m-brief-title"><h2>今日简报</h2><span>LES SIGNAUX · {{ vm.alerts.length }}</span></div>
        <ol class="m-briefs">
          <li v-for="alert in vm.alerts.slice(0, 4)" :key="alert.id" :class="{ warn: alert.severity !== 'critical' }">
            <span class="m-dia">◆</span>
            <div>
              <h3>{{ alert.title }}</h3>
              <p>{{ alert.summary }}</p>
              <small>{{ alert.severityLabel }} · {{ alert.productName || alert.shopName || '全店' }}</small>
            </div>
          </li>
        </ol>
        <div v-if="!vm.alerts.length" class="m-empty">暂无待处理预警</div>
      </aside>
    </section>

    <section class="maison-cards">
      <div class="m-card">
        <h3>差评主题榜 <span>LLM CLUSTERING · 7D</span></h3>
        <template v-if="vm.topics.length">
          <div v-for="topic in vm.topics.slice(0, 4)" :key="topic.label" class="m-topic">
            <span class="m-topic__name" :title="topic.label">{{ topic.label }}</span>
            <span class="m-topic__track"><i :style="{ width: topicWidth(topic) }"></i></span>
            <span class="m-topic__val">{{ topic.count }}</span>
          </div>
        </template>
        <div v-else-if="vm.topicsLoading" class="m-empty">正在聚类近 7 日差评…</div>
        <div v-else class="m-empty">暂无差评主题数据</div>
      </div>

      <div class="m-card">
        <h3>履约与库存 <span>STOCK / SLA</span></h3>
        <div class="m-stock-row"><span>及时发货率 · 近 7 日</span><b>{{ vm.onTime.value }}%</b></div>
        <div v-for="item in vm.inventory.slice(0, 3)" :key="`${item.name}-${item.shop}`" class="m-stock-row">
          <span>{{ item.name }} · {{ item.market }} 可售</span>
          <b :class="{ low: item.risk === 'critical' }">{{ item.cover.toFixed(1) }} 天</b>
        </div>
        <div class="m-stock-note">缺货高风险 {{ vm.inventorySummary.critical }} SKU · 超 SLA 未发货 {{ vm.inventorySummary.overdueUnshipped }} 单</div>
      </div>

      <div class="m-card m-card--ask">
        <div>
          <h3>账房问答 <span>CONCIERGE</span></h3>
          <div class="m-quote">“{{ vm.aiQuestion }}”</div>
          <p>本店数据直接给出范围、样本量与语义口径；市场数据未接入时只说明边界，不拿本店数字冒充大盘。</p>
        </div>
        <button class="m-ask-line" type="button" @click="ask"><span>直接向 AI 账房提问</span><b>DEMANDER →</b></button>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { lineGeometry } from '@/utils/homeChart'

const props = defineProps({ vm: { type: Object, required: true } })
const router = useRouter()
const fmtMoney = value => Number(value || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const dateRange = computed(() => {
  const first = props.vm.trend[0]?.date || ''
  const last = props.vm.trend[props.vm.trend.length - 1]?.date || ''
  return `${first.slice(5).replace('-', '.')} — ${last.slice(5).replace('-', '.')}`
})
const gmvGeo = computed(() => lineGeometry(props.vm.trend.map(point => point.gmv), { width: 760, height: 240, padX: 26, padTop: 18, padBottom: 34, zeroBase: false }))
const gmvLast = computed(() => gmvGeo.value.points[gmvGeo.value.points.length - 1])
const orderGeo = computed(() => lineGeometry(props.vm.trend.map(point => point.orders), { width: 760, height: 240, padX: 26, padTop: 18, padBottom: 34, zeroBase: true }))
const avgGmv = computed(() => {
  const rows = props.vm.trend
  return rows.length ? rows.reduce((sum, row) => sum + row.gmv, 0) / rows.length : 0
})
const dateLabel = index => (props.vm.trend[index]?.date || '').slice(5).replace('-', '.')
const topicWidth = topic => `${Math.max(8, Math.round((topic.count / props.vm.maxTopicCount) * 100))}%`
function ask() {
  router.push({ path: '/manager/chat', query: { ask: props.vm.aiQuestion } })
}
</script>

<style scoped>
.maison { display: flex; flex-direction: column; gap: 18px; padding-bottom: 12px; }

.maison-top { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; padding: 6px 2px 0; }
.maison-crumb { font-family: var(--font-num); font-size: 10.5px; font-weight: 600; letter-spacing: 0.1em; color: var(--app-text-secondary); }
.maison-crumb b { margin: 0 4px; color: var(--app-brass, var(--app-accent)); }
.maison-top__right { display: flex; align-items: center; gap: 12px; }
.maison-date { font-family: var(--font-num); font-size: 11px; letter-spacing: 0.04em; color: var(--app-text-secondary); }
.maison-askbtn { display: inline-flex; align-items: center; gap: 7px; padding: 7px 14px; border: 1px solid var(--app-brass, var(--app-accent)); border-radius: 0; background: transparent; font-family: var(--font-sans); font-size: 11.5px; font-weight: 600; letter-spacing: 0.04em; color: var(--app-text); cursor: pointer; }
.maison-askbtn i { width: 6px; height: 6px; border-radius: 50%; background: var(--app-brass, var(--app-accent)); }
.maison-askbtn:hover { background: var(--app-text); color: var(--app-bg); }

.maison-hero { display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(250px, 0.8fr); gap: 18px; align-items: stretch; }
.m-hero__main { padding: 10px 2px 4px; min-width: 0; }
.m-eyebrow { display: inline-block; padding-bottom: 4px; border-bottom: 1px solid var(--app-brass, var(--app-accent)); font-family: var(--font-num); font-size: 10.5px; font-weight: 600; letter-spacing: 0.14em; color: var(--app-text-secondary); }
.m-hero__main h1 { margin: 12px 0 6px; font-family: var(--font-display); font-size: clamp(44px, 5.6vw, 76px); font-weight: 600; line-height: 1; letter-spacing: -0.015em; color: var(--app-text); }
.m-hero__main h1 small { font-family: var(--font-num); font-size: 0.2em; font-weight: 500; letter-spacing: 0.1em; color: var(--app-text-secondary); }
.m-delta { font-family: var(--font-display); font-size: 15px; font-weight: 600; color: var(--app-text); }
.m-delta span { display: inline-block; margin-left: 8px; font-family: var(--font-sans); font-size: 11px; font-weight: 400; color: var(--app-text-secondary); }
.m-meta { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0; margin-top: 20px; border-top: 1px solid var(--app-border); border-bottom: 1px solid var(--app-border); }
.m-cell { padding: 11px 12px 11px 0; }
.m-cell + .m-cell { padding-left: 12px; border-left: 1px solid var(--app-border); }
.m-cell span { display: block; font-family: var(--font-num); font-size: 9.5px; letter-spacing: 0.06em; color: var(--app-text-secondary); }
.m-cell b { display: block; margin-top: 5px; font-family: var(--font-num); font-size: clamp(16px, 1.7vw, 21px); font-weight: 600; color: var(--app-text); }

.m-hero__aside { position: relative; padding: 18px 20px; border: 1px solid var(--app-brass, var(--app-accent)); background: var(--app-card-bg); display: flex; flex-direction: column; }
.m-hero__aside::after { content: ''; position: absolute; inset: 5px; border: 1px solid color-mix(in srgb, var(--app-brass, var(--app-accent)) 36%, transparent); pointer-events: none; }
.m-aside__top { display: flex; justify-content: space-between; gap: 8px; font-family: var(--font-num); font-size: 9.5px; letter-spacing: 0.1em; color: var(--app-text-secondary); }
.m-aside__num { margin-top: 10px; font-family: var(--font-display); font-size: 46px; font-weight: 600; line-height: 1; color: var(--app-text); }
.m-aside__num small { margin-left: 6px; font-family: var(--font-sans); font-size: 12px; font-weight: 500; color: var(--app-text-secondary); }
.m-aside__sub { margin-top: 8px; font-size: 11.5px; line-height: 1.7; color: var(--app-text-secondary); }
.m-aside__sub b { color: var(--app-text); }
.m-aside__rule { height: 1px; margin: 12px 0 10px; background: var(--app-border-strong); }
.m-aside__mini { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; margin-top: auto; }
.m-aside__mini div { font-size: 10px; color: var(--app-text-secondary); }
.m-aside__mini b { display: block; margin-top: 3px; font-family: var(--font-num); font-size: 15px; font-weight: 600; color: var(--app-text); }

.maison-row { display: grid; grid-template-columns: minmax(0, 1.52fr) minmax(270px, 0.78fr); gap: 18px; }
.m-chart-panel, .m-brief-panel, .m-card { position: relative; min-width: 0; padding: 18px 20px; border: 1px solid var(--app-border-strong); background: var(--app-card-bg); background-image: var(--app-card-bg-image); }
.m-chart-panel::after, .m-brief-panel::after, .m-card::after { content: ''; position: absolute; inset: 5px; border: 1px solid color-mix(in srgb, var(--app-border-strong) 30%, transparent); pointer-events: none; }
.m-panel-head { display: flex; align-items: baseline; justify-content: space-between; gap: 10px; padding-bottom: 8px; border-bottom: 1px solid var(--app-border); }
.m-panel-head h2 { margin: 0; font-family: var(--font-display); font-size: 18px; font-weight: 600; letter-spacing: 0.01em; color: var(--app-text); }
.m-panel-head span { font-family: var(--font-num); font-size: 9.5px; letter-spacing: 0.08em; color: var(--app-text-secondary); }
.m-chart-panel svg { display: block; width: 100%; height: auto; margin: 6px 0 4px; }
.m-grid line { stroke: var(--app-border); stroke-width: 1; }
.m-gmv-line { stroke: var(--chart-primary); }
.m-order-line { stroke: var(--app-text-secondary); }
.m-dots circle { fill: var(--app-card-bg); stroke: var(--chart-primary); stroke-width: 1.4; }
.m-last-dot { fill: var(--app-accent); stroke: var(--app-card-bg); stroke-width: 2; }
.m-axis text { fill: var(--app-text-secondary); font-family: var(--font-num); font-size: 9.5px; }
.m-chart-foot { display: flex; flex-wrap: wrap; gap: 8px 20px; padding-top: 10px; border-top: 1px solid var(--app-border); font-family: var(--font-num); font-size: 8.5px; letter-spacing: 0.08em; color: var(--app-text-secondary); }
.m-chart-foot b { display: block; margin-top: 3px; font-family: var(--font-display); font-size: 17px; font-weight: 600; letter-spacing: 0; color: var(--app-text); }

.m-brief-title { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; padding-bottom: 8px; border-bottom: 1px solid var(--app-border); }
.m-brief-title h2 { margin: 0; font-family: var(--font-display); font-size: 18px; font-weight: 600; color: var(--app-text); }
.m-brief-title span { font-family: var(--font-num); font-size: 9px; letter-spacing: 0.08em; color: var(--app-text-secondary); }
.m-briefs { margin: 0; padding: 0; list-style: none; }
.m-briefs li { display: grid; grid-template-columns: 16px minmax(0, 1fr); gap: 8px; padding: 11px 0; border-bottom: 1px solid var(--app-border); }
.m-briefs li:last-child { border-bottom: 0; }
.m-dia { font-size: 10px; line-height: 1.7; color: var(--app-accent); }
.m-briefs li.warn .m-dia { color: var(--app-warning); }
.m-briefs h3 { margin: 0; font-size: 12.5px; font-weight: 700; line-height: 1.45; color: var(--app-text); }
.m-briefs p { margin: 3px 0 4px; font-size: 11px; line-height: 1.65; color: var(--app-text-secondary); }
.m-briefs small { font-family: var(--font-num); font-size: 9px; letter-spacing: 0.04em; color: var(--app-text-secondary); }

.maison-cards { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px; }
.m-card { display: flex; flex-direction: column; gap: 8px; }
.m-card h3 { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; margin: 0 0 4px; padding-bottom: 8px; border-bottom: 1px solid var(--app-border); font-family: var(--font-display); font-size: 17px; font-weight: 600; color: var(--app-text); }
.m-card h3 span { font-family: var(--font-num); font-size: 8.5px; letter-spacing: 0.08em; color: var(--app-text-secondary); }
.m-topic { display: grid; grid-template-columns: minmax(86px, 122px) minmax(0, 1fr) 26px; gap: 9px; align-items: center; padding: 5px 0; font-size: 11.5px; }
.m-topic__name { overflow: hidden; font-weight: 600; color: var(--app-text); text-overflow: ellipsis; white-space: nowrap; }
.m-topic__track { height: 7px; background: var(--app-surface-soft); overflow: hidden; }
.m-topic__track i { display: block; height: 100%; background: var(--chart-primary); }
.m-topic__val { font-family: var(--font-num); font-weight: 600; text-align: right; color: var(--app-text); }
.m-stock-row { display: flex; justify-content: space-between; gap: 8px; padding: 6px 0; border-bottom: 1px dashed var(--app-border); font-size: 11.5px; color: var(--app-text); }
.m-stock-row span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--app-text-secondary); }
.m-stock-row b { font-family: var(--font-num); white-space: nowrap; }
.m-stock-row b.low { color: var(--app-danger-text); }
.m-stock-note { margin-top: auto; padding-top: 6px; font-size: 10px; line-height: 1.6; color: var(--app-text-secondary); }
.m-card--ask { justify-content: space-between; gap: 12px; background-image: radial-gradient(220px 160px at 94% 0%, color-mix(in srgb, var(--app-accent) 16%, transparent), transparent 72%), var(--app-card-bg-image); }
.m-quote { margin: 4px 0 8px; font-family: var(--font-display); font-size: 20px; font-weight: 600; line-height: 1.35; color: var(--app-text); }
.m-card--ask p { margin: 0; font-size: 11px; line-height: 1.7; color: var(--app-text-secondary); }
.m-ask-line { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 8px 0 2px; border: 0; border-top: 1px solid var(--app-border); background: transparent; font-family: var(--font-num); font-size: 10px; letter-spacing: 0.05em; color: var(--app-text-secondary); cursor: pointer; }
.m-ask-line:hover { color: var(--app-primary); }
.m-ask-line b { display: inline-flex; align-items: center; gap: 5px; color: var(--app-primary); }
.m-empty { padding: 12px 0; font-size: 11px; color: var(--app-text-secondary); }

@media (max-width: 1080px) {
  .maison-hero, .maison-row { grid-template-columns: minmax(0, 1fr); }
  .maison-cards { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
  .maison-cards .m-card--ask { grid-column: 1 / -1; }
}
@media (max-width: 720px) {
  .m-meta { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .m-cell:nth-child(3) { padding-left: 0; border-left: 0; }
  .m-cell:nth-child(n+3) { border-top: 1px solid var(--app-border); }
  .maison-cards { grid-template-columns: minmax(0, 1fr); }
  .maison-cards .m-card--ask { grid-column: auto; }
  .m-hero__main h1 { font-size: 44px; }
  .m-delta span { display: block; margin: 4px 0 0; }
}
</style>
