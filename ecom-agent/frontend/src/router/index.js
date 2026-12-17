import { getToken } from '@/utils/auth'
import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', redirect: '/manager/home' },
    {
      path: '/manager',
      name: 'Layout',
      component: () => import('@/layouts/Layout.vue'),
      children: [
        { path: 'briefing', name: 'Briefing', component: () => import('@/views/Briefing.vue') },
        { path: 'alerts', name: 'Alerts', component: () => import('@/views/Alerts.vue') },
        { path: 'after-sales', name: 'AfterSales', component: () => import('@/views/AfterSales.vue') },
        { path: 'review-topics', name: 'ReviewTopics', component: () => import('@/views/ReviewTopics.vue') },
        { path: 'profit', name: 'Profit', component: () => import('@/views/Profit.vue') },
        { path: 'fulfillment', name: 'Fulfillment', component: () => import('@/views/Fulfillment.vue') },
        { path: 'growth/content', name: 'GrowthContent', component: () => import('@/views/IntegrationEntry.vue'), meta: { moduleKey: 'content' } },
        { path: 'growth/market', name: 'GrowthMarket', component: () => import('@/views/IntegrationEntry.vue'), meta: { moduleKey: 'market' } },
        { path: 'growth/multilingual', name: 'GrowthMultilingual', component: () => import('@/views/IntegrationEntry.vue'), meta: { moduleKey: 'multilingual' } },
        { path: 'growth/compliance', name: 'GrowthCompliance', component: () => import('@/views/IntegrationEntry.vue'), meta: { moduleKey: 'compliance' } },
        { path: 'growth/team', name: 'GrowthTeam', component: () => import('@/views/IntegrationEntry.vue'), meta: { moduleKey: 'team' } },
        { path: 'home', name: 'Home', component: () => import('@/views/Home.vue') },
        { path: 'semantic', name: 'SemanticSearch', component: () => import('@/views/SemanticSearch.vue') },
        { path: 'history', name: 'History', component: () => import('@/views/History.vue') },
        { path: 'metrics', name: 'Metrics', component: () => import('@/views/Metrics.vue') },
        { path: 'reports', name: 'ReportList', component: () => import('@/views/ReportList.vue') },
        { path: 'theme', name: 'ThemeStudio', component: () => import('@/views/Theme.vue') },
        { path: 'profile', name: 'Profile', component: () => import('@/views/Profile.vue') },
        { path: 'password', name: 'Password', component: () => import('@/views/Password.vue') },
        { path: 'user', name: 'User', component: () => import('@/views/User.vue') },
        {
          path: 'product',
          name: 'ProductList',
          component: () => import('@/views/ProductList.vue')
        },
        {
          path: 'order',
          name: 'OrderList',
          component: () => import('@/views/OrderList.vue')
        },
        {
          path: 'review',
          name: 'ReviewList',
          component: () => import('@/views/ReviewList.vue')
        },
        {
          path: 'chat',
          name: 'Chat',
          component: () => import('@/views/Chat.vue')
        }
      ]
    },
    { path: '/login', name: 'Login', component: () => import('@/views/Login.vue') },
    { path: '/register', name: 'Register', component: () => import('@/views/Register.vue') }
  ]
})

// 路由守卫：验证token
router.beforeEach((to, from) => {
  const token = getToken()

  if (to.path === '/login' || to.path === '/register') {
    return true
  } else {
    return token ? true : '/login'
  }
})

export default router
