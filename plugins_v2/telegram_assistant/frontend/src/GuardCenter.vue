<script setup>
import { computed, onMounted, ref } from 'vue'
import { useHostUi } from '../../../_frontend/hostUi.js'

const props = defineProps({host: {type: Object, required: true}, embedded: Boolean})
const { LoadingState, ErrorState, EmptyState, confirm } = useHostUi(props.host)
const groups = {records:'拦截记录', pending:'待验证', allow:'白名单', blocked:'黑名单'}
const categories = {intercept:'已拦截', observe:'仅记录', passed:'验证通过', error:'操作未完成'}
const controls = {allow:'放行', remove:'取消放行', restore:'移出归档', block:'拉黑', unblock:'解除拉黑', forget:'删除记录'}
const metrics = {actions:'今日拦截', pending:'待验证', total:'累计拦截'}
const account = ref('')
const accounts = ref([])
const result = ref({})
const kind = ref('records')
const category = ref('')
const search = ref('')
const users = ref('')
const loading = ref(false)
const writing = ref(false)
const error = ref('')
const note = ref('')
const page = ref(1)
const busy = computed(() => loading.value || writing.value)
const stamp = (at) => new Date(at * 1000).toLocaleString('zh-CN', {hour12:false})
const actions = (row) => {
  if (kind.value === 'blocked') return ['unblock']
  if (kind.value === 'allow') return ['remove']
  if (kind.value === 'pending') return ['allow','block']
  const list = row.blocked ? ['unblock'] : row.allowed ? ['remove'] : ['allow']
  if (row.result === '静音归档') list.push('restore')
  return [...list, 'forget']
}

async function refresh(number = 1) {
  loading.value = true
  error.value = ''
  const query = new URLSearchParams({account:account.value, kind:kind.value, page:String(number),
    search:search.value, category:category.value})
  try {
    const data = await props.host.callApi('/guard?' + query)
    if (Array.isArray(data?.accounts)) accounts.value = data.accounts
    if (!data?.ok || !data.stats) throw new Error(data?.message || '请确认已启用私聊防护')
    result.value = data
    account.value = data.account
    page.value = data.page
  } catch (err) {
    result.value = {}
    error.value = err.message || '读取失败'
  } finally {
    loading.value = false
  }
}

function switchTo(tab) {
  kind.value = tab
  users.value = search.value = category.value = note.value = ''
  refresh()
}

async function change(action, row = {}) {
  if (busy.value || !account.value) return
  writing.value = true
  note.value = ''
  try {
    if (action !== 'batch' && !await confirm({title:controls[action] + '？',
      message:'当前账号 ' + account.value + ' · 用户 ' + row.peer, confirmText:controls[action],
      danger:['forget','block','remove'].includes(action)})) return
    const body = {action, account:account.value, id:row.id, peer:row.peer, users:users.value}
    const data = await props.host.callApi('/guard', {method:'POST', body})
    note.value = data?.message || '请刷新核对操作结果'
    if (data?.ok && action === 'batch') users.value = ''
    await refresh(page.value)
  } catch {
    note.value = '操作结果未确认，请刷新核对'
  } finally {
    writing.value = false
  }
}
onMounted(() => refresh())
</script>

<template>
  <main class="pg-center">
    <header>
      <h2 v-if="!embedded">私聊防护</h2>
      <select v-if="accounts.length" v-model="account" aria-label="Telegram 账号" :disabled="busy" @change="switchTo(kind)">
        <option v-for="uid in accounts" :key="uid" :value="uid">账号 {{ uid }}</option>
      </select>
      <button type="button" :disabled="busy" @click="refresh(page)">刷新</button>
    </header>
    <ErrorState v-if="error" :message="error" :busy="busy" @retry="refresh()" />
    <template v-else-if="result.stats">
      <div class="metrics">
        <div v-for="(label,key) in metrics" :key="key"><b>{{ result.stats[key] }}</b><span>{{ label }}</span></div>
      </div>
      <nav aria-label="私聊管理">
        <button v-for="(label,key) in groups" :key="key" type="button" :aria-pressed="kind === key"
          :disabled="busy" @click="switchTo(key)">{{ label }}</button>
      </nav>
      <form v-if="kind === 'allow'" @submit.prevent="change('batch')">
        <textarea v-model="users" rows="2" maxlength="2000" :disabled="busy" aria-label="添加用户" placeholder="用户 ID 或 @用户名，每行一个，最多 50 人" />
        <button :disabled="busy || !users.trim()">批量放行</button>
      </form>
      <form @submit.prevent="refresh()">
        <input v-model.trim="search" type="search" placeholder="昵称、ID 或原因" aria-label="搜索" :disabled="busy" maxlength="64">
        <select v-if="kind === 'records'" v-model="category" aria-label="处理结果" :disabled="busy" @change="refresh()">
          <option value="">全部结果</option>
          <option v-for="(label,key) in categories" :key="key" :value="key">{{ label }}</option>
        </select>
        <button :disabled="busy">搜索</button>
      </form>
      <p v-if="note" role="status">{{ note }}</p>
      <section v-if="result.rows.length" :aria-busy="busy">
        <article v-for="row in result.rows" :key="row.id || row.peer">
          <div class="row-head">
            <b><bdi>{{ row.name }}</bdi><small v-if="row.name !== row.peer"> · {{ row.peer }}</small></b>
            <span :class="{failed:row.category === 'error'}">{{ row.result || row.kind || '等待验证' }}</span>
          </div>
          <p v-if="row.reasons">{{ row.reasons.join(' · ') }}{{ row.score == null ? '' : ' · ' + row.score + ' 分' }}</p>
          <div class="row-foot">
            <small>{{ row.at ? stamp(row.at) : row.until ? stamp(row.until) + ' 到期' : '' }}</small>
            <div>
              <button v-for="op in actions(row)" :key="op" type="button" :disabled="busy" @click="change(op, row)">{{ controls[op] }}</button>
            </div>
          </div>
        </article>
      </section>
      <EmptyState v-else :title="'暂无' + groups[kind]" />
      <footer>
        <small>共 {{ result.total }} 条</small>
        <button :disabled="busy || page <= 1" @click="refresh(page - 1)">上一页</button>
        <span>{{ page }} / {{ Math.max(1, Math.ceil(result.total / 10)) }}</span>
        <button :disabled="busy || page * 10 >= result.total" @click="refresh(page + 1)">下一页</button>
      </footer>
    </template>
    <LoadingState v-else-if="loading" label="正在读取防护记录…" />
  </main>
</template>

<style scoped>
.pg-center { display: grid; grid-template-columns: minmax(0,1fr); gap: 16px; color: var(--ios-text); min-width: 0; }
header, form, footer, .row-head, .row-foot, .row-foot div { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
header h2 { font-size: 20px; margin: 0 auto 0 0; }
.pg-center :is(select,input,textarea,button) { border-radius: 12px; padding: 9px 12px; min-height: 42px; min-width: 0; max-width: 100%; border: 1px solid var(--ios-line); color: var(--ios-text); background: var(--ios-inset); }
.pg-center select { width: auto; }
.pg-center input, .pg-center textarea { flex: 1 1 150px; width: auto; }
.pg-center button { cursor: pointer; color: var(--ios-accent-text); font-weight: 550; background: var(--ios-control); }
button:disabled { pointer-events: none; opacity: .55; }
nav, .metrics { display: flex; align-items: stretch; border-radius: 16px; background: var(--ios-inset); padding: 4px; }
nav button { flex: 1; border: none !important; padding-inline: 0 !important; background: transparent !important; font-size: clamp(12px, 3cqi, 14px); color: var(--ios-secondary) !important; }
nav button[aria-pressed=true] { background: var(--ios-control) !important; box-shadow: 0 2px 5px #0001; color: var(--ios-text) !important; }
.metrics, section { background: var(--ios-surface); border: 1px solid var(--ios-line); border-radius: 20px; padding: 16px; }
.metrics div { flex: 1; display: grid; text-align: center; color: var(--ios-secondary); font-size: 13px; }
.metrics div+div { border-left: 1px solid var(--ios-line); }
.metrics b { color: var(--ios-text); font-size: 24px; font-variant-numeric: tabular-nums; }
section { padding-block: 0; }
article { padding: 16px 0; overflow-wrap: anywhere; }
article+article { border-top: 1px solid var(--ios-line); }
.row-head, .row-foot { justify-content: space-between; }
.row-head span { color: var(--ios-accent-text); }
.row-head .failed { color: var(--danger,#be3030); }
p, small { font-size: 13px; font-weight: 400; color: var(--ios-secondary); margin: 5px 0; }
.row-foot { margin-top: 8px; }
.row-foot button { min-height: 34px; font-size: 13px; padding: 4px 8px; }
footer { justify-content: center; font-size: 13px; }
</style>
