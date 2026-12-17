<template>
  <div class="bul">
    <header class="bul-mast">
      <div class="bul-mast__side">
        <strong>{{ vm.primaryShop }}</strong>
        <span>TikTok 店铺 · {{ vm.dataSource }}</span>
        <span>第 {{ vm.issueNo }} 期 · 经营总览</span>
      </div>
      <div class="bul-mast__title">
        <div class="cn">商户日报</div>
        <div class="en">The Merchant's Daily Ledger</div>
      </div>
      <div class="bul-mast__side right">
        <strong>{{ vm.reportDate }} · {{ vm.reportWeekday }}</strong>
        <span>业务日 {{ vm.reportDate }} · 金额 USD</span>
        <span>本店数据 · 非行业大盘</span>
      </div>
    </header>
    <div class="bul-double"></div>

    <nav class="bul-nav" aria-label="栏目导航">
      <router-link to="/manager/briefing" class="is-on">每日晨报</router-link>
      <router-link to="/manager/alerts">异常预警</router-link>
      <router-link to="/manager/after-sales">售后原因</router-link>
      <router-link to="/manager/review-topics">差评主题</router-link>
      <router-link to="/manager/profit">利润与定价</router-link>
      <router-link to="/manager/fulfillment">履约与库存</router-link>
      <span class="bul-nav__pending">内容与达人 / 市场对标 · API 待接入</span>
      <span class="bul-nav__spacer"></span>
      <router-link to="/manager/chat" class="bul-nav__ask">问 AI 编辑部 →</router-link>
    </nav>

    <div class="bul-front">
      <article class="bul-main">
        <div class="bul-kicker">头版 · 昨日经营 / FRONT PAGE</div>
        <h1 class="bul-headline">
          <template v-if="hasDelta">
            昨日 GMV {{ gmvVerb }} <em>{{ Math.abs(vm.gmv.deltaPct).toFixed(1) }}%</em>，
          </template>
          <template v-else>昨日 GMV {{ fmtMoney(vm.gmv.value) }} 美元，</template>
          <small>{{ vm.topics[0] ? `「${vm.topics[0].label}」等反馈仍在高位` : '售后与口碑变化值得关注' }}</small>
        </h1>
        <p class="bul-deck">
          {{ vm.reportDate }} 全店成交 <b>${{ fmtMoney(vm.gmv.value) }}</b>、订单 {{ vm.orders.value }} 单（AOV ${{ fmtMoney(vm.orders.aov) }}）。近 7 日退款率 <b>{{ vm.refund.value }}%</b>、1–2 星负评占比 <b>{{ vm.neg.value }}%</b>，异常预警尚有 <b>{{ vm.alertSummary.open }} 条</b>待处理，其中 {{ vm.alertSummary.critical }} 条为严重级别。
        </p>
        <div class="bul-byline">数据 / {{ vm.dataSource }}（拟真） · 单位 USD · 业务日 {{ vm.reportDate }}</div>

        <div class="bul-figures">
          <div class="bul-figure-item">
            <div class="bul-fig__label">昨日 GMV</div>
            <div class="bul-fig__val">${{ fmtMoney(vm.gmv.value) }}</div>
            <div class="bul-fig__note" :class="deltaTone">{{ vm.gmv.deltaText }}</div>
          </div>
          <div class="bul-figure-item">
            <div class="bul-fig__label">近 7 日退款率</div>
            <div class="bul-fig__val">{{ vm.refund.value }}%</div>
            <div class="bul-fig__note down">{{ vm.refund.hint }}</div>
          </div>
          <div class="bul-figure-item">
            <div class="bul-fig__label">近 7 日负评率</div>
            <div class="bul-fig__val">{{ vm.neg.value }}%</div>
            <div class="bul-fig__note down">{{ vm.neg.hint }}</div>
          </div>
          <div class="bul-figure-item">
            <div class="bul-fig__label">近 7 日净利</div>
            <div class="bul-fig__val">${{ fmtMoney(vm.profit.net_profit_usd) }}</div>
            <div class="bul-fig__note up">净利率 {{ vm.ringMargin.value }}%</div>
          </div>
        </div>

        <div class="bul-article">
          <div class="bul-copy">
            <p class="dropcap">{{ leadParagraph }}</p>
            <p v-if="secondParagraph" class="bul-copy__second">{{ secondParagraph }}</p>
            <blockquote class="bul-pull">
              「{{ vm.pullQuote }}」
              <span>—— AGENT 今日建议 / 行动优先级</span>
            </blockquote>
          </div>
          <figure class="bul-chart">
            <div class="bul-chart__head">
              <div class="bul-chart__title">近 14 天销售走势</div>
              <div class="bul-chart__unit">USD / ORDERS</div>
            </div>
            <svg viewBox="0 0 520 230" role="img" aria-label="近 14 天 GMV 与订单走势">
              <g class="bul-grid">
                <line v-for="y in [30, 71, 112, 153, 194]" :key="y" x1="14" :y1="y" x2="514" :y2="y" />
              </g>
              <g class="bul-axis">
                <text x="14" y="222">{{ dateLabel(0) }}</text>
                <text x="258" y="222" text-anchor="middle">{{ dateLabel(Math.floor((vm.trend.length - 1) / 2)) }}</text>
                <text x="514" y="222" text-anchor="end">{{ dateLabel(vm.trend.length - 1) }}</text>
              </g>
              <g class="bul-bars">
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
              <path v-if="ordersLine.line" :d="ordersLine.line" fill="none" class="bul-orders-line" stroke-width="1.6" />
              <g class="bul-orders-dots">
                <circle v-for="(point, index) in ordersLine.points" :key="index" :cx="point.x" :cy="point.y" r="2.1" />
              </g>
            </svg>
            <figcaption>柱为每日 GMV（强调色为最新业务日 {{ dateLabel(vm.trend.length - 1) }}），虚线折线为订单量；数据源本店业务库。</figcaption>
          </figure>
        </div>
      </article>

      <aside class="bul-side">
        <div class="bul-side__head">
          <h2>今日预警</h2>
          <span>OPEN / {{ vm.alertSummary.open }}</span>
        </div>
        <div class="bul-stamp">需优先处理 · {{ vm.alertSummary.critical }} 条<small>ACT NOW</small></div>
        <ol class="bul-briefs">
          <li v-for="(alert, index) in vm.alerts.slice(0, 4)" :key="alert.id" class="bul-brief">
            <span class="bul-no">{{ String(index + 1).padStart(2, '0') }}</span>
            <div>
              <h3>{{ alert.title }}</h3>
              <p>{{ alert.summary }}</p>
              <span class="bul-brieftag">{{ alert.severityLabel }} · {{ alert.productName || alert.shopName || '全店' }}</span>
            </div>
          </li>
        </ol>
        <div v-if="!vm.alerts.length" class="bul-empty">暂无待处理预警</div>
        <router-link to="/manager/alerts" class="bul-more">进入预警闭环 →</router-link>
      </aside>
    </div>

    <div class="bul-lower">
      <section class="bul-col">
        <div class="bul-sec-head"><h3>差评主题榜</h3><span>LLM CLUSTERING / 7D</span></div>
        <template v-if="vm.topics.length">
          <div v-for="topic in vm.topics.slice(0, 4)" :key="topic.label" class="bul-rank">
            <div class="bul-rank__name">{{ topic.label }}<small>占本期负评 {{ topic.share }}% · 上期 {{ topic.previous }} 条</small></div>
            <div class="bul-rank__bar"><i :style="{ width: topicWidth(topic) }"></i></div>
            <div class="bul-rank__val">{{ topic.count }}</div>
          </div>
        </template>
        <div v-else-if="vm.topicsLoading" class="bul-empty">正在聚类本期差评…</div>
        <div v-else class="bul-empty">暂无差评主题数据</div>
      </section>

      <section class="bul-col">
        <div class="bul-sec-head"><h3>利润摘要</h3><span>LAST 7 DAYS · USD</span></div>
        <table class="bul-ledger">
          <tbody>
            <tr><td>GMV</td><td>${{ fmtMoney(vm.profit.gmv_usd) }}</td></tr>
            <tr><td>退款损失</td><td class="minus">-${{ fmtMoney(vm.profit.refund_usd) }}</td></tr>
            <tr><td>货品 + 头程 + 包装</td><td>${{ fmtMoney(vm.profit.cogs_usd) }}</td></tr>
            <tr><td>履约配送</td><td>${{ fmtMoney(vm.profit.fulfillment_cost_usd) }}</td></tr>
            <tr><td>平台佣金 + 支付费</td><td>${{ fmtMoney(Number(vm.profit.platform_fee_usd || 0) + Number(vm.profit.payment_fee_usd || 0)) }}</td></tr>
            <tr><td>达人佣金 + 广告</td><td>${{ fmtMoney(Number(vm.profit.affiliate_fee_usd || 0) + Number(vm.profit.ad_spend_usd || 0)) }}</td></tr>
            <tr class="total"><td><strong>净利</strong></td><td><strong>${{ fmtMoney(vm.profit.net_profit_usd) }}</strong></td></tr>
          </tbody>
        </table>
      </section>

      <section class="bul-col">
        <div class="bul-sec-head"><h3>编辑部问答</h3><span>ASK THE AGENT</span></div>
        <div class="bul-ask">
          <div class="bul-ask__kicker">DIRECT QUESTION / 直接提问</div>
          <p>「{{ vm.aiQuestion }}」</p>
          <button class="bul-ask__btn" type="button" @click="ask"><span>去数据分析对话提问</span><b>ENTER ↵</b></button>
        </div>
        <p class="bul-note">回答只引用本店证据；涉及行业大盘或市场对比时会明确标注数据源未接入，不用本店数据冒充市场。</p>
      </section>
    </div>

    <div class="bul-foot">
      <span>拟真经营数据 · 业务日 {{ vm.reportDate }} · 金额 USD</span>
      <span>{{ vm.dataSource }} · 每日晨报 · 第 {{ vm.issueNo }} 期</span>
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
const hasDelta = computed(() => props.vm.gmv.deltaPct !== null && props.vm.gmv.deltaPct !== undefined)
const gmvVerb = computed(() => {
  const delta = Number(props.vm.gmv.deltaPct)
  return delta < 0 ? '回落' : delta > 0 ? '增长' : '持平'
})
const deltaTone = computed(() => {
  const delta = Number(props.vm.gmv.deltaPct)
  if (!Number.isFinite(delta) || delta === 0) return ''
  return delta < 0 ? 'down' : 'up'
})
const leadParagraph = computed(() => [props.vm.sections.sales?.[0], props.vm.sections.after_sales?.[0]].filter(Boolean).join(' '))
const secondParagraph = computed(() => [props.vm.sections.reviews?.[0], props.vm.sections.profit?.[0]].filter(Boolean).join(' '))
const bars = computed(() => barGeometry(props.vm.trend.map(point => point.gmv), { width: 500, height: 230, padBottom: 34, padTop: 16, gap: 0.42 }).bars.map(bar => ({ ...bar, x: bar.x + 14 })))
const ordersLine = computed(() => lineGeometry(props.vm.trend.map(point => point.orders), { width: 500, height: 230, padX: 14, padTop: 16, padBottom: 34, zeroBase: true }))
const dateLabel = index => (props.vm.trend[index]?.date || '').slice(5)
const topicWidth = topic => `${Math.max(6, Math.round((topic.count / props.vm.maxTopicCount) * 100))}%`
function ask() {
  router.push({ path: '/manager/chat', query: { ask: props.vm.aiQuestion } })
}
</script>

<style scoped>
.bul { padding: 4px 2px 12px; color: var(--app-text); }

.bul-mast { display: grid; grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr); align-items: center; gap: 18px; padding: 8px 2px 14px; }
.bul-mast__side { display: flex; flex-direction: column; gap: 3px; font-size: 11px; line-height: 1.5; color: var(--app-text-secondary); }
.bul-mast__side strong { font-size: 12.5px; font-weight: 700; color: var(--app-text); }
.bul-mast__side.right { text-align: right; align-items: flex-end; }
.bul-mast__title { text-align: center; }
.bul-mast__title .cn { font-family: var(--font-display); font-size: clamp(32px, 4vw, 48px); font-weight: 700; line-height: 1.05; letter-spacing: 0.06em; color: var(--app-text); }
.bul-mast__title .en { margin-top: 4px; font-family: var(--font-display); font-size: 12px; font-style: italic; letter-spacing: 0.04em; color: var(--app-text-secondary); }
.bul-double { height: 3px; border-top: 2px solid var(--app-border-strong); border-bottom: 1px solid var(--app-border-strong); margin-bottom: 10px; }

.bul-nav { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 16px; padding: 8px 2px; border-bottom: 1px solid var(--app-border-strong); font-size: 12.5px; }
.bul-nav a { padding: 3px 0; color: var(--app-text-secondary); border-bottom: 2px solid transparent; }
.bul-nav a:hover, .bul-nav a.is-on { color: var(--app-text); border-bottom-color: var(--app-accent); font-weight: 700; }
.bul-nav__pending {font-size: 11px; color: var(--app-text-faint, var(--app-text-secondary)); }
.bul-nav__spacer { flex: 1; }
.bul-nav__ask { color: var(--app-primary) !important; font-weight: 700; }

.bul-front { display: grid; grid-template-columns: minmax(0, 1.28fr) minmax(270px, 0.72fr); gap: 26px; padding: 22px 0 20px; border-bottom: 1px solid var(--app-border-strong); }
.bul-main { min-width: 0; }
.bul-kicker { font-size: 11px; font-weight: 700; letter-spacing: 0.12em; color: var(--app-primary); }
.bul-headline { margin: 10px 0 12px; font-family: var(--font-display); font-size: clamp(28px, 3.1vw, 42px); font-weight: 700; line-height: 1.18; letter-spacing: -0.01em; color: var(--app-text); }
.bul-headline em { font-style: normal; color: var(--app-accent); }
.bul-headline small { display: block; margin-top: 6px; font-size: 0.56em; font-weight: 600; line-height: 1.4; color: var(--app-text-soft, var(--app-text)); }
.bul-deck { margin: 0; font-size: 13.5px; line-height: 1.85; color: var(--app-text-soft, var(--app-text)); }
.bul-deck b { color: var(--app-text); }
.bul-byline { margin-top: 10px; padding-bottom: 12px; font-size: 11px; letter-spacing: 0.04em; color: var(--app-text-secondary); border-bottom: 1px solid var(--app-border); }

.bul-figures { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0; margin: 4px 0 16px; border-bottom: 1px solid var(--app-border); }
.bul-figure-item { padding: 12px 14px 12px 0; border-right: 1px dashed var(--app-border); }
.bul-figure-item + .bul-figure-item { padding-left: 14px; }
.bul-figure-item:last-child { border-right: 0; }
.bul-fig__label { font-size: 11px; letter-spacing: 0.06em; color: var(--app-text-secondary); }
.bul-fig__val { margin: 6px 0 3px; font-family: var(--font-num); font-size: clamp(20px, 2vw, 27px); font-weight: 700; line-height: 1.1; color: var(--app-text); }
.bul-fig__note { font-size: 10.5px; line-height: 1.5; color: var(--app-text-secondary); }
.bul-fig__note.down { color: var(--app-danger-text); }
.bul-fig__note.up { color: var(--app-good-dark); }

.bul-article { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.06fr); gap: 22px; }
.bul-copy p { margin: 0 0 10px; font-size: 12.5px; line-height: 1.9; color: var(--app-text-soft, var(--app-text)); }
.bul-copy .dropcap::first-letter { float: left; margin: 4px 7px 0 0; font-family: var(--font-display); font-size: 44px; font-weight: 700; line-height: 0.86; color: var(--app-accent); }
.bul-pull { margin: 14px 0 0; padding: 10px 0 0; border-top: 2px solid var(--app-text); font-family: var(--font-display); font-size: 15px; font-weight: 600; line-height: 1.55; color: var(--app-text); }
.bul-pull span { display: block; margin-top: 6px; font-family: var(--font-sans); font-size: 10.5px; font-weight: 400; letter-spacing: 0.04em; color: var(--app-text-secondary); }

.bul-chart { margin: 0; min-width: 0; }
.bul-chart__head { display: flex; justify-content: space-between; gap: 10px; padding-bottom: 6px; border-bottom: 1px solid var(--app-border-strong); }
.bul-chart__title { font-family: var(--font-display); font-size: 15px; font-weight: 700; color: var(--app-text); }
.bul-chart__unit { font-family: var(--font-num); font-size: 10px; color: var(--app-text-secondary); }
.bul-chart svg { display: block; width: 100%; height: auto; margin-top: 4px; }
.bul-grid line { stroke: var(--app-border); stroke-width: 1; }
.bul-grid line:last-child { stroke: var(--app-border-strong); }
.bul-axis text { fill: var(--app-text-secondary); font-family: var(--font-num); font-size: 9.5px; }
.bul-bars rect { fill: var(--app-text-soft, var(--app-text)); opacity: 0.78; }
.bul-bars rect.is-latest { fill: var(--app-accent); opacity: 1; }
.bul-orders-line { stroke: var(--app-good); stroke-dasharray: 4 3; }
.bul-orders-dots circle { fill: var(--app-card-bg); stroke: var(--app-good); stroke-width: 1.3; }
.bul-chart figcaption { margin-top: 4px; font-size: 10px; line-height: 1.6; color: var(--app-text-secondary); }

.bul-side { min-width: 0; padding-left: 22px; border-left: 1px solid var(--app-border); }
.bul-side__head { display: flex; align-items: baseline; justify-content: space-between; gap: 10px; padding-bottom: 8px; border-bottom: 1px solid var(--app-border-strong); }
.bul-side__head h2 { margin: 0; font-family: var(--font-display); font-size: 20px; font-weight: 700; color: var(--app-text); }
.bul-side__head span { font-family: var(--font-num); font-size: 11px; font-weight: 700; letter-spacing: 0.05em; color: var(--app-danger-text); }
.bul-stamp { display: inline-flex; flex-direction: column; align-items: center; margin: 14px 0 10px; padding: 7px 16px 6px; border: 2px solid var(--app-accent); border-radius: 4px; transform: rotate(-2deg); font-family: var(--font-display); font-size: 15px; font-weight: 700; letter-spacing: 0.08em; color: var(--app-accent); }
.bul-stamp small { margin-top: 1px; font-family: var(--font-num); font-size: 8.5px; letter-spacing: 0.2em; }
.bul-briefs { margin: 0; padding: 0; list-style: none; }
.bul-brief { display: grid; grid-template-columns: 28px minmax(0, 1fr); gap: 10px; padding: 11px 0; border-bottom: 1px dashed var(--app-border); }
.bul-no { font-family: var(--font-display); font-size: 19px; font-weight: 700; line-height: 1.1; color: var(--app-text-faint, var(--app-text-secondary)); }
.bul-brief h3 { margin: 0; font-size: 13px; font-weight: 700; line-height: 1.5; color: var(--app-text); }
.bul-brief p { margin: 4px 0 6px; font-size: 11.5px; line-height: 1.7; color: var(--app-text-secondary); }
.bul-brieftag { display: inline-block; padding: 2px 7px; border: 1px solid var(--app-border-strong); border-radius: 2px; font-size: 10px; font-weight: 600; color: var(--app-text-secondary); }
.bul-more { display: inline-block; margin-top: 12px; font-size: 12px; font-weight: 700; color: var(--app-primary); }

.bul-lower { display: grid; grid-template-columns: 1.12fr 0.94fr 0.94fr; gap: 26px; padding: 20px 0 16px; }
.bul-col { min-width: 0; }
.bul-sec-head { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; padding-bottom: 7px; margin-bottom: 10px; border-bottom: 1px solid var(--app-border-strong); }
.bul-sec-head h3 { margin: 0; font-family: var(--font-display); font-size: 16px; font-weight: 700; color: var(--app-text); }
.bul-sec-head span { font-family: var(--font-num); font-size: 9.5px; letter-spacing: 0.05em; color: var(--app-text-secondary); }
.bul-rank { display: grid; grid-template-columns: minmax(0, 1fr) minmax(70px, 0.8fr) 32px; align-items: center; gap: 10px; padding: 7px 0; border-bottom: 1px dashed var(--app-border); }
.bul-rank__name { overflow: hidden; font-size: 12px; font-weight: 600; color: var(--app-text); text-overflow: ellipsis; white-space: nowrap; }
.bul-rank__name small { display: block; margin-top: 2px; font-size: 10px; font-weight: 400; color: var(--app-text-secondary); }
.bul-rank__bar { height: 6px; background: var(--app-surface-soft); border-radius: 2px; overflow: hidden; }
.bul-rank__bar i { display: block; height: 100%; background: var(--app-accent); }
.bul-rank__val { font-family: var(--font-num); font-size: 13px; font-weight: 700; text-align: right; color: var(--app-text); }
.bul-ledger { width: 100%; border-collapse: collapse; font-size: 11.5px; }
.bul-ledger td { padding: 6px 0; border-bottom: 1px dashed var(--app-border); color: var(--app-text-soft, var(--app-text)); }
.bul-ledger td + td { text-align: right; font-family: var(--font-num); white-space: nowrap; }
.bul-ledger .minus { color: var(--app-danger-text); }
.bul-ledger tr.total td { padding-top: 9px; border-bottom: 0; border-top: 2px solid var(--app-border-strong); color: var(--app-text); }
.bul-ask { padding: 12px 14px; border: 1px solid var(--app-border-strong); background: var(--app-quote-bg, var(--app-card-bg)); }
.bul-ask__kicker { font-family: var(--font-num); font-size: 9.5px; letter-spacing: 0.08em; color: var(--app-text-secondary); }
.bul-ask p { margin: 8px 0 10px; font-family: var(--font-display); font-size: 17px; font-weight: 600; line-height: 1.4; color: var(--app-text); }
.bul-ask__btn { display: flex; align-items: center; justify-content: space-between; gap: 8px; width: 100%; padding: 7px 10px; border: 1px solid var(--app-border-strong); background: transparent; font-family: var(--font-sans); font-size: 11px; color: var(--app-text); cursor: pointer; }
.bul-ask__btn:hover { background: var(--app-primary); border-color: var(--app-primary); color: var(--app-primary-contrast); }
.bul-ask__btn b { font-family: var(--font-num); font-size: 10px; letter-spacing: 0.05em; }
.bul-note { margin: 10px 0 0; font-size: 11px; line-height: 1.75; color: var(--app-text-secondary); }
.bul-empty { padding: 14px 0; font-size: 11.5px; color: var(--app-text-secondary); }
.bul-foot { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; padding-top: 10px; border-top: 1px solid var(--app-border-strong); font-size: 10px; letter-spacing: 0.04em; color: var(--app-text-secondary); }

@media (max-width: 1080px) {
  .bul-front { grid-template-columns: minmax(0, 1fr); gap: 18px; }
  .bul-side { padding-left: 0; padding-top: 14px; border-left: 0; border-top: 1px solid var(--app-border-strong); }
  .bul-lower { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
  .bul-lower .bul-col:last-child { grid-column: 1 / -1; }
}
@media (max-width: 760px) {
  .bul-mast { grid-template-columns: minmax(0, 1fr); gap: 8px; text-align: center; }
  .bul-mast__side, .bul-mast__side.right { text-align: center; align-items: center; }
  .bul-figures { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .bul-figure-item:nth-child(2) { border-right: 0; }
  .bul-figure-item:nth-child(3) { padding-left: 0; }
  .bul-article { grid-template-columns: minmax(0, 1fr); }
  .bul-lower { grid-template-columns: minmax(0, 1fr); gap: 18px; }
  .bul-lower .bul-col:last-child { grid-column: auto; }
}
</style>
