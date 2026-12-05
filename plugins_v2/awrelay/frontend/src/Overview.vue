<script setup>
import { computed, onMounted, ref } from 'vue'
import IosSettings from '../../../_frontend/IosSettings.vue'
import { useHostUi } from '../../../_frontend/hostUi.js'
const props = defineProps({ pluginId: { type: String, required: true }, host: { type: Object, required: true } })
const { LoadingState, ErrorState, EmptyState, confirm } = useHostUi(props.host)
const status = ref(null), topics = ref([]), loading = ref(false), error = ref(''), busy = ref(null), search = ref(''), page = ref(1)
const active = computed(() => props.host.route?.path === '/topics' ? 'topics' : 'status')
const matches = computed(() => topics.value.filter(row => !search.value || String(row.name || '').toLowerCase().includes(search.value.toLowerCase()) || String(row.user_id).includes(search.value)))
const pages = computed(() => Math.max(1, Math.ceil(matches.value.length / 20)))
const currentPage = computed(() => Math.min(page.value, pages.value))
const visible = computed(() => matches.value.slice((currentPage.value - 1) * 20, currentPage.value * 20))
async function navigate(path) {
  try { await props.host.navigate(path) } catch (e) { error.value = '切换失败，请重试。' }
}
async function load() {
  if (loading.value) return
  loading.value = true; error.value = ''
  try {
    const [overview, users] = await Promise.all([props.host.callApi('/status'), props.host.callApi('/topics')])
    if (!overview || !Array.isArray(users?.topics)) throw new Error('返回数据格式异常')
    status.value = overview; topics.value = users.topics
  } catch (e) { error.value = '读取访客状态失败：' + (e.message || e) + '。请点击刷新重试。' }
  finally { loading.value = false }
}
async function toggleBan(row) {
  if (busy.value !== null) return
  const banned = row.status !== '已封禁'
  if (!await confirm({ title: (banned ? '封禁' : '解除封禁') + '访客？', message: '访客「' + (row.name || row.user_id) + '」', confirmText: banned ? '封禁' : '解除封禁', danger: banned })) return
  busy.value = row.user_id
  try {
    const result = await props.host.callApi('/ban', { method: 'POST', body: { user_id: row.user_id, banned } })
    if (!result?.ok) throw new Error('服务端未确认操作结果')
    row.status = banned ? '已封禁' : '正常'
    await load()
    props.host.toast.success(banned ? '已封禁' : '已解除封禁')
  } catch (e) { error.value = '操作未确认：' + (e.message || e) + '。先刷新核对，不要重复点击。' }
  finally { busy.value = null }
}
onMounted(load)
</script>

<template>
  <IosSettings>
    <section class="relay-workspace">
      <!-- THESIS: actionable visitor management, not settings. OWN-WORLD: inherited iOS host light/dark/transparent surfaces. STORY: inspect relay state and manage visitors explicitly. FIRST VIEWPORT: title, task navigation and real status or paginated visitor list. FORM: narrow Operate extension. FINISH: root batched visual review; no raster assets. -->
      <header><div><h1>AWRelay 访客管理</h1><p>查看中继状态，在访客列表中封禁或解除封禁。聊天回复仍在 Telegram 话题中进行。</p></div><button type="button" :disabled="loading || busy !== null" @click="load">{{ loading ? '刷新中…' : '刷新' }}</button></header>
      <nav aria-label="AWRelay 功能"><button type="button" :class="{ active: active === 'status' }" :aria-current="active === 'status' ? 'page' : undefined" @click="navigate('/')">运行状态</button><button type="button" :class="{ active: active === 'topics' }" :aria-current="active === 'topics' ? 'page' : undefined" @click="navigate('/topics')">访客话题</button></nav>
      <ErrorState v-if="error" title="访客状态读取失败" :message="error" :busy="loading" @retry="load" />
      <LoadingState v-if="loading && !status" label="正在读取访客状态…" />
      <dl v-else-if="active === 'status' && status" class="overview">
        <div><dt>消息中继</dt><dd>{{ status.bot_status || '未知' }}</dd></div>
        <div><dt>目标群组</dt><dd>{{ status.group_title || '尚未设置' }}</dd></div>
        <div><dt>访客话题</dt><dd>{{ status.total_topics || 0 }}</dd></div>
        <div><dt>已封禁访客</dt><dd>{{ status.banned_users || 0 }}</dd></div>
      </dl>
      <section v-else-if="active === 'topics'" aria-label="访客列表">
        <label class="search"><span>查找访客</span><input v-model="search" type="search" placeholder="输入昵称或用户 ID" @input="page = 1"></label>
        <p class="count">{{ matches.length }} 个访客<span v-if="loading"> · 刷新中…</span></p>
        <ul class="visitors"><li v-for="row in visible" :key="row.user_id"><div><strong>{{ row.name || '未命名访客' }}</strong><p>用户 {{ row.user_id }} · 话题 {{ row.topic_id || '—' }}</p><p>最近活跃 {{ row.last_active || '尚无记录' }}</p></div><div class="visitor-action"><span>{{ row.status }}</span><button type="button" :class="{ danger: row.status !== '已封禁' }" :disabled="busy !== null || loading" @click="toggleBan(row)">{{ busy === row.user_id ? '处理中…' : row.status === '已封禁' ? '解除封禁' : '封禁' }}</button></div></li></ul>
        <EmptyState v-if="!visible.length && !loading" :title="search ? '没有匹配的访客' : '暂无访客话题'" :description="search ? '请换个关键词。' : '有人向机器人私聊后，记录会出现在这里。'" />
        <footer v-if="pages > 1"><button type="button" :disabled="currentPage <= 1" @click="page = currentPage - 1">上一页</button><span>{{ currentPage }} / {{ pages }}</span><button type="button" :disabled="currentPage >= pages" @click="page = currentPage + 1">下一页</button></footer>
      </section>
    </section>
  </IosSettings>
</template>

<style scoped>
.relay-workspace { max-width: 1100px; min-width: 0; margin-inline: auto; padding: 8px 4px 28px; }
header { display: flex; align-items: start; gap: 20px; justify-content: space-between; margin-bottom: 24px; }
h1 { margin: 0; font-size: 26px; line-height: 1.4; letter-spacing: -.025em; font-weight: 650; }
header p { max-width: 68ch; margin: 6px 0 0; color: var(--ios-secondary); }
button { min-height: 44px; padding: 9px 16px; border: 1px solid var(--ios-line); border-radius: 12px; background: var(--ios-control); color: var(--ios-text); cursor: pointer; white-space: nowrap; }
button:hover:not(:disabled) { background: var(--ios-inset); }
button:disabled { opacity: .55; }
nav { display: flex; gap: 6px; margin-bottom: 24px; } nav button { background: transparent; } nav .active { background: var(--ios-control); font-weight: 650; }
.overview { margin: 0; border: 1px solid var(--ios-line); border-radius: 16px; background: var(--ios-surface); }
.overview div { display: grid; grid-template-columns: 130px 1fr; gap: 24px; padding: 16px 20px; }
.overview div + div { border-top: 1px solid var(--ios-line); } dt { color: var(--ios-secondary); } dd { margin: 0; overflow-wrap: anywhere; font-variant-numeric: tabular-nums; }
.search { display: flex; align-items: center; gap: 18px; } input { width: min(420px, 100%); min-width: 0; min-height: 44px; padding: 10px 12px; background: var(--ios-control); color: var(--ios-text); border: 1px solid var(--ios-line); border-radius: 12px; }
.count { margin: 14px 0; color: var(--ios-secondary); }
.visitors { list-style: none; padding: 0; margin: 0; border: 1px solid var(--ios-line); border-radius: 16px; overflow: hidden; background: var(--ios-surface); }
.visitors:empty { display: none; } li { display: flex; justify-content: space-between; gap: 20px; padding: 18px 20px; } li + li { border-top: 1px solid var(--ios-line); }
li strong { overflow-wrap: anywhere; } li p { margin: 4px 0 0; color: var(--ios-secondary); font-size: 13px; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.visitor-action { display: flex; flex-direction: column; align-items: end; gap: 8px; flex-shrink: 0; }
.visitor-action span { font-size: 12px; color: var(--ios-secondary); } .danger, .error { color: var(--danger, #b42332); } .error { margin-bottom: 20px; overflow-wrap: anywhere; }
.empty { padding: 32px 16px; color: var(--ios-secondary); text-align: center; } footer { display: flex; justify-content: center; align-items: center; gap: 20px; margin-top: 20px; }
@media (max-width: 600px) { .relay-workspace { padding-inline: 0; } h1 { font-size: 23px; } header { flex-wrap: wrap; } .overview div { grid-template-columns: 100px 1fr; gap: 16px; padding: 14px 16px; } .search { align-items: stretch; flex-direction: column; gap: 6px; } input { font-size: 16px; width: 100%; } li { padding: 16px; gap: 12px; } }
</style>

