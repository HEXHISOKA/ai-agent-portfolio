<template>
  <div class="hring" :style="{ '--val': clamped, '--col': color, '--size': `${size}px` }" role="img" :aria-label="`${ariaLabel} ${value}${unit}`">
    <span class="hring__value">{{ display }}<small v-if="unit">{{ unit }}</small></span>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  value: { type: Number, default: 0 },
  pct: { type: Number, default: 0 },
  color: { type: String, default: 'var(--chart-primary)' },
  size: { type: Number, default: 108 },
  unit: { type: String, default: '%' },
  ariaLabel: { type: String, default: '指标' }
})

const clamped = computed(() => Math.max(0, Math.min(100, Number(props.pct) || 0)))
const display = computed(() => {
  const num = Number(props.value || 0)
  return Number.isInteger(num) ? num : num.toFixed(2).replace(/0$/, '')
})
</script>

<style scoped>
.hring {
  position: relative;
  width: var(--size);
  height: var(--size);
  border-radius: 50%;
  background: conic-gradient(var(--col) calc(var(--val) * 1%), var(--app-ring-track, var(--app-surface-soft)) 0);
  display: grid;
  place-items: center;
  flex-shrink: 0;
  box-shadow: inset 0 2px 8px rgba(0, 0, 0, 0.06);
}

.hring::after {
  content: '';
  position: absolute;
  inset: 11%;
  border-radius: 50%;
  background: var(--app-ring-inner, var(--app-card-bg));
  box-shadow: 0 4px 14px -8px rgba(11, 59, 52, 0.45);
}

.hring__value {
  position: relative;
  z-index: 1;
  font-family: var(--font-num);
  font-weight: 600;
  font-size: calc(var(--size) * 0.22);
  letter-spacing: -0.02em;
  line-height: 1;
  color: var(--app-text);
  white-space: nowrap;
}

.hring__value small {
  margin-left: 2px;
  font-family: var(--font-sans);
  font-size: 10px;
  font-weight: 500;
  color: var(--app-text-secondary);
}
</style>
