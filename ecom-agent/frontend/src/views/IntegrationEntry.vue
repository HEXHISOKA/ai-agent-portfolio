<template>
  <div class="page-container ops-page">
    <div class="content-card ops-head">
      <div>
        <div class="ops-head__title">{{ cfg.title }}</div>
        <div class="ops-head__sub">{{ cfg.subtitle }}</div>
      </div>
      <div class="ops-head__actions">
        <span v-for="s in moduleStatuses" :key="s.key" class="ops-badge ops-badge--warning">{{ s.status_label }}</span>
      </div>
    </div>

    <el-alert
      v-if="missingNames.length"
      :title="`${missingNames.join('、')} 尚未接入`"
      type="warning"
      :closable="false"
      show-icon
      :description="`本页为前端入口与能力说明：真实数据接入前不展示伪造的外部指标，接入后在该入口直接呈现。`"
    />

    <div class="ops-grid-2">
      <div v-for="s in moduleStatuses" :key="s.key" class="content-card">
        <div class="ops-panel-title">
          <h3>{{ s.name }}</h3>
          <span class="ops-badge ops-badge--muted">{{ s.connected ? '已接入' : '未接入' }}</span>
        </div>
        <div class="ops-badge ops-badge--warning" style="margin-bottom: 8px">{{ s.status_label }}</div>
        <div class="ops-note">{{ s.detail }}</div>
      </div>
    </div>

    <div class="content-card">
      <div class="ops-panel-title">
        <h3>数据可视化看板</h3>
        <span class="ops-badge" :class="cfg.dataReady ? 'ops-badge--good' : 'ops-badge--warning'">
          {{ cfg.dataReady ? '当前站内真实数据' : 'API 未接入 · 仅展示规划维度，无数据' }}
        </span>
      </div>
      <div class="ops-grid-2">
        <div v-for="(ch, idx) in chartCards" :key="idx" class="plan-chart-card">
          <div class="plan-chart-card__head">
            <span class="plan-chart-card__title">{{ ch.title }}</span>
            <span class="ops-text-muted" style="font-size: 12px">{{ ch.subtitle }}</span>
          </div>
          <OpsChart :option="ch.option" height="250px" />
        </div>
      </div>
      <div class="ops-notice" style="margin-top: 10px">
        {{ cfg.dataReady ? '图表来自站内预警闭环的真实记录；飞书推送、报表分享等协同 API 仍未接入。' : '以上图表只展示接入后要看的业务维度与结构，未接入前不填充任何数值；接入真实 API 后在同一入口自动出数。' }}
      </div>
    </div>

    <div class="content-card">
      <div class="ops-panel-title"><h3>接入后将提供的能力</h3><span class="ops-text-muted" style="font-size: 12px">规划项 · 依赖上方 API 授权</span></div>
      <div class="cap-grid">
        <div v-for="cap in cfg.capabilities" :key="cap.title" class="cap-card">
          <div class="cap-card__title">{{ cap.title }}</div>
          <p>{{ cap.desc }}</p>
          <div class="cap-card__tags"><span v-for="t in cap.tags" :key="t" class="ops-badge ops-badge--muted">{{ t }}</span></div>
        </div>
      </div>
    </div>

    <div class="ops-grid-2">
      <div v-if="cfg.alignment?.length" class="content-card">
        <div class="ops-panel-title"><h3>口径与前置条件</h3></div>
        <ul class="ops-points"><li v-for="(a, i) in cfg.alignment" :key="i">{{ a }}</li></ul>
      </div>
      <div class="content-card">
        <div class="ops-panel-title"><h3>当前可行的替代路径</h3></div>
        <p class="ops-note" style="line-height: 1.8">{{ cfg.fallback }}</p>
        <div class="ops-toolbar" style="margin-top: 12px">
          <el-button v-if="cfg.link" type="primary" plain @click="router.push(cfg.link.path)">{{ cfg.link.label }}</el-button>
        </div>
      </div>
    </div>

    <div v-if="cfg.notes?.length" class="content-card">
      <div class="ops-panel-title"><h3>边界说明</h3></div>
      <ul class="ops-points"><li v-for="(n, i) in cfg.notes" :key="i">{{ n }}</li></ul>
    </div>
  </div>
</template>

<script setup>
import { themeColor } from '@/utils/chartTheme'
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getOpsIntegrations, getAlerts } from '@/api/ops'
import OpsChart from '@/components/OpsChart.vue'
import {
  TEXT_STYLE, axisCategory, axisValue, tooltip, emptyChartOption
} from '@/utils/chartTheme'

const route = useRoute(), router = useRouter()
const integrations = ref([])
const teamAlerts = ref([]), teamSummary = ref({})

const CONFIG = {
  content: {
    title: '内容与达人运营',
    subtitle: '短视频 播放→完播→点击→下单 漏斗、达人寄样→发布→GMV/佣金 ROI、直播场次表现；依赖 TikTok Shop Affiliate / Content 与 Ads API。',
    keys: ['tiktok_affiliate', 'tiktok_ads'],
    capabilities: [
      { title: '短视频带货漏斗', desc: '按视频统计播放、3 秒/完播、商品点击、下单与 GMV，识别高转化开头、脚本与素材类型。', tags: ['播放→完播→点击→下单', 'CTR / CVR', '开头与脚本标签'] },
      { title: '达人寄样与带货 ROI', desc: '寄样申请→发货→内容发布→成交→佣金结算全链路，按达人分层评估发布率与带货 ROI。', tags: ['寄样状态机', '发布率', 'GMV / 佣金 ROI'] },
      { title: '直播场次表现', desc: '场次 GMV、观看人数、平均停留、商品点击与成交转化，按主播和时段对比。', tags: ['场次 GMV', '停留时长', '成交转化率'] },
      { title: '素材复盘与脚本沉淀', desc: '沉淀高转化脚本、镜头与开头，反哺新视频脚本与合规文案生成。', tags: ['素材库', 'A/B 版本', '脚本复用'] },
    ],
    alignment: [
      '内容指标需按 video_id / live_id 关联商品与订单，才能计算真实成交归因与佣金 ROI。',
      'TikTok Shop Affiliate API 与 TikTok Ads / 直播数据属于不同权限域，需分别授权。',
      '归因窗口与平台口径需与广告/联盟后台保持一致，避免把自然流量记到达人头上。',
    ],
    fallback: '当前可先用「售后原因」「差评主题自动发现」定位问题商品与卖点风险，并生成 Listing/视频脚本建议；内容 API 接入后再把问题商品与达人/视频表现关联。',
    notes: ['不自动爬取 TikTok 页面，不自动私信达人或发布内容；仅在取得授权后读取数据。'],
    link: { label: '去看差评主题', path: '/manager/review-topics' },
  },
  market: {
    title: '市场对标（EchoTik / Kalodata）',
    subtitle: '选品机会、竞品价格与销量、类目热销榜、相似达人；先把类目映射、时间窗、币种和指标口径对齐，再谈「本店 vs 市场」。',
    keys: ['echotik', 'kalodata'],
    capabilities: [
      { title: '类目热销与选品机会', desc: '按市场/类目查看热销商品、价格带与增速，对照本店 SKU 找到缺口与机会。', tags: ['热销榜', '价格带', '类目机会'] },
      { title: '竞品价格 / 销量 / 评价', desc: '跟踪同类竞品价格、销量估算与评价痛点，用于定价与卖点差异化。', tags: ['竞品价格', '销量估算', '评价痛点'] },
      { title: '相似达人与内容参考', desc: '按类目、粉丝画像与带货表现寻找可合作达人及可借鉴的内容类型。', tags: ['达人画像', '带货视频', '类目达人榜'] },
      { title: '本店 vs 市场对齐看板', desc: '把本店 GMV、退款率、语义差评占比与市场参考指标并排展示，并强制标注来源与口径差异。', tags: ['来源分离', '口径说明', '时间窗对齐'] },
    ],
    alignment: [
      '类目映射：本店商品品类 ↔ TikTok 类目/叶子类目，映射表需人工确认后固化为版本。',
      '时间窗：统一自然日/周并分别标注数据延迟；本店拟真数据截至业务日 2026-12-16。',
      '币种：统一折算 USD 并记录汇率日期；本店 UK 店 GBP 按 1.27 折 USD。',
      '指标口径：本店语义占比是 LLM 按评价语义判定；若第三方只有关键词/评分聚合，只能标「近似口径」，不直接比较数值。',
    ],
    fallback: '当前本店已具备 GMV、退款率、差评主题与利润数据（可在「每日晨报」「售后原因」「差评主题」查看）；市场侧数据列在 EchoTik/Kalodata 接入前保持留白，不填充估算数。',
    notes: ['EchoTik 与 Kalodata 均为第三方估算数据，需标注来源性质；不可冒充平台官方口径，也不得在未接入时伪造市场数值。'],
    link: { label: '查看本店每日晨报', path: '/manager/briefing' },
  },
  multilingual: {
    title: '多语言与多市场',
    subtitle: '欧美/东南亚评价的多语言语义判定、翻译摘要与本地化文案/合规检查；当前拟真数据已包含英文评价，更多语种服务待接入。',
    keys: ['multilang', 'tiktok_shop'],
    capabilities: [
      { title: '多语言评价理解', desc: '英文、泰语、越南语、印尼语等评价的翻译、语义主题聚类与情感判断。', tags: ['多语言 embedding', '主题聚类', '情感/严重度'] },
      { title: '本地化文案与脚本', desc: '按目标市场生成符合当地表达习惯的标题、卖点与短视频脚本，不做机械直译。', tags: ['Listing 本地化', '脚本/口播', 'CTA'] },
      { title: '多市场合规词库', desc: '按市场维护违禁词、功效宣称与类目特殊要求，避免一套文案直接复用多国。', tags: ['市场词库', '宣称边界', '本地化审查'] },
      { title: '时区 / 币种 / 度量统一', desc: '统一折算 USD 与业务日口径，避免跨市场比较时口径漂移。', tags: ['USD 归一', '业务日', '市场标签'] },
    ],
    alignment: [
      '当前英文拟真评价可进入「差评主题」流程；泰语/越南语等多语言向量模型与词库未接入前不承诺效果。',
      '不同市场需分开统计样本量与分母，不默认合并后代表单一市场。',
    ],
    fallback: '可先查看当前英文拟真评价驱动的「差评主题自动发现」，验证跨语言语义流程后再扩展到其他语种。',
    notes: ['本地化文案输出需人工复核后再上架，不自动发布到 TikTok。'],
    link: { label: '查看差评主题', path: '/manager/review-topics' },
  },
  compliance: {
    title: '合规与风控',
    subtitle: '标题 / 视频脚本 / 口播中的违禁词、功效宣称、侵权与认证提醒，以及商品下架/处罚风险预警；仅给审核建议，高风险判定留人工。',
    keys: ['compliance'],
    capabilities: [
      { title: 'Listing 文本检查', desc: '标题、详情与属性中的违禁词、绝对化用语、功效宣称与误导描述检查。', tags: ['违禁词', '功效宣称', '绝对化用语'] },
      { title: '短视频脚本 / 口播检查', desc: '脚本与字幕中的风险宣称、对比评价与未经证实的效果描述提醒。', tags: ['脚本审查', '字幕', '口播话术'] },
      { title: '侵权与认证提醒', desc: '品牌/图片/素材侵权风险与类目资质、认证要求提醒。', tags: ['IP 风险', '类目资质', '认证要求'] },
      { title: '下架 / 处罚风险预警', desc: '结合违规记录与商品状态，提示可能的限流、下架或处罚风险。', tags: ['下架预警', '限流风险', '整改跟踪'] },
    ],
    alignment: [
      '合规规则按目标市场（US/UK/SEA）与类目版本化管理；模型输出只作初筛建议。',
      '高风险结论（侵权、医疗功效、认证缺失等）必须人工复核，不自动修改线上商品。',
    ],
    fallback: '当前可先在商品上架前做人工清单核对；规则库接入后再开放自动检查入口。',
    notes: ['不构成法律意见；不自动修改或发布平台商品内容。'],
  },
  team: {
    title: '团队协作与报表',
    subtitle: '角色权限（老板/运营/内容/客服）、预警审批与指派、飞书/IM 推送、报表导出分享、操作审计与数据血缘。',
    keys: ['feishu', 'report_share'],
    dataReady: true,
    capabilities: [
      { title: '角色与权限', desc: '老板看经营与利润、运营看预警与活动、品控看售后与差评、客服看售后进度；按角色控制数据可见范围。', tags: ['老板', '运营', '品控', '客服'] },
      { title: '审批与指派闭环', desc: '预警认领、指派、处理、解决与重开；高风险动作（调价、停广告、清仓）保留审批。', tags: ['责任人', '处理时限', '审批留痕'] },
      { title: '飞书 / IM 推送', desc: '把晨报、严重预警与待办推送到群或负责人；未授权时不发送真实消息。', tags: ['晨报推送', '预警推送', '待办提醒'] },
      { title: '报表导出 / 分享与审计', desc: '按周期导出经营报表、生成对外分享页，保留数据来源、生成时间与操作审计记录。', tags: ['导出', '分享链接', '数据血缘'] },
    ],
    alignment: [
      '当前站内已具备预警状态流转与操作时间线（可在「异常预警」体验）；飞书推送仅记录请求日志。',
      '上线飞书前需完成应用授权、群机器人配置与敏感数据最小化范围确认。',
    ],
    fallback: '当前可先在站内「异常预警」完成认领/指派/解决闭环，运行过程可在「运行历史」查看；待飞书授权后一键推送。',
    notes: ['飞书授权未接入，点击推送不会发送任何外部消息。'],
    link: { label: '去异常预警中心', path: '/manager/alerts' },
  },
}

const cfg = computed(() => CONFIG[route.meta.moduleKey] || CONFIG.content)
const moduleStatuses = computed(() => theirKeys().map(key =>
  integrations.value.find(i => i.key === key) || { key, name: key, status_label: 'API 尚未接入', detail: '', connected: false }
))
const missingNames = computed(() => moduleStatuses.value.filter(s => !s.connected).map(s => s.name))
function theirKeys() { return cfg.value.keys || [] }

// 未接入模块的规划维度：只展示维度标签与空坐标轴，不填充任何数值
const PLANS = {
  content: [
    { title: '短视频带货漏斗（规划）', subtitle: '播放 → 完播 → 商品点击 → 下单', categories: ['播放', '完播', '商品点击', '下单'] },
    { title: '达人寄样与达人带货（规划）', subtitle: '寄样申请 → 已发货 → 已发布 → 成交', categories: ['寄样申请', '已发货', '已发布', '成交'] }
  ],
  market: [
    { title: '本店 vs 市场对标（市场侧待接入）', subtitle: '价格带 · 销量 · 退款率 · 差评率', categories: ['价格带', '销量', '退款率', '差评率'] },
    { title: '类目热销价格带（规划）', subtitle: '按价格带看热销商品与增速', categories: ['<$10', '$10-20', '$20-30', '$30-50', '>$50'] }
  ],
  multilingual: [
    { title: '多语言评价覆盖（规划）', subtitle: '各语种评价量、语义主题命中与负评率', categories: ['英语', '泰语', '越南语', '印尼语', '马来语'] },
    { title: '跨市场经营对比（规划）', subtitle: 'US / UK / SEA 分市场并排对比，不合并分母', categories: ['US', 'UK', 'SEA'] }
  ],
  compliance: [
    { title: '合规风险维度（规则库接入后）', subtitle: 'Listing 文本与短视频脚本的风险命中分布', categories: ['违禁词', '功效宣称', '绝对化用语', '侵权素材', '类目资质'] },
    { title: '商品下架 / 处罚风险（规划）', subtitle: '按商品看风险等级与整改进度', categories: ['无风险', '待整改', '高风险', '已处理'] }
  ]
}

function plannedOption(categories) {
  return {
    textStyle: TEXT_STYLE,
    graphic: [{
      type: 'text', left: 'center', top: 'middle',
      style: { text: 'API 未接入 · 暂无真实数据', fill: themeColor('faint'), fontSize: 12, fontFamily: 'inherit' }
    }],
    grid: { left: 8, right: 12, top: 16, bottom: 4, containLabel: true },
    xAxis: axisCategory({ data: categories, axisLabel: { color: themeColor('faint'), fontSize: 11, interval: 0, rotate: categories.length > 4 ? 16 : 0 } }),
    yAxis: axisValue({ axisLabel: { show: false }, splitLine: { lineStyle: { type: 'dashed', color: themeColor('grid') } } }),
    series: [{ type: 'bar', data: categories.map(() => null), barMaxWidth: 26 }]
  }
}

const chartCards = computed(() => {
  if (cfg.value.dataReady) {
    const list = teamAlerts.value
    if (!list.length) {
      return [
        { title: '站内预警状态分布', subtitle: '来自异常预警闭环 · 真实数据', option: emptyChartOption('暂无站内预警数据') },
        { title: '站内预警类型分布', subtitle: '按严重级别堆叠 · 真实数据', option: emptyChartOption('暂无站内预警数据') }
      ]
    }
    const s = teamSummary.value || {}
    const statusRows = [
      { name: '待处理', value: s.open || 0, color: themeColor('danger') },
      { name: '已认领', value: s.acknowledged || 0, color: themeColor('warning') },
      { name: '处理中', value: s.in_progress || 0, color: themeColor('secondary') },
      { name: '已解决', value: s.resolved || 0, color: themeColor('good') }
    ].filter(r => r.value > 0)
    const statusOption = {
      textStyle: TEXT_STYLE,
      tooltip: tooltip({ trigger: 'item', formatter: p => `${p.name}：${p.value} 条（${p.percent}%）` }),
      legend: { type: 'scroll', orient: 'vertical', right: 0, top: 'center', itemWidth: 10, itemHeight: 8, textStyle: { fontSize: 11, color: themeColor('textSoft') } },
      series: [{
        type: 'pie', radius: ['46%', '70%'], center: ['32%', '52%'],
        itemStyle: { borderColor: themeColor('surface'), borderWidth: 2, borderRadius: 3 },
        label: { show: false },
        emphasis: { label: { show: true, formatter: '{b}\n{c} 条', fontSize: 11, color: themeColor('text') } },
        data: statusRows.map(r => ({ name: r.name, value: r.value, itemStyle: { color: r.color } }))
      }]
    }
    const map = new Map()
    for (const a of list) {
      const label = a.alert_type_label || a.alert_type || '其他'
      if (!map.has(label)) map.set(label, { label, critical: 0, warning: 0, info: 0 })
      const row = map.get(label)
      const key = ['critical', 'warning', 'info'].includes(a.severity) ? a.severity : 'info'
      row[key] += 1
    }
    const rows = [...map.values()].sort((a, b) => (a.critical + a.warning + a.info) - (b.critical + b.warning + b.info))
    const typeOption = {
      textStyle: TEXT_STYLE,
      legend: { top: 0, right: 0, itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11, color: themeColor('muted') } },
      tooltip: tooltip({
        formatter: params => {
          const r = rows[params[0].dataIndex]
          return `${r.label}<br/>严重 ${r.critical} 条 · 预警 ${r.warning} 条 · 提示 ${r.info} 条`
        }
      }),
      grid: { left: 8, right: 28, top: 32, bottom: 4, containLabel: true },
      xAxis: axisValue({ minInterval: 1 }),
      yAxis: axisCategory({ data: rows.map(r => r.label), axisLabel: { color: themeColor('textSoft'), fontSize: 11, width: 96, overflow: 'truncate' } }),
      series: [
        { name: '严重', type: 'bar', stack: 'sev', barMaxWidth: 16, itemStyle: { color: themeColor('danger') }, data: rows.map(r => r.critical) },
        { name: '预警', type: 'bar', stack: 'sev', barMaxWidth: 16, itemStyle: { color: themeColor('warning') }, data: rows.map(r => r.warning) },
        { name: '提示', type: 'bar', stack: 'sev', barMaxWidth: 16, itemStyle: { color: themeColor('faint'), borderRadius: [0, 3, 3, 0] }, data: rows.map(r => r.info) }
      ]
    }
    return [
      { title: '站内预警状态分布', subtitle: '来自异常预警闭环 · 真实数据', option: statusOption },
      { title: '站内预警类型分布', subtitle: '按严重级别堆叠 · 真实数据', option: typeOption }
    ]
  }
  const plans = PLANS[route.meta.moduleKey] || PLANS.content
  return plans.map(p => ({ title: p.title, subtitle: p.subtitle, option: plannedOption(p.categories) }))
})

async function loadIntegrations() {
  try {
    const res = await getOpsIntegrations()
    integrations.value = res.data?.items || []
  } catch { integrations.value = [] }
}
async function loadTeamAlerts() {
  if (!cfg.value.dataReady) return
  try {
    const res = await getAlerts({})
    teamAlerts.value = res.data?.list || []
    teamSummary.value = res.data?.summary || {}
  } catch {
    teamAlerts.value = []
    teamSummary.value = {}
  }
}
watch(() => route.meta.moduleKey, () => {
  if (cfg.value.dataReady) loadTeamAlerts()
})
onMounted(() => {
  loadIntegrations()
  loadTeamAlerts()
})
</script>

<style scoped>
.ops-note { font-size: 13px; line-height: 1.8; color: var(--app-text-secondary); }
.plan-chart-card { border: 1px dashed var(--app-border-strong); border-radius: 8px; padding: 10px 12px 4px; background: var(--app-surface-soft); min-width: 0; }
.plan-chart-card__head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 8px; margin-bottom: 4px; }
.plan-chart-card__title { font-size: 13px; font-weight: 600; color: var(--app-text); }
.cap-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.cap-card { border: 1px solid var(--app-border); border-radius: 8px; padding: 12px 14px; background: var(--app-surface-soft); }
.cap-card__title { font-size: 14px; font-weight: 600; color: var(--app-text); }
.cap-card p { margin: 6px 0 8px; font-size: 13px; line-height: 1.7; color: var(--app-text-secondary); }
.cap-card__tags { display: flex; flex-wrap: wrap; gap: 6px; }
@media (max-width: 900px) { .cap-grid { grid-template-columns: minmax(0, 1fr); } }
</style>
