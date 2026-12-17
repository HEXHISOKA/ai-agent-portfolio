<template>
  <div class="page-container ops-page theme-studio">
    <div class="content-card ops-head">
      <div>
        <div class="ops-head__title">主题外观</div>
        <div class="ops-head__sub">
          为同一套店铺经营工作台切换视觉语言。默认「潮汐玻璃」；选择立即生效并保存在当前浏览器，不影响任何店铺数据。
        </div>
      </div>
      <div class="ops-head__actions">
        <span class="ops-badge ops-badge--muted">当前主题 · {{ activeTheme.name }}</span>
        <el-button :disabled="theme === 'tide'" @click="reset">恢复默认（潮汐玻璃）</el-button>
      </div>
    </div>

    <div class="theme-note">
      <span class="theme-note__tick" aria-hidden="true"></span>
      5 套主题共用同一组真实数据与页面功能，切换只改变配色、字体、圆角、描边与质感；图表会随主题重新着色。
    </div>

    <div class="theme-grid">
      <article
        v-for="t in themes"
        :key="t.key"
        class="content-card theme-card"
        :class="{ 'theme-card--active': theme === t.key }"
        :aria-current="theme === t.key ? 'true' : undefined"
      >
        <div class="theme-preview" :style="previewVars(t.key)" aria-hidden="true">
          <div class="tp-side">
            <span class="tp-mark"></span>
            <span class="tp-nav tp-nav--on"></span>
            <span class="tp-nav"></span>
            <span class="tp-nav"></span>
            <span class="tp-nav tp-nav--short"></span>
          </div>
          <div class="tp-main">
            <div class="tp-top">
              <span class="tp-title"></span>
              <span class="tp-date"></span>
            </div>
            <div class="tp-hero">
              <div>
                <small>昨日 GMV · USD</small>
                <strong>$1,164.53</strong>
              </div>
              <span class="tp-chip">▼ 13.4%</span>
            </div>
            <div class="tp-body">
              <div class="tp-chart">
                <i v-for="(h, i) in [44, 62, 54, 78, 66, 88, 58, 72, 50, 68, 82, 60]" :key="i" :style="{ height: h + '%' }" />
              </div>
              <div class="tp-cards">
                <span></span><span></span><span></span>
              </div>
            </div>
          </div>
        </div>

        <div class="theme-card__body">
          <div class="theme-card__head">
            <div>
              <div class="theme-card__en">{{ t.en }}</div>
              <h2>{{ t.name }}</h2>
            </div>
            <span v-if="theme === t.key" class="theme-card__current">当前使用</span>
            <span v-else-if="t.default" class="theme-card__default">默认主题</span>
          </div>
          <div class="theme-card__mood">{{ t.mood }}</div>
          <p class="theme-card__desc">{{ t.desc }}</p>

          <div class="theme-swatches" aria-label="主题色板">
            <span v-for="s in t.swatches" :key="s.value" class="theme-swatch">
              <i :style="{ background: s.value }" />
              <em>{{ s.name }}</em>
            </span>
          </div>

          <div class="theme-card__tags">
            <span v-for="tag in t.tags" :key="tag" class="ops-badge ops-badge--muted">{{ tag }}</span>
          </div>

          <div class="theme-card__foot">
            <span class="theme-card__state">
              {{ theme === t.key ? '已应用到工作台' : '点击切换，全站立即生效' }}
            </span>
            <el-button
              v-if="theme !== t.key"
              type="primary"
              size="small"
              @click="choose(t)"
            >
              使用此主题
            </el-button>
            <span v-else class="theme-card__check">✓ 已启用</span>
          </div>
        </div>
      </article>
    </div>

    <div class="content-card layout-studio">
      <div class="ops-panel-title">
        <h3>首页布局</h3>
        <span class="ops-badge ops-badge--muted">当前 · {{ activeLayout.name }}</span>
      </div>
      <div class="layout-note">
        经营首页可在 5 套信息编排之间切换：布局决定首页的结构与信息顺序，主题决定配色与字体，两者自由搭配、互不绑定；默认「潮汐玻璃」。
      </div>
      <div class="layout-grid">
        <article
          v-for="item in layouts"
          :key="item.key"
          class="layout-card"
          :class="{ 'layout-card--active': layout === item.key }"
          :aria-current="layout === item.key ? 'true' : undefined"
        >
          <div class="layout-wire" :class="`is-${item.key}`" aria-hidden="true">
            <i></i><i></i><i></i><i></i><i></i><i></i>
          </div>
          <div class="layout-card__body">
            <div class="layout-card__head">
              <div>
                <div class="layout-card__en">{{ item.en }}</div>
                <h2>{{ item.name }}</h2>
              </div>
              <span v-if="layout === item.key" class="layout-card__current">当前使用</span>
              <span v-else-if="item.key === 'tide'" class="layout-card__default">默认</span>
            </div>
            <div class="layout-card__mood">{{ item.mood }}</div>
            <p class="layout-card__desc">{{ item.desc }}</p>
            <div class="layout-card__tags">
              <span v-for="tag in item.tags" :key="tag" class="ops-badge ops-badge--muted">{{ tag }}</span>
            </div>
            <div class="layout-card__foot">
              <span class="layout-card__state">{{ layout === item.key ? '已应用到经营首页' : '点击切换，仅改变首页结构' }}</span>
              <el-button v-if="layout !== item.key" type="primary" size="small" @click="chooseLayout(item)">使用此布局</el-button>
              <span v-else class="layout-card__check">✓ 已启用</span>
            </div>
          </div>
        </article>
      </div>
    </div>

    <div class="content-card tips-card">
      <div class="ops-panel-title"><h3>说明</h3></div>
      <ul class="ops-points">
        <li>主题与首页布局偏好都保存在浏览器本地（localStorage），同一浏览器下次打开自动恢复；换设备或清缓存后回到默认「潮汐玻璃」。</li>
        <li>主题只影响配色、字体与质感，首页布局只影响经营首页的信息编排；两者都不会修改店铺数据、接口口径或报表。</li>
        <li>默认主题与默认首页布局都是「潮汐玻璃」。首页右上角也会显示「首页布局」快捷切换，改完即时生效。</li>
        <li>主题与布局可以自由混搭，例如「夜间指挥舱主题 + 商户日报布局」也有独立效果；也可以保持整套样机的原配组合。</li>
      </ul>
    </div>
  </div>
</template>

<script setup>
import { ElMessage } from 'element-plus'
import { useTheme } from '@/composables/useTheme'
import { useHomeLayout } from '@/composables/useHomeLayout'

const { theme, themes, activeTheme, setTheme, resetTheme } = useTheme()
const { layout, layouts, activeLayout, setLayout } = useHomeLayout()

const PREVIEW = {
  tide: {
    '--p-bg': 'linear-gradient(135deg, #eef8f5 0%, #e3f3ef 100%)',
    '--p-side': 'rgba(255,255,255,.58)',
    '--p-card': 'rgba(255,255,255,.72)',
    '--p-ink': '#0b3b34',
    '--p-muted': '#567c72',
    '--p-primary': '#0f7465',
    '--p-accent': '#ff6b57',
    '--p-border': 'rgba(255,255,255,.9)',
    '--p-radius': '14px',
    '--p-shadow': '0 10px 22px -14px rgba(11,59,52,.5)',
    '--p-font': "'Sora', 'PingFang SC', sans-serif"
  },
  night: {
    '--p-bg': '#060a09',
    '--p-side': '#080e0c',
    '--p-card': '#0e1815',
    '--p-ink': '#e9f2eb',
    '--p-muted': '#7f978a',
    '--p-primary': '#cbfb5a',
    '--p-accent': '#ff6a3d',
    '--p-border': '#1d2d27',
    '--p-radius': '4px',
    '--p-shadow': 'none',
    '--p-font': "'Chakra Petch', 'PingFang SC', sans-serif"
  },
  editorial: {
    '--p-bg': '#f1e9d8',
    '--p-side': '#1b1814',
    '--p-card': '#f8f2e5',
    '--p-ink': '#1b1814',
    '--p-muted': '#746a58',
    '--p-primary': '#2f6b52',
    '--p-accent': '#b43a24',
    '--p-border': '#2a251e',
    '--p-radius': '2px',
    '--p-shadow': '2px 2px 0 rgba(27,24,20,.12)',
    '--p-font': "'DM Serif Display', 'Songti SC', serif"
  },
  hyper: {
    '--p-bg': '#fff3d6',
    '--p-side': '#fff3d6',
    '--p-card': '#fffdf5',
    '--p-ink': '#111111',
    '--p-muted': '#5c5442',
    '--p-primary': '#2845ff',
    '--p-accent': '#ff5c21',
    '--p-border': '#111111',
    '--p-radius': '2px',
    '--p-shadow': '3px 3px 0 #111111',
    '--p-font': "'Bricolage Grotesque', 'PingFang SC', sans-serif"
  },
  maison: {
    '--p-bg': '#f0e6d2',
    '--p-side': '#16110d',
    '--p-card': 'rgba(250,244,232,.7)',
    '--p-ink': '#1d1812',
    '--p-muted': '#7c6c57',
    '--p-primary': '#a6402b',
    '--p-accent': '#c8a15a',
    '--p-border': '#c8a15a',
    '--p-radius': '0px',
    '--p-shadow': 'none',
    '--p-font': "'Cormorant Garamond', 'Songti SC', serif"
  }
}

function previewVars(key) {
  return PREVIEW[key] || PREVIEW.tide
}

function choose(t) {
  if (theme.value === t.key) return
  setTheme(t.key)
  ElMessage.success(`已切换为「${t.name}」`)
}

function reset() {
  resetTheme()
  ElMessage.success('已恢复默认主题「潮汐玻璃」')
}

function chooseLayout(item) {
  if (layout.value === item.key) return
  setLayout(item.key)
  ElMessage.success(`首页布局已切换为「${item.name}」`)
}
</script>

<style scoped>
.theme-note {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  padding: 11px 14px;
  border: 1px solid var(--app-border);
  border-radius: var(--app-control-radius);
  background: var(--app-surface-soft);
  font-size: 12.5px;
  line-height: 1.7;
  color: var(--app-text-secondary);
}
.theme-note__tick {
  flex-shrink: 0;
  width: 4px;
  height: 15px;
  margin-top: 2px;
  border-radius: 1px;
  background: var(--app-panel-tick);
}
.theme-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(330px, 1fr));
  gap: var(--app-space-gap);
}
.theme-card {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 14px;
  transition: transform 0.18s var(--app-ease), box-shadow 0.18s var(--app-ease);
}
.theme-card:hover {
  transform: translateY(-2px);
}
.theme-card--active {
  outline: 2px solid var(--app-primary);
  outline-offset: 2px;
}

/* 缩略样机：用各主题固定色板，不随当前主题变化 */
.theme-preview {
  display: grid;
  grid-template-columns: 58px minmax(0, 1fr);
  gap: 8px;
  height: 176px;
  padding: 9px;
  border-radius: var(--p-radius);
  background: var(--p-bg);
  border: 2px solid var(--p-border);
  box-shadow: var(--p-shadow);
  font-family: var(--p-font);
  color: var(--p-ink);
  overflow: hidden;
}
.tp-side {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 7px 5px;
  border-radius: calc(var(--p-radius) - 2px);
  background: var(--p-side);
  border: 1px solid var(--p-border);
}
.tp-mark {
  width: 16px;
  height: 16px;
  margin-bottom: 4px;
  border-radius: calc(var(--p-radius) / 2);
  background: var(--p-accent);
  border: 1px solid var(--p-border);
}
.tp-nav {
  height: 6px;
  border-radius: 2px;
  background: color-mix(in srgb, var(--p-ink) 22%, transparent);
}
.tp-nav--on { background: var(--p-primary); }
.tp-nav--short { width: 60%; }

.tp-main { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.tp-top { display: flex; align-items: center; gap: 6px; padding: 4px 6px; border-bottom: 1px solid var(--p-border); }
.tp-title { width: 34%; height: 7px; border-radius: 2px; background: var(--p-ink); opacity: 0.85; }
.tp-date { margin-left: auto; width: 22%; height: 6px; border-radius: 2px; border: 1px solid var(--p-border); background: var(--p-card); }
.tp-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  padding: 8px 9px;
  border-radius: calc(var(--p-radius) - 3px);
  background: var(--p-card);
  border: 1px solid var(--p-border);
  box-shadow: var(--p-shadow);
}
.tp-hero small { display: block; font-family: var(--p-font); font-size: 7px; letter-spacing: 0.04em; color: var(--p-muted); }
.tp-hero strong { display: block; margin-top: 2px; font-size: 18px; line-height: 1; letter-spacing: -0.03em; color: var(--p-ink); font-weight: 700; }
.tp-chip {
  flex-shrink: 0;
  padding: 2px 5px;
  border-radius: 999px;
  background: var(--p-accent);
  color: #fff;
  font-family: var(--p-font);
  font-size: 7px;
  font-weight: 700;
  white-space: nowrap;
}
.tp-body { flex: 1; display: grid; grid-template-columns: 1.45fr 1fr; gap: 6px; min-height: 0; }
.tp-chart {
  display: flex;
  align-items: flex-end;
  gap: 3px;
  padding: 7px 8px 6px;
  border-radius: calc(var(--p-radius) - 3px);
  background: var(--p-card);
  border: 1px solid var(--p-border);
  box-shadow: var(--p-shadow);
}
.tp-chart i { flex: 1; min-width: 2px; border-radius: 1px 1px 0 0; background: var(--p-primary); opacity: 0.88; }
.tp-chart i:nth-child(3n) { background: var(--p-accent); opacity: 0.9; }
.tp-cards { display: flex; flex-direction: column; gap: 5px; }
.tp-cards span { flex: 1; border-radius: calc(var(--p-radius) - 4px); background: var(--p-card); border: 1px solid var(--p-border); box-shadow: var(--p-shadow); }
.tp-cards span:nth-child(2) { border-left: 3px solid var(--p-primary); }
.tp-cards span:nth-child(3) { border-left: 3px solid var(--p-accent); }

.theme-card__body { display: flex; flex-direction: column; gap: 10px; min-width: 0; flex: 1; }
.theme-card__head { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }
.theme-card__en {
  font-family: var(--font-num);
  font-size: 10px;
  letter-spacing: 0.14em;
  color: var(--app-text-secondary);
}
.theme-card__head h2 {
  margin-top: 3px;
  font-size: 19px;
  font-weight: 700;
  letter-spacing: -0.01em;
  color: var(--app-text);
  line-height: 1.25;
}
.theme-card__current,
.theme-card__default {
  flex-shrink: 0;
  padding: 3px 8px;
  border-radius: var(--app-badge-radius);
  font-size: 11px;
  font-weight: 700;
  border: 1px solid var(--badge-border);
  background: var(--badge-bg);
  color: var(--badge-color);
}
.theme-card__default {
  border-color: var(--badge-muted-border);
  background: var(--badge-muted-bg);
  color: var(--badge-muted-color);
  font-weight: 600;
}
.theme-card__mood {
  font-size: 12px;
  font-weight: 600;
  color: var(--app-primary);
  letter-spacing: 0.02em;
}
.theme-card__desc {
  font-size: 12.5px;
  line-height: 1.75;
  color: var(--app-text-secondary);
}
.theme-swatches { display: flex; flex-wrap: wrap; gap: 8px 10px; }
.theme-swatch { display: inline-flex; align-items: center; gap: 5px; }
.theme-swatch i {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  border: 1px solid var(--app-border-strong);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.25);
}
.theme-swatch em { font-style: normal; font-size: 10.5px; color: var(--app-text-secondary); }
.theme-card__tags { display: flex; flex-wrap: wrap; gap: 6px; }
.theme-card__foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: auto;
  padding-top: 10px;
  border-top: 1px dashed var(--app-border);
}
.theme-card__state { font-size: 11.5px; color: var(--app-text-secondary); }
.theme-card__check { font-size: 12.5px; font-weight: 700; color: var(--app-primary); }
.tips-card :deep(.ops-points) { gap: 7px; }

@media (max-width: 720px) {
  .theme-grid { grid-template-columns: minmax(0, 1fr); }
  .theme-preview { height: 164px; grid-template-columns: 50px minmax(0, 1fr); }
  .theme-card__head h2 { font-size: 17px; }
}

/* —— 首页布局选择 —— */
.layout-note {
  margin-bottom: 12px;
  font-size: 12px;
  line-height: 1.7;
  color: var(--app-text-secondary);
}
.layout-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: var(--app-space-gap);
}
.layout-card {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px;
  border: 1px solid var(--app-border);
  border-radius: var(--app-control-radius);
  background: var(--app-surface-soft);
  transition: transform 0.18s var(--app-ease), border-color 0.18s var(--app-ease);
}
.layout-card:hover { transform: translateY(-2px); border-color: var(--app-border-strong); }
.layout-card--active { outline: 2px solid var(--app-primary); outline-offset: 1px; }
.layout-wire {
  display: grid;
  gap: 4px;
  height: 82px;
  padding: 6px;
  border: 1px solid var(--app-border);
  border-radius: 8px;
  background: var(--app-card-bg);
}
.layout-wire i {
  display: block;
  border-radius: 3px;
  background: color-mix(in srgb, var(--app-primary) 28%, transparent);
}
.layout-wire i:nth-child(2n) { background: color-mix(in srgb, var(--app-accent) 30%, transparent); }
.layout-wire.is-tide { grid-template: "a b c" 1.25fr "d e f" 1fr / 1.7fr 1fr 1fr; border-radius: 12px; }
.layout-wire.is-tide i:nth-child(1) { grid-area: a; }
.layout-wire.is-tide i:nth-child(2) { grid-area: b; }
.layout-wire.is-tide i:nth-child(3) { grid-area: c; }
.layout-wire.is-tide i:nth-child(4) { grid-area: d; }
.layout-wire.is-tide i:nth-child(5) { grid-area: e; }
.layout-wire.is-tide i:nth-child(6) { grid-area: f; }
.layout-wire.is-telemetry { grid-template: "a a b" 1fr "c c b" 1.2fr / 1fr 1fr 0.9fr; border-radius: 4px; }
.layout-wire.is-telemetry i:nth-child(1) { grid-area: a; }
.layout-wire.is-telemetry i:nth-child(2) { grid-area: b; }
.layout-wire.is-telemetry i:nth-child(3) { grid-area: c; }
.layout-wire.is-telemetry i:nth-child(4), .layout-wire.is-telemetry i:nth-child(5), .layout-wire.is-telemetry i:nth-child(6) { display: none; }
.layout-wire.is-bulletin { grid-template: "a b b" 1fr "c d e" 1fr / 1fr 1fr 1fr; border-radius: 2px; }
.layout-wire.is-bulletin i:nth-child(1) { grid-area: a; }
.layout-wire.is-bulletin i:nth-child(2) { grid-area: b; }
.layout-wire.is-bulletin i:nth-child(3) { grid-area: c; }
.layout-wire.is-bulletin i:nth-child(4) { grid-area: d; }
.layout-wire.is-bulletin i:nth-child(5) { grid-area: e; }
.layout-wire.is-bulletin i:nth-child(6) { display: none; }
.layout-wire.is-brutal { grid-template: "a a b" 1.2fr "c d e" 1fr / 1.2fr 1fr 1fr; border-radius: 2px; border-width: 2px; border-color: var(--app-border-strong); }
.layout-wire.is-brutal i { border: 1px solid var(--app-border-strong); border-radius: 1px; }
.layout-wire.is-brutal i:nth-child(1) { grid-area: a; }
.layout-wire.is-brutal i:nth-child(2) { grid-area: b; }
.layout-wire.is-brutal i:nth-child(3) { grid-area: c; }
.layout-wire.is-brutal i:nth-child(4) { grid-area: d; }
.layout-wire.is-brutal i:nth-child(5) { grid-area: e; }
.layout-wire.is-brutal i:nth-child(6) { display: none; }
.layout-wire.is-maison { grid-template: "a a b" 1.2fr "c c d" 1fr / 1.6fr 1fr 1.2fr; border-radius: 0; border-color: var(--app-border-strong); }
.layout-wire.is-maison i { border-radius: 0; }
.layout-wire.is-maison i:nth-child(1) { grid-area: a; }
.layout-wire.is-maison i:nth-child(2) { grid-area: b; }
.layout-wire.is-maison i:nth-child(3) { grid-area: c; }
.layout-wire.is-maison i:nth-child(4) { grid-area: d; }
.layout-wire.is-maison i:nth-child(5), .layout-wire.is-maison i:nth-child(6) { display: none; }
.layout-card__body { display: flex; flex-direction: column; gap: 8px; flex: 1; min-width: 0; }
.layout-card__head { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; }
.layout-card__en { font-family: var(--font-num); font-size: 9.5px; letter-spacing: 0.12em; color: var(--app-text-secondary); }
.layout-card__head h2 { margin: 2px 0 0; font-size: 16px; font-weight: 700; line-height: 1.25; color: var(--app-text); }
.layout-card__current, .layout-card__default {
  flex-shrink: 0;
  padding: 2px 7px;
  border: 1px solid var(--badge-border);
  border-radius: var(--app-badge-radius);
  background: var(--badge-bg);
  color: var(--badge-color);
  font-size: 10.5px;
  font-weight: 700;
}
.layout-card__default { border-color: var(--badge-muted-border); background: var(--badge-muted-bg); color: var(--badge-muted-color); font-weight: 600; }
.layout-card__mood { font-size: 11.5px; font-weight: 600; color: var(--app-primary); }
.layout-card__desc { font-size: 12px; line-height: 1.7; color: var(--app-text-secondary); }
.layout-card__tags { display: flex; flex-wrap: wrap; gap: 5px; }
.layout-card__foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-top: auto;
  padding-top: 8px;
  border-top: 1px dashed var(--app-border);
}
.layout-card__state { font-size: 11px; color: var(--app-text-secondary); }
.layout-card__check { font-size: 12px; font-weight: 700; color: var(--app-primary); }
</style>
