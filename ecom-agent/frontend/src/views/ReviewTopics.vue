<template>
  <div class="page-container ops-page">
    <div class="content-card ops-head">
      <div>
        <div class="ops-head__title">差评主题自动发现</div>
        <div class="ops-head__sub">
          无需预设关键词：LLM 对 1–2 星差评自动语义聚类，并与前 {{ days }} 天对比识别新增/激增主题。业务日截至 {{ data?.anchor_date || '—' }}
        </div>
      </div>
      <div class="ops-head__actions">
        <el-select v-model="days" style="width: 120px" @change="load(false)">
          <el-option label="近 7 天" :value="7" />
          <el-option label="近 14 天" :value="14" />
          <el-option label="近 30 天" :value="30" />
        </el-select>
        <el-select v-model="shopId" clearable placeholder="全部店铺" style="width: 180px" @change="load(false)">
          <el-option v-for="s in shops" :key="s.id" :label="s.name" :value="s.id" />
        </el-select>
        <el-button :loading="loading" @click="load(true)">{{ loading ? '聚类中…' : '重新发现' }}</el-button>
      </div>
    </div>

    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />

    <div v-loading="loading" element-loading-text="正在让模型阅读负评并聚类主题…" class="ops-page">
      <template v-if="data">
        <div class="ops-kpi-grid">
          <div class="ops-kpi" :class="data.total_negative_current >= data.total_negative_previous * 1.5 ? 'ops-kpi--danger' : ''">
            <div class="ops-kpi__label">本期负评（1–2 星）</div>
            <div class="ops-kpi__value">{{ data.total_negative_current }}<small>条</small></div>
            <div class="ops-kpi__hint">上期 {{ data.total_negative_previous }} 条 · 占本期评价 {{ data.negative_rate_current_pct }}%（上期 {{ data.negative_rate_previous_pct }}%）</div>
          </div>
          <div class="ops-kpi"><div class="ops-kpi__label">识别主题</div><div class="ops-kpi__value">{{ data.topics.length }}<small>个</small></div><div class="ops-kpi__hint">{{ data.method_note }}</div></div>
          <div class="ops-kpi"><div class="ops-kpi__label">聚类方式</div><div class="ops-kpi__value" style="font-size: 18px">{{ data.generated_by === 'llm' ? 'LLM 语义聚类' : data.generated_by === 'fallback' ? '规则兜底（LLM 暂不可用）' : '无负评' }}</div><div class="ops-kpi__hint">生成于 {{ data.generated_at }} · 缓存 10 分钟</div></div>
        </div>

        <div v-if="data.generated_by !== 'llm'" class="el-alert el-alert--warning" style="padding: 8px 12px; font-size: 12px; color: var(--app-warning-text)">
          提示：当前展示为规则兜底结果，未使用 LLM 语义聚类；点击「重新发现」可重试。
        </div>

        <div v-if="data.topics.length" class="ops-grid-2">
          <div class="content-card">
            <div class="ops-panel-title"><h3>主题本期 vs 上期对比</h3><span class="ops-text-muted" style="font-size: 12px">负评条数 · 本期/上期各 {{ days }} 天</span></div>
            <OpsChart :option="compareOption" :height="compareHeight" />
          </div>
          <div class="content-card">
            <div class="ops-panel-title"><h3>本期负评主题占比</h3><span class="ops-text-muted" style="font-size: 12px">共 {{ data.total_negative_current }} 条 1–2 星负评</span></div>
            <OpsChart :option="shareOption" height="300px" />
          </div>
        </div>

        <div v-if="data.topics.length" class="ops-list">
          <div v-for="(t, idx) in data.topics" :key="idx" class="content-card">
            <div class="topic-head">
              <div class="topic-head__left">
                <span class="ops-badge" :class="t.severity === 'critical' ? 'ops-badge--danger' : t.severity === 'warning' ? 'ops-badge--warning' : 'ops-badge--muted'">
                  {{ t.severity === 'critical' ? '激增' : t.severity === 'warning' ? '上升' : '常规' }}
                </span>
                <h3>{{ t.label }}</h3>
                <span v-if="t.is_new" class="ops-badge ops-badge--danger">本期新增</span>
              </div>
              <div class="topic-head__nums">
                <strong>{{ t.count }} 条</strong>
                <span class="ops-text-muted">上期 {{ t.previous_count }} 条</span>
                <span :class="changeClass(t)">{{ changeText(t) }}</span>
              </div>
            </div>
            <p class="topic-desc">{{ t.description }} <span class="ops-text-muted">· 占本期负评 {{ t.share_pct }}%</span></p>
            <div class="topic-tags">
              <span v-for="p in t.products" :key="p.product_name" class="ops-badge ops-badge--muted">{{ p.product_name }} × {{ p.count }}</span>
              <span v-for="k in t.keywords.slice(0, 5)" :key="k" class="ops-badge">#{{ k }}</span>
            </div>
            <div v-if="t.examples?.length" class="topic-examples">
              <div v-for="e in t.examples" :key="e.review_no" class="ops-quote">
                <div class="ops-list__head" style="margin-bottom: 4px">
                  <span class="ops-badge" :class="e.rating <= 2 ? 'ops-badge--danger' : 'ops-badge--muted'">{{ e.rating }} 星</span>
                  <span class="ops-text-muted" style="font-size: 12px">{{ e.product_name }} · {{ e.market }} · {{ e.created_date }} · {{ e.review_no }}</span>
                </div>
                {{ e.content }}
              </div>
            </div>
            <div v-if="t.suggested_action" class="topic-action">建议动作：{{ t.suggested_action }}</div>
          </div>
        </div>
        <div v-else class="content-card ops-empty">区间内没有 1–2 星负评</div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { themeColor } from '@/utils/chartTheme'
import { computed, onMounted, ref } from 'vue'
import { getReviewTopics, getOpsShops } from '@/api/ops'
import OpsChart from '@/components/OpsChart.vue'
import {
  CHART_COLORS, TEXT_STYLE, axisCategory, axisValue, tooltip, emptyChartOption
} from '@/utils/chartTheme'

const days = ref(7), shopId = ref(null), shops = ref([])
const data = ref(null), loading = ref(false), error = ref('')
const compareHeight = computed(() => Math.max(240, (data.value?.topics?.length || 0) * 46 + 48) + 'px')

const compareOption = computed(() => {
  const rows = (data.value?.topics || []).slice().sort((a, b) => (a.count - b.count) || (a.previous_count - b.previous_count))
  if (!rows.length) return emptyChartOption('暂无差评主题')
  return {
    textStyle: TEXT_STYLE,
    legend: { top: 0, right: 0, itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11, color: themeColor('muted') } },
    tooltip: tooltip({
      formatter: params => {
        const t = rows[params[0].dataIndex]
        return `${t.label}<br/>本期 ${t.count} 条 · 上期 ${t.previous_count} 条${t.is_new ? '（本期新增）' : ''}`
      }
    }),
    grid: { left: 8, right: 36, top: 32, bottom: 4, containLabel: true },
    xAxis: axisValue({ minInterval: 1 }),
    yAxis: axisCategory({ data: rows.map(t => t.label), axisLabel: { color: themeColor('textSoft'), fontSize: 11, width: 122, overflow: 'truncate' } }),
    series: [
      { name: '上期', type: 'bar', barMaxWidth: 12, itemStyle: { color: themeColor('neutral'), borderRadius: [0, 3, 3, 0] }, data: rows.map(t => t.previous_count) },
      {
        name: '本期', type: 'bar', barMaxWidth: 12,
        data: rows.map(t => ({
          value: t.count,
          itemStyle: {
            color: t.severity === 'critical' ? themeColor('danger') : t.severity === 'warning' ? themeColor('warning') : themeColor('secondary'),
            borderRadius: [0, 3, 3, 0]
          }
        }))
      }
    ]
  }
})

const shareOption = computed(() => {
  const rows = (data.value?.topics || []).filter(t => t.count > 0).map(t => ({ name: t.label, value: t.count }))
  if (!rows.length) return emptyChartOption('本期暂无负评')
  return {
    color: CHART_COLORS,
    textStyle: TEXT_STYLE,
    tooltip: tooltip({ trigger: 'item', formatter: p => `${p.name}<br/>${p.value} 条（占本期负评 ${p.percent}%）` }),
    legend: { type: 'scroll', orient: 'vertical', right: 0, top: 'center', itemWidth: 10, itemHeight: 8, textStyle: { fontSize: 11, color: themeColor('textSoft') } },
    series: [{
      type: 'pie', radius: ['44%', '70%'], center: ['32%', '52%'], avoidLabelOverlap: true,
      itemStyle: { borderColor: themeColor('surface'), borderWidth: 2, borderRadius: 3 },
      label: { show: false },
      emphasis: { label: { show: true, formatter: '{b}\n{d}%', fontSize: 11, color: themeColor('text') } },
      data: rows
    }]
  }
})

function changeText(t) {
  if (t.is_new) return '新增'
  if (t.change_pct === null || t.change_pct === undefined) return '—'
  return `${t.change_pct > 0 ? '+' : ''}${t.change_pct}%`
}
function changeClass(t) {
  if (t.is_new || (t.change_pct ?? 0) > 0) return 'ops-text-danger'
  if ((t.change_pct ?? 0) < 0) return 'ops-text-good'
  return 'ops-text-muted'
}
async function load(refresh) {
  if (loading.value) return
  loading.value = true
  error.value = ''
  try {
    const params = { days: days.value, refresh: refresh ? true : undefined }
    if (shopId.value) params.shop_id = shopId.value
    const res = await getReviewTopics(params)
    if (res.code !== 200) throw new Error(res.message || '差评主题读取失败')
    data.value = res.data
  } catch (err) { error.value = err.message || '差评主题读取失败' }
  finally { loading.value = false }
}
onMounted(async () => {
  try { const res = await getOpsShops(); shops.value = res.data || [] } catch { /* ignore */ }
  load(false)
})
</script>

<style scoped>
.topic-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap; }
.topic-head__left { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.topic-head__left h3 { font-size: 15px; font-weight: 600; color: var(--app-text); margin: 0; }
.topic-head__nums { display: flex; align-items: baseline; gap: 10px; font-size: 12px; flex-wrap: wrap; }
.topic-head__nums strong { font-size: 18px; color: var(--app-text); }
.topic-desc { margin: 8px 0 0; font-size: 13px; color: var(--app-text-secondary); line-height: 1.7; }
.topic-tags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
.topic-examples { margin-top: 8px; display: flex; flex-direction: column; gap: 6px; }
.topic-action { margin-top: 10px; padding: 8px 10px; background: var(--app-primary-soft); border-radius: 6px; font-size: 13px; color: var(--app-primary); }
</style>
