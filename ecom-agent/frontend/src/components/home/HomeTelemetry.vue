<template>
  <div class="tele">
    <div class="tele-tape" role="note" aria-label="关键指标">
      <span class="tele-tape__tag"><i></i>LIVE ALERTS</span>
      <div class="tele-tape__track">
        <span>OPEN <b>{{ vm.alertSummary.open }}</b> 条预警</span>
        <span>严重未解决 <b>{{ vm.alertSummary.critical }}</b> 条</span>
        <span>昨日 GMV <em>${{ fmtMoney(vm.gmv.value) }}</em> {{ deltaShort }}</span>
        <span>退款率 <b>{{ vm.refund.value }}%</b></span>
        <span>负评率 <b>{{ vm.neg.value }}%</b></span>
        <span>净利率 <b>{{ vm.ringMargin.value }}%</b></span>
        <span>缺货高风险 <b>{{ vm.inventorySummary.critical }} SKU</b></span>
        <span v-if="vm.topics[0]">差评主题 <b>{{ vm.topics[0].label }} {{ vm.topics[0].count }} 条</b></span>
      </div>
    </div>

    <header class="tele-head">
      <div>
        <div class="tele-sys">SYS.01 // {{ vm.reportDate }} // {{ vm.dataSource }}</div>
        <h1>每日晨报 <span>/ MORNING BRIEF</span></h1>
      </div>
      <div class="tele-chips" aria-label="数据窗口">
        <span class="on">7D OPS</span>
        <span>14D TREND</span>
        <span>USD</span>
      </div>
    </header>

    <div class="tele-grid">
      <section class="t-card tele-hero">
        <div class="t-label"><span class="t-dot"></span>昨日 GMV · {{ vm.reportDate }} · USD</div>
        <div class="tele-hero__val">
          ${{ fmtMoney(vm.gmv.value) }}
          <span class="delta">{{ vm.gmv.deltaText }}</span>
        </div>
        <div class="tele-meta">
          <span>订单<b>{{ vm.orders.value }} 单</b></span>
          <span>AOV<b>${{ fmtMoney(vm.orders.aov) }}</b></span>
          <span v-if="vm.gmv.hint">基准<b>{{ vm.gmv.hint }}</b></span>
          <span>数据源<b>{{ vm.dataSource }}</b></span>
        </div>
        <svg class="tele-spark" viewBox="0 0 860 74" preserveAspectRatio="none" aria-hidden="true">
          <defs>
            <linearGradient id="teleSparkFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" style="stop-color: var(--chart-primary); stop-opacity: 0.34" />
              <stop offset="1" style="stop-color: var(--chart-primary); stop-opacity: 0" />
            </linearGradient>
          </defs>
          <path v-if="spark.area" :d="spark.area" fill="url(#teleSparkFill)" />
          <path v-if="spark.line" :d="spark.line" fill="none" class="spark-line" stroke-width="2.4" stroke-linejoin="round" />
          <circle v-if="spark.last" :cx="spark.last.x" :cy="spark.last.y" r="3.5" class="spark-dot" />
        </svg>
      </section>

      <section class="t-card tele-rings">
        <div class="ring-cell">
          <HomeRing :value="vm.ringRefund.value" :pct="vm.ringRefund.pct" :color="vm.ringRefund.color" :size="92" :aria-label="vm.ringRefund.label" />
          <div class="ring-label"><b>{{ vm.ringRefund.label }}</b><span>{{ vm.refund.hint }}</span></div>
        </div>
        <div class="ring-cell">
          <HomeRing :value="vm.ringMargin.value" :pct="vm.ringMargin.pct" :color="vm.ringMargin.color" :size="92" :aria-label="vm.ringMargin.label" />
          <div class="ring-label"><b>{{ vm.ringMargin.label }}</b><span>净利 ${{ fmtMoney(vm.profit.net_profit_usd) }}</span></div>
        </div>
        <div class="rings-alert">
          <span>OPEN ALERTS · 待处理预警</span>
          <b>{{ vm.alertSummary.open }}</b>
          <small>其中 {{ vm.alertSummary.critical }} 条严重</small>
        </div>
      </section>

      <section class="t-card tele-chart">
        <div class="t-head">
          <div class="t-kicker">TREND / <b>14 DAY ROLLUP</b></div>
          <div class="legend">
            <span><i class="lg lg--gmv"></i>GMV</span>
            <span><i class="lg lg--orders"></i>订单量</span>
          </div>
        </div>
        <div class="tele-chart__wrap">
          <svg viewBox="0 0 760 250" role="img" aria-label="近 14 天 GMV 与订单量趋势">
            <g class="grid-lines">
              <line v-for="y in [30, 90, 150, 210]" :key="y" x1="62" :y1="y" x2="740" :y2="y" />
            </g>
            <g class="axis-label">
              <text x="6" y="34">{{ compactMoney(gmvGeo.hi) }}</text>
              <text x="6" y="94">{{ compactMoney(gmvGeo.hi * 0.66) }}</text>
              <text x="6" y="154">{{ compactMoney(gmvGeo.hi * 0.33) }}</text>
              <text x="6" y="214">$0</text>
              <text x="62" y="238">{{ dateLabel(0) }}</text>
              <text x="400" y="238" text-anchor="middle">{{ dateLabel(Math.floor((vm.trend.length - 1) / 2)) }}</text>
              <text x="740" y="238" text-anchor="end">{{ dateLabel(vm.trend.length - 1) }}</text>
            </g>
            <path v-if="gmvGeo.area" :d="gmvGeo.area" fill="url(#teleAreaFill)" />
            <path v-if="gmvGeo.line" :d="gmvGeo.line" fill="none" class="gmv-line" stroke-width="2.4" stroke-linejoin="round" />
            <path v-if="ordersGeo.line" :d="ordersGeo.line" fill="none" class="orders-line" stroke-width="1.6" stroke-dasharray="4 4" />
            <g class="gmv-dots">
              <circle v-for="(point, index) in gmvGeo.points" :key="index" :cx="point.x" :cy="point.y" r="3" />
            </g>
            <defs>
              <linearGradient id="teleAreaFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" style="stop-color: var(--chart-primary); stop-opacity: 0.26" />
                <stop offset="1" style="stop-color: var(--chart-primary); stop-opacity: 0" />
              </linearGradient>
            </defs>
          </svg>
        </div>
      </section>

      <section class="t-card tele-watch">
        <div class="t-head">
          <div class="t-kicker">WATCHLIST / <b>异常预警</b></div>
          <span class="pill">{{ vm.alertSummary.open }} OPEN</span>
        </div>
        <button v-for="alert in vm.alerts.slice(0, 4)" :key="alert.id" class="watch-item" :class="{ warn: alert.severity !== 'critical' }" type="button" @click="router.push('/manager/alerts')">
          <span class="watch-sev"></span>
          <span class="watch-body">
            <b>{{ alert.title }}</b>
            <small>{{ alert.summary }}</small>
          </span>
          <span class="watch-tag">{{ alert.severity === 'critical' ? 'CRIT' : 'WARN' }}</span>
        </button>
        <div v-if="!vm.alerts.length" class="tele-empty">暂无待处理预警</div>
      </section>

      <section class="t-card tele-mini">
        <div class="t-kicker">VOICE OF CUSTOMER / <b>差评主题</b></div>
        <template v-if="vm.topics.length">
          <div v-for="topic in vm.topics.slice(0, 4)" :key="topic.label" class="mini-row">
            <span class="mini-name" :title="topic.label">{{ topic.label }}</span>
            <span class="mini-track"><i :style="{ width: topicWidth(topic) }"></i></span>
            <b>{{ topic.count }}</b>
          </div>
        </template>
        <div v-else-if="vm.topicsLoading" class="tele-empty">正在聚类近 7 日差评…</div>
        <div v-else class="tele-empty">暂无差评主题</div>
        <div class="mini-meta">
          <span>本期负评<b>{{ vm.topicsTotal }}</b></span>
          <span>LLM 语义聚类</span>
        </div>
      </section>

      <section class="t-card tele-mini">
        <div class="t-kicker">INVENTORY COVER / <b>可售天数</b></div>
        <div v-for="item in vm.inventory" :key="`${item.name}-${item.shop}`" class="stock-row">
          <span>{{ item.name }} · {{ item.market }}</span>
          <b :class="{ danger: item.risk === 'critical' }">{{ item.cover.toFixed(1) }} 天</b>
        </div>
        <div class="mini-meta">
          <span>缺货高风险<b>{{ vm.inventorySummary.critical }} SKU</b></span>
          <span>积压<b>{{ vm.inventorySummary.overstock }} SKU</b></span>
        </div>
      </section>

      <section class="t-card tele-mini tele-ai">
        <div class="t-kicker">AGENT / <b>DIRECT ASK</b></div>
        <h3>从数字直接<br />追问到原因。</h3>
        <p>自然语言即可下钻评价、售后与利润口径；市场数据未接入时会明确说明来源边界。</p>
        <button class="tele-ask" type="button" @click="ask"><span>{{ vm.aiQuestion }}</span><i>↵</i></button>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import HomeRing from './HomeRing.vue'
import { compactMoney } from '@/utils/chartTheme'
import { lineGeometry } from '@/utils/homeChart'

const props = defineProps({ vm: { type: Object, required: true } })
const router = useRouter()
const fmtMoney = value => Number(value || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const deltaShort = computed(() => {
  const value = props.vm.gmv.deltaPct
  if (value === null || value === undefined) return ''
  return `${value < 0 ? '↓' : '↑'}${Math.abs(Number(value)).toFixed(1)}%`
})
const spark = computed(() => {
  const geo = lineGeometry(props.vm.trend.map(point => point.gmv), { width: 860, height: 74, padX: 2, padTop: 8, padBottom: 6, zeroBase: true })
  return { ...geo, last: geo.points[geo.points.length - 1] }
})
const gmvGeo = computed(() => lineGeometry(props.vm.trend.map(point => point.gmv), { width: 760, height: 250, padX: 62, padTop: 30, padBottom: 40, zeroBase: true }))
const ordersGeo = computed(() => lineGeometry(props.vm.trend.map(point => point.orders), { width: 760, height: 250, padX: 62, padTop: 30, padBottom: 40, zeroBase: true }))
const dateLabel = index => (props.vm.trend[index]?.date || '').slice(5)
const topicWidth = topic => `${Math.max(8, Math.round((topic.count / props.vm.maxTopicCount) * 100))}%`
function ask() {
  router.push({ path: '/manager/chat', query: { ask: props.vm.aiQuestion } })
}
</script>

<style scoped>
.tele { display: flex; flex-direction: column; gap: 14px; padding-bottom: 8px; }

.tele-tape { display: flex; align-items: center; gap: 12px; padding: 7px 14px; border: 1px solid var(--app-border); border-radius: 10px; background: var(--app-card-bg); overflow: hidden; }
.tele-tape__tag { display: inline-flex; align-items: center; gap: 7px; flex-shrink: 0; font-family: var(--font-num); font-size: 10.5px; font-weight: 700; letter-spacing: 0.08em; color: var(--app-danger-text); }
.tele-tape__tag i { width: 6px; height: 6px; border-radius: 50%; background: var(--app-danger); }
.tele-tape__track { display: flex; gap: 22px; min-width: 0; overflow-x: auto; scrollbar-width: none; font-size: 11.5px; color: var(--app-text-secondary); white-space: nowrap; }
.tele-tape__track::-webkit-scrollbar { display: none; }
.tele-tape__track b { color: var(--app-text); font-family: var(--font-num); }
.tele-tape__track em { font-style: normal; font-family: var(--font-num); color: var(--app-text); font-weight: 700; }

.tele-head { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 12px; padding: 6px 2px 0; }
.tele-sys { font-family: var(--font-num); font-size: 10.5px; letter-spacing: 0.12em; color: var(--app-text-secondary); }
.tele-head h1 { margin: 6px 0 0; font-family: var(--font-display); font-size: clamp(24px, 2.6vw, 34px); font-weight: 700; line-height: 1.1; letter-spacing: -0.01em; color: var(--app-text); }
.tele-head h1 span { font-family: var(--font-num); font-size: 0.5em; font-weight: 600; letter-spacing: 0.08em; color: var(--app-text-secondary); }
.tele-chips { display: inline-flex; gap: 2px; padding: 3px; border: 1px solid var(--app-border); border-radius: 8px; background: var(--app-card-bg); font-family: var(--font-num); font-size: 10px; font-weight: 700; letter-spacing: 0.05em; color: var(--app-text-secondary); }
.tele-chips span { padding: 5px 10px; border-radius: 6px; }
.tele-chips .on { background: var(--app-primary); color: var(--app-primary-contrast); }

.tele-grid { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 14px; }
.t-card { position: relative; min-width: 0; padding: 18px 20px; border: 1px solid var(--app-border); border-radius: 12px; background: var(--app-card-bg); background-image: var(--app-card-bg-image); box-shadow: var(--app-card-shadow); overflow: hidden; }
.t-label { display: inline-flex; align-items: center; gap: 7px; font-family: var(--font-num); font-size: 10.5px; font-weight: 600; letter-spacing: 0.06em; color: var(--app-text-secondary); }
.t-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--chart-primary); box-shadow: 0 0 0 4px color-mix(in srgb, var(--chart-primary) 20%, transparent); }
.t-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 10px; }
.t-kicker { font-family: var(--font-num); font-size: 10.5px; letter-spacing: 0.07em; color: var(--app-text-secondary); }
.t-kicker b { color: var(--app-text); font-weight: 700; letter-spacing: 0.02em; }

.tele-hero { grid-column: span 7; padding: 20px 22px 14px; }
.tele-hero__val { display: flex; align-items: baseline; flex-wrap: wrap; gap: 12px; margin: 12px 0 10px; font-family: var(--font-num); font-size: clamp(38px, 4.2vw, 58px); font-weight: 700; letter-spacing: -0.03em; line-height: 1; color: var(--app-text); }
.delta { display: inline-flex; padding: 4px 10px; border-radius: 6px; background: color-mix(in srgb, var(--app-danger) 15%, transparent); color: var(--app-danger-text); font-family: var(--font-sans); font-size: 11px; font-weight: 700; letter-spacing: 0; }
.tele-meta { display: flex; flex-wrap: wrap; gap: 8px 18px; font-size: 11px; color: var(--app-text-secondary); }
.tele-meta b { margin-left: 5px; font-family: var(--font-num); font-weight: 700; color: var(--app-text); }
.tele-spark { display: block; width: 100%; height: 64px; margin-top: 12px; }
.spark-line { stroke: var(--chart-primary); }
.spark-dot { fill: var(--app-card-bg); stroke: var(--chart-primary); stroke-width: 2; }

.tele-rings { grid-column: span 5; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; padding: 16px 18px; }
.ring-cell { display: flex; flex-direction: column; align-items: center; gap: 8px; text-align: center; }
.ring-label b { display: block; font-size: 12px; color: var(--app-text); }
.ring-label span { display: block; margin-top: 2px; font-size: 10.5px; line-height: 1.5; color: var(--app-text-secondary); }
.rings-alert { grid-column: 1 / -1; display: flex; align-items: center; gap: 8px; padding-top: 10px; border-top: 1px dashed var(--app-border); font-size: 11px; color: var(--app-text-secondary); }
.rings-alert b { margin-left: auto; font-family: var(--font-num); font-size: 20px; font-weight: 700; color: var(--app-danger-text); }
.rings-alert small { font-size: 10.5px; color: var(--app-text-secondary); }

.tele-chart { grid-column: span 8; }
.legend { display: flex; gap: 12px; font-size: 10.5px; color: var(--app-text-secondary); }
.legend span { display: inline-flex; align-items: center; gap: 5px; }
.lg { display: inline-block; width: 9px; height: 9px; border-radius: 2px; }
.lg--gmv { background: var(--chart-primary); }
.lg--orders { background: var(--chart-warning); }
.tele-chart__wrap svg { display: block; width: 100%; height: auto; }
.grid-lines line { stroke: var(--app-border); stroke-width: 1; }
.axis-label text { fill: var(--app-text-secondary); font-family: var(--font-num); font-size: 10px; }
.gmv-line { stroke: var(--chart-primary); }
.orders-line { stroke: var(--chart-warning); }
.gmv-dots circle { fill: var(--app-card-bg); stroke: var(--chart-primary); stroke-width: 1.5; }

.tele-watch { grid-column: span 4; display: flex; flex-direction: column; gap: 2px; }
.pill { padding: 2px 8px; border: 1px solid var(--app-border); border-radius: 999px; font-family: var(--font-num); font-size: 10px; font-weight: 700; color: var(--app-danger-text); }
.watch-item { display: grid; grid-template-columns: 7px minmax(0, 1fr) auto; gap: 9px; align-items: start; padding: 9px 0; border: 0; border-bottom: 1px dashed var(--app-border); background: transparent; text-align: left; cursor: pointer; color: inherit; }
.watch-item:last-of-type { border-bottom: 0; }
.watch-item:hover .watch-body b { color: var(--app-primary); }
.watch-sev { width: 7px; height: 7px; margin-top: 5px; border-radius: 50%; background: var(--app-danger); }
.watch-item.warn .watch-sev { background: var(--app-warning); }
.watch-body b { display: block; font-size: 12px; font-weight: 700; line-height: 1.45; color: var(--app-text); }
.watch-body small { display: -webkit-box; margin-top: 2px; overflow: hidden; font-size: 10.5px; line-height: 1.5; color: var(--app-text-secondary); -webkit-line-clamp: 2; -webkit-box-orient: vertical; }
.watch-tag { padding: 2px 6px; border: 1px solid var(--app-border); border-radius: 4px; font-family: var(--font-num); font-size: 9.5px; font-weight: 700; color: var(--app-text-secondary); }

.tele-mini { grid-column: span 4; display: flex; flex-direction: column; gap: 6px; min-height: 168px; }
.mini-row { display: grid; grid-template-columns: minmax(84px, 118px) minmax(0, 1fr) 28px; gap: 8px; align-items: center; padding: 5px 0; font-size: 11.5px; }
.mini-name { overflow: hidden; font-weight: 600; color: var(--app-text); text-overflow: ellipsis; white-space: nowrap; }
.mini-track { height: 7px; border-radius: 3px; background: var(--app-surface-soft); overflow: hidden; }
.mini-track i { display: block; height: 100%; border-radius: 3px; background: var(--chart-primary); }
.mini-row b { font-family: var(--font-num); font-size: 12px; text-align: right; color: var(--app-text); }
.stock-row { display: flex; justify-content: space-between; gap: 8px; padding: 7px 0; border-bottom: 1px dashed var(--app-border); font-size: 11.5px; color: var(--app-text); }
.stock-row span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.stock-row b { font-family: var(--font-num); white-space: nowrap; }
.stock-row b.danger { color: var(--app-danger-text); }
.mini-meta { display: flex; flex-wrap: wrap; gap: 6px 14px; margin-top: auto; padding-top: 8px; font-size: 10.5px; color: var(--app-text-secondary); }
.mini-meta b { margin-left: 4px; font-family: var(--font-num); color: var(--app-text); }
.tele-empty { padding: 14px 0; font-size: 11.5px; color: var(--app-text-secondary); }

.tele-ai { justify-content: space-between; background-image: radial-gradient(240px 160px at 92% 0%, color-mix(in srgb, var(--chart-primary) 34%, transparent), transparent 72%), var(--app-card-bg-image); }
.tele-ai h3 { margin: 8px 0 6px; font-family: var(--font-display); font-size: 19px; font-weight: 600; line-height: 1.3; color: var(--app-text); }
.tele-ai p { margin: 0; font-size: 11px; line-height: 1.65; color: var(--app-text-secondary); }
.tele-ask { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 12px; padding: 8px 10px 8px 12px; border: 1px solid var(--app-border); border-radius: 10px; background: var(--app-surface-soft); font-family: var(--font-sans); font-size: 11px; color: var(--app-text); cursor: pointer; text-align: left; }
.tele-ask:hover { border-color: var(--app-primary); }
.tele-ask span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tele-ask i { display: grid; place-items: center; flex-shrink: 0; width: 22px; height: 22px; border-radius: 6px; background: var(--app-primary); color: var(--app-primary-contrast); font-style: normal; font-size: 12px; }

@media (max-width: 1080px) {
  .tele-hero, .tele-rings { grid-column: span 12; }
  .tele-chart { grid-column: span 12; }
  .tele-watch { grid-column: span 12; }
  .tele-mini { grid-column: span 6; }
}
@media (max-width: 720px) {
  .tele-mini { grid-column: span 12; }
  .tele-rings { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .t-card { padding: 14px; }
}
</style>
