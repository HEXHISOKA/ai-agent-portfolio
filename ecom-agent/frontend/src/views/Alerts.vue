<template>
  <div class="page-container ops-page">
    <div class="content-card ops-head">
      <div>
        <div class="ops-head__title">异常预警中心</div>
        <div class="ops-head__sub">
          规则由晨报按近 7 日 vs 前 7 日自动识别；支持认领、指派、处理中、解决与重开，全程保留时间线。
        </div>
      </div>
      <div class="ops-head__actions">
        <el-select v-model="filters.status" clearable placeholder="全部状态" style="width: 130px" @change="loadList">
          <el-option v-for="(v, k) in statusMap" :key="k" :label="v" :value="k" />
        </el-select>
        <el-select v-model="filters.severity" clearable placeholder="全部级别" style="width: 120px" @change="loadList">
          <el-option label="严重" value="critical" />
          <el-option label="预警" value="warning" />
          <el-option label="提示" value="info" />
        </el-select>
        <el-button :loading="loading" @click="loadList">刷新</el-button>
        <el-button type="primary" :loading="generating" @click="runRules">重新跑规则</el-button>
      </div>
    </div>

    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />

    <div class="ops-kpi-grid">
      <div class="ops-kpi ops-kpi--danger"><div class="ops-kpi__label">严重未解决</div><div class="ops-kpi__value">{{ summary.critical_open }}</div><div class="ops-kpi__hint">critical 且未标记解决</div></div>
      <div class="ops-kpi"><div class="ops-kpi__label">待处理</div><div class="ops-kpi__value">{{ (summary.open || 0) + (summary.acknowledged || 0) }}</div><div class="ops-kpi__hint">open / 已认领</div></div>
      <div class="ops-kpi"><div class="ops-kpi__label">处理中</div><div class="ops-kpi__value">{{ summary.in_progress }}</div><div class="ops-kpi__hint">已开始跟进</div></div>
      <div class="ops-kpi"><div class="ops-kpi__label">已解决</div><div class="ops-kpi__value">{{ summary.resolved }}</div><div class="ops-kpi__hint">共 {{ summary.total }} 条预警</div></div>
    </div>

    <div class="ops-grid-2">
      <div class="content-card">
        <div class="ops-panel-title"><h3>预警类型分布</h3><span class="ops-text-muted" style="font-size: 12px">当前筛选结果 · 按严重级别堆叠</span></div>
        <OpsChart :option="typeOption" height="280px" />
      </div>
      <div class="content-card">
        <div class="ops-panel-title"><h3>处理状态分布</h3><span class="ops-text-muted" style="font-size: 12px">共 {{ summary.total || 0 }} 条预警</span></div>
        <OpsChart :option="statusOption" height="280px" />
      </div>
    </div>

    <div class="content-card">
      <div class="ops-panel-title"><h3>按业务日新增预警</h3><span class="ops-text-muted" style="font-size: 12px">当前筛选结果 · 严重 / 预警 / 提示</span></div>
      <OpsChart :option="trendOption" height="240px" />
    </div>

    <div class="content-card">
      <el-table :data="alerts" v-loading="loading" style="width: 100%" empty-text="暂无符合条件的预警">
        <el-table-column label="级别" width="82">
          <template #default="{ row }">
            <span class="ops-badge" :class="row.severity === 'critical' ? 'ops-badge--danger' : 'ops-badge--warning'">{{ row.severity_label }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="92">
          <template #default="{ row }">
            <span class="ops-badge" :class="row.status === 'resolved' ? 'ops-badge--good' : row.status === 'open' ? 'ops-badge--danger' : 'ops-badge--info'">{{ row.status_label }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="alert_type_label" label="类型" width="118" />
        <el-table-column label="预警" min-width="280">
          <template #default="{ row }">
            <div style="font-weight: 500">{{ row.title }}</div>
            <div class="ops-text-muted" style="font-size: 12px; line-height: 1.6">{{ row.summary }}</div>
          </template>
        </el-table-column>
        <el-table-column label="范围" width="180">
          <template #default="{ row }">
            <span class="ops-text-muted">{{ row.shop_name }}<template v-if="row.product_name"> · {{ row.product_name }}</template></span>
          </template>
        </el-table-column>
        <el-table-column prop="assignee" label="负责人" width="120"><template #default="{ row }">{{ row.assignee || '—' }}</template></el-table-column>
        <el-table-column prop="alert_date" label="业务日" width="108" />
        <el-table-column label="操作" width="90" fixed="right">
          <template #default="{ row }"><el-button type="primary" link @click="openDetail(row.id)">处理</el-button></template>
        </el-table-column>
      </el-table>
    </div>

    <el-drawer v-model="drawerVisible" size="560px" :title="detail ? `预警处理 · ${detail.alert_no}` : '预警处理'">
      <div v-if="detail" v-loading="detailLoading" class="ops-page">
        <div class="ops-list__item">
          <div class="ops-list__head">
            <span class="ops-badge" :class="detail.severity === 'critical' ? 'ops-badge--danger' : 'ops-badge--warning'">{{ detail.severity_label }}</span>
            <span class="ops-badge ops-badge--muted">{{ detail.alert_type_label }}</span>
            <span class="ops-badge" :class="detail.status === 'resolved' ? 'ops-badge--good' : 'ops-badge--info'">{{ detail.status_label }}</span>
            <span class="ops-text-muted" style="font-size: 12px">{{ detail.alert_date }} · {{ detail.shop_name }}<template v-if="detail.product_name"> · {{ detail.product_name }}</template></span>
          </div>
          <div style="margin-top: 8px; font-weight: 600; font-size: 14px">{{ detail.title }}</div>
          <div class="ops-list__body">{{ detail.summary }}</div>
          <div v-if="detail.metric_value !== null" class="ops-text-muted" style="margin-top: 6px; font-size: 12px">
            指标值：{{ detail.metric_value }}{{ detail.unit || '' }}
            <template v-if="detail.baseline_value !== null"> · 对比基线：{{ detail.baseline_value }}{{ detail.unit || '' }}</template>
          </div>
        </div>

        <div v-if="detail.evidence" class="content-card" style="padding: 12px">
          <div class="ops-panel-title"><h3>证据与指标</h3></div>
          <pre class="ops-evidence">{{ JSON.stringify(detail.evidence, null, 2) }}</pre>
        </div>

        <div class="content-card" style="padding: 12px">
          <div class="ops-panel-title"><h3>处理记录</h3><span class="ops-text-muted" style="font-size: 12px">{{ detail.events?.length || 0 }} 条</span></div>
          <div v-if="detail.events?.length" class="ops-list">
            <div v-for="e in detail.events" :key="e.id" class="ops-list__item">
              <div class="ops-list__head">
                <span class="ops-badge ops-badge--info">{{ e.action_label }}</span>
                <strong style="font-size: 13px">{{ e.actor }}</strong>
                <span class="ops-text-muted" style="font-size: 12px; margin-left: auto">{{ e.created_at }}</span>
              </div>
              <div v-if="e.note" class="ops-list__body">{{ e.note }}</div>
            </div>
          </div>
          <div v-else class="ops-empty">暂无处理记录</div>
        </div>

        <div class="content-card" style="padding: 12px">
          <div class="ops-panel-title"><h3>推进处理</h3></div>
          <template v-if="detail.status !== 'resolved'">
            <div class="ops-toolbar" style="margin-bottom: 10px">
              <el-select v-model="assigneeTo" placeholder="指派负责人" style="width: 180px">
                <el-option v-for="p in assignees" :key="p" :label="p" :value="p" />
              </el-select>
              <el-button @click="act('assign')">指派</el-button>
              <el-button v-if="detail.status === 'open'" type="primary" plain @click="act('acknowledge')">认领</el-button>
              <el-button v-if="['open','acknowledged'].includes(detail.status)" type="primary" plain @click="act('start')">开始处理</el-button>
            </div>
            <el-input v-model="note" type="textarea" :rows="3" maxlength="500" show-word-limit placeholder="填写处理说明 / 结论（标记已解决时必填）" />
            <div style="margin-top: 10px; display: flex; gap: 10px; flex-wrap: wrap">
              <el-button type="primary" :loading="acting" @click="act('resolve')">标记已解决</el-button>
              <span class="ops-text-muted" style="font-size: 12px; line-height: 32px">解决后仍可重新打开并保留全部记录</span>
            </div>
          </template>
          <template v-else>
            <div class="ops-list__item" style="margin-bottom: 10px">
              <div class="ops-text-muted" style="font-size: 12px">处理结论（{{ detail.resolved_at }}）</div>
              <div class="ops-list__body">{{ detail.resolution_note || '—' }}</div>
            </div>
            <el-button :loading="acting" @click="act('reopen')">重新打开</el-button>
          </template>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { themeColor } from '@/utils/chartTheme'
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getAlerts, generateAlerts, getAlertDetail, transitionAlert } from '@/api/ops'
import OpsChart from '@/components/OpsChart.vue'
import { TEXT_STYLE, axisCategory, axisValue, tooltip, emptyChartOption } from '@/utils/chartTheme'

const route = useRoute()
const statusMap = { open: '待处理', acknowledged: '已认领', in_progress: '处理中', resolved: '已解决' }
const filters = reactive({ status: '', severity: '' })
const alerts = ref([]), summary = ref({}), loading = ref(false), generating = ref(false), error = ref('')
const drawerVisible = ref(false), detail = ref(null), detailLoading = ref(false), acting = ref(false)
const note = ref(''), assigneeTo = ref('')
const assignees = ['运营-小林', '品控-阿May', '供应链-老周', '客服-小夏']

const typeOption = computed(() => {
  const list = alerts.value || []
  if (!list.length) return emptyChartOption('暂无符合条件的预警')
  const map = new Map()
  for (const a of list) {
    const label = a.alert_type_label || a.alert_type || '其他'
    if (!map.has(label)) map.set(label, { label, critical: 0, warning: 0, info: 0 })
    const row = map.get(label)
    const key = ['critical', 'warning', 'info'].includes(a.severity) ? a.severity : 'info'
    row[key] += 1
  }
  // 横向堆叠条形图：数量少的排底部，保证最多的类型显示在最上方
  const rows = [...map.values()].sort((a, b) => (a.critical + a.warning + a.info) - (b.critical + b.warning + b.info))
  return {
    textStyle: TEXT_STYLE,
    legend: { top: 0, right: 0, itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11, color: themeColor('muted') } },
    tooltip: tooltip({
      formatter: params => {
        const r = rows[params[0].dataIndex]
        return `${r.label}<br/>严重 ${r.critical} 条 · 预警 ${r.warning} 条 · 提示 ${r.info} 条<br/>合计 ${r.critical + r.warning + r.info} 条`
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
})

const statusOption = computed(() => {
  const s = summary.value || {}
  const rows = [
    { name: '待处理', value: s.open || 0, color: themeColor('danger') },
    { name: '已认领', value: s.acknowledged || 0, color: themeColor('warning') },
    { name: '处理中', value: s.in_progress || 0, color: themeColor('secondary') },
    { name: '已解决', value: s.resolved || 0, color: themeColor('good') }
  ].filter(r => r.value > 0)
  if (!rows.length) return emptyChartOption('暂无预警数据')
  return {
    textStyle: TEXT_STYLE,
    tooltip: tooltip({ trigger: 'item', formatter: p => `${p.name}：${p.value} 条（${p.percent}%）` }),
    legend: { type: 'scroll', orient: 'vertical', right: 0, top: 'center', itemWidth: 10, itemHeight: 8, textStyle: { fontSize: 11, color: themeColor('textSoft') } },
    series: [{
      type: 'pie', radius: ['48%', '72%'], center: ['32%', '52%'],
      itemStyle: { borderColor: themeColor('surface'), borderWidth: 2, borderRadius: 3 },
      label: { show: false },
      emphasis: { label: { show: true, formatter: '{b}\n{c} 条 · {d}%', fontSize: 11, color: themeColor('text') } },
      data: rows.map(r => ({ name: r.name, value: r.value, itemStyle: { color: r.color } }))
    }]
  }
})

const trendOption = computed(() => {
  const list = alerts.value || []
  if (!list.length) return emptyChartOption('暂无预警数据')
  const dates = [...new Set(list.map(a => a.alert_date))].sort()
  const build = (sev) => dates.map(d => list.filter(a => a.alert_date === d && a.severity === sev).length)
  return {
    textStyle: TEXT_STYLE,
    legend: { top: 0, right: 0, itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11, color: themeColor('muted') } },
    tooltip: tooltip(),
    grid: { left: 8, right: 12, top: 32, bottom: 4, containLabel: true },
    xAxis: axisCategory({ data: dates.map(d => d.slice(5)) }),
    yAxis: axisValue({ minInterval: 1 }),
    series: [
      { name: '严重', type: 'bar', stack: 'date', barMaxWidth: 24, itemStyle: { color: themeColor('danger') }, data: build('critical') },
      { name: '预警', type: 'bar', stack: 'date', barMaxWidth: 24, itemStyle: { color: themeColor('warning') }, data: build('warning') },
      { name: '提示', type: 'bar', stack: 'date', barMaxWidth: 24, itemStyle: { color: themeColor('faint'), borderRadius: [3, 3, 0, 0] }, data: build('info') }
    ]
  }
})

async function loadList() {
  loading.value = true
  error.value = ''
  try {
    const params = {}
    if (filters.status) params.status = filters.status
    if (filters.severity) params.severity = filters.severity
    const res = await getAlerts(params)
    if (res.code !== 200) throw new Error(res.message || '预警读取失败')
    alerts.value = res.data.list || []
    summary.value = res.data.summary || {}
  } catch (err) {
    error.value = err.message || '预警读取失败'
  } finally {
    loading.value = false
  }
}
async function openDetail(id) {
  drawerVisible.value = true
  detailLoading.value = true
  note.value = ''
  try {
    const res = await getAlertDetail(id)
    if (res.code !== 200) throw new Error(res.message || '详情读取失败')
    detail.value = res.data
    assigneeTo.value = res.data.assignee || ''
    if (res.data.status === 'resolved') note.value = ''
  } catch (err) {
    ElMessage.error(err.message || '预警详情读取失败')
  } finally {
    detailLoading.value = false
  }
}
async function act(action) {
  if (!detail.value) return
  if (action === 'resolve' && !note.value.trim()) {
    ElMessage.warning('请先填写处理结论，再标记已解决')
    return
  }
  if (action === 'assign' && !assigneeTo.value) {
    ElMessage.warning('请选择指派负责人')
    return
  }
  acting.value = true
  try {
    const payload = { action }
    if (note.value.trim()) payload.note = note.value.trim()
    if (action === 'assign') payload.assignee = assigneeTo.value
    const res = await transitionAlert(detail.value.id, payload)
    if (res.code !== 200) throw new Error(res.message || '操作失败')
    detail.value = res.data
    if (action === 'resolve' || action === 'reopen') note.value = ''
    ElMessage.success('已更新预警状态')
    await loadList()
  } catch (err) {
    ElMessage.error(err.message || '操作失败')
  } finally {
    acting.value = false
  }
}
async function runRules() {
  generating.value = true
  try {
    const res = await generateAlerts({})
    if (res.code !== 200) throw new Error(res.message || '规则执行失败')
    ElMessage.success(res.data?.created ? `新生成 ${res.data.created} 条预警（同日同规则不重复）` : '当前规则下没有新的预警')
    await loadList()
  } catch (err) {
    ElMessage.error(err.message || '规则执行失败')
  } finally {
    generating.value = false
  }
}
onMounted(async () => {
  await loadList()
  const id = Number(route.query.alert_id)
  if (id) openDetail(id)
})
</script>

<style scoped>
.ops-evidence { margin: 0; max-height: 180px; overflow: auto; padding: 10px; border-radius: 6px; background: var(--app-surface-soft); border: 1px solid var(--app-border); font: 12px/1.6 Consolas, 'Microsoft YaHei', monospace; white-space: pre-wrap; word-break: break-all; color: var(--app-text); }
</style>
