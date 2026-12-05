<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import IosSettings from '../../../_frontend/IosSettings.vue'
import { useHostUi } from '../../../_frontend/hostUi.js'

const props = defineProps({ pluginId: String, host: { type: Object, required: true } })
const { LoadingState, ErrorState, EmptyState } = useHostUi(props.host)
const tabs = [{ path: '/', label: '当前任务' }, { path: '/results', label: '签到结果' }, { path: '/logs', label: '运行日志' }]
const active = computed(() => tabs.some(item => item.path === props.host.route?.path) ? props.host.route.path : '/')
const status = ref({}), history = ref([]), logs = ref([])
const loading = ref(true), busy = ref(false), error = ref('')
const confirmed = ref(false), reading = ref(false)
let timer, alive = true
const progress = computed(() => status.value.total > 0 ? Math.min(100, Math.round((status.value.completed || 0) / status.value.total * 100)) : 0)
async function refresh() {
  if (reading.value || busy.value) return
  reading.value = true; error.value = ''
  try {
    const [current, records, lines] = await Promise.all([
      props.host.callApi('/status'), props.host.callApi('/history'), props.host.callApi('/logs'),
    ])
    if (!alive) return
    if (current?.ok === false || typeof current?.running !== 'boolean') throw new Error('签到状态无效')
    status.value = current || {}; history.value = records?.items || []; logs.value = lines?.items || []
    confirmed.value = true
  } catch { if (alive) { confirmed.value = false; error.value = '读取签到状态失败，当前运行状态未确认。请刷新重试；不会自动重新签到。' } }
  finally {
    reading.value = false
    if (alive) { loading.value = false; clearTimeout(timer); timer = setTimeout(refresh, status.value.running ? 4000 : 30000) }
  }
}
async function run() {
  if (busy.value || reading.value || !confirmed.value || status.value.running) return
  busy.value = true; confirmed.value = false; error.value = ''
  try {
    const result = await props.host.callApi('/run', { method: 'POST' })
    if (result?.ok !== true) throw new Error(result?.message || '未能确认启动结果')
    if (!alive) return
    props.host.toast.success(result?.message || '签到任务已开始')
    busy.value = false
    await refresh()
  } catch (cause) {
    if (!alive) return
    error.value = '未能确认任务是否开始，请先刷新状态；请勿重复启动。'
    props.host.toast.error(cause.message || error.value)
  }
  finally { if (alive) busy.value = false }
}
function navigate(path) { props.host.navigate(path) }
watch(() => props.host.route?.path, () => { void refresh() })
onMounted(refresh)
onBeforeUnmount(() => { alive = false; clearTimeout(timer) })
</script>

<template>
  <IosSettings>
    <!-- THESIS: 已保存配置驱动的签到操作中心，不把敏感设置搬进任务页。
    OWN-WORLD: 沿用插件 iOS 分组、系统字体和平台透明主题。
    STORY: 查看当前执行，按需启动，再检查站点结果与日志。
    FIRST VIEWPORT: 标题与执行按钮，分段导航，下方是实时任务状态。
    FORM: 现有 Operate 面板的指定扩展，无新视觉世界。
    FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance -->
    <main class="pc-center">
      <header class="pc-header"><div><h2>签到中心</h2><p>按已保存的站点设置执行；账号、站点和定时安排仍在插件设置中管理。</p></div><div class="pc-actions"><button type="button" :disabled="reading || busy" @click="refresh">{{ reading ? '读取中…' : '刷新状态' }}</button><button type="button" class="pc-primary" :disabled="loading || busy || reading || !confirmed || status.running" @click="run">{{ busy ? '正在启动…' : !confirmed ? '状态未确认' : status.running ? '签到进行中' : '立即签到' }}</button></div></header>
      <nav class="pc-tabs" aria-label="签到中心分组"><button v-for="tab in tabs" :key="tab.path" type="button" :aria-current="active === tab.path ? 'page' : undefined" :class="{ active: active === tab.path }" @click="navigate(tab.path)">{{ tab.label }}</button></nav>
      <ErrorState v-if="error" title="签到状态未确认" :message="error" :busy="reading || busy" @retry="refresh" />
      <LoadingState v-if="loading" label="正在读取签到状态…" />
      <section v-else-if="active === '/' && !confirmed" class="pc-section" aria-labelledby="pc-unknown-heading"><header class="pc-section-title"><h3 id="pc-unknown-heading">签到状态未确认</h3><span class="pc-badge">未确认</span></header><p class="pc-message">请先刷新状态，确认当前没有运行中的任务后再启动签到。</p></section>
      <section v-else-if="active === '/'" class="pc-section" aria-labelledby="pc-task-heading">
        <header class="pc-section-title"><h3 id="pc-task-heading">{{ status.running ? '当前签到任务' : '等待下一次签到' }}</h3><span :class="['pc-badge', { running: status.running }]">{{ status.running ? '运行中' : '空闲' }}</span></header>
        <dl class="pc-state"><div><dt>执行阶段</dt><dd>{{ status.phase || '尚未开始' }}</dd></div><div><dt>当前站点</dt><dd>{{ status.current || '—' }}</dd></div><div><dt>处理进度</dt><dd>{{ status.completed || 0 }} / {{ status.total || 0 }}</dd></div><div><dt>最近结束</dt><dd>{{ status.finished_at || history[0]?.time || '暂无记录' }}</dd></div></dl>
        <progress v-if="status.running" :value="progress" max="100" :aria-label="`签到进度 ${progress}%`"></progress>
        <p class="pc-message">{{ status.message || '手动执行与定时任务共用当前配置。任务未结束时，请勿重复启动。' }}</p>
        <button v-if="history.length" type="button" class="pc-text-button" @click="navigate('/results')">查看最近签到结果</button>
      </section>
      <section v-else-if="active === '/results'" class="pc-section" aria-labelledby="pc-results-heading">
        <h3 id="pc-results-heading">最近签到结果</h3>
        <EmptyState v-if="!history.length" title="还没有签到记录" description="执行完成后，结果会显示在这里。" />
        <details v-for="(record, index) in history" :key="`${record.time}-${index}`" class="pc-result" :open="index === 0"><summary><span :class="['pc-badge', record.ok ? 'success' : 'warning']">{{ record.ok ? '全部成功' : '有未成功站点' }}</span><b>{{ record.summary }}</b><time>{{ record.time }}</time></summary><ul><li v-for="(site, siteIndex) in record.sites || []" :key="site.key || `${site.site}-${siteIndex}`"><b>{{ site.site }}</b><span :class="site.ok ? 'pc-success' : 'pc-warning'">{{ site.message }}</span></li></ul></details>
      </section>
      <section v-else class="pc-section" aria-labelledby="pc-logs-heading"><h3 id="pc-logs-heading">运行日志</h3><p class="pc-message">最多显示 200 条；运行时自动刷新。</p><EmptyState v-if="!logs.length" title="暂无日志" description="开始任务后可在这里查看执行过程。" /><ol v-else class="pc-logs"><li v-for="(line, index) in logs" :key="`${line.time}-${index}`" :class="line.level"><time>{{ line.time }}</time><b>{{ line.site || '系统' }}</b><span>{{ line.message }}</span></li></ol></section>
    </main>
  </IosSettings>
</template>

<style scoped>
.pc-center{color:var(--ios-text);max-width:1200px;margin:0 auto;display:grid;gap:22px;min-width:0;font-variant-numeric:tabular-nums}.pc-center *{box-sizing:border-box}.pc-center h2,.pc-center h3,.pc-center p{margin:0}.pc-center h2{font-size:23px;letter-spacing:-.02em}.pc-center h3{font-size:16px}.pc-center p{color:var(--ios-secondary);font-size:13px;line-height:1.8;overflow-wrap:anywhere}.pc-header,.pc-actions,.pc-section-title{display:flex;align-items:center;justify-content:space-between;gap:14px}.pc-header p{margin-top:7px;max-width:65ch}.pc-actions{flex-shrink:0}.pc-center button{font:inherit;font-size:13px;min-height:42px;border:1px solid var(--ios-line);background:var(--ios-control);color:var(--ios-text);border-radius:12px;padding:9px 15px;cursor:pointer}.pc-center button:hover{background:var(--ios-inset)}.pc-center button:focus-visible{outline:3px solid var(--ios-accent);outline-offset:3px}.pc-center button:disabled{opacity:.5;cursor:not-allowed}.pc-center .pc-primary{background:var(--ios-accent);color:white;border-color:transparent}.pc-tabs{display:flex;gap:5px;padding:5px;background:var(--ios-inset);border-radius:14px;width:fit-content;max-width:100%}.pc-tabs button{border:0;background:transparent}.pc-tabs button.active{background:var(--ios-control);color:var(--ios-accent)}.pc-section{background:var(--ios-surface);border:1px solid var(--ios-line);border-radius:16px;padding:22px;min-width:0}.pc-state{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 30px;margin:16px 0}.pc-state div{display:flex;justify-content:space-between;gap:16px;padding:13px 0;border-bottom:1px solid var(--ios-line)}.pc-state dt{font-size:13px;color:var(--ios-secondary)}.pc-state dd{font-size:13px;margin:0;text-align:right;overflow-wrap:anywhere}.pc-badge{display:inline-flex;font-size:12px;line-height:1.5;border-radius:8px;padding:4px 9px;background:var(--ios-inset);color:var(--ios-secondary);flex-shrink:0}.pc-badge.running,.pc-badge.success,.pc-success{color:var(--ios-accent)}.pc-warning,.pc-badge.warning{color:var(--ios-text)}.pc-message{margin:14px 0!important}.pc-center progress{width:100%;height:7px;accent-color:var(--ios-accent)}.pc-text-button{color:var(--ios-accent)!important}.pc-empty{padding:28px 0;color:var(--ios-secondary);font-size:14px;line-height:1.8}.pc-error{padding:14px 16px;background:var(--ios-inset);border-radius:12px;color:var(--ios-text)!important}.pc-result{border-bottom:1px solid var(--ios-line);padding:18px 0}.pc-result:last-child{border:0;padding-bottom:0}.pc-result summary{cursor:pointer;display:flex;align-items:center;gap:12px;flex-wrap:wrap}.pc-result summary b{font-size:14px}.pc-result time{color:var(--ios-secondary);font-size:12px;margin-left:auto}.pc-result ul{padding:0;margin:15px 0 0;list-style:none}.pc-result li{display:grid;grid-template-columns:130px minmax(0,1fr);gap:15px;padding:10px 0;font-size:13px;line-height:1.7}.pc-result li span{overflow-wrap:anywhere}.pc-logs{padding:0;margin:15px 0 0;list-style:none}.pc-logs li{display:grid;grid-template-columns:90px 110px minmax(0,1fr);gap:14px;padding:12px 0;border-bottom:1px solid var(--ios-line);font-size:12px;line-height:1.7}.pc-logs time{color:var(--ios-secondary)}.pc-logs span{overflow-wrap:anywhere;white-space:pre-wrap}.pc-logs .error span{font-weight:600}.pc-center ::selection{background:var(--ios-accent);color:white}@media(max-width:650px){.pc-header{align-items:stretch;flex-direction:column}.pc-actions{justify-content:flex-start;flex-wrap:wrap}.pc-section{padding:17px}.pc-state{grid-template-columns:1fr}.pc-tabs{width:100%}.pc-tabs button{flex:1;padding:9px 6px}.pc-result summary{gap:8px}.pc-result time{width:100%;margin-left:0}.pc-result li{grid-template-columns:1fr;gap:3px}.pc-logs li{grid-template-columns:72px minmax(0,1fr);gap:4px 10px}.pc-logs span{grid-column:1/-1}}@media(prefers-reduced-motion:no-preference){.pc-tabs button{transition:background .18s ease-out,color .18s ease-out}}
</style>
