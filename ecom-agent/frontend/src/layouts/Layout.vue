<template>
  <el-container class="layout layout--admin" :class="{ 'layout--tide': isTideNav }">
    <!-- 04 潮汐玻璃：悬浮胶囊顶部导航（仅 tide 首页布局启用；其他布局保留左侧栏） -->
    <template v-if="isTideNav">
      <div class="tide-nav-wrap">
        <nav class="tide-nav" aria-label="主导航">
          <router-link class="tide-logo" to="/manager/home">tide<i aria-hidden="true"></i></router-link>
          <router-link
            v-for="item in tideMainLinks"
            :key="item.path"
            class="tide-link"
            :class="{ on: route.path === item.path }"
            :to="item.path"
          >
            {{ item.label }}<em v-if="item.badge && openAlerts" class="tide-link__badge">{{ openAlerts }}</em>
          </router-link>
          <span class="tide-sep" aria-hidden="true"></span>
          <el-dropdown trigger="click" placement="bottom" popper-class="tide-menu" @command="goPath">
            <button type="button" class="tide-link tide-link--menu" :class="{ on: tideGroupActive(tideAiLinks) }">
              AI 与数据<el-icon class="tide-caret"><ArrowDown /></el-icon>
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item v-for="item in tideAiLinks" :key="item.path" :command="item.path">{{ item.label }}</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
          <el-dropdown trigger="click" placement="bottom" popper-class="tide-menu" @command="goPath">
            <button type="button" class="tide-link tide-link--menu tide-link--hide" :class="{ on: tideGroupActive(tideSoonLinks) }">
              即将接入<el-icon class="tide-caret"><ArrowDown /></el-icon>
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item v-for="item in tideSoonLinks" :key="item.path" :command="item.path">{{ item.label }}</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
          <span class="tide-sep tide-sep--hide" aria-hidden="true"></span>
          <router-link class="tide-link tide-link--theme" :class="{ on: route.path === '/manager/theme' }" to="/manager/theme" title="主题与布局">主题与布局</router-link>
          <el-popover v-model:visible="alertVisible" placement="bottom-end" :width="340" trigger="click" popper-class="alert-popover" @show="loadRecent">
            <template #reference>
              <button class="tide-bell" :aria-label="unread === null ? '预警通知，未读数暂不可用' : `预警通知，${unread}条未读`">
                <el-badge :value="unread" :hidden="!unread" :max="99"><el-icon :size="17"><Bell /></el-icon></el-badge>
              </button>
            </template>
            <div class="alert-panel">
              <div class="alert-panel__head"><strong>预警通知</strong><span class="alert-panel__unread">{{ unread === null ? '未读数待获取' : `${unread}条未读` }}</span></div>
              <div v-if="summaryError" role="alert">{{ summaryError }} <el-button link @click="refreshUnread()">重试未读统计</el-button></div>
              <div v-if="recentError" role="alert">{{ recentError }} <el-button link @click="loadRecent">重试最近预警</el-button></div>
              <div v-else-if="recentLoading">正在读取预警…</div>
              <template v-else>
                <ul v-if="recentAlerts.length" class="alert-panel__list">
                  <li v-for="item in recentAlerts" :key="item.id">
                    <button class="alert-panel__item" :title="`${item.title}：${item.content}`" @click="goAlerts">
                      <el-tag size="small" effect="light" round :type="{ critical: 'danger', warning: 'warning' }[item.level] || 'info'">{{ { critical: '严重', warning: '提醒' }[item.level] || '未知等级' }}</el-tag>
                      <span class="alert-panel__content">{{ item.content }}</span>
                      <time class="alert-panel__time" :datetime="item.create_time || undefined" :title="item.create_time?.replace('T', ' ') || '—'">{{ shortTime(item.create_time) }}</time>
                    </button>
                  </li>
                </ul>
                <div v-else class="alert-panel__empty">暂无预警</div>
              </template>
              <div class="alert-panel__foot"><el-button class="alert-panel__all" link type="primary" @click="goAlerts">查看全部预警</el-button></div>
            </div>
          </el-popover>
          <el-dropdown trigger="click" placement="bottom-end" @command="handleCommand">
            <span class="topbar-dropdown-trigger">
              <el-avatar :size="34" class="tide-avatar" :src="userInfo?.avatar || undefined">{{ avatarLetter }}</el-avatar>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile"><el-icon><UserFilled /></el-icon>个人信息</el-dropdown-item>
                <el-dropdown-item command="password"><el-icon><Lock /></el-icon>修改密码</el-dropdown-item>
                <el-dropdown-item command="theme"><el-icon><Brush /></el-icon>主题外观</el-dropdown-item>
                <el-dropdown-item divided command="logout"><el-icon><SwitchButton /></el-icon>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </nav>
      </div>
      <main class="tide-main">
        <router-view :key="renderKey" />
      </main>
    </template>

    <template v-else>
    <el-aside width="252px" class="sidebar">
      <div class="brand">
        <div class="brand-icon">
          <el-icon :size="20"><DataAnalysis /></el-icon>
        </div>
        <div class="brand-text">
          <span>电商分析 Agent</span>
          <small>跨境店铺运营台</small>
        </div>
      </div>
      <el-menu
        :default-active="activeMenu"
        :default-openeds="openedGroups"
        router
        class="sidebar-menu"
        background-color="transparent"
      >
        <el-menu-item index="/manager/home">
          <el-icon><Odometer /></el-icon>
          <span>经营首页</span>
        </el-menu-item>
        <el-menu-item-group title="每日经营">
          <el-menu-item index="/manager/briefing">
            <el-icon><DataLine /></el-icon><span>每日晨报</span>
          </el-menu-item>
          <el-menu-item index="/manager/alerts">
            <el-icon><Warning /></el-icon>
            <span>异常预警</span>
            <span v-if="openAlerts" class="nav-count" :aria-label="`待处理预警 ${openAlerts} 条`">{{ openAlerts > 99 ? '99+' : openAlerts }}</span>
          </el-menu-item>
          <el-menu-item index="/manager/after-sales">
            <el-icon><Money /></el-icon><span>售后原因</span>
          </el-menu-item>
          <el-menu-item index="/manager/review-topics">
            <el-icon><ChatLineSquare /></el-icon><span>差评主题</span>
          </el-menu-item>
          <el-menu-item index="/manager/profit">
            <el-icon><TrendCharts /></el-icon><span>利润与定价</span>
          </el-menu-item>
          <el-menu-item index="/manager/fulfillment">
            <el-icon><Box /></el-icon><span>履约与库存</span>
          </el-menu-item>
        </el-menu-item-group>
        <el-sub-menu index="grp-ai">
          <template #title>
            <el-icon><Cpu /></el-icon>
            <span>AI 与数据</span>
          </template>
          <el-menu-item index="/manager/chat">
            <el-icon><ChatDotRound /></el-icon><span>数据分析对话</span>
          </el-menu-item>
          <el-menu-item index="/manager/history">
            <el-icon><Clock /></el-icon><span>运行历史</span>
          </el-menu-item>
          <el-menu-item index="/manager/reports">
            <el-icon><Document /></el-icon><span>诊断报告</span>
          </el-menu-item>
          <el-menu-item index="/manager/metrics">
            <el-icon><TrendCharts /></el-icon><span>观测看板</span>
          </el-menu-item>
          <el-menu-item index="/manager/product">
            <el-icon><Goods /></el-icon><span>商品数据</span>
          </el-menu-item>
          <el-menu-item index="/manager/order">
            <el-icon><List /></el-icon><span>订单数据</span>
          </el-menu-item>
          <el-menu-item index="/manager/review">
            <el-icon><ChatLineSquare /></el-icon><span>评价数据</span>
          </el-menu-item>
          <el-menu-item index="/manager/semantic">
            <el-icon><Search /></el-icon><span>语义检索</span>
          </el-menu-item>
          <el-menu-item v-if="userInfo?.role === 'admin'" index="/manager/user">
            <el-icon><User /></el-icon><span>用户管理</span>
          </el-menu-item>
        </el-sub-menu>
        <el-sub-menu index="grp-growth">
          <template #title>
            <el-icon><Promotion /></el-icon>
            <span>即将接入</span>
            <em class="nav-soon">API</em>
          </template>
          <el-menu-item index="/manager/growth/content">
            <el-icon><Promotion /></el-icon><span>内容与达人</span>
          </el-menu-item>
          <el-menu-item index="/manager/growth/market">
            <el-icon><Share /></el-icon><span>市场对标</span>
          </el-menu-item>
          <el-menu-item index="/manager/growth/multilingual">
            <el-icon><ChatDotRound /></el-icon><span>多语言与市场</span>
          </el-menu-item>
          <el-menu-item index="/manager/growth/compliance">
            <el-icon><Lock /></el-icon><span>合规风控</span>
          </el-menu-item>
          <el-menu-item index="/manager/growth/team">
            <el-icon><Tickets /></el-icon><span>团队与报表</span>
          </el-menu-item>
        </el-sub-menu>
      </el-menu>
      <div class="sidebar-foot">
        <router-link class="sidebar-foot__link" to="/manager/theme" aria-label="主题与布局">
          <el-icon><Brush /></el-icon><span>主题与布局</span>
        </router-link>
      </div>
    </el-aside>

    <el-container class="main-wrap">
      <el-header class="topbar" height="64px">
        <div class="topbar-left">
          <span class="topbar-title">{{ currentTitle }}</span>
          <span class="topbar-date">{{ todayLabel }}</span>
        </div>
        <div class="topbar-right">
          <el-popover v-model:visible="alertVisible" placement="bottom-end" :width="340" trigger="click" popper-class="alert-popover" @show="loadRecent">
            <template #reference>
              <button class="topbar-bell" :aria-label="unread === null ? '预警通知，未读数暂不可用' : `预警通知，${unread}条未读`">
                <el-badge :value="unread" :hidden="!unread" :max="99"><el-icon :size="20"><Bell /></el-icon></el-badge>
              </button>
            </template>
            <div class="alert-panel">
              <div class="alert-panel__head"><strong>预警通知</strong><span class="alert-panel__unread">{{ unread === null ? '未读数待获取' : `${unread}条未读` }}</span></div>
              <div v-if="summaryError" role="alert">{{ summaryError }} <el-button link @click="refreshUnread()">重试未读统计</el-button></div>
              <div v-if="recentError" role="alert">{{ recentError }} <el-button link @click="loadRecent">重试最近预警</el-button></div>
              <div v-else-if="recentLoading">正在读取预警…</div>
              <template v-else>
                <ul v-if="recentAlerts.length" class="alert-panel__list">
                  <li v-for="item in recentAlerts" :key="item.id">
                    <button class="alert-panel__item" :title="`${item.title}：${item.content}`" @click="goAlerts">
                      <el-tag size="small" effect="light" round :type="{ critical: 'danger', warning: 'warning' }[item.level] || 'info'">{{ { critical: '严重', warning: '提醒' }[item.level] || '未知等级' }}</el-tag>
                      <span class="alert-panel__content">{{ item.content }}</span>
                      <time class="alert-panel__time" :datetime="item.create_time || undefined" :title="item.create_time?.replace('T', ' ') || '—'">{{ shortTime(item.create_time) }}</time>
                    </button>
                  </li>
                </ul>
                <div v-else class="alert-panel__empty">暂无预警</div>
              </template>
              <div class="alert-panel__foot"><el-button class="alert-panel__all" link type="primary" @click="goAlerts">查看全部预警</el-button></div>
            </div>
          </el-popover>
          <span class="topbar-user">{{ userInfo?.name || userInfo?.username }}</span>
          <el-dropdown trigger="click" placement="bottom-end" @command="handleCommand">
            <span class="topbar-dropdown-trigger">
              <el-avatar :size="36" class="topbar-avatar" :src="userInfo?.avatar || undefined">
                {{ avatarLetter }}
              </el-avatar>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">
                  <el-icon><UserFilled /></el-icon>
                  个人信息
                </el-dropdown-item>
                <el-dropdown-item command="password">
                  <el-icon><Lock /></el-icon>
                  修改密码
                </el-dropdown-item>
                <el-dropdown-item command="theme">
                  <el-icon><Brush /></el-icon>
                  主题外观
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">
                  <el-icon><SwitchButton /></el-icon>
                  退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      <el-main class="main-content">
        <router-view :key="renderKey" />
      </el-main>
    </el-container>
    </template>
  </el-container>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import {
  Menu as IconMenu,
  User,
  DataAnalysis,
  UserFilled,
  Lock,
  SwitchButton,
  Goods,
  ShoppingCart,
  ChatDotRound,
  ChatLineRound,
  Bell,
  Clock,
  Document,
  TrendCharts,
  List,
  ChatLineSquare,
  Search,
  DataLine,
  Warning,
  Money,
  Box,
  Promotion,
  Share,
  Tickets,
  Brush,
  Odometer,
  Cpu,
  ArrowDown
} from '@element-plus/icons-vue'
import router from '@/router'
import { logout } from '@/utils/auth'
import { useUser } from '@/utils/user'
import { useTheme } from '@/composables/useTheme'
import { useHomeLayout } from '@/composables/useHomeLayout'
import request from '@/utils/request'
import { getToken } from '@/utils/auth'
import { useAlertUnread } from '@/composables/useAlertUnread'

const route = useRoute()
// 顶栏日期作为工作台上下文提示，按用户本地时区显示
const todayLabel = new Date().toLocaleDateString('zh-CN', { month: 'long', day: 'numeric', weekday: 'short' })
const { userInfo } = useUser()
const { theme } = useTheme()
// 04 潮汐玻璃首页布局启用顶部悬浮胶囊导航；其余首页布局保留左侧栏
const { layout: homeLayout } = useHomeLayout()
const isTideNav = computed(() => homeLayout.value === 'tide')
const tideMainLinks = [
  { label: '首页', path: '/manager/home' },
  { label: '晨报', path: '/manager/briefing' },
  { label: '预警', path: '/manager/alerts', badge: true },
  { label: '售后', path: '/manager/after-sales' },
  { label: '差评', path: '/manager/review-topics' },
  { label: '利润', path: '/manager/profit' },
  { label: '库存', path: '/manager/fulfillment' }
]
const tideAiLinks = computed(() => [
  { label: '数据分析对话', path: '/manager/chat' },
  { label: '运行历史', path: '/manager/history' },
  { label: '诊断报告', path: '/manager/reports' },
  { label: '观测看板', path: '/manager/metrics' },
  { label: '商品数据', path: '/manager/product' },
  { label: '订单数据', path: '/manager/order' },
  { label: '评价数据', path: '/manager/review' },
  { label: '语义检索', path: '/manager/semantic' },
  ...(userInfo.value?.role === 'admin' ? [{ label: '用户管理', path: '/manager/user' }] : [])
])
const tideSoonLinks = [
  { label: '内容与达人', path: '/manager/growth/content' },
  { label: '市场对标', path: '/manager/growth/market' },
  { label: '多语言与市场', path: '/manager/growth/multilingual' },
  { label: '合规风控', path: '/manager/growth/compliance' },
  { label: '团队与报表', path: '/manager/growth/team' }
]
const goPath = path => router.push(path)
const tideGroupActive = links => links.some(item => route.path.startsWith(item.path))
const { unread, error: summaryError, refresh: refreshUnread, reset: resetUnread } = useAlertUnread()
const alertVisible = ref(false), recentAlerts = ref([]), recentLoading = ref(false), recentError = ref('')
let recentSequence = 0, disposed = false, pollTimer
async function loadRecent() {
  refreshUnread()
  const id = ++recentSequence, token = getToken()
  recentLoading.value = true
  recentError.value = ''
  const current = () => !disposed && id === recentSequence && token === getToken()
  try {
    const res = await request.get('/api/ecommerce/alerts', { params: { page: 1, page_size: 5 } })
    if (res.code !== 200) throw new Error(res.message || '最近预警读取失败')
    if (current()) recentAlerts.value = res.data.list
  } catch (err) {
    if (current()) recentError.value = err.message || '最近预警读取失败'
  } finally { if (current()) recentLoading.value = false }
}
function shortTime(value) {
  // 完整时间保留在提示中，紧凑行只显示月日和时分；不把本地时间转成UTC。
  return value ? String(value).replace('T', ' ').slice(5, 16) : '—'
}
function goAlerts() {
  alertVisible.value = false
  router.push({ path: '/manager/reports', query: { tab: 'alerts' } })
}
function refreshVisible() {
  // 隐藏页面暂停轮询；回到页面或打开浮层时再读取最新数据。
  if (document.visibilityState !== 'visible') return
  if (alertVisible.value) loadRecent()
  else refreshUnread()
}
const LAYOUT_LOCK_CLASS = 'admin-layout-lock'

const TITLE_MAP = {
  '/manager/briefing': '每日晨报',
  '/manager/alerts': '异常预警',
  '/manager/after-sales': '售后原因',
  '/manager/review-topics': '差评主题',
  '/manager/profit': '利润与定价',
  '/manager/fulfillment': '履约与库存',
  '/manager/growth/content': '内容与达人',
  '/manager/growth/market': '市场对标',
  '/manager/growth/multilingual': '多语言与市场',
  '/manager/growth/compliance': '合规风控',
  '/manager/growth/team': '团队与报表',
  '/manager/home': '经营首页',
  '/manager/semantic': '语义检索',
  '/manager/reports': '诊断报告',
  '/manager/history': '运行历史',
  '/manager/metrics': '观测看板',
  '/manager/user': '用户管理',
  '/manager/chat': '数据分析对话',
  '/manager/product': '商品数据',
  '/manager/order': '订单数据',
  '/manager/review': '评价数据',
  '/manager/theme': '主题外观',
  '/manager/profile': '个人信息',
  '/manager/password': '修改密码'
}

const activeMenu = computed(() => {
  if (route.path.startsWith('/manager/profile') || route.path.startsWith('/manager/password')) {
    return ''
  }
  return route.path
})

const currentTitle = computed(() => TITLE_MAP[route.path] || '电商分析 Agent')

// 新导航：只固定暴露每日经营 7 个入口，AI/数据与即将接入默认折叠；进入相关页面时才自动展开
const AI_PATHS = ['/manager/chat', '/manager/history', '/manager/reports', '/manager/metrics', '/manager/product', '/manager/order', '/manager/review', '/manager/semantic', '/manager/user']
const openedGroups = computed(() => {
  if (route.path.startsWith('/manager/growth')) return ['grp-growth']
  if (AI_PATHS.some(path => route.path.startsWith(path))) return ['grp-ai']
  return []
})
const openAlerts = ref(0)
let alertBadgeLoading = false
async function loadOpenAlerts() {
  if (alertBadgeLoading) return
  alertBadgeLoading = true
  try {
    const res = await request.get('/api/ops/briefing')
    if (res.code === 200) openAlerts.value = Number(res.data?.alert_summary?.open || 0)
  } catch {
    /* 徽标读取失败不影响导航本身 */
  } finally {
    alertBadgeLoading = false
  }
}
const renderKey = computed(() => `${route.path}::${theme.value}`)

const avatarLetter = computed(() => {
  const name = userInfo.value?.name || userInfo.value?.username || '?'
  return String(name).slice(0, 1).toUpperCase()
})

onMounted(() => {
  document.documentElement.classList.add(LAYOUT_LOCK_CLASS)
  refreshVisible()
  loadOpenAlerts()
  pollTimer = setInterval(() => { refreshVisible(); loadOpenAlerts() }, 60000)
  document.addEventListener('visibilitychange', refreshVisible)
})
watch(() => route.path, () => { loadOpenAlerts() })

onUnmounted(() => {
  disposed = true
  recentSequence++
  clearInterval(pollTimer)
  document.removeEventListener('visibilitychange', refreshVisible)
  resetUnread()
  document.documentElement.classList.remove(LAYOUT_LOCK_CLASS)
})

const handleCommand = (command) => {
  if (command === 'profile') {
    router.push('/manager/profile')
  } else if (command === 'password') {
    router.push('/manager/password')
  } else if (command === 'theme') {
    router.push('/manager/theme')
  } else if (command === 'logout') {
    resetUnread()
    alertVisible.value = false
    logout()
    router.push('/login')
  }
}
</script>

<style>
.alert-popover.el-popover { max-width: calc(100vw - 24px); box-sizing: border-box; }
/* 潮汐玻璃下拉菜单：白玻璃底 + 深墨字 */
.tide-menu.el-popper {
  border: 1px solid var(--app-card-border);
  border-radius: 16px;
  background: color-mix(in srgb, var(--app-overlay-bg) 88%, transparent);
  box-shadow: 0 22px 50px -26px rgba(11, 59, 52, 0.5);
  -webkit-backdrop-filter: blur(18px);
  backdrop-filter: blur(18px);
}
.tide-menu .el-dropdown-menu { background: transparent; padding: 6px; }
.tide-menu .el-dropdown-menu__item {
  border-radius: 10px;
  font-family: var(--font-sans);
  font-size: 12.5px;
  font-weight: 500;
  color: var(--app-text-soft);
}
.tide-menu .el-dropdown-menu__item:not(.is-disabled):hover {
  background: color-mix(in srgb, var(--app-primary) 10%, transparent);
  color: var(--app-text);
}
</style>
<style scoped>
.topbar-bell { width: 40px; height: 40px; border: 1px solid transparent; border-radius: var(--app-control-radius); background: transparent; color: var(--app-text-secondary); cursor: pointer; display: grid; place-items: center; flex-shrink: 0; transition: background-color .16s ease, color .16s ease, border-color .16s ease; }
.topbar-bell:hover { color: var(--app-text); background: var(--app-surface-soft); border-color: var(--app-border); }
.topbar-bell:focus-visible { outline: 2px solid var(--app-primary); outline-offset: 2px; }
.alert-panel { font-size: 13px; max-height: calc(100dvh - 100px); overflow-y: auto; color: var(--app-text); }
.alert-panel__head { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding-bottom: 8px; border-bottom: 1px solid var(--app-border); color: var(--app-text); font-weight: 600; }
.alert-panel__unread { color: var(--app-accent); font-size: 12px; font-weight: 600; }
.alert-panel__list { margin: 0; padding: 0; list-style: none; max-height: 260px; overflow-y: auto; }
.alert-panel__item { display: flex; align-items: center; gap: 8px; min-height: 44px; width: 100%; padding: 8px 0; border: 0; border-bottom: 1px dashed var(--app-border); background: transparent; cursor: pointer; text-align: left; color: var(--app-text); }
.alert-panel__list li:last-child .alert-panel__item { border-bottom: none; }
.alert-panel__item:hover .alert-panel__content { color: var(--app-primary); }
.alert-panel__item:focus-visible { outline: 2px solid var(--app-primary); outline-offset: -2px; }
.alert-panel__item :deep(.el-tag) { flex-shrink: 0; }
.alert-panel__content { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 13px; }
.alert-panel__time { flex-shrink: 0; color: var(--app-text-secondary); font-size: 12px; white-space: nowrap; font-variant-numeric: tabular-nums; }
.alert-panel__empty { padding: 14px 0; text-align: center; color: var(--app-text-secondary); font-size: 12px; }
.alert-panel__foot { padding-top: 8px; border-top: 1px solid var(--app-border); text-align: right; }
.alert-panel__all { min-height: 44px; }

.layout {
  width: 100%;
  max-width: 100vw;
  height: 100vh;
  max-height: 100vh;
  overflow: hidden;
  background-color: var(--app-bg);
  background-image: var(--app-bg-image);
  background-size: var(--app-bg-size, auto);
  background-attachment: var(--app-bg-attachment, scroll);
}

/* ═══ 04 潮汐玻璃：顶部悬浮胶囊导航 ═══ */
.layout--tide {
  flex-direction: column;
  overflow-x: hidden;
  overflow-y: auto;
}
.tide-nav-wrap {
  position: sticky;
  top: 0;
  z-index: 40;
  display: flex;
  justify-content: center;
  flex-shrink: 0;
  padding: 18px 24px 10px;
  pointer-events: none;
}
.tide-nav {
  pointer-events: auto;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  max-width: 100%;
  padding: 7px 9px 7px 20px;
  border: 1px solid var(--app-card-border);
  border-radius: 999px;
  background: var(--app-card-bg);
  box-shadow: 0 20px 50px -28px rgba(11, 59, 52, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.7);
  -webkit-backdrop-filter: blur(22px) saturate(125%);
  backdrop-filter: blur(22px) saturate(125%);
  overflow-x: auto;
  scrollbar-width: none;
}
.tide-nav::-webkit-scrollbar { display: none; }
.tide-logo {
  display: inline-flex;
  align-items: baseline;
  gap: 2px;
  margin-right: 14px;
  font-family: var(--font-display);
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -0.04em;
  color: var(--app-text);
  white-space: nowrap;
}
.tide-logo i {
  display: inline-block;
  width: 8px;
  height: 8px;
  margin-left: 1px;
  border-radius: 50%;
  background: var(--app-coral, var(--app-accent));
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--app-coral, var(--app-accent)) 18%, transparent);
}
.tide-link {
  display: inline-flex;
  align-items: center;
  flex-shrink: 0;
  padding: 8px 12px;
  border: 0;
  border-radius: 999px;
  background: transparent;
  color: var(--app-text-secondary);
  font-family: var(--font-sans);
  font-size: 12.5px;
  font-weight: 600;
  line-height: 1.2;
  white-space: nowrap;
  text-decoration: none;
  cursor: pointer;
  transition: background 0.16s ease, color 0.16s ease;
}
.tide-link:hover { color: var(--app-text); background: color-mix(in srgb, var(--app-overlay-bg) 62%, transparent); }
.tide-link.on {
  color: var(--app-text);
  background: color-mix(in srgb, var(--app-overlay-bg) 90%, transparent);
  box-shadow: 0 4px 12px -6px rgba(11, 59, 52, 0.3);
}
.tide-link--menu { font: inherit; font-weight: 600; padding: 8px 10px 8px 12px; }
.tide-caret { margin-left: 2px; font-size: 11px; color: var(--app-text-faint); }
.tide-link__badge {
  display: inline-grid;
  place-items: center;
  min-width: 16px;
  height: 16px;
  margin-left: 4px;
  padding: 0 4px;
  border-radius: 999px;
  background: var(--app-coral, var(--app-danger));
  color: #fff;
  font-family: var(--font-num);
  font-size: 10px;
  font-style: normal;
  font-weight: 700;
  line-height: 1;
}
.tide-sep { width: 1px; height: 20px; margin: 0 4px; background: var(--app-border); flex-shrink: 0; }
.tide-link--theme { color: var(--app-text-secondary); font-size: 12px; }
.tide-bell {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  flex-shrink: 0;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: var(--app-text-secondary);
  cursor: pointer;
  transition: background 0.16s ease, color 0.16s ease;
}
.tide-bell:hover { color: var(--app-text); background: color-mix(in srgb, var(--app-overlay-bg) 62%, transparent); }
.tide-avatar {
  flex-shrink: 0;
  background: var(--app-ink);
  color: #e8fff9;
  font-family: var(--font-display);
  font-size: 12.5px;
  font-weight: 600;
  box-shadow: 0 0 0 3px rgba(255, 255, 255, 0.7);
}
.tide-main {
  flex: 1 1 auto;
  width: 100%;
  max-width: 1320px;
  min-width: 0;
  margin: 0 auto;
  padding: 8px 24px 44px;
}
.layout--tide :deep(.home-page) { height: auto; overflow: visible; padding: 0; gap: 10px; }
.layout--tide :deep(.home-tools) { min-height: 22px; }
.layout--tide :deep(.home-tools__theme) { display: none; }
/* 对话页以可视高度排布；顶部导航比侧栏模式多占约 38px，需同步收缩 */
.layout--tide :deep(.chat-page) { height: calc(100dvh - 130px); }
@media (max-width: 1120px) {
  .tide-link--hide, .tide-sep--hide, .tide-link--theme { display: none; }
}
@media (max-width: 760px) {
  .tide-nav-wrap { justify-content: flex-start; padding: 10px 12px 6px; }
  .tide-nav { padding: 6px 8px 6px 14px; gap: 2px; }
  .tide-logo { margin-right: 6px; font-size: 17px; }
  .tide-link { padding: 7px 9px; font-size: 11.5px; }
  .tide-main { padding: 6px 12px 30px; }
}
@media (max-width: 420px) {
  .tide-link--theme { display: none; }
}

.sidebar {
  position: relative;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background-color: var(--sidebar-bg);
  background-image: var(--sidebar-bg-image);
  background-size: var(--sidebar-bg-size, auto);
  border-right: 1px solid var(--sidebar-border);
  transition: background-color .25s var(--app-ease), border-color .25s var(--app-ease), border-radius .25s var(--app-ease);
}

.sidebar::after {
  content: '';
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  width: 1px;
  pointer-events: none;
  background: linear-gradient(180deg, var(--sidebar-item-active-bar), transparent 36%);
  opacity: 0.45;
}

.brand {
  height: 72px;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0 20px;
  border-bottom: 1px solid var(--sidebar-line);
  flex-shrink: 0;
}

.brand-icon {
  width: 38px;
  height: 38px;
  border-radius: var(--sidebar-mark-radius);
  background: var(--sidebar-mark-bg);
  color: var(--sidebar-mark-color);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: var(--sidebar-mark-shadow);
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.brand-text span {
  font-family: var(--sidebar-brand-font);
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 0.03em;
  color: var(--sidebar-brand-color);
  white-space: nowrap;
}

.brand-text small {
  margin-top: 2px;
  font-family: var(--font-sans);
  font-size: 10px;
  letter-spacing: 0.14em;
  color: var(--sidebar-brand-sub);
  white-space: nowrap;
}

.sidebar-menu {
  border-right: none;
  padding: 12px 10px 18px;
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  background: transparent !important;
  --el-menu-bg-color: transparent;
  --el-menu-text-color: var(--sidebar-item-color);
  --el-menu-active-color: var(--sidebar-item-active-color);
  --el-menu-hover-bg-color: var(--sidebar-item-hover-bg);
}

.sidebar-menu :deep(.el-menu-item-group__title) {
  padding: 15px 12px 6px !important;
  font-family: var(--font-sans);
  font-size: 10.5px;
  letter-spacing: 0.1em;
  color: var(--sidebar-group-color);
}

.sidebar-menu :deep(.el-menu-item-group:first-child .el-menu-item-group__title) {
  padding-top: 8px !important;
}

.sidebar-menu :deep(.el-menu-item) {
  height: 38px;
  line-height: 38px;
  margin-bottom: 2px;
  border-radius: var(--sidebar-item-radius);
  color: var(--sidebar-item-color);
  font-family: var(--font-sans);
  font-size: 13.5px;
  letter-spacing: 0.01em;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.sidebar-menu :deep(.el-menu-item .el-icon) {
  font-size: 17px;
  color: var(--sidebar-icon-color);
  transition: color 0.15s ease;
}

.sidebar-menu :deep(.el-menu-item:hover) {
  background: var(--sidebar-item-hover-bg) !important;
  color: var(--sidebar-item-hover-color) !important;
}

.sidebar-menu :deep(.el-menu-item:hover .el-icon) {
  color: var(--sidebar-icon-active-color);
}

.sidebar-menu :deep(.el-menu-item.is-active) {
  background: var(--sidebar-item-active-bg) !important;
  color: var(--sidebar-item-active-color) !important;
  font-weight: 600;
  box-shadow: inset 3px 0 0 var(--sidebar-item-active-bar);
}

.sidebar-menu :deep(.el-menu-item.is-active .el-icon) {
  color: var(--sidebar-icon-active-color);
}

.sidebar-foot {
  flex-shrink: 0;
  padding: 8px 10px 12px;
  border-top: 1px solid var(--sidebar-line);
}

.sidebar-foot__link {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 38px;
  padding: 0 12px;
  border-radius: var(--sidebar-item-radius);
  color: var(--sidebar-item-color);
  font-family: var(--font-sans);
  font-size: 13px;
  text-decoration: none;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.sidebar-foot__link .el-icon {
  font-size: 17px;
  color: var(--sidebar-icon-color);
}

.sidebar-foot__link:hover {
  background: var(--sidebar-item-hover-bg);
  color: var(--sidebar-item-hover-color);
}

.sidebar-foot__link.router-link-active {
  color: var(--sidebar-item-active-color);
  font-weight: 600;
}

.sidebar-foot__link.router-link-active .el-icon {
  color: var(--sidebar-icon-active-color);
}

.nav-count {
  margin-left: auto;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: 999px;
  background: var(--app-danger, var(--app-accent));
  color: #fff;
  font-family: var(--font-num);
  font-size: 10.5px;
  font-weight: 700;
  line-height: 18px;
  text-align: center;
  font-variant-numeric: tabular-nums;
}

.nav-soon {
  margin-left: auto;
  padding: 1px 5px;
  border: 1px solid var(--app-border);
  border-radius: 4px;
  font-style: normal;
  font-family: var(--font-num);
  font-size: 9px;
  letter-spacing: 0.04em;
  color: var(--sidebar-group-color);
}

.sidebar-menu :deep(.el-sub-menu__title) {
  height: 38px;
  line-height: 38px;
  margin-bottom: 2px;
  border-radius: var(--sidebar-item-radius);
  color: var(--sidebar-item-color);
  font-family: var(--font-sans);
  font-size: 13.5px;
  letter-spacing: 0.01em;
}

.sidebar-menu :deep(.el-sub-menu__title .el-icon) {
  font-size: 17px;
  color: var(--sidebar-icon-color);
}

.sidebar-menu :deep(.el-sub-menu__title:hover) {
  background: var(--sidebar-item-hover-bg) !important;
  color: var(--sidebar-item-hover-color) !important;
}

.sidebar-menu :deep(.el-sub-menu__title:hover .el-icon) {
  color: var(--sidebar-icon-active-color);
}

.sidebar-menu :deep(.el-sub-menu.is-active > .el-sub-menu__title) {
  color: var(--sidebar-item-active-color);
  font-weight: 600;
}

.sidebar-menu :deep(.el-sub-menu.is-active > .el-sub-menu__title .el-icon) {
  color: var(--sidebar-icon-active-color);
}

.sidebar-menu :deep(.el-sub-menu .el-menu) {
  background: transparent !important;
}

.sidebar-menu :deep(.el-sub-menu .el-menu-item) {
  padding-left: 38px !important;
  height: 34px;
  line-height: 34px;
  font-size: 13px;
}

.sidebar-menu :deep(.el-sub-menu__icon-arrow) {
  color: var(--sidebar-group-color);
}

.main-wrap {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.topbar {
  flex-shrink: 0;
  min-width: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 var(--app-space-page);
  background: var(--topbar-bg);
  backdrop-filter: blur(var(--topbar-blur));
  -webkit-backdrop-filter: blur(var(--topbar-blur));
  border-bottom: var(--topbar-border);
}

.topbar-left {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
  flex: 1;
  overflow: hidden;
}

.topbar-title {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 700;
  letter-spacing: -0.01em;
  color: var(--topbar-title-color);
  white-space: nowrap;
}

.topbar-title::before {
  content: '';
  width: 4px;
  height: 16px;
  border-radius: 1px;
  background: var(--topbar-accent);
  flex-shrink: 0;
}

.topbar-date {
  padding: 2px 8px;
  border: 1px solid var(--topbar-date-border);
  border-radius: var(--app-badge-radius);
  background: var(--topbar-date-bg);
  font-family: var(--font-num);
  font-size: 11.5px;
  color: var(--topbar-date-color);
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.topbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}

.topbar-dropdown-trigger {
  display: inline-flex;
  align-items: center;
  outline: none;
  cursor: pointer;
}

.topbar-user {
  font-size: 13px;
  color: var(--app-text-secondary);
}

.topbar-avatar {
  background: var(--avatar-bg);
  color: var(--avatar-color);
  font-weight: 700;
  font-family: var(--font-display);
  border: var(--avatar-border);
}

.main-content {
  flex: 1;
  min-width: 0;
  min-height: 0;
  --el-main-padding: 0;
  padding: var(--app-space-page);
  overflow: hidden;
}

/* 窄屏保留图标导航 */
@media (max-width: 900px) {
  .sidebar {
    width: 72px !important;
  }
  .brand {
    padding: 0;
    justify-content: center;
  }
  .brand-text {
    display: none;
  }
  .sidebar-menu {
    padding: 12px 8px;
  }
  .sidebar-menu :deep(.el-menu-item-group__title) {
    display: none;
  }
  .sidebar-menu :deep(.el-menu-item) {
    justify-content: center;
    padding: 0 !important;
  }
  .sidebar-menu :deep(.el-menu-item .el-icon) {
    margin-right: 0;
  }
  .sidebar-menu :deep(.el-menu-item > span) {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }
  .sidebar-menu :deep(.el-menu-item > .nav-count) {
    display: none;
  }
  .sidebar-menu :deep(.el-sub-menu) {
    display: none;
  }
  .sidebar-foot {
    padding: 8px 8px 12px;
  }
  .sidebar-foot__link {
    justify-content: center;
    padding: 0;
  }
  .sidebar-foot__link span {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }
  .topbar {
    padding: 0 16px;
  }
}
@media (max-width: 640px) {
  .topbar-date {
    display: none;
  }
}
@media (max-width: 500px) {
  .topbar-user {
    display: none;
  }
  .topbar-right {
    gap: 8px;
  }
}
</style>

<style>
html.admin-layout-lock,
html.admin-layout-lock body,
html.admin-layout-lock #app {
  width: 100%;
  height: 100%;
  overflow: hidden;
}

html.admin-layout-lock .layout--admin .main-content {
  overflow-x: hidden;
  overflow-y: auto;
}
</style>
