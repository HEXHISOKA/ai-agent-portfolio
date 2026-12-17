<template>
  <div class="home-page">
    <div class="home-tools">
      <span v-if="updatedAt" class="home-tools__updated">数据更新于 {{ updatedAt }}</span>
      <label class="home-tools__label" for="home-layout-select">首页布局</label>
      <el-select
        id="home-layout-select"
        :model-value="layout"
        size="small"
        class="home-tools__select"
        aria-label="切换首页布局"
        @update:model-value="chooseLayout"
      >
        <el-option v-for="item in layouts" :key="item.key" :label="item.name" :value="item.key" />
      </el-select>
      <el-button size="small" :icon="Refresh" :loading="loading" @click="reload">刷新</el-button>
      <el-button size="small" text class="home-tools__theme" @click="router.push('/manager/theme')">主题与布局</el-button>
    </div>

    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />

    <div v-if="!vm && loading" class="home-loading" v-loading="true"></div>
    <div v-else-if="!vm && !error" class="home-empty">
      <el-empty description="暂无经营数据" />
    </div>
    <component :is="layoutComponent" v-else-if="vm" :vm="vm" />
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { useHomeData } from '@/composables/useHomeData'
import { useHomeLayout } from '@/composables/useHomeLayout'
import HomeTide from '@/components/home/HomeTide.vue'
import HomeTelemetry from '@/components/home/HomeTelemetry.vue'
import HomeBulletin from '@/components/home/HomeBulletin.vue'
import HomeBrutal from '@/components/home/HomeBrutal.vue'
import HomeMaison from '@/components/home/HomeMaison.vue'

defineOptions({ name: 'Home' })
const router = useRouter()
const { layout, layouts, setLayout } = useHomeLayout()
const { vm, loading, error, updatedAt, load } = useHomeData()
const LAYOUT_COMPONENTS = {
  tide: HomeTide,
  telemetry: HomeTelemetry,
  bulletin: HomeBulletin,
  brutal: HomeBrutal,
  maison: HomeMaison
}
const layoutComponent = computed(() => LAYOUT_COMPONENTS[layout.value] || HomeTide)

function chooseLayout(key) {
  const next = setLayout(key)
  if (next !== key) return
  const item = layouts.find(entry => entry.key === key)
  ElMessage.success(`首页布局已切换为「${item?.name || key}」`)
}
async function reload() {
  await load({ refreshTopics: true })
  if (error.value) ElMessage.error(error.value)
}
onMounted(() => load())
</script>

<style scoped>
.home-page {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
  height: 100%;
  overflow-y: auto;
  padding: 2px 4px 8px 2px;
}

.home-tools {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  min-height: 28px;
}

.home-tools__updated {
  margin-right: auto;
  font-size: 11.5px;
  color: var(--app-text-secondary);
  font-variant-numeric: tabular-nums;
}

.home-tools__label {
  font-size: 12px;
  color: var(--app-text-secondary);
}

.home-tools__select {
  width: 132px;
}

.home-tools__theme {
  font-weight: 600;
}

.home-loading {
  min-height: 420px;
  border-radius: var(--app-card-radius);
}

.home-empty {
  padding: 40px 0;
  border-radius: var(--app-card-radius);
  background: var(--app-card-bg);
  border: 1px solid var(--app-card-border);
}

@media (max-width: 720px) {
  .home-tools {
    justify-content: flex-start;
  }
  .home-tools__updated {
    flex-basis: 100%;
    margin-right: 0;
  }
}
</style>
