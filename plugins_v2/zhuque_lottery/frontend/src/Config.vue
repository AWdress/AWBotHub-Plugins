<script setup>
// 朱雀 · 配置/管理界面（模块联邦暴露为 ./Config）。
// 平台注入 props { pluginId, host }；host: getConfig/saveConfig/callApi/toast/token。
// 两个页签：配置（左侧 11 分组 + 右侧明细）/ 战绩（个人信息 实时查 / 转账榜 / 大劫 / 骰子YDX）。
import { ref, reactive, onMounted, watch } from 'vue'
import IosSettings from '../../../_frontend/IosSettings.vue'
import { useHostUi } from '../../../_frontend/hostUi.js'
import HostField from '../../../_frontend/HostField.vue'

const props = defineProps({
  pluginId: { type: String, required: true },
  host: { type: Object, required: true },
  operate: { type: Boolean, default: false },
})
const { LoadingState, ErrorState, EmptyState, DataTable, confirm } = useHostUi(props.host)

const DEFAULTS = {
  message_style: 'poster',
  cookie: '', xcsrf: '', my_name: '我',
  enable_getinfo: true, getinfo_command: 'getinfo',
  enable_prizewheel: true, prizewheel_command: 'prizewheel', prize_tasks: 4,
  enable_betbonus: true, betbonus_command: 'betbonus',
  enable_firegenshin: false, firegenshin_interval: 20,
  enable_raiding: false, fanda_mode: 'off', fanxian: false,
  fanxian_probability: 1, fanxian_blacklist: '', raid_cd_minutes: 5,
  enable_redpocket: false, redpocket_max_retry: 20,
  enable_transform: false, transform_notification: false,
  transform_leaderboard: false, transform_payleaderboard: false,
  enable_ydx: false, ydx_dice_reveal: true, ydx_dice_bet: false,
  ydx_wwd_switch: false, ydx_start_count: 5, ydx_stop_count: 5,
  ydx_start_bouns: 500, ydx_bet_model: 'a',
  enable_card: false, card_command: 'card',
  card_id_1: '1', card_id_2: '2', card_id_3: '3', card_id_4: '4',
  owner_notify: true,
}

const GROUPS = [
  { key: 'cred', label: '凭据' },
  { key: 'getinfo', label: '个人查询', en: 'enable_getinfo' },
  { key: 'wheel', label: '大转盘', en: 'enable_prizewheel' },
  { key: 'betbonus', label: '倍投计算', en: 'enable_betbonus' },
  { key: 'fire', label: '魔法卡定时', en: 'enable_firegenshin' },
  { key: 'raid', label: '大劫反击', en: 'enable_raiding' },
  { key: 'redpocket', label: '红包雨', en: 'enable_redpocket' },
  { key: 'transform', label: '转账记录', en: 'enable_transform' },
  { key: 'ydx', label: '鳄鱼丼YDX', en: 'enable_ydx' },
  { key: 'card', label: '道具卡回收', en: 'enable_card' },
  { key: 'notify', label: '通知', en: 'owner_notify' },
]
const FANDA_MODES = [
  { v: 'off', l: '关闭' }, { v: 'lose', l: '仅被打输时反打' },
  { v: 'win', l: '仅被打赢时反打' }, { v: 'all', l: '都反打' },
]
const YDX_MODELS = [
  { v: 'a', l: 'A 打反' }, { v: 'b', l: 'B 打顺' }, { v: 'e', l: 'E 随机' }, { v: 's', l: 'S KDJ指标' },
]

const tab = ref(props.operate ? 'data' : 'settings')
const group = ref('cred')
const view = ref(props.operate ? 'transform' : 'info')  // 战绩子视图
const loading = ref(true)
const saving = ref(false)
const loadError = ref('')
const configReady = ref(false)
const cfg = reactive({ ...DEFAULTS })
const secretVisible = reactive({ cookie: false, xcsrf: false })

// 战绩数据
const infoLoading = ref(false)
const info = ref(null)
const infoError = ref('')
const fireTotal = ref(0)
const fireDate = ref('')
const transform = ref(null)
const raids = ref(null)
const ydx = ref(null)
const dataLoading = ref(false)
const dataErrors = reactive({ transform: '', raids: '', ydx: '' })
const confirmingClear = ref(false)
const clearing = ref(false)
const pages = reactive({ get: 1, pay: 1, transform: 1, raids: 1, ydx: 1 })
const leaderboardColumns = [
  { key: 'rank', label: '名次', numeric: true }, { key: 'name', label: '用户' },
  { key: 'total', label: '累计', numeric: true, format: value => fmtNum(value) }, { key: 'count', label: '次数', numeric: true },
]
const transformColumns = [
  { key: 'direction', label: '方向' }, { key: 'amount', label: '金额', numeric: true, format: value => fmtNum(Math.abs(value)) },
  { key: 'user_name', label: '对方', format: value => value || '—' }, { key: 'ts', label: '时间', format: value => fmtTime(value) },
]
const raidColumns = [
  { key: 'action', label: '类型', format: value => value === 'raiding' ? '主动打劫' : '被打劫' },
  { key: 'amount', label: '金额', numeric: true }, { key: 'count', label: '连打', numeric: true },
  { key: 'ts', label: '时间', format: value => fmtTime(value) },
]
const ydxColumns = [
  { key: 'die_point', label: '点数', numeric: true },
  { key: 'lottery_result', label: '结果', format: value => value === 'Big' ? '大' : value === 'Small' ? '小' : '?' },
  { key: 'bet_side', label: '下注方', format: value => value || '—' },
  { key: 'bet_amount', label: '下注', numeric: true, format: value => fmtNum(value) },
  { key: 'win_amount', label: '中奖', numeric: true }, { key: 'ts', label: '时间', format: value => fmtTime(value) },
]
function ranked(rows) { return (rows || []).map((row, index) => ({ ...row, rank: index + 1 })) }

onMounted(async () => {
  if (props.operate) {
    loading.value = false
    const path = String(props.host.route?.path || '/').slice(1)
    switchView(['info', 'transform', 'raids', 'ydx'].includes(path) ? path : 'transform')
    return
  }
  await loadConfig()
})

async function loadConfig() {
  if (saving.value) return
  loading.value = true
  configReady.value = false
  loadError.value = ''
  try {
    const saved = await props.host.getConfig()
    for (const field of Object.keys(secretVisible)) {
      if (saved?.[field] === '********') saved[field] = await props.host.revealSecret(field)
    }
    Object.assign(cfg, DEFAULTS, saved || {})
    cfg.message_style = cfg.message_style === 'receipt' ? 'receipt' : 'poster'
    configReady.value = true
  } catch (e) {
    loadError.value = '读取配置失败：' + (e.message || e)
    props.host.toast.error(loadError.value)
  } finally {
    loading.value = false
  }
}

async function save() {
  if (!configReady.value || saving.value) return
  saving.value = true
  try {
    await props.host.saveConfig({ ...cfg, message_style: cfg.message_style === 'receipt' ? 'receipt' : 'poster' })
    props.host.toast.success('配置已保存')
  } catch (e) {
    props.host.toast.error('保存失败：' + (e.message || e))
  } finally {
    saving.value = false
  }
}

// ── 战绩 ──
async function loadInfo() {
  infoLoading.value = true
  infoError.value = ''
  try {
    const r = await props.host.callApi('/info', { method: 'POST', body: {} })
    if (r.ok) {
      info.value = r.info || {}
      fireTotal.value = r.firegenshin_total || 0
      fireDate.value = r.firegenshin_last_date || ''
    } else {
      info.value = null
      infoError.value = r.message || '查询失败'
      props.host.toast.error(infoError.value)
    }
  } catch (e) { infoError.value = '查询失败：' + (e.message || e); props.host.toast.error(infoError.value) }
  finally { infoLoading.value = false }
}
async function loadTransform() {
  dataLoading.value = true
  dataErrors.transform = ''
  try { transform.value = await props.host.callApi('/transform') }
  catch (e) { dataErrors.transform = '读取失败：' + (e.message || e); props.host.toast.error(dataErrors.transform) }
  finally { dataLoading.value = false }
}
async function loadRaids() {
  dataLoading.value = true
  dataErrors.raids = ''
  try { raids.value = await props.host.callApi('/raids') }
  catch (e) { dataErrors.raids = '读取失败：' + (e.message || e); props.host.toast.error(dataErrors.raids) }
  finally { dataLoading.value = false }
}
async function loadYdx() {
  dataLoading.value = true
  dataErrors.ydx = ''
  try { ydx.value = await props.host.callApi('/ydx') }
  catch (e) { dataErrors.ydx = '读取失败：' + (e.message || e); props.host.toast.error(dataErrors.ydx) }
  finally { dataLoading.value = false }
}
async function clearData(type, label) {
  if (confirmingClear.value || clearing.value || dataLoading.value) return
  confirmingClear.value = true
  let approved = false
  try { approved = await confirm({ title: `清空${label}记录`, message: `清空${label}记录？此操作不可恢复。`, confirmText: '确定清空', cancelText: '保留记录', danger: true }) }
  finally { confirmingClear.value = false }
  if (!approved) return
  clearing.value = true
  try {
    await props.host.callApi('/clear', { method: 'POST', body: { type } })
    props.host.toast.success('已清空')
    if (type === 'transform') transform.value = null
    if (type === 'raids') raids.value = null
    if (type === 'ydx') ydx.value = null
    dataErrors[type] = ''
  } catch (e) { props.host.toast.error('清空失败：' + (e.message || e)) }
  finally { clearing.value = false }
}

function switchView(v) {
  if (props.operate && props.host.navigate && props.host.route?.path !== '/' + v) {
    props.host.navigate('/' + v).catch(error => props.host.toast.error('切换失败：' + error.message))
  }
  view.value = v
  if (v === 'info' && !info.value) loadInfo()
  if (v === 'transform' && !transform.value) loadTransform()
  if (v === 'raids' && !raids.value) loadRaids()
  if (v === 'ydx' && !ydx.value) loadYdx()
}
watch(() => props.host.route?.path, path => {
  if (!props.operate) return
  const value = String(path || '/').slice(1)
  switchView(['info', 'transform', 'raids', 'ydx'].includes(value) ? value : 'transform')
})
function switchTab(t) {
  tab.value = t
  if (t === 'data') switchView(view.value)
}
function fmtTime(ts) { return String(ts || '').replace('T', ' ').slice(0, 16) }
function fmtNum(n) { return Number(n || 0).toLocaleString() }
</script>

<template>
  <IosSettings>
  <div class="zq">
    <LoadingState v-if="loading" label="正在读取配置…" />
    <ErrorState v-else-if="loadError" title="配置读取失败" :message="loadError + '。读取成功前不能保存，以免覆盖原设置。'" retry-label="重新读取配置" @retry="loadConfig" />
    <template v-else>
      <div v-if="!operate" class="tabs" :style="{ '--zq-tab-index': tab === 'settings' ? 0 : 1 }" aria-label="朱雀页面">
        <button :class="['tab', { on: tab === 'settings' }]" :aria-pressed="tab === 'settings'" @click="switchTab('settings')">功能设置</button>
        <button :class="['tab', { on: tab === 'data' }]" :aria-pressed="tab === 'data'" @click="switchTab('data')">战绩记录</button>
      </div>

      <!-- ============ 配置 ============ -->
      <div v-if="!operate && tab === 'settings'" class="layout">
        <aside class="sidebar">
          <div class="side-title">功能分组</div>
          <button v-for="g in GROUPS" :key="g.key"
                  :class="['side-item', { on: group === g.key }]" :aria-pressed="group === g.key" @click="group = g.key">
            <span>{{ g.label }}</span>
            <span v-if="g.en && cfg[g.en]" class="dot"></span>
          </button>
        </aside>

        <div class="detail">
          <template v-if="group === 'cred'">
            <h3 class="det-title">凭据</h3>
            <section class="card">
              <label class="row"><span>Cookie</span><div class="secret-field"><input v-model="cfg.cookie" class="inp" :type="secretVisible.cookie ? 'text' : 'password'" placeholder="F12 里 zhuque.in 请求的整条 Cookie" /><button type="button" aria-label="显示或隐藏 Cookie" @click="secretVisible.cookie = !secretVisible.cookie"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></svg></button></div></label>
              <label class="row"><span>X-Csrf-Token</span><div class="secret-field"><input v-model="cfg.xcsrf" class="inp" :type="secretVisible.xcsrf ? 'text' : 'password'" placeholder="F12 请求头 x-csrf-token" /><button type="button" aria-label="显示或隐藏 X-Csrf-Token" @click="secretVisible.xcsrf = !secretVisible.xcsrf"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></svg></button></div></label>
              <HostField :host="host" name="my_name" :spec="{ type: 'string', label: '主人昵称' }" :value="cfg.my_name" @update="cfg.my_name = $event"><label class="row"><span>主人昵称</span><input v-model="cfg.my_name" class="inp" placeholder="用于生成打劫反击文案" /></label></HostField>
              <p class="tip">配好后可到「战绩 → 个人信息」点查询验证凭据是否有效。</p>
            </section>
          </template>

          <template v-else-if="group === 'getinfo'">
            <h3 class="det-title">个人查询</h3>
            <section class="card">
              <label class="row switch"><input v-model="cfg.enable_getinfo" type="checkbox" role="switch" /><span>启用个人信息查询</span></label>
              <label v-if="cfg.enable_getinfo" class="row"><span>查询命令词</span><input v-model="cfg.getinfo_command" class="inp" /></label>
            </section>
          </template>

          <template v-else-if="group === 'wheel'">
            <h3 class="det-title">大转盘</h3>
            <section class="card">
              <label class="row switch"><input v-model="cfg.enable_prizewheel" type="checkbox" role="switch" /><span>启用大转盘</span></label>
              <template v-if="cfg.enable_prizewheel">
                <label class="row"><span>大转盘命令词</span><input v-model="cfg.prizewheel_command" class="inp" /><span class="hint">用法 /命令词 次数</span></label>
                <label class="row"><span>并发任务数</span><input v-model.number="cfg.prize_tasks" class="inp sm" type="number" min="1" max="8" /></label>
              </template>
            </section>
          </template>

          <template v-else-if="group === 'betbonus'">
            <h3 class="det-title">倍投计算</h3>
            <section class="card">
              <label class="row switch"><input v-model="cfg.enable_betbonus" type="checkbox" role="switch" /><span>启用倍投起手表</span></label>
              <label v-if="cfg.enable_betbonus" class="row"><span>倍投命令词</span><input v-model="cfg.betbonus_command" class="inp" /><span class="hint">/命令词 本金 连输次数</span></label>
            </section>
          </template>

          <template v-else-if="group === 'fire'">
            <h3 class="det-title">魔法卡定时释放</h3>
            <section class="card">
              <label class="row switch"><input v-model="cfg.enable_firegenshin" type="checkbox" role="switch" /><span>启用魔法卡定时释放（每天一次，失败按间隔重试）</span></label>
              <label v-if="cfg.enable_firegenshin" class="row"><span>检查间隔</span><input v-model.number="cfg.firegenshin_interval" class="inp sm" type="number" min="5" max="240" /><span class="hint">分钟</span></label>
            </section>
          </template>

          <template v-else-if="group === 'raid'">
            <h3 class="det-title">大劫监听/反击</h3>
            <section class="card">
              <label class="row switch"><input v-model="cfg.enable_raiding" type="checkbox" role="switch" /><span>启用大劫监听/反击</span></label>
              <template v-if="cfg.enable_raiding">
                <label class="row"><span>自动反击模式</span><select v-model="cfg.fanda_mode" class="inp"><option v-for="o in FANDA_MODES" :key="o.v" :value="o.v">{{ o.l }}</option></select></label>
                <label class="row"><span>反打劫冷却</span><input v-model.number="cfg.raid_cd_minutes" class="inp sm" type="number" min="0" max="1440" /><span class="hint">分钟</span></label>
                <label class="row switch"><input v-model="cfg.fanxian" type="checkbox" role="switch" /><span>被打赢时概率返现</span></label>
                <template v-if="cfg.fanxian">
                  <label class="row"><span>返现概率</span><input v-model.number="cfg.fanxian_probability" class="inp sm" type="number" min="0" max="100" /><span class="hint">%</span></label>
                  <label class="row top"><span>返现黑名单</span><textarea v-model="cfg.fanxian_blacklist" class="inp" rows="2" placeholder="逗号分隔的 TGID，这些人不返现"></textarea></label>
                </template>
              </template>
            </section>
          </template>

          <template v-else-if="group === 'redpocket'">
            <h3 class="det-title">红包雨</h3>
            <section class="card">
              <label class="row switch"><input v-model="cfg.enable_redpocket" type="checkbox" role="switch" /><span>启用自动抢红包（监听群内朱雀红包，自动点回调抢灵石）</span></label>
              <label v-if="cfg.enable_redpocket" class="row"><span>最大重试</span><input v-model.number="cfg.redpocket_max_retry" class="inp sm" type="number" min="1" max="50" /></label>
            </section>
          </template>

          <template v-else-if="group === 'transform'">
            <h3 class="det-title">灵石转账记录</h3>
            <section class="card">
              <label class="row switch"><input v-model="cfg.enable_transform" type="checkbox" role="switch" /><span>启用灵石转账记录（监听群内转入/转出并记录）</span></label>
              <template v-if="cfg.enable_transform">
                <label class="row switch"><input v-model="cfg.transform_notification" type="checkbox" role="switch" /><span>转账通知（记录后在群里回一条，含累计/排名；关闭则只记录）</span></label>
                <label class="row switch"><input v-model="cfg.transform_leaderboard" type="checkbox" role="switch" /><span>转入榜（打赏总榜，需开转账通知）</span></label>
                <label class="row switch"><input v-model="cfg.transform_payleaderboard" type="checkbox" role="switch" /><span>转出榜（赏赐总榜，需开转账通知）</span></label>
                <p class="tip">榜单数据随时可在「战绩 → 转账」查看，与通知开关无关。</p>
              </template>
            </section>
          </template>

          <template v-else-if="group === 'ydx'">
            <h3 class="det-title">鳄鱼丼 YDX（骰子大小投注）</h3>
            <section class="card">
              <label class="row switch"><input v-model="cfg.enable_ydx" type="checkbox" role="switch" /><span>启用鳄鱼丼YDX（依赖bot文案/回调，需实盘校验，谨慎开启）</span></label>
              <template v-if="cfg.enable_ydx">
                <label class="row switch"><input v-model="cfg.ydx_dice_reveal" type="checkbox" role="switch" /><span>记录开奖结果</span></label>
                <label class="row switch"><input v-model="cfg.ydx_dice_bet" type="checkbox" role="switch" /><span>自动下注</span></label>
                <label class="row switch"><input v-model="cfg.ydx_wwd_switch" type="checkbox" role="switch" /><span>下注二级开关(wwd)：关闭时只计算不实际下注</span></label>
                <div class="grid">
                  <label class="row"><span>几连开始下注</span><input v-model.number="cfg.ydx_start_count" class="inp sm" type="number" min="0" max="9" /></label>
                  <label class="row"><span>最大追投次数</span><input v-model.number="cfg.ydx_stop_count" class="inp sm" type="number" min="1" max="10" /></label>
                  <label class="row"><span>起手金额</span><input v-model.number="cfg.ydx_start_bouns" class="inp sm" type="number" min="500" /></label>
                  <label class="row"><span>下注模型</span><select v-model="cfg.ydx_bet_model" class="inp"><option v-for="o in YDX_MODELS" :key="o.v" :value="o.v">{{ o.l }}</option></select></label>
                </div>
              </template>
            </section>
          </template>

          <template v-else-if="group === 'card'">
            <h3 class="det-title">道具卡回收</h3>
            <section class="card">
              <label class="row switch"><input v-model="cfg.enable_card" type="checkbox" role="switch" /><span>启用道具卡回收（.card 换灵石，需实盘校验，默认关）</span></label>
              <template v-if="cfg.enable_card">
                <label class="row"><span>回收命令词</span><input v-model="cfg.card_command" class="inp" /><span class="hint">/命令词 [卡号] [数量]</span></label>
                <div class="grid">
                  <label class="row"><span>改名卡ID</span><input v-model="cfg.card_id_1" class="inp sm" /></label>
                  <label class="row"><span>神佑7天卡ID</span><input v-model="cfg.card_id_2" class="inp sm" /></label>
                  <label class="row"><span>邀请卡ID</span><input v-model="cfg.card_id_3" class="inp sm" /></label>
                  <label class="row"><span>释放7天卡ID</span><input v-model="cfg.card_id_4" class="inp sm" /></label>
                </div>
              </template>
            </section>
          </template>

          <template v-else-if="group === 'notify'">
            <h3 class="det-title">通知</h3>
            <section class="card">
              <label class="row"><span>消息样式</span><select v-model="cfg.message_style" class="inp"><option value="poster">典藏海报</option><option value="receipt">简洁票据</option></select></label>
              <p class="tip">结果图片仅保留顶部摘要，正文放在同条消息图注；长名单仅展示前几名与总数。</p>
              <label class="row switch"><input v-model="cfg.owner_notify" type="checkbox" role="switch" /><span>推送给平台主人（抢红包/魔法卡释放/转账等事件）</span></label>
            </section>
          </template>

          <div class="savebar"><button class="btn primary lg" :disabled="saving" @click="save">{{ saving ? '保存中…' : '保存配置' }}</button></div>
        </div>
      </div>

      <!-- ============ 战绩 ============ -->
      <div v-show="tab === 'data'" class="pane">
        <div class="subtabs" :style="{ '--zq-tab-index': ['info','transform','raids','ydx'].indexOf(view) }" aria-label="战绩分类">
          <button :class="['stab', { on: view === 'info' }]" :aria-pressed="view === 'info'" @click="switchView('info')">个人信息</button>
          <button :class="['stab', { on: view === 'transform' }]" :aria-pressed="view === 'transform'" @click="switchView('transform')">转账</button>
          <button :class="['stab', { on: view === 'raids' }]" :aria-pressed="view === 'raids'" @click="switchView('raids')">大劫</button>
          <button :class="['stab', { on: view === 'ydx' }]" :aria-pressed="view === 'ydx'" @click="switchView('ydx')">骰子YDX</button>
        </div>

        <!-- 个人信息 -->
        <div v-show="view === 'info'">
          <div class="toolbar"><span class="grow"></span><button class="btn" :disabled="infoLoading" @click="loadInfo">{{ infoLoading ? '查询中…' : '刷新查询' }}</button></div>
          <LoadingState v-if="infoLoading" label="正在查询个人信息…" />
          <ErrorState v-else-if="infoError" title="个人信息查询失败" :message="infoError" @retry="loadInfo" />
          <EmptyState v-else-if="!info" title="尚未查询个人信息" description="点「刷新查询」实时拉取朱雀个人信息。" />
          <div v-else-if="info" class="cards">
            <div v-for="(v, k) in info" :key="k" class="stat">
              <div class="stat-l">{{ k }}</div><div class="stat-n">{{ v }}</div>
            </div>
            <div class="stat"><div class="stat-l">魔法卡累计</div><div class="stat-n">{{ fmtNum(fireTotal) }}</div></div>
            <div class="stat"><div class="stat-l">魔法卡上次</div><div class="stat-n sm">{{ fireDate || '—' }}</div></div>
          </div>
        </div>

        <!-- 转账 -->
        <div v-show="view === 'transform'">
          <div class="toolbar">
            <span v-if="transform" class="muted">打赏共 {{ fmtNum(transform.get_total) }} · 赏赐共 {{ fmtNum(transform.pay_total) }}</span>
            <span class="grow"></span>
            <button class="btn" @click="loadTransform">刷新</button>
            <button class="btn danger" @click="clearData('transform','转账')">清空</button>
          </div>
          <LoadingState v-if="dataLoading" label="正在读取转账记录…" />
          <ErrorState v-else-if="dataErrors.transform" title="转账记录读取失败" :message="dataErrors.transform" @retry="loadTransform" />
          <template v-else-if="transform">
            <div class="lbs">
              <div class="lb">
                <div class="lb-h">打赏榜（转入 TOP{{ transform.get_leaderboard.length }}）</div>
                <DataTable v-model:page="pages.get" :columns="leaderboardColumns" :rows="ranked(transform.get_leaderboard)" row-key="rank" caption="打赏榜" empty-title="暂无打赏记录" />
              </div>
              <div class="lb">
                <div class="lb-h">赏赐榜（转出 TOP{{ transform.pay_leaderboard.length }}）</div>
                <DataTable v-model:page="pages.pay" :columns="leaderboardColumns" :rows="ranked(transform.pay_leaderboard)" row-key="rank" caption="赏赐榜" empty-title="暂无赏赐记录" />
              </div>
            </div>
            <div class="hist-h">最近流水</div>
            <DataTable v-model:page="pages.transform" :columns="transformColumns" :rows="transform.recent || []" caption="最近转账流水" empty-title="暂无转账流水">
              <template #cell-direction="{ value }"><span :style="{ color: value === 'get' ? 'var(--success, #087758)' : 'var(--accent, #0063dc)' }">{{ value === 'get' ? '转入' : '转出' }}</span></template>
            </DataTable>
          </template>
          <EmptyState v-else title="暂无转账记录" description="点击刷新读取最新记录。" />
        </div>

        <!-- 大劫 -->
        <div v-show="view === 'raids'">
          <div class="toolbar"><span class="grow"></span><button class="btn" @click="loadRaids">刷新</button><button class="btn danger" @click="clearData('raids','大劫')">清空</button></div>
          <LoadingState v-if="dataLoading" label="正在读取大劫记录…" />
          <ErrorState v-else-if="dataErrors.raids" title="大劫记录读取失败" :message="dataErrors.raids" @retry="loadRaids" />
          <template v-else-if="raids">
            <div class="cards">
              <div class="stat"><div class="stat-l">主动打劫·获得</div><div class="stat-n" style="color:var(--success, #087758)">{{ fmtNum(raids.raiding.gain) }}</div></div>
              <div class="stat"><div class="stat-l">主动打劫·亏损</div><div class="stat-n" style="color:var(--danger, #bd2733)">{{ fmtNum(raids.raiding.loss) }}</div></div>
              <div class="stat"><div class="stat-l">被打劫·获得</div><div class="stat-n" style="color:var(--success, #087758)">{{ fmtNum(raids.beraided.gain) }}</div></div>
              <div class="stat"><div class="stat-l">被打劫·亏损</div><div class="stat-n" style="color:var(--danger, #bd2733)">{{ fmtNum(raids.beraided.loss) }}</div></div>
            </div>
            <div class="hist-h">最近记录</div>
            <DataTable v-model:page="pages.raids" :columns="raidColumns" :rows="raids.recent || []" caption="最近大劫记录" empty-title="暂无大劫记录">
              <template #cell-amount="{ value }"><span :style="{ color: value >= 0 ? 'var(--success, #087758)' : 'var(--danger, #bd2733)' }">{{ fmtNum(value) }}</span></template>
            </DataTable>
          </template>
          <EmptyState v-else title="暂无大劫记录" description="点击刷新读取最新记录。" />
        </div>

        <!-- 骰子 YDX -->
        <div v-show="view === 'ydx'">
          <div class="toolbar"><span class="grow"></span><button class="btn" @click="loadYdx">刷新</button><button class="btn danger" @click="clearData('ydx','骰子')">清空</button></div>
          <LoadingState v-if="dataLoading" label="正在读取骰子记录…" />
          <ErrorState v-else-if="dataErrors.ydx" title="骰子记录读取失败" :message="dataErrors.ydx" @retry="loadYdx" />
          <template v-else-if="ydx">
            <div class="cards">
              <div class="stat"><div class="stat-l">总局数</div><div class="stat-n">{{ ydx.total }}</div></div>
              <div class="stat"><div class="stat-l">大 / 小</div><div class="stat-n">{{ ydx.big }} / {{ ydx.small }}</div></div>
              <div class="stat"><div class="stat-l">下注共</div><div class="stat-n">{{ fmtNum(ydx.bet_total) }}</div></div>
              <div class="stat"><div class="stat-l">中奖共</div><div class="stat-n" style="color:var(--success, #087758)">{{ fmtNum(ydx.win_total) }}</div></div>
            </div>
            <div class="hist-h">最近开奖</div>
            <DataTable v-model:page="pages.ydx" :columns="ydxColumns" :rows="ydx.recent || []" caption="最近骰子开奖" empty-title="暂无骰子开奖记录">
              <template #cell-win_amount="{ value }"><span :style="{ color: value > 0 ? 'var(--success, #087758)' : '' }">{{ fmtNum(value) }}</span></template>
            </DataTable>
          </template>
          <EmptyState v-else title="暂无骰子开奖记录" description="点击刷新读取最新记录。" />
        </div>
      </div>
    </template>
  </div>
</IosSettings>
</template>

<style scoped>
/* User-pinned iOS grouped settings; shared tokens own theme and material.
   THESIS: configure each Zhuque feature, then inspect its live results.
   OWN-WORLD: iOS grouped rows, rounded switches, restrained platform accents.
   STORY: select a feature, adjust its existing fields, save, then query records.
   FIRST VIEWPORT: two sliding segments; 150px feature rail and credential group.
   FORM: the user's established iOS settings direction; no new direction selection.
   FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance */
.zq { display: flex; flex-direction: column; gap: 24px; min-width: 0; color: var(--ios-text); }
.tabs, .subtabs { position: relative; isolation: isolate; display: grid; gap: 4px; padding: 4px; border: 1px solid var(--ios-line); border-radius: 16px; background: var(--ios-inset); }
.tabs { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.tabs::before, .subtabs::before { content: ''; position: absolute; inset: 4px auto 4px 4px; border-radius: 11px; background: var(--ios-control); box-shadow: 0 2px 5px rgb(0 0 0 / .08); transform: translateX(calc(var(--zq-tab-index) * (100% + 4px))); transition: transform var(--ios-duration) var(--ios-ease); z-index: -1; }
.tabs::before { width: calc((100% - 12px) / 2); }
.tab, .stab { min-width: 0; min-height: 44px; padding: 9px 12px; border: 0; border-radius: 11px; background: transparent; color: var(--ios-secondary); cursor: pointer; }
.tab.on, .stab.on { color: var(--ios-text); font-weight: 650; }
.layout { display: grid; grid-template-columns: 150px minmax(0, 1fr); gap: 24px; align-items: start; min-width: 0; }
.sidebar { display: flex; flex-direction: column; gap: 4px; min-width: 0; padding: 6px; border: 1px solid var(--ios-line); border-radius: 18px; background: var(--ios-inset); }
.side-title { padding: 6px 10px 8px; color: var(--ios-secondary); font-size: 12px; }
.side-item { display: flex; align-items: center; justify-content: space-between; gap: 8px; min-height: 44px; padding: 9px 10px; border: 0; border-radius: 12px; background: transparent; color: var(--ios-secondary); text-align: left; cursor: pointer; }
.side-item:hover { color: var(--ios-text); background: var(--ios-control); }
.side-item.on { color: var(--ios-text); background: var(--ios-control); font-weight: 600; }
.dot { flex: 0 0 auto; width: 6px; height: 6px; border-radius: 50%; background: var(--success, #087758); }
.detail { display: flex; flex-direction: column; gap: 16px; min-width: 0; }
.det-title { margin: 0; color: var(--ios-text); font-size: 16px; font-weight: 650; line-height: 1.5; letter-spacing: -.015em; }
.pane { display: flex; flex-direction: column; gap: 20px; min-width: 0; }
.card { display: flex; flex-direction: column; min-width: 0; padding: 4px 20px; border: 1px solid var(--ios-line); border-radius: 20px; background: var(--ios-surface); }
.grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 20px; }
.row { display: flex; align-items: center; flex-wrap: wrap; gap: 12px 16px; min-height: 74px; padding: 16px 0; }
.row + .row { border-top: 1px solid var(--ios-line); }
.row.top { align-items: flex-start; flex-direction: column; gap: 8px; }
.row > span:first-child { flex: 0 0 114px; min-width: 0; color: var(--ios-text); }
.row.top > span:first-child { flex: none; }
.row.switch { flex-direction: row-reverse; flex-wrap: nowrap; justify-content: space-between; gap: 20px; cursor: pointer; }
.row.switch span { flex: 1; min-width: 0; line-height: 1.7; }
.hint { min-width: 0 !important; color: var(--ios-secondary); font-size: 12px; line-height: 1.7; }
.tip { margin: 0; padding-bottom: 16px; max-width: 72ch; color: var(--ios-secondary); font-size: 12px; line-height: 1.75; overflow-wrap: anywhere; }
.secret-field { position: relative; flex: 1; min-width: 0; }
.secret-field .inp { width: 100%; padding-right: 52px; }
.secret-field button { position: absolute; right: 1px; top: 1px; display: grid; place-items: center; width: 44px; height: calc(100% - 2px); border: 0; border-radius: 11px; background: transparent; color: var(--ios-secondary); cursor: pointer; }
.secret-field button:hover { color: var(--ios-text); }
.secret-field svg { width: 20px; fill: none; stroke: currentColor; stroke-width: 1.8; }
.inp { flex: 1; min-width: 0; width: 100%; min-height: 44px; padding: 10px 12px; border: 1px solid var(--ios-line); border-radius: 12px; background: var(--ios-inset); color: var(--ios-text); transition: border-color var(--ios-fast) ease; }
.inp:focus { border-color: var(--accent, #0063dc); }
.inp.sm { flex: 0 0 100px; width: 100px; text-align: right; }
textarea.inp { resize: vertical; line-height: 1.7; }
select.inp { cursor: pointer; }
.row.switch input { appearance: none; -webkit-appearance: none; position: relative; flex: 0 0 50px; width: 50px; height: 30px; margin: 0; border: 1px solid var(--ios-line); border-radius: 999px; background: var(--ios-inset); cursor: pointer; transition: background-color var(--ios-fast) ease; }
.row.switch input::before { content: ''; position: absolute; top: 2px; left: 2px; width: 24px; height: 24px; border-radius: 50%; background: #fff; box-shadow: 0 2px 4px rgb(0 0 0 / .2); transition: transform var(--ios-duration) var(--ios-ease); }
.row.switch input:checked { border-color: transparent; background: var(--ios-accent); }
.row.switch input:checked::before { transform: translateX(20px); }
.btn { min-height: 44px; padding: 10px 18px; border: 1px solid var(--ios-line); border-radius: 14px; background: var(--ios-control); color: var(--ios-text); font-weight: 500; cursor: pointer; }
.btn:hover:not(:disabled) { border-color: var(--accent, #0063dc); }
.btn.primary { min-width: 132px; border-color: transparent; background: var(--ios-accent); color: #fff; font-weight: 600; }
.btn.primary:hover:not(:disabled) { filter: brightness(1.08); }
.btn.danger { color: var(--danger, #bd2733); }
.btn.danger:hover:not(:disabled) { border-color: var(--danger, #bd2733); }
.btn:disabled { opacity: .5; cursor: not-allowed; }
.savebar { display: flex; justify-content: flex-end; padding-top: 8px; }
.subtabs { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.subtabs::before { width: calc((100% - 20px) / 4); }
.stab { padding-inline: 8px; font-size: 13px; }
.toolbar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 0 0 16px; }
.grow { flex: 1; }
.cards { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); overflow: hidden; border: 1px solid var(--ios-line); border-radius: 18px; background: var(--ios-surface); }
.stat { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 8px 16px; min-width: 0; padding: 16px; border-bottom: 1px solid var(--ios-line); }
.stat-l { color: var(--ios-secondary); font-size: 12px; }
.stat-n { min-width: 0; color: var(--ios-text); font-size: 16px; font-weight: 600; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.stat-n.sm { font-size: 13px; font-weight: 500; }
.lbs { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px; margin-bottom: 20px; }
.lb { min-width: 0; padding: 16px; border: 1px solid var(--ios-line); border-radius: 18px; background: var(--ios-surface); }
.lb-h, .hist-h { margin-bottom: 12px; color: var(--ios-text); font-size: 14px; font-weight: 650; }
.hist-h { margin-top: 20px; }
.zq-table-wrap { max-width: 100%; min-width: 0; overflow: auto; border: 1px solid var(--ios-line); border-radius: 14px; background: var(--ios-surface); scrollbar-width: thin; scrollbar-color: var(--border-light, #b9bec9) transparent; }
.lb .zq-table-wrap { border: 0; border-radius: 0; background: transparent; }
.tbl { width: 100%; border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; }
.tbl th, .tbl td { padding: 12px; border-bottom: 1px solid var(--ios-line); text-align: left; white-space: nowrap; }
.tbl th { color: var(--ios-secondary); font-size: 12px; font-weight: 500; background: var(--ios-inset); }
.tbl td { color: var(--ios-text); }
.tbl tbody tr:last-child td { border-bottom: 0; }
.tbl td:nth-child(2) { max-width: 240px; white-space: normal; overflow-wrap: anywhere; }
.rank { width: 32px; color: var(--ios-secondary); }
.empty { padding: 40px 20px; border: 1px solid var(--ios-line); border-radius: 18px; background: var(--ios-surface); color: var(--ios-secondary); text-align: center; }
.muted { color: var(--ios-secondary); font-size: 12px; }
:global(html[data-theme='transparent'] .zq .card),
:global(html[data-theme='transparent'] .zq .cards),
:global(html[data-theme='transparent'] .zq .lb),
:global(html[data-theme='transparent'] .zq .empty) { backdrop-filter: blur(var(--glass-blur, 16px)) saturate(var(--glass-saturation, 155%)); -webkit-backdrop-filter: blur(var(--glass-blur, 16px)) saturate(var(--glass-saturation, 155%)); }
@container (max-width: 640px) {
  .zq { gap: 20px; }
  .layout { grid-template-columns: minmax(0, 1fr); gap: 20px; }
  .sidebar { flex-direction: row; flex-wrap: wrap; gap: 4px; padding: 5px; border-radius: 16px; }
  .side-title { display: none; }
  .side-item { flex: 1 1 auto; justify-content: center; min-height: 40px; padding: 8px 10px; font-size: 13px; }
  .card { padding-inline: 16px; }
  .row:not(.switch) { align-items: flex-start; flex-direction: column; gap: 8px; }
  .row:not(.switch) > span:first-child { flex: none; }
  .row .secret-field { flex: none; width: 100%; }
  .inp { font-size: 16px; }
  .inp.sm { flex: none; width: 130px; }
  .grid, .lbs { grid-template-columns: minmax(0, 1fr); }
  .subtabs .stab { padding-inline: 4px; font-size: 12px; }
  .savebar .primary { width: 100%; }
  .cards { grid-template-columns: minmax(0, 1fr); }
}
@media (forced-colors: active) {
  .row.switch input { appearance: auto !important; }
  .row.switch input::before { display: none; }
  .tabs::before, .subtabs::before { border: 2px solid Highlight; }
}
</style>
