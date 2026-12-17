import request from '@/utils/request'

export function getOpsIntegrations() {
  return request({ url: '/api/ops/integrations', method: 'get' })
}

export function getOpsShops() {
  return request({ url: '/api/ops/shops', method: 'get' })
}

export function getBriefing(params) {
  return request({ url: '/api/ops/briefing', method: 'get', params })
}

export function regenerateBriefing(params) {
  return request({ url: '/api/ops/briefing/generate', method: 'post', params })
}

export function getAlerts(params) {
  return request({ url: '/api/ops/alerts', method: 'get', params })
}

export function generateAlerts(params) {
  return request({ url: '/api/ops/alerts/generate', method: 'post', params })
}

export function getAlertDetail(id) {
  return request({ url: `/api/ops/alerts/${id}`, method: 'get' })
}

export function transitionAlert(id, data) {
  return request({ url: `/api/ops/alerts/${id}/transition`, method: 'post', data })
}

export function getAfterSales(params) {
  return request({ url: '/api/ops/after-sales', method: 'get', params })
}

export function getReviewTopics(params) {
  return request({ url: '/api/ops/review-topics', method: 'get', params, timeout: 120000 })
}

export function getProfit(params) {
  return request({ url: '/api/ops/profit', method: 'get', params })
}

export function checkPrice(data) {
  return request({ url: '/api/ops/profit/price-check', method: 'post', data })
}

export function getFulfillment(params) {
  return request({ url: '/api/ops/fulfillment', method: 'get', params })
}

export function pushFeishu(data) {
  return request({ url: '/api/ops/push/feishu', method: 'post', data })
}
