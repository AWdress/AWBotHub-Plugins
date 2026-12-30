import { importShared } from './__federation_fn_import-JrT3xvdd.js';

const _export_sfc = (sfc, props) => {
  const target = sfc.__vccOpts || sfc;
  for (const [key, val] of props) {
    target[key] = val;
  }
  return target;
};

const {renderSlot:_renderSlot,openBlock:_openBlock$1,createElementBlock:_createElementBlock$1} = await importShared('vue');


const _hoisted_1$1 = { class: "aw-ios-settings" };


const _sfc_main$1 = {
  __name: 'IosSettings',
  setup(__props) {

// Shared presentation only. The plugin retains its own state, APIs and actions.

return (_ctx, _cache) => {
  return (_openBlock$1(), _createElementBlock$1("div", _hoisted_1$1, [
    _renderSlot(_ctx.$slots, "default", {}, undefined, true)
  ]))
}
}

};
const IosSettings = /*#__PURE__*/_export_sfc(_sfc_main$1, [['__scopeId',"data-v-3b88f062"]]);

const {computed: computed$1,defineComponent,h,watch: watch$1} = await importShared('vue');

// Resolve per mounted surface: never retain a host or its dialogs across logins.
// Older platforms keep working; current platforms render their own components.
const LoadingFallback = defineComponent({
  props: { label: { type: String, default: '正在加载…' } },
  setup: props => () => h('div', { class: 'aw-plugin-state', role: 'status', 'aria-live': 'polite' }, props.label),
});
const EmptyFallback = defineComponent({
  props: { title: { type: String, default: '暂无数据' }, description: String },
  setup: (props, { slots }) => () => h('div', { class: 'aw-plugin-state' }, [
    h('strong', props.title), props.description && h('p', props.description), slots.default?.(),
  ]),
});
const ErrorFallback = defineComponent({
  props: { title: { type: String, default: '操作未完成' }, message: String, busy: Boolean,
    retryable: { type: Boolean, default: true }, retryLabel: { type: String, default: '重试' } },
  emits: ['retry'],
  setup: (props, { emit, slots }) => () => h('div', { class: 'aw-plugin-state aw-plugin-error', role: 'alert' }, [
    h('strong', props.title), props.message && h('p', props.message),
    props.retryable && h('button', { type: 'button', class: 'btn', disabled: props.busy, onClick: () => emit('retry') }, props.retryLabel),
    slots.default?.(),
  ]),
});

function pageNumber(value, fallback = 1) {
  const number = Number(value);
  return Number.isFinite(number) ? Math.max(1, Math.floor(number)) : fallback
}

// Used only when an older host does not yet expose DataTable. Slots, escaping,
// page events and server-side semantics match the public UI toolbox contract.
const TableFallback = defineComponent({
  props: { columns: { type: Array, default: () => [] }, rows: { type: Array, default: () => [] },
    rowKey: { type: [String, Function], default: 'id' }, page: { type: Number, default: 1 },
    pageSize: { type: Number, default: 20 }, total: Number, serverSide: Boolean,
    loading: Boolean, error: String, caption: { type: String, default: '数据列表' },
    emptyTitle: { type: String, default: '暂无数据' } },
  emits: ['update:page', 'page-change', 'retry'],
  setup(props, { emit, slots }) {
    const size = computed$1(() => Math.min(200, pageNumber(props.pageSize, 20)));
    const total = computed$1(() => props.serverSide ? Math.max(0, Number(props.total ?? props.rows.length) || 0) : props.rows.length);
    const pages = computed$1(() => Math.max(1, Math.ceil(total.value / size.value)));
    const page = computed$1(() => Math.min(pages.value, pageNumber(props.page)));
    const change = next => {
      const value = Math.max(1, Math.min(pages.value, next));
      if (value === props.page) return
      emit('update:page', value);
      emit('page-change', { page: value, pageSize: size.value });
    };
    watch$1(() => [props.page, pages.value, size.value], () => {
      if (page.value !== props.page) change(page.value);
    }, { immediate: true });
    return () => {
      if (props.error) return h(ErrorFallback, { message: props.error, busy: props.loading, onRetry: () => emit('retry') })
      if (props.loading && !props.rows.length) return h(LoadingFallback)
      if (!props.rows.length) return h(EmptyFallback, { title: props.emptyTitle }, { default: slots.empty })
      const start = (page.value - 1) * size.value;
      const rows = props.serverSide ? props.rows : props.rows.slice(start, start + size.value);
      return h('div', { class: 'aw-plugin-table', 'aria-busy': props.loading }, [
        h('div', { class: 'aw-plugin-table-scroll', role: 'region', 'aria-label': props.caption, tabindex: 0 }, [
          h('table', [h('caption', props.caption), h('thead', [h('tr', props.columns.map(column => h('th', { scope: 'col' }, column.label || column.key)))]),
            h('tbody', rows.map((row, index) => h('tr', { key: typeof props.rowKey === 'function' ? props.rowKey(row) : row?.[props.rowKey] ?? start + index },
              props.columns.map(column => h('td', { 'data-label': column.label || column.key, class: { numeric: column.numeric } },
                slots[`cell-${column.key}`]?.({ row, value: row?.[column.key], index })
                  ?? String(typeof column.format === 'function' ? column.format(row?.[column.key], row) : row?.[column.key] ?? '—'))))))]),
        ]),
        h('nav', { class: 'aw-plugin-pagination', 'aria-label': `${props.caption}分页` }, [
          h('span', `共 ${total.value} 条`),
          h('button', { type: 'button', class: 'btn', disabled: props.loading || page.value <= 1, onClick: () => change(page.value - 1) }, '上一页'),
          h('span', { 'aria-live': 'polite' }, `${page.value} / ${pages.value}`),
          h('button', { type: 'button', class: 'btn', disabled: props.loading || page.value >= pages.value, onClick: () => change(page.value + 1) }, '下一页'),
        ]),
      ])
    }
  },
});

function useHostUi(host) {
  const ui = host?.ui || {};
  return Object.freeze({
    LoadingState: ui.LoadingState || LoadingFallback,
    ErrorState: ui.ErrorState || ErrorFallback,
    EmptyState: ui.EmptyState || EmptyFallback,
    DataTable: ui.DataTable || TableFallback,
    async confirm(options = {}) {
      if (typeof host?.confirm === 'function') return (await host.confirm(options)) === true
      // A missing/closed confirmation never authorizes a mutation.
      if (typeof window === 'undefined' || typeof window.confirm !== 'function') return false
      return window.confirm([options.title, options.message].filter(Boolean).join('\n\n')) === true
    },
  })
}

const {unref:_unref,openBlock:_openBlock,createBlock:_createBlock,createCommentVNode:_createCommentVNode,createElementVNode:_createElementVNode,createElementBlock:_createElementBlock,normalizeClass:_normalizeClass,toDisplayString:_toDisplayString,normalizeStyle:_normalizeStyle,vShow:_vShow,withDirectives:_withDirectives,renderList:_renderList,Fragment:_Fragment,vModelText:_vModelText,vModelDynamic:_vModelDynamic,vModelSelect:_vModelSelect,vModelCheckbox:_vModelCheckbox,createTextVNode:_createTextVNode,isRef:_isRef,resolveDynamicComponent:_resolveDynamicComponent,withCtx:_withCtx,createVNode:_createVNode} = await importShared('vue');


const _hoisted_1 = { class: "ap-ios-awp" };
const _hoisted_2 = {
  key: 0,
  class: "ap-ios-workspace-heading"
};
const _hoisted_3 = { class: "ap-ios-tabs" };
const _hoisted_4 = { class: "ap-ios-pane" };
const _hoisted_5 = { class: "ap-ios-card" };
const _hoisted_6 = { class: "ap-ios-run-row" };
const _hoisted_7 = ["disabled"];
const _hoisted_8 = ["disabled"];
const _hoisted_9 = ["disabled"];
const _hoisted_10 = {
  key: 3,
  class: "ap-ios-metaline"
};
const _hoisted_11 = { class: "ap-ios-muted" };
const _hoisted_12 = { class: "ap-ios-muted" };
const _hoisted_13 = { class: "ap-ios-muted" };
const _hoisted_14 = { class: "ap-ios-muted" };
const _hoisted_15 = {
  key: 4,
  class: "ap-ios-output"
};
const _hoisted_16 = { class: "ap-ios-stats" };
const _hoisted_17 = { class: "ap-ios-stat" };
const _hoisted_18 = { class: "ap-ios-stat-n" };
const _hoisted_19 = { class: "ap-ios-stat" };
const _hoisted_20 = { class: "ap-ios-stat-n" };
const _hoisted_21 = { class: "ap-ios-stat" };
const _hoisted_22 = { class: "ap-ios-stat-n" };
const _hoisted_23 = {
  key: 0,
  class: "ap-ios-stat"
};
const _hoisted_24 = {
  key: 1,
  class: "ap-ios-stat"
};
const _hoisted_25 = {
  key: 0,
  class: "ap-ios-card"
};
const _hoisted_26 = { class: "ap-ios-metaline" };
const _hoisted_27 = { class: "ap-ios-muted" };
const _hoisted_28 = { class: "ap-ios-muted" };
const _hoisted_29 = { class: "ap-ios-muted" };
const _hoisted_30 = {
  key: 1,
  class: "ap-ios-layout"
};
const _hoisted_31 = { class: "ap-ios-sidebar" };
const _hoisted_32 = ["onClick"];
const _hoisted_33 = {
  key: 0,
  class: "ap-ios-dot"
};
const _hoisted_34 = { class: "ap-ios-detail" };
const _hoisted_35 = { class: "ap-ios-card" };
const _hoisted_36 = { class: "ap-ios-grid" };
const _hoisted_37 = { class: "ap-ios-row" };
const _hoisted_38 = { class: "ap-ios-row" };
const _hoisted_39 = { class: "ap-ios-row" };
const _hoisted_40 = { class: "ap-ios-secret-field" };
const _hoisted_41 = ["type"];
const _hoisted_42 = ["aria-label"];
const _hoisted_43 = { class: "ap-ios-row" };
const _hoisted_44 = ["value"];
const _hoisted_45 = { class: "ap-ios-row" };
const _hoisted_46 = { class: "ap-ios-card" };
const _hoisted_47 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_48 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_49 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_50 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_51 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_52 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_53 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_54 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_55 = { class: "ap-ios-card" };
const _hoisted_56 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_57 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_58 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_59 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_60 = { class: "ap-ios-card" };
const _hoisted_61 = { class: "ap-ios-grid" };
const _hoisted_62 = { class: "ap-ios-row" };
const _hoisted_63 = { class: "ap-ios-row" };
const _hoisted_64 = { class: "ap-ios-fld" };
const _hoisted_65 = { class: "ap-ios-chips" };
const _hoisted_66 = ["checked", "onChange"];
const _hoisted_67 = { class: "ap-ios-fid" };
const _hoisted_68 = { class: "ap-ios-row ap-ios-top" };
const _hoisted_69 = { class: "ap-ios-card" };
const _hoisted_70 = { class: "ap-ios-card" };
const _hoisted_71 = { class: "ap-ios-row ap-ios-top" };
const _hoisted_72 = { class: "ap-ios-row ap-ios-top" };
const _hoisted_73 = { class: "ap-ios-row ap-ios-top" };
const _hoisted_74 = { class: "ap-ios-card" };
const _hoisted_75 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_76 = { class: "ap-ios-grid" };
const _hoisted_77 = { class: "ap-ios-row" };
const _hoisted_78 = { class: "ap-ios-row" };
const _hoisted_79 = { class: "ap-ios-row" };
const _hoisted_80 = { class: "ap-ios-row" };
const _hoisted_81 = { class: "ap-ios-row" };
const _hoisted_82 = { class: "ap-ios-row" };
const _hoisted_83 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_84 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_85 = { class: "ap-ios-card" };
const _hoisted_86 = { class: "ap-ios-row ap-ios-top" };
const _hoisted_87 = { class: "ap-ios-row ap-ios-top" };
const _hoisted_88 = { class: "ap-ios-card" };
const _hoisted_89 = { class: "ap-ios-row" };
const _hoisted_90 = { class: "ap-ios-row ap-ios-top" };
const _hoisted_91 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_92 = { class: "ap-ios-card" };
const _hoisted_93 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_94 = { class: "ap-ios-grid" };
const _hoisted_95 = { class: "ap-ios-row" };
const _hoisted_96 = { class: "ap-ios-row" };
const _hoisted_97 = { class: "ap-ios-row" };
const _hoisted_98 = { class: "ap-ios-row ap-ios-switch" };
const _hoisted_99 = { class: "ap-ios-card" };
const _hoisted_100 = { class: "ap-ios-row ap-ios-top" };
const _hoisted_101 = { class: "ap-ios-row" };
const _hoisted_102 = { class: "ap-ios-savebar" };
const _hoisted_103 = ["disabled"];
const _hoisted_104 = { class: "ap-ios-pane" };
const _hoisted_105 = { class: "ap-ios-subtabs" };
const _hoisted_106 = { class: "ap-ios-toolbar" };
const _hoisted_107 = {
  key: 0,
  class: "ap-ios-muted"
};
const _hoisted_108 = ["disabled"];
const _hoisted_109 = ["href"];
const _hoisted_110 = { key: 1 };
const _hoisted_111 = {
  key: 2,
  class: "ap-ios-dot",
  style: {"margin-left":"6px"},
  "aria-label": "未读"
};
const _hoisted_112 = {
  key: 2,
  class: "ap-ios-pane"
};
const _hoisted_113 = { class: "ap-ios-card" };
const _hoisted_114 = { class: "ap-ios-run-row" };
const _hoisted_115 = {
  key: 0,
  class: "ap-ios-muted"
};
const _hoisted_116 = ["disabled"];
const _hoisted_117 = {
  key: 0,
  class: "ap-ios-card"
};
const _hoisted_118 = { class: "ap-ios-pane" };
const _hoisted_119 = {
  key: 0,
  class: "ap-ios-logbox"
};

const {ref,reactive,computed,onMounted,onUnmounted,watch} = await importShared('vue');


const _sfc_main = {
  __name: 'Config',
  props: {
  pluginId: { type: String, required: true },
  host: { type: Object, required: true },
  workspace: { type: Boolean, default: false },
},
  setup(__props) {

// AWPulse 色花堂助手 · 配置/管理界面（模块联邦暴露为 ./Config）。
// 平台注入 props { pluginId, host }；host: getConfig/saveConfig/callApi/toast/token。
// 页签：运行状态 / 设置(左分组+右明细) / 记录 / Cookie / 日志。
const props = __props;
const { LoadingState, ErrorState, EmptyState, DataTable, confirm } = useHostUi(props.host);
const CronInput = computed(() => props.host.ui.CronInput);

const LEGACY_AI_KEYS = ['ai_api_type', 'ai_api_url', 'ai_api_key', 'ai_model', 'ai_temperature', 'ai_max_tokens', 'ai_timeout', 'ai_proxy'];

// Discuz 论坛固定的安全提问（值为字符串，与后端一致）。
const SECURITY_QUESTIONS = [
  { v: '0', l: '不设置安全提问' },
  { v: '1', l: '母亲的名字' },
  { v: '2', l: '爷爷的名字' },
  { v: '3', l: '父亲出生的城市' },
  { v: '4', l: '您其中一位老师的名字' },
  { v: '5', l: '您个人计算机的型号' },
  { v: '6', l: '您最喜欢的餐馆名称' },
  { v: '7', l: '驾驶执照最后四位数字' },
];

// 配置分组（左侧导航）。en=对应启用开关键（有则显示启用小圆点）。
const GROUPS = [
  { key: 'account', label: '账号' },
  { key: 'features', label: '功能开关' },
  { key: 'reply', label: '回复设置', en: 'enable_auto_reply' },
  { key: 'autopost', label: '自动发帖', en: 'enable_auto_post' },
  { key: 'ai', label: 'AI 设置', en: 'enable_ai_reply' },
  { key: 'schedule', label: '定时/通知' },
  { key: 'net', label: '代理/浏览器' },
];

// 与后端 DEFAULTS 对齐（深合并，含嵌套对象）。
const DEFAULTS = {
  base_url: 'https://sehuatang.org/', username: '', password: '',
  security_question_id: '0', security_answer: '', headless: true,
  enable_auto_reply: true, enable_daily_checkin: true, enable_smart_reply: true,
  enable_ai_reply: false, enable_ai_post_filter: true, enable_auto_post: false,
  enable_random_delay: false,
  enable_test_mode: false, enable_test_checkin: false, enable_test_reply: false, enable_test_post: false,
  skip_admin_posts: true, max_replies_per_day: 3, reply_interval: [60, 120],
  schedule_cron: '', schedule_times: ['03:00', '09:00', '15:00', '21:00'], schedule_time: '03:00',
  notify: true,
  target_forums: ['fid=141'],
  reply_templates: ['谢谢楼主分享！', '感谢分享，收藏了！'],
  skip_keywords: ['公告', '通知', '规则', '版规', '置顶', '热门', '2024年永久访问本站方法', 'APP下载', '白名单', '邀请码', '访问方法', '屏蔽', '封禁', '违规', '删除', '警告', '发布器', '最新方法', '申诉', '二次验证', '禁止申诉', '高薪', '招聘'],
  skip_prefixes: ['【公告】', '【通知】', '【规则】', '【版规】', '公告:', '通知:', '规则:', '版规:'],
  admin_usernames: ['admin', '管理员', '版主'],
  auto_post: {
    enabled: false, target_fid: 139, category_id: null, post_folder: 'novels', posted_folder: 'posted',
    post_interval: 300, max_posts_per_day: 5, content_preview_length: 500, move_after_post: true, skip_posted_files: true,
  },
  ai_system_prompt: '你是一个论坛用户，需要根据帖子标题和内容生成简短的回复。回复要自然、简洁，不超过50字。',
  ai_reply_reject_markers: '',
  proxy: { enabled: false, http_proxy: '', https_proxy: '', no_proxy: 'localhost,127.0.0.1', use_for_browser: false },
  browser_headers: { user_agent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36', accept_language: 'zh-CN,zh;q=0.9,en;q=0.8' },
};

function deepMerge(base, over) {
  const out = Array.isArray(base) ? [...base] : { ...base };
  for (const k in (over || {})) {
    const bv = base ? base[k] : undefined;
    const ov = over[k];
    if (ov && typeof ov === 'object' && !Array.isArray(ov) && bv && typeof bv === 'object' && !Array.isArray(bv)) {
      out[k] = deepMerge(bv, ov);
    } else if (ov !== undefined) {
      out[k] = ov;
    }
  }
  return out
}

const tab = ref('run');
const group = ref('account');
const loading = ref(true);
const loadError = ref('');
const saving = ref(false);
const running = ref(false);
const stopping = ref(false);
const passwordVisible = ref(false);
const cfg = reactive(JSON.parse(JSON.stringify(DEFAULTS)));

// 运行状态
const status = ref({});
const statusConfirmed = ref(false);
const statusReading = ref(false);
const statusError = ref('');
let statusTimer = null;
let statusRefreshTimer = null;
let alive = true;
// 记录
const recTab = ref('replies');
const posts = ref([]);
const replies = ref([]);
const messages = ref({ messages: [], total: 0, unread: 0, timestamp: null });
const recLoading = ref(false);
const recPage = ref(1);
const recError = ref('');
const recordRequests = { replies: 0, posts: 0, messages: 0 };
const recordRows = computed(() => recTab.value === 'replies' ? replies.value : recTab.value === 'posts' ? posts.value : messages.value.messages || []);
const recordColumns = computed(() => [{key: 'title', label: recTab.value === 'replies' ? '帖子' : '标题'}, {key: recTab.value === 'posts' ? 'file' : 'content', label: recTab.value === 'posts' ? '文件' : recTab.value === 'replies' ? '回复内容' : '内容'}, {key: 'time', label: '时间'}]);
watch(recTab, () => { recPage.value = 1; recError.value = ''; });
const refreshingMsg = ref(false);
// Cookie
const cookie = ref({});
const cookieImport = ref('');
// 日志
const logs = ref([]);
let logTimer = null;
// ── 行文本 <-> 数组（每行一项） ──
function lineModel(key) {
  return computed({
    get: () => (cfg[key] || []).join('\n'),
    set: (v) => { cfg[key] = v.split('\n').map(s => s.trim()).filter(Boolean); },
  })
}
const templatesText = lineModel('reply_templates');
const keywordsText = lineModel('skip_keywords');
const prefixesText = lineModel('skip_prefixes');
const adminsText = lineModel('admin_usernames');
const timesText = lineModel('schedule_times');
const replyMin = computed({ get: () => cfg.reply_interval[0], set: v => { cfg.reply_interval[0] = Number(v); } });
const replyMax = computed({ get: () => cfg.reply_interval[1], set: v => { cfg.reply_interval[1] = Number(v); } });

// 目标版块：已知版块用勾选(fid -> 名称)，另留「自定义」文本框补充列表外的 fid。
const knownForums = computed(() => Object.entries(cfg.forum_names || {}).map(([v, l]) => ({ v, l })));
function toggleForum(fid) {
  const arr = cfg.target_forums || (cfg.target_forums = []);
  const i = arr.indexOf(fid);
  if (i >= 0) arr.splice(i, 1); else arr.push(fid);
}
// 只暴露「不在已知列表里」的额外 fid，避免与勾选互相覆盖。
const customForumsText = computed({
  get: () => (cfg.target_forums || []).filter(f => !(f in (cfg.forum_names || {}))).join('\n'),
  set: (v) => {
    const known = (cfg.target_forums || []).filter(f => f in (cfg.forum_names || {}));
    const custom = v.split('\n').map(s => s.trim()).filter(Boolean);
    cfg.target_forums = [...known, ...custom];
  },
});

async function loadConfig() {
  loading.value = true; loadError.value = '';
  try {
    if (!props.workspace) {
    const saved = await props.host.getConfig();
    if (saved?.password === '********') saved.password = await props.host.revealSecret('password');
    Object.assign(cfg, deepMerge(DEFAULTS, saved || {}));
    LEGACY_AI_KEYS.forEach(key => delete cfg[key]);
    if (cfg.proxy) delete cfg.proxy.use_for_ai;
    if (!Array.isArray(cfg.reply_interval) || cfg.reply_interval.length < 2) cfg.reply_interval = [60, 120];
    }
  } catch (e) {
    loadError.value = e.message || String(e);
    props.host.toast.error('读取配置失败：' + (e.message || e));
  } finally {
    loading.value = false;
  }
}
onMounted(async () => {
  await loadConfig();
  if (props.workspace) applyRoute();
  else loadStatus();
  statusTimer = setInterval(() => { if (tab.value === 'run') loadStatus(); }, 5000);
});
onUnmounted(() => { alive = false; clearInterval(statusTimer); clearInterval(logTimer); clearTimeout(statusRefreshTimer); });

async function save() {
  saving.value = true;
  try {
    const payload = JSON.parse(JSON.stringify(cfg));
    LEGACY_AI_KEYS.forEach(key => delete payload[key]);
    if (payload.proxy) delete payload.proxy.use_for_ai;
    await props.host.saveConfig(payload);
    props.host.toast.success('配置已保存（定时任务将随之更新）');
  } catch (e) {
    props.host.toast.error('保存失败：' + (e.message || e));
  } finally {
    saving.value = false;
  }
}

// ── 运行状态 ──
async function loadStatus() {
  if (statusReading.value || running.value || stopping.value || !alive) return
  statusReading.value = true;
  statusError.value = '';
  try {
    const current = await props.host.callApi('/status');
    if (!alive) return
    if (current?.ok === false || typeof current?.running !== 'boolean') throw new Error('运行状态无效')
    status.value = current;
    cookie.value = current.cookie || {};
    statusConfirmed.value = true;
  } catch (e) {
    if (!alive) return
    statusConfirmed.value = false;
    statusError.value = '读取运行状态失败，当前状态未确认。请刷新后再运行任务。';
  } finally { if (alive) statusReading.value = false; }
}
async function runNow() {
  if (running.value || stopping.value || statusReading.value || !statusConfirmed.value || status.value.running) return
  running.value = true;
  statusConfirmed.value = false;
  statusError.value = '';
  try {
    const r = await props.host.callApi('/run', { method: 'POST', body: {} });
    if (r?.ok !== true) throw new Error(r?.message || '未能确认启动结果')
    if (!alive) return
    props.host.toast.success('已发送启动请求，正在确认运行状态');
    clearTimeout(statusRefreshTimer);
    statusRefreshTimer = setTimeout(loadStatus, 800);
  } catch (e) {
    if (!alive) return
    statusError.value = '未能确认任务是否开始，请先刷新状态；请勿重复启动。';
    props.host.toast.error(statusError.value);
  } finally {
    if (alive) running.value = false;
  }
}
async function stopNow() {
  if (stopping.value || running.value || statusReading.value || !statusConfirmed.value || !status.value.running) return
  stopping.value = true;
  statusConfirmed.value = false;
  statusError.value = '';
  try {
    const r = await props.host.callApi('/stop', { method: 'POST', body: {} });
    if (r?.ok !== true) throw new Error(r?.message || '未能确认停止结果')
    if (!alive) return
    props.host.toast.success(r.message || '已请求停止');
    clearTimeout(statusRefreshTimer);
    statusRefreshTimer = setTimeout(loadStatus, 800);
  } catch (e) {
    if (!alive) return
    statusError.value = '未能确认停止结果，请刷新状态后查看当前任务。';
    props.host.toast.error(statusError.value);
  } finally {
    if (alive) stopping.value = false;
  }
}

// ── 记录 ──
async function loadRecords(which) {
  if (!Object.hasOwn(recordRequests, which)) return
  const request = ++recordRequests[which];
  const latest = () => alive && recordRequests[which] === request;
  const current = () => latest() && recTab.value === which;
  if (current()) { recLoading.value = true; recError.value = ''; }
  try {
    const result = await props.host.callApi('/' + which);
    if (!latest()) return
    // Keep each view's data independently; a late response must not replace
    // another view's loading/error state or a newer response for the same view.
    if (which === 'replies') replies.value = result.items || [];
    else if (which === 'posts') posts.value = result.items || [];
    else messages.value = result;
  } catch (e) {
    if (!current()) return
    recError.value = e.message || String(e);
    props.host.toast.error('读取失败：' + (e.message || e));
  } finally {
    if (current()) recLoading.value = false;
  }
}
function switchRec(t) {
  if (props.workspace) { props.host.navigate('/records?view=' + encodeURIComponent(t)); return }
  recTab.value = t; loadRecords(t);
}
async function refreshMessages() {
  refreshingMsg.value = true;
  try {
    const r = await props.host.callApi('/messages/refresh', { method: 'POST', body: {} });
    if (r.ok) { props.host.toast.success(`已刷新，共 ${r.count} 条（未读 ${r.unread}）`); loadRecords('messages'); }
    else props.host.toast.error('刷新失败：' + (r.message || ''));
  } catch (e) {
    props.host.toast.error('刷新失败：' + (e.message || e));
  } finally {
    refreshingMsg.value = false;
  }
}

// ── Cookie ──
async function checkCookie() {
  try { cookie.value = await props.host.callApi('/cookie/check'); } catch (e) { props.host.toast.error('检查失败：' + (e.message || e)); }
}
async function importCookie() {
  if (!cookieImport.value.trim()) return props.host.toast.error('请先粘贴 storage_state JSON')
  try {
    const r = await props.host.callApi('/cookie/import', { method: 'POST', body: { storage_state: cookieImport.value } });
    if (r.ok) { props.host.toast.success(r.message || '已导入'); cookieImport.value = ''; checkCookie(); }
    else props.host.toast.error(r.message || '导入失败');
  } catch (e) { props.host.toast.error('导入失败：' + (e.message || e)); }
}
async function deleteCookie() {
  if (!await confirm({ title: '删除已保存的登录状态？', message: '下次运行需重新登录。', confirmText: '删除登录状态', danger: true })) return
  try {
    const r = await props.host.callApi('/cookie/delete', { method: 'POST', body: {} });
    props.host.toast.success(r.message || '已删除'); checkCookie();
  } catch (e) { props.host.toast.error('删除失败：' + (e.message || e)); }
}

// ── 日志 ──
async function loadLogs() {
  try { logs.value = (await props.host.callApi('/logs')).lines || []; } catch (e) { /* 静默 */ }
}
async function clearLogs() {
  if (!await confirm({ title: '清空日志？', message: '清空后无法恢复。', confirmText: '清空日志', danger: true })) return
  try { await props.host.callApi('/logs/clear', { method: 'POST', body: {} }); logs.value = []; } catch (e) { /* 静默 */ }
}

function activateTab(t) {
  tab.value = t;
  clearInterval(logTimer); logTimer = null;
  if (t === 'run') loadStatus();
  if (t === 'records') loadRecords(recTab.value);
  if (t === 'cookie') checkCookie();
  if (t === 'logs') { loadLogs(); logTimer = setInterval(loadLogs, 4000); }
}
const pagePaths = { run: '/', records: '/records', logs: '/logs' };
function switchTab(t) {
  if (props.workspace) { props.host.navigate(pagePaths[t] || '/'); return }
  activateTab(t);
}
function applyRoute() {
  const path = props.host.route?.path || '/';
  const key = Object.keys(pagePaths).find(item => pagePaths[item] === path) || 'run';
  const view = props.host.route?.query?.view;
  if (['replies', 'posts', 'messages'].includes(view)) recTab.value = view;
  activateTab(key);
}
watch(() => [props.host.route?.path, props.host.route?.query?.view], () => { if (props.workspace) applyRoute(); });

return (_ctx, _cache) => {
  return (_openBlock(), _createBlock(IosSettings, null, {
    default: _withCtx(() => [
      _createElementVNode("div", _hoisted_1, [
        (loading.value)
          ? (_openBlock(), _createBlock(_unref(LoadingState), {
              key: 0,
              label: "正在读取配置…"
            }))
          : (loadError.value)
            ? (_openBlock(), _createBlock(_unref(ErrorState), {
                key: 1,
                title: "配置读取失败",
                message: loadError.value,
                onRetry: loadConfig
              }, null, 8, ["message"]))
            : (_openBlock(), _createElementBlock(_Fragment, { key: 2 }, [
                (__props.workspace)
                  ? (_openBlock(), _createElementBlock("header", _hoisted_2, [...(_cache[59] || (_cache[59] = [
                      _createElementVNode("h2", null, "论坛工作台", -1),
                      _createElementVNode("p", null, "运行任务、查看记录与日志；账号、登录状态和自动化规则仍在插件设置中管理。", -1)
                    ]))]))
                  : _createCommentVNode("", true),
                _createElementVNode("div", _hoisted_3, [
                  _createElementVNode("button", {
                    class: _normalizeClass(['ap-ios-tab', { on: tab.value === 'run' }]),
                    onClick: _cache[0] || (_cache[0] = $event => (switchTab('run')))
                  }, "运行状态", 2),
                  (!__props.workspace)
                    ? (_openBlock(), _createElementBlock("button", {
                        key: 0,
                        class: _normalizeClass(['ap-ios-tab', { on: tab.value === 'settings' }]),
                        onClick: _cache[1] || (_cache[1] = $event => (switchTab('settings')))
                      }, "设置", 2))
                    : _createCommentVNode("", true),
                  _createElementVNode("button", {
                    class: _normalizeClass(['ap-ios-tab', { on: tab.value === 'records' }]),
                    onClick: _cache[2] || (_cache[2] = $event => (switchTab('records')))
                  }, "记录", 2),
                  (!__props.workspace)
                    ? (_openBlock(), _createElementBlock("button", {
                        key: 1,
                        class: _normalizeClass(['ap-ios-tab', { on: tab.value === 'cookie' }]),
                        onClick: _cache[3] || (_cache[3] = $event => (switchTab('cookie')))
                      }, "Cookie", 2))
                    : _createCommentVNode("", true),
                  _createElementVNode("button", {
                    class: _normalizeClass(['ap-ios-tab', { on: tab.value === 'logs' }]),
                    onClick: _cache[4] || (_cache[4] = $event => (switchTab('logs')))
                  }, "日志", 2)
                ]),
                _createCommentVNode(" ============ 运行状态 ============ "),
                _withDirectives(_createElementVNode("div", _hoisted_4, [
                  _createElementVNode("section", _hoisted_5, [
                    _cache[61] || (_cache[61] = _createElementVNode("div", { class: "ap-ios-card-h" }, "运行", -1)),
                    _createElementVNode("div", _hoisted_6, [
                      _createElementVNode("span", {
                        class: _normalizeClass(['ap-ios-badge', statusConfirmed.value && status.value.running ? 'ap-ios-live' : 'ap-ios-idle'])
                      }, _toDisplayString(!statusConfirmed.value ? '状态未确认' : status.value.running ? '运行中 · ' + (status.value.task || '') : '空闲'), 3),
                      _cache[60] || (_cache[60] = _createElementVNode("span", { class: "ap-ios-grow" }, null, -1)),
                      _createElementVNode("button", {
                        class: "ap-ios-btn ap-ios-primary",
                        disabled: running.value || stopping.value || statusReading.value || !statusConfirmed.value || status.value.running,
                        onClick: runNow
                      }, _toDisplayString(running.value ? '启动中…' : !statusConfirmed.value ? '状态未确认' : status.value.running ? '进行中…' : '立即运行一次'), 9, _hoisted_7),
                      _createElementVNode("button", {
                        class: "ap-ios-btn ap-ios-danger",
                        disabled: running.value || stopping.value || statusReading.value || !statusConfirmed.value || !status.value.running,
                        onClick: stopNow
                      }, _toDisplayString(stopping.value ? '停止中…' : '停止'), 9, _hoisted_8),
                      _createElementVNode("button", {
                        class: "ap-ios-btn",
                        disabled: statusReading.value || running.value || stopping.value,
                        onClick: loadStatus
                      }, _toDisplayString(statusReading.value ? '读取中…' : '刷新'), 9, _hoisted_9)
                    ]),
                    (statusError.value)
                      ? (_openBlock(), _createBlock(_unref(ErrorState), {
                          key: 0,
                          title: "运行状态读取失败",
                          message: statusError.value,
                          busy: statusReading.value,
                          onRetry: loadStatus
                        }, null, 8, ["message", "busy"]))
                      : (!statusConfirmed.value && statusReading.value)
                        ? (_openBlock(), _createBlock(_unref(LoadingState), {
                            key: 1,
                            label: "正在读取运行状态…"
                          }))
                        : (!statusConfirmed.value)
                          ? (_openBlock(), _createBlock(_unref(EmptyState), {
                              key: 2,
                              title: "运行状态未确认",
                              description: "请先刷新状态，确认当前任务后再操作。"
                            }))
                          : _createCommentVNode("", true),
                    (statusConfirmed.value)
                      ? (_openBlock(), _createElementBlock("div", _hoisted_10, [
                          _createElementVNode("span", _hoisted_11, "上次开始：" + _toDisplayString(status.value.started_at || '—'), 1),
                          _createElementVNode("span", _hoisted_12, "上次结束：" + _toDisplayString(status.value.finished_at || '—'), 1),
                          _createElementVNode("span", _hoisted_13, "计划：" + _toDisplayString(status.value.schedule || '未设置'), 1),
                          _createElementVNode("span", _hoisted_14, "下次运行：" + _toDisplayString((status.value.next_runs || []).join('、') || '未注册'), 1)
                        ]))
                      : _createCommentVNode("", true),
                    (statusConfirmed.value && status.value.last_result)
                      ? (_openBlock(), _createElementBlock("pre", _hoisted_15, _toDisplayString(status.value.last_result), 1))
                      : _createCommentVNode("", true)
                  ]),
                  _createElementVNode("div", _hoisted_16, [
                    _createElementVNode("div", _hoisted_17, [
                      _createElementVNode("div", _hoisted_18, _toDisplayString(statusConfirmed.value ? ((status.value.today && status.value.today.reply_count) ?? '—') : '—'), 1),
                      _cache[62] || (_cache[62] = _createElementVNode("div", { class: "ap-ios-stat-l" }, "今日回复", -1))
                    ]),
                    _createElementVNode("div", _hoisted_19, [
                      _createElementVNode("div", _hoisted_20, _toDisplayString(statusConfirmed.value && status.value.today && status.value.today.checkin_success ? '✓' : '—'), 1),
                      _cache[63] || (_cache[63] = _createElementVNode("div", { class: "ap-ios-stat-l" }, "今日签到", -1))
                    ]),
                    _createElementVNode("div", _hoisted_21, [
                      _createElementVNode("div", _hoisted_22, _toDisplayString(statusConfirmed.value ? ((status.value.today && status.value.today.post_count) ?? '—') : '—'), 1),
                      _cache[64] || (_cache[64] = _createElementVNode("div", { class: "ap-ios-stat-l" }, "今日发帖", -1))
                    ]),
                    (statusConfirmed.value && cookie.value.password_login)
                      ? (_openBlock(), _createElementBlock("div", _hoisted_23, [...(_cache[65] || (_cache[65] = [
                          _createElementVNode("div", { class: "ap-ios-stat-n" }, "账密", -1),
                          _createElementVNode("div", { class: "ap-ios-stat-l" }, "登录方式", -1)
                        ]))]))
                      : (_openBlock(), _createElementBlock("div", _hoisted_24, [
                          _createElementVNode("div", {
                            class: "ap-ios-stat-n",
                            style: _normalizeStyle({ color: !statusConfirmed.value ? 'var(--ios-secondary)' : cookie.value.valid ? 'var(--success, #28a56a)' : 'var(--warning, #b58118)' })
                          }, _toDisplayString(!statusConfirmed.value ? '未确认' : cookie.value.exists ? (cookie.value.valid ? '已保存' : '过期') : '无'), 5),
                          _cache[66] || (_cache[66] = _createElementVNode("div", { class: "ap-ios-stat-l" }, "登录状态", -1))
                        ]))
                  ]),
                  (statusConfirmed.value && status.value.user_info && status.value.user_info.user_group)
                    ? (_openBlock(), _createElementBlock("section", _hoisted_25, [
                        _cache[67] || (_cache[67] = _createElementVNode("div", { class: "ap-ios-card-h" }, "账号信息", -1)),
                        _createElementVNode("div", _hoisted_26, [
                          _createElementVNode("span", _hoisted_27, "用户组：" + _toDisplayString(status.value.user_info.user_group), 1),
                          _createElementVNode("span", _hoisted_28, "积分：" + _toDisplayString(status.value.user_info.credits), 1),
                          _createElementVNode("span", _hoisted_29, "花币：" + _toDisplayString(status.value.user_info.money), 1)
                        ])
                      ]))
                    : _createCommentVNode("", true)
                ], 512), [
                  [_vShow, tab.value === 'run']
                ]),
                _createCommentVNode(" ============ 设置：左分组 + 右明细 ============ "),
                (!__props.workspace)
                  ? _withDirectives((_openBlock(), _createElementBlock("div", _hoisted_30, [
                      _createElementVNode("aside", _hoisted_31, [
                        _cache[68] || (_cache[68] = _createElementVNode("div", { class: "ap-ios-side-title" }, "设置分组", -1)),
                        (_openBlock(), _createElementBlock(_Fragment, null, _renderList(GROUPS, (g) => {
                          return _createElementVNode("button", {
                            key: g.key,
                            class: _normalizeClass(['ap-ios-side-item', { on: group.value === g.key }]),
                            onClick: $event => (group.value = g.key)
                          }, [
                            _createElementVNode("span", null, _toDisplayString(g.label), 1),
                            (g.en && cfg[g.en])
                              ? (_openBlock(), _createElementBlock("span", _hoisted_33))
                              : _createCommentVNode("", true)
                          ], 10, _hoisted_32)
                        }), 64))
                      ]),
                      _createElementVNode("div", _hoisted_34, [
                        _createCommentVNode(" 账号 "),
                        (group.value === 'account')
                          ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                              _cache[75] || (_cache[75] = _createElementVNode("h3", { class: "ap-ios-det-title" }, "论坛账号", -1)),
                              _createElementVNode("section", _hoisted_35, [
                                _createElementVNode("div", _hoisted_36, [
                                  _createElementVNode("label", _hoisted_37, [
                                    _cache[69] || (_cache[69] = _createElementVNode("span", null, "站点地址", -1)),
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[5] || (_cache[5] = $event => ((cfg.base_url) = $event)),
                                      class: "ap-ios-inp"
                                    }, null, 512), [
                                      [_vModelText, cfg.base_url]
                                    ])
                                  ]),
                                  _createElementVNode("label", _hoisted_38, [
                                    _cache[70] || (_cache[70] = _createElementVNode("span", null, "用户名", -1)),
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((cfg.username) = $event)),
                                      class: "ap-ios-inp"
                                    }, null, 512), [
                                      [_vModelText, cfg.username]
                                    ])
                                  ]),
                                  _createElementVNode("label", _hoisted_39, [
                                    _cache[72] || (_cache[72] = _createElementVNode("span", null, "密码", -1)),
                                    _createElementVNode("div", _hoisted_40, [
                                      _withDirectives(_createElementVNode("input", {
                                        "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((cfg.password) = $event)),
                                        class: "ap-ios-inp",
                                        type: passwordVisible.value ? 'text' : 'password',
                                        autocomplete: "current-password"
                                      }, null, 8, _hoisted_41), [
                                        [_vModelDynamic, cfg.password]
                                      ]),
                                      _createElementVNode("button", {
                                        type: "button",
                                        "aria-label": passwordVisible.value ? '隐藏密码' : '显示密码',
                                        onClick: _cache[8] || (_cache[8] = $event => (passwordVisible.value = !passwordVisible.value))
                                      }, [...(_cache[71] || (_cache[71] = [
                                        _createElementVNode("svg", {
                                          viewBox: "0 0 24 24",
                                          "aria-hidden": "true"
                                        }, [
                                          _createElementVNode("path", { d: "M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" }),
                                          _createElementVNode("circle", {
                                            cx: "12",
                                            cy: "12",
                                            r: "3"
                                          })
                                        ], -1)
                                      ]))], 8, _hoisted_42)
                                    ])
                                  ]),
                                  _createElementVNode("label", _hoisted_43, [
                                    _cache[73] || (_cache[73] = _createElementVNode("span", null, "安全提问", -1)),
                                    _withDirectives(_createElementVNode("select", {
                                      "onUpdate:modelValue": _cache[9] || (_cache[9] = $event => ((cfg.security_question_id) = $event)),
                                      class: "ap-ios-inp"
                                    }, [
                                      (_openBlock(), _createElementBlock(_Fragment, null, _renderList(SECURITY_QUESTIONS, (o) => {
                                        return _createElementVNode("option", {
                                          key: o.v,
                                          value: o.v
                                        }, _toDisplayString(o.l), 9, _hoisted_44)
                                      }), 64))
                                    ], 512), [
                                      [_vModelSelect, cfg.security_question_id]
                                    ])
                                  ]),
                                  _createElementVNode("label", _hoisted_45, [
                                    _cache[74] || (_cache[74] = _createElementVNode("span", null, "安全答案", -1)),
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[10] || (_cache[10] = $event => ((cfg.security_answer) = $event)),
                                      class: "ap-ios-inp",
                                      type: "text"
                                    }, null, 512), [
                                      [_vModelText, cfg.security_answer]
                                    ])
                                  ])
                                ])
                              ])
                            ], 64))
                          : (group.value === 'features')
                            ? (_openBlock(), _createElementBlock(_Fragment, { key: 1 }, [
                                _cache[101] || (_cache[101] = _createElementVNode("h3", { class: "ap-ios-det-title" }, "功能开关", -1)),
                                _createElementVNode("section", _hoisted_46, [
                                  _createElementVNode("label", _hoisted_47, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[11] || (_cache[11] = $event => ((cfg.enable_daily_checkin) = $event)),
                                      type: "checkbox"
                                    }, null, 512), [
                                      [_vModelCheckbox, cfg.enable_daily_checkin]
                                    ]),
                                    _cache[76] || (_cache[76] = _createElementVNode("span", {
                                      class: "ap-ios-track",
                                      "aria-hidden": "true"
                                    }, [
                                      _createElementVNode("span")
                                    ], -1)),
                                    _cache[77] || (_cache[77] = _createElementVNode("span", null, "每日签到", -1))
                                  ]),
                                  _createElementVNode("label", _hoisted_48, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[12] || (_cache[12] = $event => ((cfg.enable_auto_reply) = $event)),
                                      type: "checkbox"
                                    }, null, 512), [
                                      [_vModelCheckbox, cfg.enable_auto_reply]
                                    ]),
                                    _cache[78] || (_cache[78] = _createElementVNode("span", {
                                      class: "ap-ios-track",
                                      "aria-hidden": "true"
                                    }, [
                                      _createElementVNode("span")
                                    ], -1)),
                                    _cache[79] || (_cache[79] = _createElementVNode("span", null, "自动回复", -1))
                                  ]),
                                  _createElementVNode("label", _hoisted_49, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[13] || (_cache[13] = $event => ((cfg.enable_smart_reply) = $event)),
                                      type: "checkbox"
                                    }, null, 512), [
                                      [_vModelCheckbox, cfg.enable_smart_reply]
                                    ]),
                                    _cache[80] || (_cache[80] = _createElementVNode("span", {
                                      class: "ap-ios-track",
                                      "aria-hidden": "true"
                                    }, [
                                      _createElementVNode("span")
                                    ], -1)),
                                    _cache[81] || (_cache[81] = _createElementVNode("span", null, "智能模板回复", -1))
                                  ]),
                                  _createElementVNode("label", _hoisted_50, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[14] || (_cache[14] = $event => ((cfg.enable_ai_reply) = $event)),
                                      type: "checkbox"
                                    }, null, 512), [
                                      [_vModelCheckbox, cfg.enable_ai_reply]
                                    ]),
                                    _cache[82] || (_cache[82] = _createElementVNode("span", {
                                      class: "ap-ios-track",
                                      "aria-hidden": "true"
                                    }, [
                                      _createElementVNode("span")
                                    ], -1)),
                                    _cache[83] || (_cache[83] = _createElementVNode("span", null, "AI 回复", -1))
                                  ]),
                                  _createElementVNode("label", _hoisted_51, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[15] || (_cache[15] = $event => ((cfg.enable_ai_post_filter) = $event)),
                                      type: "checkbox"
                                    }, null, 512), [
                                      [_vModelCheckbox, cfg.enable_ai_post_filter]
                                    ]),
                                    _cache[84] || (_cache[84] = _createElementVNode("span", {
                                      class: "ap-ios-track",
                                      "aria-hidden": "true"
                                    }, [
                                      _createElementVNode("span")
                                    ], -1)),
                                    _cache[85] || (_cache[85] = _createElementVNode("span", null, "AI 帖子类型识别/过滤", -1))
                                  ]),
                                  _createElementVNode("label", _hoisted_52, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[16] || (_cache[16] = $event => ((cfg.enable_auto_post) = $event)),
                                      type: "checkbox"
                                    }, null, 512), [
                                      [_vModelCheckbox, cfg.enable_auto_post]
                                    ]),
                                    _cache[86] || (_cache[86] = _createElementVNode("span", {
                                      class: "ap-ios-track",
                                      "aria-hidden": "true"
                                    }, [
                                      _createElementVNode("span")
                                    ], -1)),
                                    _cache[87] || (_cache[87] = _createElementVNode("span", null, "自动发帖", -1))
                                  ]),
                                  _createElementVNode("label", _hoisted_53, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[17] || (_cache[17] = $event => ((cfg.skip_admin_posts) = $event)),
                                      type: "checkbox"
                                    }, null, 512), [
                                      [_vModelCheckbox, cfg.skip_admin_posts]
                                    ]),
                                    _cache[88] || (_cache[88] = _createElementVNode("span", {
                                      class: "ap-ios-track",
                                      "aria-hidden": "true"
                                    }, [
                                      _createElementVNode("span")
                                    ], -1)),
                                    _cache[89] || (_cache[89] = _createElementVNode("span", null, "跳过管理员/版主帖子", -1))
                                  ]),
                                  _createElementVNode("label", _hoisted_54, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[18] || (_cache[18] = $event => ((cfg.enable_random_delay) = $event)),
                                      type: "checkbox"
                                    }, null, 512), [
                                      [_vModelCheckbox, cfg.enable_random_delay]
                                    ]),
                                    _cache[90] || (_cache[90] = _createElementVNode("span", {
                                      class: "ap-ios-track",
                                      "aria-hidden": "true"
                                    }, [
                                      _createElementVNode("span")
                                    ], -1)),
                                    _cache[91] || (_cache[91] = _createElementVNode("span", null, "随机延迟", -1))
                                  ])
                                ]),
                                _createElementVNode("section", _hoisted_55, [
                                  _cache[100] || (_cache[100] = _createElementVNode("div", { class: "ap-ios-card-h" }, "测试模式", -1)),
                                  _createElementVNode("label", _hoisted_56, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[19] || (_cache[19] = $event => ((cfg.enable_test_mode) = $event)),
                                      type: "checkbox"
                                    }, null, 512), [
                                      [_vModelCheckbox, cfg.enable_test_mode]
                                    ]),
                                    _cache[92] || (_cache[92] = _createElementVNode("span", {
                                      class: "ap-ios-track",
                                      "aria-hidden": "true"
                                    }, [
                                      _createElementVNode("span")
                                    ], -1)),
                                    _cache[93] || (_cache[93] = _createElementVNode("span", null, "签到、回复、发帖各测试一次", -1))
                                  ]),
                                  _createElementVNode("label", _hoisted_57, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[20] || (_cache[20] = $event => ((cfg.enable_test_checkin) = $event)),
                                      type: "checkbox"
                                    }, null, 512), [
                                      [_vModelCheckbox, cfg.enable_test_checkin]
                                    ]),
                                    _cache[94] || (_cache[94] = _createElementVNode("span", {
                                      class: "ap-ios-track",
                                      "aria-hidden": "true"
                                    }, [
                                      _createElementVNode("span")
                                    ], -1)),
                                    _cache[95] || (_cache[95] = _createElementVNode("span", null, "仅测试签到", -1))
                                  ]),
                                  _createElementVNode("label", _hoisted_58, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[21] || (_cache[21] = $event => ((cfg.enable_test_reply) = $event)),
                                      type: "checkbox"
                                    }, null, 512), [
                                      [_vModelCheckbox, cfg.enable_test_reply]
                                    ]),
                                    _cache[96] || (_cache[96] = _createElementVNode("span", {
                                      class: "ap-ios-track",
                                      "aria-hidden": "true"
                                    }, [
                                      _createElementVNode("span")
                                    ], -1)),
                                    _cache[97] || (_cache[97] = _createElementVNode("span", null, "仅测试回复", -1))
                                  ]),
                                  _createElementVNode("label", _hoisted_59, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[22] || (_cache[22] = $event => ((cfg.enable_test_post) = $event)),
                                      type: "checkbox"
                                    }, null, 512), [
                                      [_vModelCheckbox, cfg.enable_test_post]
                                    ]),
                                    _cache[98] || (_cache[98] = _createElementVNode("span", {
                                      class: "ap-ios-track",
                                      "aria-hidden": "true"
                                    }, [
                                      _createElementVNode("span")
                                    ], -1)),
                                    _cache[99] || (_cache[99] = _createElementVNode("span", null, "仅测试发帖", -1))
                                  ])
                                ])
                              ], 64))
                            : (group.value === 'reply')
                              ? (_openBlock(), _createElementBlock(_Fragment, { key: 2 }, [
                                  _cache[112] || (_cache[112] = _createElementVNode("h3", { class: "ap-ios-det-title" }, "回复设置", -1)),
                                  _createElementVNode("section", _hoisted_60, [
                                    _createElementVNode("div", _hoisted_61, [
                                      _createElementVNode("label", _hoisted_62, [
                                        _cache[102] || (_cache[102] = _createElementVNode("span", null, "每日上限", -1)),
                                        _withDirectives(_createElementVNode("input", {
                                          "onUpdate:modelValue": _cache[23] || (_cache[23] = $event => ((cfg.max_replies_per_day) = $event)),
                                          class: "ap-ios-inp",
                                          type: "number"
                                        }, null, 512), [
                                          [
                                            _vModelText,
                                            cfg.max_replies_per_day,
                                            void 0,
                                            { number: true }
                                          ]
                                        ])
                                      ]),
                                      _createElementVNode("label", _hoisted_63, [
                                        _cache[103] || (_cache[103] = _createElementVNode("span", null, "间隔(秒)", -1)),
                                        _withDirectives(_createElementVNode("input", {
                                          "onUpdate:modelValue": _cache[24] || (_cache[24] = $event => ((replyMin).value = $event)),
                                          class: "ap-ios-inp",
                                          type: "number"
                                        }, null, 512), [
                                          [_vModelText, replyMin.value]
                                        ]),
                                        _cache[104] || (_cache[104] = _createElementVNode("span", { class: "ap-ios-hint" }, "~", -1)),
                                        _withDirectives(_createElementVNode("input", {
                                          "onUpdate:modelValue": _cache[25] || (_cache[25] = $event => ((replyMax).value = $event)),
                                          class: "ap-ios-inp",
                                          type: "number"
                                        }, null, 512), [
                                          [_vModelText, replyMax.value]
                                        ])
                                      ])
                                    ]),
                                    _createElementVNode("div", _hoisted_64, [
                                      _cache[105] || (_cache[105] = _createElementVNode("span", { class: "ap-ios-lbl" }, "目标版块", -1)),
                                      _createElementVNode("div", _hoisted_65, [
                                        (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(knownForums.value, (o) => {
                                          return (_openBlock(), _createElementBlock("label", {
                                            key: o.v,
                                            class: "ap-ios-chip"
                                          }, [
                                            _createElementVNode("input", {
                                              type: "checkbox",
                                              checked: (cfg.target_forums || []).includes(o.v),
                                              onChange: $event => (toggleForum(o.v))
                                            }, null, 40, _hoisted_66),
                                            _createTextVNode(_toDisplayString(o.l), 1),
                                            _createElementVNode("span", _hoisted_67, _toDisplayString(o.v), 1)
                                          ]))
                                        }), 128))
                                      ])
                                    ]),
                                    _createElementVNode("label", _hoisted_68, [
                                      _cache[106] || (_cache[106] = _createElementVNode("span", null, "自定义版块", -1)),
                                      _withDirectives(_createElementVNode("textarea", {
                                        "onUpdate:modelValue": _cache[26] || (_cache[26] = $event => ((customForumsText).value = $event)),
                                        class: "ap-ios-inp",
                                        rows: "2",
                                        placeholder: "列表外的版块，每行一个，如 fid=999"
                                      }, null, 512), [
                                        [_vModelText, customForumsText.value]
                                      ])
                                    ])
                                  ]),
                                  _createElementVNode("section", _hoisted_69, [
                                    _cache[107] || (_cache[107] = _createElementVNode("div", { class: "ap-ios-card-h" }, "回复模板（智能/AI 关闭时随机取用）", -1)),
                                    _withDirectives(_createElementVNode("textarea", {
                                      "onUpdate:modelValue": _cache[27] || (_cache[27] = $event => (_isRef(templatesText) ? (templatesText).value = $event : null)),
                                      class: "ap-ios-inp",
                                      rows: "6",
                                      placeholder: "每行一条模板"
                                    }, null, 512), [
                                      [_vModelText, _unref(templatesText)]
                                    ])
                                  ]),
                                  _createElementVNode("section", _hoisted_70, [
                                    _cache[111] || (_cache[111] = _createElementVNode("div", { class: "ap-ios-card-h" }, "过滤", -1)),
                                    _createElementVNode("label", _hoisted_71, [
                                      _cache[108] || (_cache[108] = _createElementVNode("span", null, "跳过关键词", -1)),
                                      _withDirectives(_createElementVNode("textarea", {
                                        "onUpdate:modelValue": _cache[28] || (_cache[28] = $event => (_isRef(keywordsText) ? (keywordsText).value = $event : null)),
                                        class: "ap-ios-inp",
                                        rows: "4",
                                        placeholder: "每行一个，标题含则跳过"
                                      }, null, 512), [
                                        [_vModelText, _unref(keywordsText)]
                                      ])
                                    ]),
                                    _createElementVNode("label", _hoisted_72, [
                                      _cache[109] || (_cache[109] = _createElementVNode("span", null, "跳过前缀", -1)),
                                      _withDirectives(_createElementVNode("textarea", {
                                        "onUpdate:modelValue": _cache[29] || (_cache[29] = $event => (_isRef(prefixesText) ? (prefixesText).value = $event : null)),
                                        class: "ap-ios-inp",
                                        rows: "2",
                                        placeholder: "每行一个"
                                      }, null, 512), [
                                        [_vModelText, _unref(prefixesText)]
                                      ])
                                    ]),
                                    _createElementVNode("label", _hoisted_73, [
                                      _cache[110] || (_cache[110] = _createElementVNode("span", null, "管理员名", -1)),
                                      _withDirectives(_createElementVNode("textarea", {
                                        "onUpdate:modelValue": _cache[30] || (_cache[30] = $event => (_isRef(adminsText) ? (adminsText).value = $event : null)),
                                        class: "ap-ios-inp",
                                        rows: "2",
                                        placeholder: "每行一个用户名"
                                      }, null, 512), [
                                        [_vModelText, _unref(adminsText)]
                                      ])
                                    ])
                                  ])
                                ], 64))
                              : (group.value === 'autopost')
                                ? (_openBlock(), _createElementBlock(_Fragment, { key: 3 }, [
                                    _cache[126] || (_cache[126] = _createElementVNode("h3", { class: "ap-ios-det-title" }, "自动发帖", -1)),
                                    _createElementVNode("section", _hoisted_74, [
                                      _createElementVNode("label", _hoisted_75, [
                                        _withDirectives(_createElementVNode("input", {
                                          "onUpdate:modelValue": _cache[31] || (_cache[31] = $event => ((cfg.auto_post.enabled) = $event)),
                                          type: "checkbox"
                                        }, null, 512), [
                                          [_vModelCheckbox, cfg.auto_post.enabled]
                                        ]),
                                        _cache[113] || (_cache[113] = _createElementVNode("span", {
                                          class: "ap-ios-track",
                                          "aria-hidden": "true"
                                        }, [
                                          _createElementVNode("span")
                                        ], -1)),
                                        _cache[114] || (_cache[114] = _createElementVNode("span", null, "启用自动发帖（同时需打开「功能开关」里的自动发帖）", -1))
                                      ]),
                                      _createElementVNode("div", _hoisted_76, [
                                        _createElementVNode("label", _hoisted_77, [
                                          _cache[115] || (_cache[115] = _createElementVNode("span", null, "目标版块fid", -1)),
                                          _withDirectives(_createElementVNode("input", {
                                            "onUpdate:modelValue": _cache[32] || (_cache[32] = $event => ((cfg.auto_post.target_fid) = $event)),
                                            class: "ap-ios-inp",
                                            type: "number"
                                          }, null, 512), [
                                            [
                                              _vModelText,
                                              cfg.auto_post.target_fid,
                                              void 0,
                                              { number: true }
                                            ]
                                          ])
                                        ]),
                                        _createElementVNode("label", _hoisted_78, [
                                          _cache[116] || (_cache[116] = _createElementVNode("span", null, "分类ID", -1)),
                                          _withDirectives(_createElementVNode("input", {
                                            "onUpdate:modelValue": _cache[33] || (_cache[33] = $event => ((cfg.auto_post.category_id) = $event)),
                                            class: "ap-ios-inp",
                                            placeholder: "留空=不选"
                                          }, null, 512), [
                                            [_vModelText, cfg.auto_post.category_id]
                                          ])
                                        ]),
                                        _createElementVNode("label", _hoisted_79, [
                                          _cache[117] || (_cache[117] = _createElementVNode("span", null, "待发文件夹", -1)),
                                          _withDirectives(_createElementVNode("input", {
                                            "onUpdate:modelValue": _cache[34] || (_cache[34] = $event => ((cfg.auto_post.post_folder) = $event)),
                                            class: "ap-ios-inp"
                                          }, null, 512), [
                                            [_vModelText, cfg.auto_post.post_folder]
                                          ])
                                        ]),
                                        _createElementVNode("label", _hoisted_80, [
                                          _cache[118] || (_cache[118] = _createElementVNode("span", null, "已发文件夹", -1)),
                                          _withDirectives(_createElementVNode("input", {
                                            "onUpdate:modelValue": _cache[35] || (_cache[35] = $event => ((cfg.auto_post.posted_folder) = $event)),
                                            class: "ap-ios-inp"
                                          }, null, 512), [
                                            [_vModelText, cfg.auto_post.posted_folder]
                                          ])
                                        ]),
                                        _createElementVNode("label", _hoisted_81, [
                                          _cache[119] || (_cache[119] = _createElementVNode("span", null, "发帖间隔(秒)", -1)),
                                          _withDirectives(_createElementVNode("input", {
                                            "onUpdate:modelValue": _cache[36] || (_cache[36] = $event => ((cfg.auto_post.post_interval) = $event)),
                                            class: "ap-ios-inp",
                                            type: "number"
                                          }, null, 512), [
                                            [
                                              _vModelText,
                                              cfg.auto_post.post_interval,
                                              void 0,
                                              { number: true }
                                            ]
                                          ])
                                        ]),
                                        _createElementVNode("label", _hoisted_82, [
                                          _cache[120] || (_cache[120] = _createElementVNode("span", null, "每日上限", -1)),
                                          _withDirectives(_createElementVNode("input", {
                                            "onUpdate:modelValue": _cache[37] || (_cache[37] = $event => ((cfg.auto_post.max_posts_per_day) = $event)),
                                            class: "ap-ios-inp",
                                            type: "number"
                                          }, null, 512), [
                                            [
                                              _vModelText,
                                              cfg.auto_post.max_posts_per_day,
                                              void 0,
                                              { number: true }
                                            ]
                                          ])
                                        ])
                                      ]),
                                      _createElementVNode("label", _hoisted_83, [
                                        _withDirectives(_createElementVNode("input", {
                                          "onUpdate:modelValue": _cache[38] || (_cache[38] = $event => ((cfg.auto_post.move_after_post) = $event)),
                                          type: "checkbox"
                                        }, null, 512), [
                                          [_vModelCheckbox, cfg.auto_post.move_after_post]
                                        ]),
                                        _cache[121] || (_cache[121] = _createElementVNode("span", {
                                          class: "ap-ios-track",
                                          "aria-hidden": "true"
                                        }, [
                                          _createElementVNode("span")
                                        ], -1)),
                                        _cache[122] || (_cache[122] = _createElementVNode("span", null, "发布后移动到已发文件夹", -1))
                                      ]),
                                      _createElementVNode("label", _hoisted_84, [
                                        _withDirectives(_createElementVNode("input", {
                                          "onUpdate:modelValue": _cache[39] || (_cache[39] = $event => ((cfg.auto_post.skip_posted_files) = $event)),
                                          type: "checkbox"
                                        }, null, 512), [
                                          [_vModelCheckbox, cfg.auto_post.skip_posted_files]
                                        ]),
                                        _cache[123] || (_cache[123] = _createElementVNode("span", {
                                          class: "ap-ios-track",
                                          "aria-hidden": "true"
                                        }, [
                                          _createElementVNode("span")
                                        ], -1)),
                                        _cache[124] || (_cache[124] = _createElementVNode("span", null, "跳过已发布过的文件", -1))
                                      ]),
                                      _cache[125] || (_cache[125] = _createElementVNode("p", { class: "ap-ios-tip" }, [
                                        _createTextVNode("待发文件放在插件数据目录的 "),
                                        _createElementVNode("code", null, "novels/"),
                                        _createTextVNode(" 下（.txt/.pdf/.doc/.docx/.epub/.mobi）。")
                                      ], -1))
                                    ])
                                  ], 64))
                                : (group.value === 'ai')
                                  ? (_openBlock(), _createElementBlock(_Fragment, { key: 4 }, [
                                      _cache[131] || (_cache[131] = _createElementVNode("h3", { class: "ap-ios-det-title" }, "平台 AI", -1)),
                                      _createElementVNode("section", _hoisted_85, [
                                        _cache[129] || (_cache[129] = _createElementVNode("p", { class: "ap-ios-tip" }, "请先在「系统设置 → AI 服务」配置并授权本插件。", -1)),
                                        _createElementVNode("label", _hoisted_86, [
                                          _cache[127] || (_cache[127] = _createElementVNode("span", null, "系统提示词", -1)),
                                          _withDirectives(_createElementVNode("textarea", {
                                            "onUpdate:modelValue": _cache[40] || (_cache[40] = $event => ((cfg.ai_system_prompt) = $event)),
                                            class: "ap-ios-inp",
                                            rows: "4"
                                          }, null, 512), [
                                            [_vModelText, cfg.ai_system_prompt]
                                          ])
                                        ]),
                                        _createElementVNode("label", _hoisted_87, [
                                          _cache[128] || (_cache[128] = _createElementVNode("span", null, "自定义回复拦截词", -1)),
                                          _withDirectives(_createElementVNode("textarea", {
                                            "onUpdate:modelValue": _cache[41] || (_cache[41] = $event => ((cfg.ai_reply_reject_markers) = $event)),
                                            class: "ap-ios-inp",
                                            rows: "5",
                                            placeholder: "一行一个或用逗号分隔\n例如：无法检索\n作为 AI"
                                          }, null, 512), [
                                            [_vModelText, cfg.ai_reply_reject_markers]
                                          ])
                                        ]),
                                        _cache[130] || (_cache[130] = _createElementVNode("p", { class: "ap-ios-tip" }, "命中拦截词时不发送 AI 回复，改用本地规则。", -1))
                                      ])
                                    ], 64))
                                  : (group.value === 'schedule')
                                    ? (_openBlock(), _createElementBlock(_Fragment, { key: 5 }, [
                                        _cache[137] || (_cache[137] = _createElementVNode("h3", { class: "ap-ios-det-title" }, "定时与通知", -1)),
                                        _createElementVNode("section", _hoisted_88, [
                                          _createElementVNode("label", _hoisted_89, [
                                            _cache[132] || (_cache[132] = _createElementVNode("span", null, "Cron", -1)),
                                            (_openBlock(), _createBlock(_resolveDynamicComponent(CronInput.value), {
                                              modelValue: cfg.schedule_cron,
                                              "onUpdate:modelValue": _cache[42] || (_cache[42] = $event => ((cfg.schedule_cron) = $event))
                                            }, null, 8, ["modelValue"]))
                                          ]),
                                          _createElementVNode("label", _hoisted_90, [
                                            _cache[133] || (_cache[133] = _createElementVNode("span", null, "每日时刻", -1)),
                                            _withDirectives(_createElementVNode("textarea", {
                                              "onUpdate:modelValue": _cache[43] || (_cache[43] = $event => (_isRef(timesText) ? (timesText).value = $event : null)),
                                              class: "ap-ios-inp",
                                              rows: "4",
                                              placeholder: "每行一个 HH:MM，如 03:00"
                                            }, null, 512), [
                                              [_vModelText, _unref(timesText)]
                                            ])
                                          ]),
                                          _createElementVNode("label", _hoisted_91, [
                                            _withDirectives(_createElementVNode("input", {
                                              "onUpdate:modelValue": _cache[44] || (_cache[44] = $event => ((cfg.notify) = $event)),
                                              type: "checkbox"
                                            }, null, 512), [
                                              [_vModelCheckbox, cfg.notify]
                                            ]),
                                            _cache[134] || (_cache[134] = _createElementVNode("span", {
                                              class: "ap-ios-track",
                                              "aria-hidden": "true"
                                            }, [
                                              _createElementVNode("span")
                                            ], -1)),
                                            _cache[135] || (_cache[135] = _createElementVNode("span", null, "运行结果推送通知", -1))
                                          ]),
                                          _cache[136] || (_cache[136] = _createElementVNode("p", { class: "ap-ios-tip" }, "Cron 留空时使用「每日时刻」。", -1))
                                        ])
                                      ], 64))
                                    : (group.value === 'net')
                                      ? (_openBlock(), _createElementBlock(_Fragment, { key: 6 }, [
                                          _cache[149] || (_cache[149] = _createElementVNode("h3", { class: "ap-ios-det-title" }, "代理与浏览器", -1)),
                                          _createElementVNode("section", _hoisted_92, [
                                            _cache[145] || (_cache[145] = _createElementVNode("div", { class: "ap-ios-card-h" }, "代理", -1)),
                                            _createElementVNode("label", _hoisted_93, [
                                              _withDirectives(_createElementVNode("input", {
                                                "onUpdate:modelValue": _cache[45] || (_cache[45] = $event => ((cfg.proxy.enabled) = $event)),
                                                type: "checkbox"
                                              }, null, 512), [
                                                [_vModelCheckbox, cfg.proxy.enabled]
                                              ]),
                                              _cache[138] || (_cache[138] = _createElementVNode("span", {
                                                class: "ap-ios-track",
                                                "aria-hidden": "true"
                                              }, [
                                                _createElementVNode("span")
                                              ], -1)),
                                              _cache[139] || (_cache[139] = _createElementVNode("span", null, "启用自定义代理（关闭则出站默认走平台代理）", -1))
                                            ]),
                                            (cfg.proxy.enabled)
                                              ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                                                  _createElementVNode("div", _hoisted_94, [
                                                    _createElementVNode("label", _hoisted_95, [
                                                      _cache[140] || (_cache[140] = _createElementVNode("span", null, "HTTP", -1)),
                                                      _withDirectives(_createElementVNode("input", {
                                                        "onUpdate:modelValue": _cache[46] || (_cache[46] = $event => ((cfg.proxy.http_proxy) = $event)),
                                                        class: "ap-ios-inp",
                                                        placeholder: "http://127.0.0.1:7890"
                                                      }, null, 512), [
                                                        [_vModelText, cfg.proxy.http_proxy]
                                                      ])
                                                    ]),
                                                    _createElementVNode("label", _hoisted_96, [
                                                      _cache[141] || (_cache[141] = _createElementVNode("span", null, "HTTPS", -1)),
                                                      _withDirectives(_createElementVNode("input", {
                                                        "onUpdate:modelValue": _cache[47] || (_cache[47] = $event => ((cfg.proxy.https_proxy) = $event)),
                                                        class: "ap-ios-inp",
                                                        placeholder: "http://127.0.0.1:7890"
                                                      }, null, 512), [
                                                        [_vModelText, cfg.proxy.https_proxy]
                                                      ])
                                                    ]),
                                                    _createElementVNode("label", _hoisted_97, [
                                                      _cache[142] || (_cache[142] = _createElementVNode("span", null, "no_proxy", -1)),
                                                      _withDirectives(_createElementVNode("input", {
                                                        "onUpdate:modelValue": _cache[48] || (_cache[48] = $event => ((cfg.proxy.no_proxy) = $event)),
                                                        class: "ap-ios-inp"
                                                      }, null, 512), [
                                                        [_vModelText, cfg.proxy.no_proxy]
                                                      ])
                                                    ])
                                                  ]),
                                                  _createElementVNode("label", _hoisted_98, [
                                                    _withDirectives(_createElementVNode("input", {
                                                      "onUpdate:modelValue": _cache[49] || (_cache[49] = $event => ((cfg.proxy.use_for_browser) = $event)),
                                                      type: "checkbox"
                                                    }, null, 512), [
                                                      [_vModelCheckbox, cfg.proxy.use_for_browser]
                                                    ]),
                                                    _cache[143] || (_cache[143] = _createElementVNode("span", {
                                                      class: "ap-ios-track",
                                                      "aria-hidden": "true"
                                                    }, [
                                                      _createElementVNode("span")
                                                    ], -1)),
                                                    _cache[144] || (_cache[144] = _createElementVNode("span", null, "用于浏览器", -1))
                                                  ])
                                                ], 64))
                                              : _createCommentVNode("", true)
                                          ]),
                                          _createElementVNode("section", _hoisted_99, [
                                            _cache[148] || (_cache[148] = _createElementVNode("div", { class: "ap-ios-card-h" }, "浏览器指纹", -1)),
                                            _createElementVNode("label", _hoisted_100, [
                                              _cache[146] || (_cache[146] = _createElementVNode("span", null, "User-Agent", -1)),
                                              _withDirectives(_createElementVNode("textarea", {
                                                "onUpdate:modelValue": _cache[50] || (_cache[50] = $event => ((cfg.browser_headers.user_agent) = $event)),
                                                class: "ap-ios-inp",
                                                rows: "2"
                                              }, null, 512), [
                                                [_vModelText, cfg.browser_headers.user_agent]
                                              ])
                                            ]),
                                            _createElementVNode("label", _hoisted_101, [
                                              _cache[147] || (_cache[147] = _createElementVNode("span", null, "Accept-Language", -1)),
                                              _withDirectives(_createElementVNode("input", {
                                                "onUpdate:modelValue": _cache[51] || (_cache[51] = $event => ((cfg.browser_headers.accept_language) = $event)),
                                                class: "ap-ios-inp"
                                              }, null, 512), [
                                                [_vModelText, cfg.browser_headers.accept_language]
                                              ])
                                            ])
                                          ])
                                        ], 64))
                                      : _createCommentVNode("", true),
                        _createElementVNode("div", _hoisted_102, [
                          _createElementVNode("button", {
                            class: "ap-ios-btn ap-ios-primary ap-ios-lg",
                            disabled: saving.value,
                            onClick: save
                          }, _toDisplayString(saving.value ? '保存中…' : '保存配置'), 9, _hoisted_103)
                        ])
                      ])
                    ], 512)), [
                      [_vShow, tab.value === 'settings']
                    ])
                  : _createCommentVNode("", true),
                _createCommentVNode(" ============ 记录 ============ "),
                _withDirectives(_createElementVNode("div", _hoisted_104, [
                  _createElementVNode("div", _hoisted_105, [
                    _createElementVNode("button", {
                      class: _normalizeClass(['ap-ios-stab', { on: recTab.value === 'replies' }]),
                      onClick: _cache[52] || (_cache[52] = $event => (switchRec('replies')))
                    }, "回复记录", 2),
                    _createElementVNode("button", {
                      class: _normalizeClass(['ap-ios-stab', { on: recTab.value === 'posts' }]),
                      onClick: _cache[53] || (_cache[53] = $event => (switchRec('posts')))
                    }, "发帖记录", 2),
                    _createElementVNode("button", {
                      class: _normalizeClass(['ap-ios-stab', { on: recTab.value === 'messages' }]),
                      onClick: _cache[54] || (_cache[54] = $event => (switchRec('messages')))
                    }, "论坛消息", 2)
                  ]),
                  _createElementVNode("div", _hoisted_106, [
                    (recTab.value === 'messages')
                      ? (_openBlock(), _createElementBlock("span", _hoisted_107, "未读 " + _toDisplayString(messages.value.unread || 0) + " · 共 " + _toDisplayString(messages.value.total || 0) + " · " + _toDisplayString(messages.value.timestamp || '未刷新'), 1))
                      : _createCommentVNode("", true),
                    _cache[150] || (_cache[150] = _createElementVNode("span", { class: "ap-ios-grow" }, null, -1)),
                    _createElementVNode("button", {
                      class: "ap-ios-btn",
                      onClick: _cache[55] || (_cache[55] = $event => (loadRecords(recTab.value)))
                    }, "刷新列表"),
                    (recTab.value === 'messages')
                      ? (_openBlock(), _createElementBlock("button", {
                          key: 1,
                          class: "ap-ios-btn ap-ios-primary",
                          disabled: refreshingMsg.value,
                          onClick: refreshMessages
                        }, _toDisplayString(refreshingMsg.value ? '抓取中…' : '登录抓取最新'), 9, _hoisted_108))
                      : _createCommentVNode("", true)
                  ]),
                  _createVNode(_unref(DataTable), {
                    page: recPage.value,
                    "onUpdate:page": _cache[56] || (_cache[56] = $event => ((recPage).value = $event)),
                    columns: recordColumns.value,
                    rows: recordRows.value,
                    loading: recLoading.value,
                    error: recError.value,
                    "page-size": 20,
                    "empty-title": recTab.value === 'messages' ? '暂无消息，点击「登录抓取最新」拉取' : recTab.value === 'posts' ? '暂无发帖记录' : '暂无回复记录',
                    caption: "论坛记录",
                    onRetry: _cache[57] || (_cache[57] = $event => (loadRecords(recTab.value)))
                  }, {
                    "cell-title": _withCtx(({ row }) => [
                      (row.url && recTab.value !== 'messages')
                        ? (_openBlock(), _createElementBlock("a", {
                            key: 0,
                            href: row.url,
                            target: "_blank",
                            rel: "noopener noreferrer"
                          }, _toDisplayString(row.title || '—'), 9, _hoisted_109))
                        : (_openBlock(), _createElementBlock("span", _hoisted_110, _toDisplayString(row.title || '—'), 1)),
                      (recTab.value === 'messages' && row.is_read === false)
                        ? (_openBlock(), _createElementBlock("span", _hoisted_111))
                        : _createCommentVNode("", true)
                    ]),
                    _: 1
                  }, 8, ["page", "columns", "rows", "loading", "error", "empty-title"])
                ], 512), [
                  [_vShow, tab.value === 'records']
                ]),
                _createCommentVNode(" ============ Cookie ============ "),
                (!__props.workspace)
                  ? _withDirectives((_openBlock(), _createElementBlock("div", _hoisted_112, [
                      _createElementVNode("section", _hoisted_113, [
                        _cache[152] || (_cache[152] = _createElementVNode("div", { class: "ap-ios-card-h" }, "当前登录状态", -1)),
                        _createElementVNode("div", _hoisted_114, [
                          _createElementVNode("span", {
                            class: _normalizeClass(['ap-ios-badge', cookie.value.valid ? 'ap-ios-live' : 'ap-ios-idle'])
                          }, _toDisplayString(cookie.value.message || '未知'), 3),
                          (cookie.value.cookie_count)
                            ? (_openBlock(), _createElementBlock("span", _hoisted_115, _toDisplayString(cookie.value.cookie_count) + " 个 cookie", 1))
                            : _createCommentVNode("", true),
                          _cache[151] || (_cache[151] = _createElementVNode("span", { class: "ap-ios-grow" }, null, -1)),
                          _createElementVNode("button", {
                            class: "ap-ios-btn",
                            onClick: checkCookie
                          }, "重新检查"),
                          _createElementVNode("button", {
                            class: "ap-ios-btn ap-ios-danger",
                            disabled: !cookie.value.exists,
                            onClick: deleteCookie
                          }, "删除登录状态", 8, _hoisted_116)
                        ])
                      ]),
                      (!cookie.value.password_login)
                        ? (_openBlock(), _createElementBlock("section", _hoisted_117, [
                            _cache[153] || (_cache[153] = _createElementVNode("div", { class: "ap-ios-card-h" }, "导入 storage_state", -1)),
                            _cache[154] || (_cache[154] = _createElementVNode("p", { class: "ap-ios-tip" }, "仅在未配置账号密码时使用已导入的会话。", -1)),
                            _withDirectives(_createElementVNode("textarea", {
                              "onUpdate:modelValue": _cache[58] || (_cache[58] = $event => ((cookieImport).value = $event)),
                              class: "ap-ios-inp ap-ios-json",
                              rows: "8",
                              placeholder: "粘贴 {\"cookies\":[...],\"origins\":[...]} JSON"
                            }, null, 512), [
                              [_vModelText, cookieImport.value]
                            ]),
                            _createElementVNode("div", { class: "ap-ios-savebar" }, [
                              _createElementVNode("button", {
                                class: "ap-ios-btn ap-ios-primary",
                                onClick: importCookie
                              }, "导入")
                            ])
                          ]))
                        : _createCommentVNode("", true)
                    ], 512)), [
                      [_vShow, tab.value === 'cookie']
                    ])
                  : _createCommentVNode("", true),
                _createCommentVNode(" ============ 日志 ============ "),
                _withDirectives(_createElementVNode("div", _hoisted_118, [
                  _createElementVNode("div", { class: "ap-ios-toolbar" }, [
                    _cache[155] || (_cache[155] = _createElementVNode("span", { class: "ap-ios-muted" }, "实时日志（每 4 秒刷新，最多 800 行）", -1)),
                    _cache[156] || (_cache[156] = _createElementVNode("span", { class: "ap-ios-grow" }, null, -1)),
                    _createElementVNode("button", {
                      class: "ap-ios-btn",
                      onClick: loadLogs
                    }, "刷新"),
                    _createElementVNode("button", {
                      class: "ap-ios-btn ap-ios-danger",
                      onClick: clearLogs
                    }, "清空")
                  ]),
                  (logs.value.length)
                    ? (_openBlock(), _createElementBlock("pre", _hoisted_119, _toDisplayString(logs.value.join('\n')), 1))
                    : (_openBlock(), _createBlock(_unref(EmptyState), {
                        key: 1,
                        title: "暂无日志",
                        description: "运行任务后可在这里查看执行过程。"
                      }))
                ], 512), [
                  [_vShow, tab.value === 'logs']
                ])
              ], 64))
      ])
    ]),
    _: 1
  }))
}
}

};
const Config = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-e92d7bc7"]]);

export { Config as default };
