<template>
  <div ref="el" class="ops-chart" :style="{ height }" />
</template>

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  option: { type: Object, required: true },
  height: { type: String, default: '260px' }
})
const el = ref(null)
let chart = null
let observer = null

function render() {
  if (!el.value || !props.option) return
  if (!chart) chart = echarts.init(el.value)
  // notMerge=true：切换时间窗/筛选时完整替换，避免旧 series 残留
  chart.setOption(props.option, true)
}

onMounted(() => {
  render()
  observer = new ResizeObserver(() => chart?.resize())
  observer.observe(el.value)
})
watch(() => props.option, () => nextTick(render), { deep: true })
onBeforeUnmount(() => {
  observer?.disconnect()
  chart?.dispose()
  chart = null
})
</script>

<style scoped>
.ops-chart { width: 100%; min-width: 0; }
</style>
