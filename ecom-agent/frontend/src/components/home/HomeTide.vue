<template>
  <div class="tide">
    <header class="tide-hello">
      <div class="tide-hello__main">
        <div class="tide-kicker">{{ vm.reportDate }} · {{ vm.reportWeekday }} · {{ vm.primaryShop }}</div>
        <h1>{{ greeting }}，{{ vm.profileName }}。<em>今天的账已经理好了。</em></h1>
        <p>
          昨日成交 ${{ fmtMoney(vm.gmv.value) }}，近 7 日退款率 {{ vm.refund.value }}%、净利率 {{ vm.ringMargin.value }}%；
          {{ vm.alertSummary.open }} 条待处理预警（{{ vm.alertSummary.critical }} 条严重）需要你看一眼。
        </p>
      </div>
      <div class="tide-hello__side">
        <span class="tide-pill"><i class="tide-live"></i>业务日 <b>{{ vm.reportDate }}</b></span>
        <span class="tide-pill">数据源 <b>{{ vm.dataSource }}</b></span>
      </div>
    </header>

    <div class="bento">
      <section class="tile gm">
        <div class="g-label">昨日 GMV · USD <span>YESTERDAY / {{ vm.orders.value }} ORDERS</span></div>
        <div class="gm-val">
          ${{ fmtMoney(vm.gmv.value) }}
          <span class="delta-chip" :class="`is-${vm.gmv.direction}`">{{ vm.gmv.deltaText }}</span>
        </div>
        <div class="gm-meta">
          <span class="meta-chip">订单 <b>{{ vm.orders.value }} 单</b></span>
          <span class="meta-chip">AOV <b>${{ fmtMoney(vm.orders.aov) }}</b></span>
          <span v-if="vm.gmv.hint" class="meta-chip">基准 <b>{{ vm.gmv.hint }}</b></span>
        </div>
        <svg class="wave" viewBox="0 0 700 190" preserveAspectRatio="none" role="img" aria-label="近 14 天 GMV 走势">
          <defs>
            <linearGradient id="tideWaveFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" style="stop-color: var(--app-coral); stop-opacity: 0.52" />
              <stop offset="1" style="stop-color: var(--app-coral); stop-opacity: 0" />
            </linearGradient>
            <linearGradient id="tideWaveLine" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0" style="stop-color: var(--app-coral); stop-opacity: 0.6" />
              <stop offset="1" style="stop-color: var(--app-coral)" />
            </linearGradient>
          </defs>
          <g class="wave-grid">
            <line x1="10" y1="46" x2="690" y2="46" />
            <line x1="10" y1="100" x2="690" y2="100" />
            <line x1="10" y1="154" x2="690" y2="154" />
          </g>
          <path v-if="wave.area" :d="wave.area" fill="url(#tideWaveFill)" />
          <path v-if="wave.line" :d="wave.line" fill="none" class="wave-line" stroke="url(#tideWaveLine)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />
          <circle v-if="wave.last" :cx="wave.last.x" :cy="wave.last.y" r="5.5" class="wave-dot" stroke-width="3" />
        </svg>
        <div class="wave-axis">
          <span>{{ dateLabel(0) }}</span>
          <span>{{ dateLabel(Math.floor((vm.trend.length - 1) / 2)) }}</span>
          <span>{{ dateLabel(vm.trend.length - 1) }}</span>
        </div>
      </section>

      <div class="tide-side">
        <section class="tile gauge">
          <HomeRing :value="vm.ringRefund.value" :pct="vm.ringRefund.pct" :color="vm.ringRefund.color" :size="108" :aria-label="vm.ringRefund.label" />
          <div class="gauge-name">{{ vm.ringRefund.label }}</div>
          <div class="gauge-sub">{{ vm.ringRefund.sub }}</div>
        </section>
        <section class="tile gauge">
          <HomeRing :value="vm.ringMargin.value" :pct="vm.ringMargin.pct" :color="vm.ringMargin.color" :size="108" :aria-label="vm.ringMargin.label" />
          <div class="gauge-name">{{ vm.ringMargin.label }}</div>
          <div class="gauge-sub">{{ vm.ringMargin.sub }}</div>
        </section>
        <section class="tile alerts">
          <div class="g-label">
            待处理预警
            <span><b class="accent">{{ vm.alertSummary.open }}</b> 条 · {{ vm.alertSummary.critical }} 条严重</span>
          </div>
          <div v-for="alert in vm.alerts.slice(0, 3)" :key="alert.id" class="alert-row">
            <span class="a-dot" :class="{ 'a-dot--warn': alert.severity !== 'critical' }"></span>
            <div class="a-body">
              <div class="a-title">{{ alert.title }}</div>
              <div class="a-sub">{{ alert.summary }}</div>
            </div>
            <span class="a-tag">{{ alert.severityLabel }}</span>
          </div>
          <div v-if="!vm.alerts.length" class="tide-empty">暂无待处理预警</div>
          <router-link class="alerts-more" to="/manager/alerts">查看全部预警 →</router-link>
        </section>
      </div>

      <section class="tile small topics">
        <div class="g-label">
          差评主题 · LLM 聚类
          <span>近 7 日 / {{ vm.topicsTotal }} 条负评</span>
        </div>
        <div v-if="vm.topics.length" class="topic-list">
          <div v-for="(topic, i) in vm.topics.slice(0, 4)" :key="topic.label" class="topic-row">
            <div class="topic-name" :title="topic.label">{{ topic.label }}</div>
            <div class="t-track">
              <i class="t-fill" :class="`tf-${FILL_TONES[i % FILL_TONES.length]}`" :style="{ width: topicWidth(topic) }"></i>
            </div>
            <div class="t-val">{{ topic.count }}</div>
          </div>
        </div>
        <div v-else-if="vm.topicsLoading" class="tide-empty">正在聚类近 7 日差评…</div>
        <div v-else class="tide-empty">暂无差评主题数据，可到差评主题页重试</div>
        <router-link class="card-link" to="/manager/review-topics">查看差评主题 →</router-link>
      </section>

      <section class="tile small stock">
        <div class="g-label">库存可售天数 <span>SKU · 店铺</span></div>
        <div v-if="vm.inventory.length" class="stock-list">
          <div v-for="item in vm.inventory" :key="`${item.name}-${item.shop}`" class="stock-row">
            <span>{{ item.name }} · {{ item.market }}</span>
            <b :class="{ low: item.risk === 'critical' }">{{ item.cover.toFixed(1) }} 天</b>
          </div>
        </div>
        <div v-else class="tide-empty">暂无库存数据</div>
        <div class="stock-note">
          缺货高风险 {{ vm.inventorySummary.critical }} SKU · 积压 {{ vm.inventorySummary.overstock }} SKU ·
          超 SLA 未发货 {{ vm.inventorySummary.overdueUnshipped }} 单
        </div>
        <router-link class="card-link" to="/manager/fulfillment">查看履约与库存 →</router-link>
      </section>

      <section class="tile small ai-card">
        <div>
          <div class="g-label">ASK THE AGENT <span>直接问</span></div>
          <h3>想知道为什么？<br />直接问一句就好。</h3>
          <p>「{{ vm.aiQuestion }}」——语义统计会给出本店范围、样本量与口径，不拿本店数字冒充大盘。</p>
        </div>
        <button class="ai-prompt" type="button" @click="ask">
          <span>{{ vm.aiQuestion }}</span><i>↵</i>
        </button>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import HomeRing from './HomeRing.vue'
import { lineGeometry } from '@/utils/homeChart'

const props = defineProps({ vm: { type: Object, required: true } })
const router = useRouter()
const FILL_TONES = ['coral', 'mint', 'sun', 'mint']
const hour = new Date().getHours()
const greeting = hour < 12 ? '早上好' : hour < 18 ? '下午好' : '晚上好'
const wave = computed(() => {
  const geo = lineGeometry(props.vm.trend.map(point => point.gmv), { width: 700, height: 190, padX: 10, padTop: 16, padBottom: 36, zeroBase: true })
  return { ...geo, last: geo.points[geo.points.length - 1] }
})
const fmtMoney = value => Number(value || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const dateLabel = index => (props.vm.trend[index]?.date || '').slice(5)
const topicWidth = topic => `${Math.max(8, Math.round((topic.count / props.vm.maxTopicCount) * 100))}%`
function ask() {
  router.push({ path: '/manager/chat', query: { ask: props.vm.aiQuestion } })
}
</script>

<style scoped>
.tide { display: flex; flex-direction: column; gap: 16px; padding-bottom: 12px; }

.tide-hello { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 16px 24px; padding: 18px 6px 10px; }
.tide-hello__main { min-width: 0; max-width: 940px; }
.tide-kicker { display: inline-flex; align-items: center; gap: 8px; margin-bottom: 10px; font-size: 11.5px; font-weight: 600; letter-spacing: 0.08em; color: var(--app-text-secondary); }
.tide-kicker::before { content: ''; width: 7px; height: 7px; border-radius: 50%; background: var(--app-coral, var(--app-accent)); }
.tide-hello h1 { margin: 0; font-family: var(--font-display); font-size: clamp(28px, 3.4vw, 44px); font-weight: 600; line-height: 1.15; letter-spacing: -0.03em; color: var(--app-text); }
.tide-hello h1 em { font-style: normal; color: var(--app-accent); }
.tide-hello p { margin: 9px 0 0; font-size: 13px; line-height: 1.7; color: var(--app-text-secondary); }
.tide-hello__side { display: flex; flex-wrap: wrap; gap: 10px; }
.tide-pill { display: inline-flex; align-items: center; gap: 8px; padding: 9px 14px; border: 1px solid var(--app-card-border); border-radius: 999px; background: var(--app-card-bg); font-size: 11.5px; font-weight: 600; color: var(--app-text-secondary); box-shadow: 0 10px 26px -20px rgba(11, 59, 52, 0.5); -webkit-backdrop-filter: blur(16px); backdrop-filter: blur(16px); }
.tide-pill b { color: var(--app-text); font-weight: 700; }
.tide-live { width: 6px; height: 6px; border-radius: 50%; background: var(--app-mint, var(--app-good)); box-shadow: 0 0 0 4px color-mix(in srgb, var(--app-mint, var(--app-good)) 18%, transparent); }

.bento { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 16px; }
.tile { position: relative; min-width: 0; padding: 22px 22px 20px; background-color: var(--app-card-bg); background-image: var(--app-card-bg-image); border: 1px solid var(--app-card-border); border-radius: var(--app-card-radius); box-shadow: var(--app-card-shadow); -webkit-backdrop-filter: blur(var(--app-card-blur, 12px)) saturate(125%); backdrop-filter: blur(var(--app-card-blur, 12px)) saturate(125%); overflow: hidden; }
.tile > * { position: relative; z-index: 1; }
.g-label { display: flex; align-items: center; justify-content: space-between; gap: 10px; font-size: 11.5px; font-weight: 700; letter-spacing: 0.06em; color: var(--app-text-secondary); }
.g-label span { font-weight: 600; letter-spacing: 0; opacity: 0.9; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.g-label b.accent { color: var(--app-danger-text); font-family: var(--font-num); font-size: 13px; }

.gm { grid-column: span 7; display: flex; flex-direction: column; padding: 24px 26px 18px; background-image: linear-gradient(160deg, color-mix(in srgb, var(--app-card-bg) 82%, #fff), color-mix(in srgb, var(--app-card-bg) 62%, transparent)); }
.gm::after { content: ''; position: absolute; right: -70px; top: -90px; width: 280px; height: 280px; border-radius: 50%; z-index: 0; pointer-events: none; background: radial-gradient(circle at 35% 35%, color-mix(in srgb, var(--app-coral) 22%, var(--app-overlay-bg)), color-mix(in srgb, var(--app-coral) 64%, transparent) 48%, transparent 72%); filter: blur(10px); opacity: 0.74; }
.gm-val { display: flex; align-items: center; flex-wrap: wrap; gap: 12px; margin: 14px 0 8px; font-family: var(--font-display); font-weight: 600; font-size: clamp(46px, 5.6vw, 72px); letter-spacing: -0.045em; line-height: 1; color: var(--app-text); }
.delta-chip { display: inline-flex; align-items: center; padding: 5px 11px; border-radius: 999px; font-family: var(--font-sans); font-size: 11.5px; font-weight: 700; letter-spacing: 0; }
.delta-chip.is-down { background: color-mix(in srgb, var(--app-coral) 16%, transparent); color: var(--app-danger-text); }
.delta-chip.is-up { background: color-mix(in srgb, var(--app-good) 16%, transparent); color: var(--app-good-dark); }
.delta-chip.is-flat { background: var(--app-surface-soft); color: var(--app-text-secondary); }
.gm-meta { display: flex; flex-wrap: wrap; gap: 8px; }
.meta-chip { padding: 5px 11px; border: 1px solid var(--app-card-border); border-radius: 999px; background: var(--app-surface-soft); font-size: 11px; color: var(--app-text-secondary); }
.meta-chip b { margin-left: 4px; color: var(--app-text); font-weight: 700; }
.wave { display: block; flex: 1 1 160px; width: 100%; min-height: 170px; margin-top: 8px; }
.wave-axis { display: flex; justify-content: space-between; padding: 6px 2px 0; font-family: var(--font-sans); font-size: 10px; font-weight: 600; color: var(--app-text-secondary); }
.wave-grid line { stroke: var(--app-border); stroke-width: 1; }
.wave-line { fill: none; }
.wave-dot { fill: var(--app-ring-inner, #fff); stroke: var(--app-coral, var(--chart-primary)); }

.tide-side { grid-column: span 5; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
.gauge { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 9px; text-align: center; padding: 18px 14px; }
.gauge-name { font-size: 12px; font-weight: 700; color: var(--app-text); }
.gauge-sub { font-size: 10.5px; line-height: 1.5; color: var(--app-text-secondary); }
.alerts { grid-column: 1 / -1; padding: 18px 20px; }
.alert-row { display: grid; grid-template-columns: 8px minmax(0, 1fr) auto; gap: 10px; align-items: start; padding: 9px 0; border-bottom: 1px dashed var(--app-border); }
.a-dot { width: 8px; height: 8px; margin-top: 5px; border-radius: 50%; background: var(--app-coral, var(--app-danger)); box-shadow: 0 0 0 4px color-mix(in srgb, var(--app-coral, var(--app-danger)) 13%, transparent); }
.a-dot--warn { background: var(--app-sun, var(--app-warning)); box-shadow: 0 0 0 4px color-mix(in srgb, var(--app-sun, var(--app-warning)) 18%, transparent); }
.a-title { font-size: 12px; font-weight: 700; line-height: 1.45; color: var(--app-text); }
.a-sub { margin-top: 2px; font-size: 10.5px; line-height: 1.55; color: var(--app-text-secondary); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.a-tag { padding: 2px 7px; border: 1px solid var(--app-card-border); border-radius: 999px; background: var(--app-surface-soft); font-size: 10px; font-weight: 600; color: var(--app-text-secondary); white-space: nowrap; }
.alerts-more { display: inline-block; margin-top: 10px; font-size: 11.5px; font-weight: 600; color: var(--app-primary); }

.small { grid-column: span 4; display: flex; flex-direction: column; gap: 10px; min-height: 190px; }
.topic-list, .stock-list { display: flex; flex-direction: column; gap: 2px; }
.topic-row { display: grid; grid-template-columns: minmax(84px, 112px) minmax(0, 1fr) 30px; gap: 10px; align-items: center; padding: 9px 0; border-bottom: 1px dashed var(--app-border); }
.topic-name { overflow: hidden; font-size: 12px; font-weight: 600; color: var(--app-text); text-overflow: ellipsis; white-space: nowrap; }
.t-track { height: 9px; border-radius: 999px; background: var(--app-ring-track, var(--app-surface-soft)); overflow: hidden; }
.t-fill { display: block; height: 100%; border-radius: 999px; transition: width 0.4s var(--app-ease, ease); }
.t-fill.tf-coral { background: linear-gradient(90deg, color-mix(in srgb, var(--app-coral) 55%, #fff), var(--app-coral)); }
.t-fill.tf-mint { background: linear-gradient(90deg, color-mix(in srgb, var(--app-mint) 50%, #fff), var(--app-mint)); }
.t-fill.tf-sun { background: linear-gradient(90deg, color-mix(in srgb, var(--app-sun) 55%, #fff), var(--app-sun)); }
.t-val { text-align: right; font-family: var(--font-display); font-size: 12.5px; font-weight: 600; color: var(--app-text); }
.stock-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 9px 0; border-bottom: 1px dashed var(--app-border); font-size: 12px; color: var(--app-text); }
.stock-row span { overflow: hidden; color: var(--app-text-secondary); text-overflow: ellipsis; white-space: nowrap; }
.stock-row b { font-family: var(--font-display); font-weight: 600; white-space: nowrap; }
.stock-row b.low { color: var(--app-danger-text); }
.stock-note { font-size: 10.5px; line-height: 1.6; color: var(--app-text-secondary); }
.card-link { margin-top: auto; font-size: 11.5px; font-weight: 600; color: var(--app-primary); }
.tide-empty { padding: 14px 0; font-size: 12px; color: var(--app-text-secondary); }

.ai-card { display: flex; flex-direction: column; justify-content: space-between; gap: 14px; background-color: var(--app-ink); background-image: radial-gradient(220px 160px at 90% 0%, color-mix(in srgb, var(--app-coral) 42%, transparent), transparent 70%), linear-gradient(150deg, color-mix(in srgb, var(--app-ink) 94%, var(--app-overlay-bg)), color-mix(in srgb, var(--app-ink) 88%, var(--app-primary))); border-color: rgba(255, 255, 255, 0.2); color: #eafff8; }
.ai-card::after { display: none; }
.ai-card .g-label { color: rgba(234, 255, 248, 0.66); }
.ai-card h3 { margin: 8px 0; font-family: var(--font-display); font-size: 20px; font-weight: 500; line-height: 1.35; letter-spacing: -0.02em; color: #fff; }
.ai-card p { margin: 0; font-size: 11.5px; line-height: 1.7; color: rgba(234, 255, 248, 0.68); }
.ai-prompt { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 10px 12px; border: 1px solid rgba(255, 255, 255, 0.24); border-radius: 16px; background: rgba(255, 255, 255, 0.13); color: #fff; font-family: var(--font-sans); font-size: 11.5px; text-align: left; cursor: pointer; transition: background 0.16s ease; }
.ai-prompt:hover { background: rgba(255, 255, 255, 0.2); }
.ai-prompt span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ai-prompt i { display: grid; place-items: center; flex-shrink: 0; width: 26px; height: 26px; border-radius: 50%; background: var(--app-coral, var(--app-accent)); color: #fff; font-style: normal; font-size: 13px; }

@media (max-width: 1080px) {
  .gm, .tide-side { grid-column: span 12; }
  .small { grid-column: span 6; }
  .small.ai-card { grid-column: span 12; }
}
@media (max-width: 760px) {
  .bento { gap: 12px; }
  .small { grid-column: span 12; }
  .tile { padding: 16px; border-radius: 20px; }
  .tide-hello h1 { font-size: 25px; }
}
</style>
