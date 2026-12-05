<script setup>
// THESIS: Operate a real print queue; configuration is not the landing screen.
// OWN-WORLD: Existing iOS grouped controls, platform foreground/surface tokens.
// STORY: Inspect the latest tasks, read failures, then explicitly maintain them.
// FIRST VIEWPORT: Task heading, refresh action, navigation and a readable ledger.
// FORM: Narrow task-workspace extension; no new visual identity or auto-print.
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import IosSettings from '../../../_frontend/IosSettings.vue'
import { useHostUi } from '../../../_frontend/hostUi.js'
import ToolResult from './ToolResult.vue'
const props = defineProps({ pluginId: { type: String, required: true }, host: { type: Object, required: true } })
const { LoadingState, ErrorState, EmptyState, DataTable, confirm } = useHostUi(props.host)
const status = ref(null), loading = ref(false), error = ref(''), acting = ref(''), result = ref(null)
const filter = ref('all')
const page = ref(1)
watch(filter, () => { page.value = 1 })
const columns = [{ key: 'filename', label: '文件' }, { key: 'settings', label: '打印设置' }, { key: 'status', label: '状态与原因' }, { key: 'created', label: '收件时间' }]
let alive = true
onBeforeUnmount(() => { alive = false })
const view = computed(() => props.host.route?.path === '/tools' ? 'tools' : 'jobs')
const labels = { receiving: '正在收文件', pending: '等待确认', queued: '等待打印', leased: '正在准备', started: '正在提交', submitted: '已提交队列', failed: '失败', unknown: '结果待核查', cancelled: '已取消', archived: '已核查归档' }
const sides = { default: '跟随默认', 'one-sided': '单面', 'two-sided-auto': '自动双面', 'two-sided-long-edge': '长边双面', 'two-sided-short-edge': '短边双面' }
const colors = { auto: '跟随打印机', monochrome: '黑白', color: '彩色' }
const jobs = computed(() => (status.value?.jobs || []).filter(job => filter.value === 'all' || (filter.value === 'attention' ? ['failed', 'unknown'].includes(job.status) : ['receiving', 'pending', 'queued', 'leased', 'started'].includes(job.status))))
async function navigate(path) { try { await props.host.navigate(path) } catch { error.value = '页面切换失败，请重试。' } }
async function refresh() {
  if (loading.value) return
  loading.value = true; error.value = ''
  try {
    const data = await props.host.callApi('/status')
    if (!data?.ok || !Array.isArray(data.jobs)) throw new Error('服务器没有返回有效任务列表')
    if (alive) status.value = data
  } catch (e) { if (alive) error.value = '读取失败：' + (e.message || '请稍后重试') }
  finally { if (alive) loading.value = false }
}
async function tool(action, title, warning = '') {
  if (acting.value || (warning && !await confirm({ title, message: warning, confirmText: '确认操作', danger: true }))) return
  if (acting.value || !alive) return
  acting.value = action; result.value = null
  try {
    const data = await props.host.callApi('/tools', { method: 'POST', body: { action, ...(warning ? { confirmed: true } : {}) } })
    if (!data || typeof data.ok !== 'boolean' || typeof data.message !== 'string') throw new Error('服务器未返回有效结果，请刷新状态核对')
    if (alive) result.value = { title, ok: data.ok, message: data.message }
    await refresh()
  } catch (e) { if (alive) result.value = { title, ok: false, message: '操作结果未确认：' + e.message + '。请先刷新状态，不要重复提交。' } }
  finally { if (alive) acting.value = '' }
}
function time(value) {
  const date = new Date(Number(value) * 1000)
  return Number.isFinite(date.getTime()) ? date.toLocaleString('zh-CN', { hour12: false }) : '—'
}
onMounted(refresh)
</script>

<template>
  <IosSettings><section class="print-workspace">
    <header class="heading"><div><h1>打印任务</h1><p>查看最近文件与处理结果；已提交打印队列不代表实际出纸。</p></div><button type="button" :disabled="loading || !!acting" @click="refresh">{{ loading ? '正在读取…' : '刷新状态' }}</button></header>
    <nav class="navigation" aria-label="打印工作台"><button type="button" :aria-pressed="view === 'jobs'" @click="navigate('/')">任务列表</button><button type="button" :aria-pressed="view === 'tools'" @click="navigate('/tools')">检查与维护</button></nav>
    <ErrorState v-if="error" title="打印状态读取失败" :message="error" :busy="loading" retry-label="重新读取" @retry="refresh" />
    <LoadingState v-if="loading && !status" label="正在读取打印队列…" />
    <template v-if="view === 'jobs'">
      <div class="toolbar"><label>显示任务 <select v-model="filter"><option value="all">全部</option><option value="active">未结束</option><option value="attention">失败 / 待核查</option></select></label><span>最近最多 20 项 · 按需刷新</span></div>
      <p v-if="status?.faulted" class="notice error">队列存储异常，请先查看平台日志核对；不要反复提交打印。</p>
      <DataTable v-if="jobs.length" v-model:page="page" :columns="columns" :rows="jobs" row-key="id" caption="最近打印任务" :loading="loading">
        <template #cell-filename="{ row: job }"><strong>{{ job.filename || '未命名文件' }}</strong><small>文件{{ job.number || '—' }} · {{ job.pages || '—' }} 页</small></template>
        <template #cell-settings="{ row: job }">{{ job.copies }} 份<small>{{ sides[job.sides] || '跟随默认' }} · {{ colors[job.color_mode] || '跟随打印机' }}</small></template>
        <template #cell-status="{ row: job }"><b :class="{ error: ['failed', 'unknown'].includes(job.status) }">{{ labels[job.status] || '状态待核对' }}</b><p v-if="job.message" class="reason">{{ job.message }}</p></template>
        <template #cell-created="{ row: job }"><time>{{ time(job.created) }}</time></template>
      </DataTable>
      <EmptyState v-else-if="status" :title="filter === 'all' ? '还没有打印任务' : '没有符合筛选的任务'" description="通过聊天发送图片或文件后，在这里查看处理结果。单文件网页仍可直接确认打印。" />
      <p class="note">确认或取消文件请使用原聊天按钮或原上传网页；结果待核查的任务不会自动重打。</p>
    </template>
    <section v-else class="tools"><h2>检查与维护</h2><p class="note">使用已保存的连接设置。修改打印机和家人权限，请到插件管理中的“配置”。</p><div class="tool-row"><div><h3>检查打印机连接</h3><p>读取设备能力，不发送打印任务。</p></div><button :disabled="!!acting" @click="tool('test_ipp', '检查打印机')">{{ acting === 'test_ipp' ? '正在检查…' : '检查连接' }}</button></div><div class="tool-row"><div><h3>清理已结束文件</h3><p>仅清理已结束任务保存的文件，不影响待打印文件。</p></div><button :disabled="!!acting" @click="tool('cleanup_files', '清理文件', '确认清理已结束任务的文件？不会重新打印，也不删除待处理任务文件。')">清理文件</button></div><div class="tool-row"><div><h3>归档待核查任务</h3><p>请先到打印机核对实际结果；归档不会重新打印或取消设备任务。</p></div><button :disabled="!!acting" @click="tool('archive_unknown', '归档待核查任务', '确认已核对所有待核查任务的实际结果？本操作只归档，不重打、不取消设备任务。')">核对后归档</button></div></section>
    <ToolResult v-if="result" :result="result" :busy="!!acting" />
  </section></IosSettings>
</template>

<style scoped>
.print-workspace { min-width: 0; color: var(--ios-text); }
h1, h2, h3, p { margin: 0; }
h1 { font-size: 24px; line-height: 1.4; letter-spacing: -.02em; }
h2 { font-size: 19px; } h3 { font-size: 15px; }
.heading { display: flex; justify-content: space-between; align-items: flex-start; gap: 20px; margin-bottom: 24px; }
.heading p, .note, .tool-row p { margin-top: 6px; color: var(--ios-secondary); max-width: 72ch; }
button, select { min-height: 44px; padding: 9px 14px; border: 1px solid var(--ios-line); border-radius: 12px; background: var(--ios-control); color: var(--ios-text); }
button { cursor: pointer; flex-shrink: 0; } button:hover:not(:disabled), button[aria-pressed=true] { background: var(--ios-inset); color: var(--ios-accent-text); }
button:disabled { opacity: .55; }
.navigation { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 24px; }
.toolbar { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; margin-bottom: 14px; }
.toolbar span, small, time { font-size: 12px; color: var(--ios-secondary); }
.ledger { width: 100%; overflow-x: auto; scrollbar-width: thin; scrollbar-color: var(--ios-line) transparent; }
table { width: 100%; min-width: 660px; border-collapse: collapse; text-align: left; font-variant-numeric: tabular-nums; }
th { color: var(--ios-secondary); font-weight: 500; background: var(--ios-inset); }
th, td { padding: 14px 12px; border-bottom: 1px solid var(--ios-line); vertical-align: top; }
td:first-child { width: 30%; } strong { overflow-wrap: anywhere; } small { display: block; margin-top: 5px; }
.reason { margin-top: 5px; max-width: 45ch; max-height: 110px; overflow-y: auto; white-space: pre-wrap; overflow-wrap: anywhere; font-size: 12px; color: var(--ios-secondary); }
.notice { padding-block: 14px; } .error { color: var(--danger, #bd2733); }
.empty { padding-block: 32px; } .empty p { margin-top: 8px; max-width: 65ch; color: var(--ios-secondary); }
.note { margin-block: 20px; font-size: 13px; }
.tool-row { display: flex; gap: 20px; align-items: center; justify-content: space-between; padding-block: 20px; border-bottom: 1px solid var(--ios-line); }
.tools { margin-bottom: 24px; }
@container (max-width: 600px) { .heading, .tool-row { flex-direction: column; align-items: stretch; gap: 12px; } .heading button { align-self: flex-start; } .tool-row button { align-self: flex-start; } select { font-size: 16px; } }
</style>
