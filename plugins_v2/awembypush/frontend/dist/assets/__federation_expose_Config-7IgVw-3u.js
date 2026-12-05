import { importShared } from './__federation_fn_import-JrT3xvdd.js';

const _export_sfc = (sfc, props) => {
  const target = sfc.__vccOpts || sfc;
  for (const [key, val] of props) {
    target[key] = val;
  }
  return target;
};

const {renderSlot:_renderSlot$1,openBlock:_openBlock$2,createElementBlock:_createElementBlock$1} = await importShared('vue');


const _hoisted_1$1 = { class: "aw-ios-settings" };


const _sfc_main$2 = {
  __name: 'IosSettings',
  setup(__props) {

// Shared presentation only. The plugin retains its own state, APIs and actions.

return (_ctx, _cache) => {
  return (_openBlock$2(), _createElementBlock$1("div", _hoisted_1$1, [
    _renderSlot$1(_ctx.$slots, "default", {}, undefined, true)
  ]))
}
}

};
const IosSettings = /*#__PURE__*/_export_sfc(_sfc_main$2, [['__scopeId',"data-v-3b88f062"]]);

const {computed: computed$2,defineComponent,h,watch} = await importShared('vue');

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
    const size = computed$2(() => Math.min(200, pageNumber(props.pageSize, 20)));
    const total = computed$2(() => props.serverSide ? Math.max(0, Number(props.total ?? props.rows.length) || 0) : props.rows.length);
    const pages = computed$2(() => Math.max(1, Math.ceil(total.value / size.value)));
    const page = computed$2(() => Math.min(pages.value, pageNumber(props.page)));
    const change = next => {
      const value = Math.max(1, Math.min(pages.value, next));
      if (value === props.page) return
      emit('update:page', value);
      emit('page-change', { page: value, pageSize: size.value });
    };
    watch(() => [props.page, pages.value, size.value], () => {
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

const {resolveDynamicComponent:_resolveDynamicComponent,openBlock:_openBlock$1,createBlock:_createBlock$1,createCommentVNode:_createCommentVNode$1,renderSlot:_renderSlot} = await importShared('vue');


const {computed: computed$1} = await importShared('vue');


const _sfc_main$1 = {
  __name: 'HostField',
  props: {
  host: { type: Object, required: true }, spec: { type: Object, required: true },
  name: { type: String, required: true }, value: { default: undefined },
  error: { type: String, default: '' },
},
  emits: ['update'],
  setup(__props) {

const props = __props;

const control = computed$1(() => props.host.ui?.FieldInput);

return (_ctx, _cache) => {
  return (control.value)
    ? (_openBlock$1(), _createBlock$1(_resolveDynamicComponent(control.value), {
        key: 0,
        name: __props.name,
        spec: __props.spec,
        value: __props.value,
        error: __props.error,
        onUpdate: _cache[0] || (_cache[0] = $event => (_ctx.$emit('update', $event)))
      }, null, 40, ["name", "spec", "value", "error"]))
    : _renderSlot(_ctx.$slots, "default", { key: 1 })
}
}

};

const {unref:_unref,openBlock:_openBlock,createBlock:_createBlock,createCommentVNode:_createCommentVNode,normalizeClass:_normalizeClass,createElementVNode:_createElementVNode,renderList:_renderList,Fragment:_Fragment,createElementBlock:_createElementBlock,toDisplayString:_toDisplayString,createTextVNode:_createTextVNode,vModelCheckbox:_vModelCheckbox,withDirectives:_withDirectives,vModelDynamic:_vModelDynamic,vModelText:_vModelText,withCtx:_withCtx,createVNode:_createVNode,vModelSelect:_vModelSelect,vShow:_vShow,normalizeStyle:_normalizeStyle} = await importShared('vue');


const _hoisted_1 = { class: "ep-ios-ep" };
const _hoisted_2 = { class: "ep-ios-tabs" };
const _hoisted_3 = { class: "ep-ios-layout" };
const _hoisted_4 = { class: "ep-ios-sidebar" };
const _hoisted_5 = ["onClick"];
const _hoisted_6 = {
  key: 0,
  class: "ep-ios-dot"
};
const _hoisted_7 = { class: "ep-ios-detail" };
const _hoisted_8 = { class: "ep-ios-card" };
const _hoisted_9 = { class: "ep-ios-webhook-block" };
const _hoisted_10 = { class: "ep-ios-webhook-url" };
const _hoisted_11 = { class: "ep-ios-tip" };
const _hoisted_12 = { class: "ep-ios-row ep-ios-switch" };
const _hoisted_13 = { class: "ep-ios-row" };
const _hoisted_14 = { class: "ep-ios-secret-field" };
const _hoisted_15 = ["type"];
const _hoisted_16 = { class: "ep-ios-grid" };
const _hoisted_17 = { class: "ep-ios-row" };
const _hoisted_18 = { class: "ep-ios-row" };
const _hoisted_19 = { class: "ep-ios-row" };
const _hoisted_20 = { class: "ep-ios-grid" };
const _hoisted_21 = { class: "ep-ios-row" };
const _hoisted_22 = { class: "ep-ios-row" };
const _hoisted_23 = { class: "ep-ios-card" };
const _hoisted_24 = { class: "ep-ios-row ep-ios-switch" };
const _hoisted_25 = { class: "ep-ios-row" };
const _hoisted_26 = ["value"];
const _hoisted_27 = { class: "ep-ios-row ep-ios-top" };
const _hoisted_28 = { class: "ep-ios-card" };
const _hoisted_29 = {
  key: 0,
  class: "ep-ios-chat-names"
};
const _hoisted_30 = { class: "ep-ios-row" };
const _hoisted_31 = { class: "ep-ios-secret-field" };
const _hoisted_32 = ["type"];
const _hoisted_33 = { class: "ep-ios-row" };
const _hoisted_34 = { class: "ep-ios-row" };
const _hoisted_35 = { class: "ep-ios-card" };
const _hoisted_36 = { class: "ep-ios-row" };
const _hoisted_37 = { class: "ep-ios-row" };
const _hoisted_38 = { class: "ep-ios-secret-field" };
const _hoisted_39 = ["type"];
const _hoisted_40 = { class: "ep-ios-grid" };
const _hoisted_41 = { class: "ep-ios-row" };
const _hoisted_42 = { class: "ep-ios-row" };
const _hoisted_43 = { class: "ep-ios-row" };
const _hoisted_44 = ["value"];
const _hoisted_45 = { class: "ep-ios-row" };
const _hoisted_46 = { class: "ep-ios-row ep-ios-switch" };
const _hoisted_47 = { class: "ep-ios-card" };
const _hoisted_48 = { class: "ep-ios-row" };
const _hoisted_49 = { class: "ep-ios-row ep-ios-top" };
const _hoisted_50 = { class: "ep-ios-card" };
const _hoisted_51 = { class: "ep-ios-row ep-ios-switch" };
const _hoisted_52 = { class: "ep-ios-row ep-ios-top" };
const _hoisted_53 = { class: "ep-ios-row ep-ios-top" };
const _hoisted_54 = { class: "ep-ios-row ep-ios-top" };
const _hoisted_55 = { class: "ep-ios-row ep-ios-top" };
const _hoisted_56 = { class: "ep-ios-row ep-ios-top" };
const _hoisted_57 = { class: "ep-ios-savebar" };
const _hoisted_58 = ["disabled"];
const _hoisted_59 = ["disabled"];
const _hoisted_60 = { class: "ep-ios-pane" };
const _hoisted_61 = { class: "ep-ios-toolbar" };
const _hoisted_62 = { class: "ep-ios-muted" };
const _hoisted_63 = ["disabled"];
const _hoisted_64 = ["disabled"];
const _hoisted_65 = {
  key: 3,
  class: "ep-ios-cards"
};
const _hoisted_66 = {
  key: 0,
  class: "ep-ios-rimg-ph"
};
const _hoisted_67 = { class: "ep-ios-rbody" };
const _hoisted_68 = { class: "ep-ios-rname" };
const _hoisted_69 = {
  key: 0,
  class: "ep-ios-rep"
};
const _hoisted_70 = { class: "ep-ios-rmeta" };
const _hoisted_71 = { class: "ep-ios-rtag" };
const _hoisted_72 = { class: "ep-ios-rch" };
const _hoisted_73 = { class: "ep-ios-rtime" };

const {computed,ref,reactive,onBeforeUnmount,onMounted} = await importShared('vue');

const TPL_VARS = '{{server_name}} {{status_text}} {{item_name}} {{episode_text}} {{genres}} {{cast}} {{rating}} {{release_date}} {{overview}} {{play_url}} {{tmdb_url}}';


const _sfc_main = {
  __name: 'Config',
  props: {
  pluginId: { type: String, required: true },
  host: { type: Object, required: true },
},
  setup(__props) {

// AWEmbyPush · 配置/管理界面（模块联邦暴露为 ./Config）。
// 平台注入 props { pluginId, host }；host: getConfig/saveConfig/callApi/toast/token。
// 两个页签：配置（左侧 6 分组 + 右侧明细）/ 最近推送（战绩 + 测试推送）。
// 注：Webhook 入站地址由平台在配置弹窗底部独立展示，不在本组件内。
const props = __props;
const { LoadingState, ErrorState, EmptyState, confirm: confirmAction } = useHostUi(props.host);
const loadError = ref('');
const recentError = ref('');
const clearingRecent = ref(false);
let alive = true;
onBeforeUnmount(() => { alive = false; });

const DEFAULTS = {
  enable_tmdb: true, tmdb_api_key: '', tmdb_api_domain: 'api.themoviedb.org',
  tmdb_image_domain: 'image.tmdb.org', emby_server_url: '',
  dedup_window: 60, episode_cache_timeout: 30,
  enable_watch_link: false, watch_link_type: 'server', link_redirect_prefix: '',
  tg_bot_token: '', tg_chat_id: '', tg_api_host: '',
  wx_corp_id: '', wx_corp_secret: '', wx_agent_id: '', wx_user_id: '@all',
  wx_msg_type: 'news_notice', wx_proxy_url: '', wx_no_proxy: true,
  bark_server: 'https://api.day.app', bark_keys: '',
  enable_custom_template: false, tg_template: '', wx_title_template: '',
  wx_body_template: '', bark_title_template: '', bark_body_template: '',
};

const GROUPS = [
  { key: 'base', label: '基础' },
  { key: 'watch', label: '观看链接', en: 'enable_watch_link' },
  { key: 'tg', label: 'Telegram' },
  { key: 'wx', label: '企业微信' },
  { key: 'bark', label: 'Bark' },
  { key: 'tpl', label: '自定义模板', en: 'enable_custom_template' },
];
const WATCH_TYPES = [
  { v: 'server', l: 'server（Emby/Jellyfin 直链）' },
  { v: 'forward', l: 'forward（Forward App）' },
  { v: 'infuse', l: 'infuse（Infuse）' },
];
const WX_MSG_TYPES = [
  { v: 'news_notice', l: 'news_notice（卡片）' },
  { v: 'news', l: 'news（图文）' },
];
// 模板可用变量说明（含双大括号，放 JS 常量里避免被 Vue 模板编译器当插值解析）。
const tab = ref('settings');
const group = ref('base');
const loading = ref(true);
const saving = ref(false);
const testing = ref(false);
const cfg = reactive({ ...DEFAULTS });
const secretVisible = reactive({ tmdb_api_key: false, tg_bot_token: false, wx_corp_secret: false });
const resolvedTgChat = ref(null);
let chatNameRequest = 0;
const tgTargetKey = (value) => JSON.stringify(['tg_chat_id', 'tg_bot_token', 'tg_api_host'].map(key => String(value[key] || '').trim()));
const tgChatName = computed(() => resolvedTgChat.value?.target === tgTargetKey(cfg) ? resolvedTgChat.value.label : '');

const recent = ref([]);
const recentLoading = ref(false);
const webhookUrl = ref('');
const webhookExact = ref(false);

async function platformJson(path, options = {}) {
  const headers = {'Content-Type': 'application/json'};
  if (props.host.token) headers.Authorization = `Bearer ${props.host.token}`;
  const response = await fetch(path, {...options, headers: {...headers, ...(options.headers || {})}});
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return response.json()
}

async function loadWebhookUrl() {
  const origin = window.location.origin.replace(/\/$/, '');
  let path = `/api/plugin/${props.pluginId}/receive`;
  try {
    const meta = await platformJson(`/api/plugins/${props.pluginId}/webhook`);
    const routes = Array.isArray(meta.webhooks) ? meta.webhooks.map(String) : [];
    const route = routes.includes('receive') ? 'receive' : (routes[0] || 'receive');
    path = `${String(meta.base_url || `/api/plugin/${props.pluginId}/`).replace(/\/$/, '')}/${route.replace(/^\//, '')}`;
  } catch (_) { /* 使用插件声明的固定公开路径 */ }
  try {
    const secret = await platformJson('/api/settings/reveal-secret', {
      method: 'POST',
      body: JSON.stringify({kind: 'system', field: 'WEBHOOK_SECRET', id: ''}),
    });
    if (secret?.value) {
      webhookUrl.value = `${origin}${path}?apikey=${encodeURIComponent(secret.value)}`;
      webhookExact.value = true;
      return
    }
  } catch (_) { /* 未设置密钥时显示可填写模板 */ }
  webhookUrl.value = `${origin}${path}?apikey=<平台 Webhook 密钥>`;
  webhookExact.value = false;
}

async function copyWebhookUrl() {
  try {
    if (!navigator.clipboard?.writeText) throw new Error('clipboard unavailable')
    await navigator.clipboard.writeText(webhookUrl.value);
    props.host.toast.success(webhookExact.value ? 'Webhook 地址已复制' : 'Webhook 地址格式已复制');
  } catch (_) {
    const field = document.createElement('textarea');
    field.value = webhookUrl.value;
    field.style.position = 'fixed';
    field.style.opacity = '0';
    document.body.appendChild(field);
    field.select();
    const copied = document.execCommand('copy');
    field.remove();
    if (copied) props.host.toast.success(webhookExact.value ? 'Webhook 地址已复制' : 'Webhook 地址格式已复制');
    else props.host.toast.error('复制失败，请手动选择地址复制');
  }
}

async function load() {
  loading.value = true;
  loadError.value = '';
  try {
    const saved = await props.host.getConfig();
    for (const field of Object.keys(secretVisible)) {
      if (saved?.[field] === '********') saved[field] = await props.host.revealSecret(field);
    }
    Object.assign(cfg, DEFAULTS, saved || {});
    await loadChatName();
    await loadWebhookUrl();
  } catch (e) {
    loadError.value = '读取配置失败：' + (e.message || e);
    props.host.toast.error('读取配置失败：' + (e.message || e));
  } finally {
    loading.value = false;
  }
}
onMounted(load);

async function save() {
  saving.value = true;
  try {
    const values = { ...cfg };
    await props.host.saveConfig(values);
    await loadChatName(values);
    props.host.toast.success('配置已保存');
  } catch (e) {
    props.host.toast.error('保存失败：' + (e.message || e));
  } finally {
    saving.value = false;
  }
}

async function loadChatName(values = cfg) {
  const request = ++chatNameRequest;
  const target = tgTargetKey(values);
  const id = String(values.tg_chat_id || '').trim();
  resolvedTgChat.value = null;
  if (!values.tg_bot_token || !id) return
  try {
    const r = await props.host.callApi('/chat_name');
    if (alive && request === chatNameRequest && r.ok && r.title && String(r.id).trim() === id) {
      resolvedTgChat.value = {target, label: `${r.title} (${r.id})`};
    }
  } catch (_) { /* 名称解析失败时继续保留原 Chat ID */ }
}

async function testPush() {
  testing.value = true;
  try {
    const r = await props.host.callApi('/test', { method: 'POST', body: {} });
    if (r.ok) props.host.toast.success(r.message || '已发送测试通知');
    else props.host.toast.error(r.message || '测试失败');
  } catch (e) { props.host.toast.error('测试失败：' + (e.message || e)); }
  finally { testing.value = false; }
}

async function loadRecent() {
  if (recentLoading.value) return
  recentError.value = '';
  recentLoading.value = true;
  try {
    const r = await props.host.callApi('/recent');
    recent.value = r.items || [];
  } catch (e) { recentError.value = '读取推送记录失败：' + (e.message || e); props.host.toast.error(recentError.value); }
  finally { recentLoading.value = false; }
}
async function clearRecent() {
  if (!alive || clearingRecent.value) return
  clearingRecent.value = true;
  try {
    if (!await confirmAction({title:'清空推送记录',message:'只清空最近推送记录，不会删除已发送的通知。',confirmText:'清空',danger:true}) || !alive) return
    await props.host.callApi('/clear', { method: 'POST', body: {} });
    recent.value = [];
    props.host.toast.success('已清空');
  } catch (e) { props.host.toast.error('清空失败：' + (e.message || e)); }
  finally { clearingRecent.value = false; }
}

function switchTab(t) {
  tab.value = t;
  if (t === 'recent' && !recent.value.length) loadRecent();
}

return (_ctx, _cache) => {
  return (_openBlock(), _createBlock(IosSettings, null, {
    default: _withCtx(() => [
      _createElementVNode("div", _hoisted_1, [
        (loading.value)
          ? (_openBlock(), _createBlock(_unref(LoadingState), {
              key: 0,
              label: "加载配置…"
            }))
          : (loadError.value)
            ? (_openBlock(), _createBlock(_unref(ErrorState), {
                key: 1,
                message: loadError.value,
                onRetry: load
              }, null, 8, ["message"]))
            : (_openBlock(), _createElementBlock(_Fragment, { key: 2 }, [
                _createElementVNode("div", _hoisted_2, [
                  _createElementVNode("button", {
                    class: _normalizeClass(['ep-ios-tab', { on: tab.value === 'settings' }]),
                    onClick: _cache[0] || (_cache[0] = $event => (switchTab('settings')))
                  }, "配置", 2),
                  _createElementVNode("button", {
                    class: _normalizeClass(['ep-ios-tab', { on: tab.value === 'recent' }]),
                    onClick: _cache[1] || (_cache[1] = $event => (switchTab('recent')))
                  }, "最近推送", 2)
                ]),
                _withDirectives(_createElementVNode("div", _hoisted_3, [
                  _createElementVNode("aside", _hoisted_4, [
                    _cache[35] || (_cache[35] = _createElementVNode("div", { class: "ep-ios-side-title" }, "设置分组", -1)),
                    (_openBlock(), _createElementBlock(_Fragment, null, _renderList(GROUPS, (g) => {
                      return _createElementVNode("button", {
                        key: g.key,
                        class: _normalizeClass(['ep-ios-side-item', { on: group.value === g.key }]),
                        onClick: $event => (group.value = g.key)
                      }, [
                        _createElementVNode("span", null, _toDisplayString(g.label), 1),
                        (g.en && cfg[g.en])
                          ? (_openBlock(), _createElementBlock("span", _hoisted_6))
                          : _createCommentVNode("", true)
                      ], 10, _hoisted_5)
                    }), 64))
                  ]),
                  _createElementVNode("div", _hoisted_7, [
                    (group.value === 'base')
                      ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                          _cache[49] || (_cache[49] = _createElementVNode("h3", { class: "ep-ios-det-title" }, "基础", -1)),
                          _createElementVNode("section", _hoisted_8, [
                            _createElementVNode("div", _hoisted_9, [
                              _createElementVNode("div", { class: "ep-ios-webhook-head" }, [
                                _cache[36] || (_cache[36] = _createElementVNode("span", null, "Emby / Jellyfin Webhook 地址", -1)),
                                _createElementVNode("button", {
                                  type: "button",
                                  class: "ep-ios-btn",
                                  onClick: copyWebhookUrl
                                }, "复制")
                              ]),
                              _createElementVNode("div", _hoisted_10, _toDisplayString(webhookUrl.value), 1),
                              _createElementVNode("p", _hoisted_11, [
                                _cache[37] || (_cache[37] = _createTextVNode("请求方式为 POST，内容类型为 application/json。", -1)),
                                (!webhookExact.value)
                                  ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                                      _createTextVNode("请先在“系统设置 → 通知渠道 → Webhook”生成平台密钥。")
                                    ], 64))
                                  : _createCommentVNode("", true)
                              ])
                            ]),
                            _createElementVNode("label", _hoisted_12, [
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((cfg.enable_tmdb) = $event)),
                                type: "checkbox"
                              }, null, 512), [
                                [_vModelCheckbox, cfg.enable_tmdb]
                              ]),
                              _cache[38] || (_cache[38] = _createElementVNode("span", {
                                class: "ep-ios-track",
                                "aria-hidden": "true"
                              }, [
                                _createElementVNode("span")
                              ], -1)),
                              _cache[39] || (_cache[39] = _createElementVNode("span", null, "TMDB 元数据增强", -1))
                            ]),
                            (cfg.enable_tmdb)
                              ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                                  _createElementVNode("label", _hoisted_13, [
                                    _cache[41] || (_cache[41] = _createElementVNode("span", null, "TMDB API Key", -1)),
                                    _createElementVNode("div", _hoisted_14, [
                                      _withDirectives(_createElementVNode("input", {
                                        "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((cfg.tmdb_api_key) = $event)),
                                        class: "ep-ios-inp",
                                        type: secretVisible.tmdb_api_key ? 'text' : 'password',
                                        placeholder: "留空则不做 TMDB 增强"
                                      }, null, 8, _hoisted_15), [
                                        [_vModelDynamic, cfg.tmdb_api_key]
                                      ]),
                                      _createElementVNode("button", {
                                        type: "button",
                                        "aria-label": "显示或隐藏 TMDB API Key",
                                        onClick: _cache[4] || (_cache[4] = $event => (secretVisible.tmdb_api_key = !secretVisible.tmdb_api_key))
                                      }, [...(_cache[40] || (_cache[40] = [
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
                                      ]))])
                                    ])
                                  ]),
                                  _createElementVNode("div", _hoisted_16, [
                                    _createVNode(_sfc_main$1, {
                                      host: __props.host,
                                      name: "tmdb_api_domain",
                                      spec: {type:'string',label:'API 域名'},
                                      value: cfg.tmdb_api_domain,
                                      onUpdate: _cache[6] || (_cache[6] = $event => (cfg.tmdb_api_domain=$event))
                                    }, {
                                      default: _withCtx(() => [
                                        _createElementVNode("label", _hoisted_17, [
                                          _cache[42] || (_cache[42] = _createElementVNode("span", null, "API 域名", -1)),
                                          _withDirectives(_createElementVNode("input", {
                                            "onUpdate:modelValue": _cache[5] || (_cache[5] = $event => ((cfg.tmdb_api_domain) = $event)),
                                            class: "ep-ios-inp"
                                          }, null, 512), [
                                            [_vModelText, cfg.tmdb_api_domain]
                                          ])
                                        ])
                                      ]),
                                      _: 1
                                    }, 8, ["host", "value"]),
                                    _createVNode(_sfc_main$1, {
                                      host: __props.host,
                                      name: "tmdb_image_domain",
                                      spec: {type:'string',label:'图片域名'},
                                      value: cfg.tmdb_image_domain,
                                      onUpdate: _cache[8] || (_cache[8] = $event => (cfg.tmdb_image_domain=$event))
                                    }, {
                                      default: _withCtx(() => [
                                        _createElementVNode("label", _hoisted_18, [
                                          _cache[43] || (_cache[43] = _createElementVNode("span", null, "图片域名", -1)),
                                          _withDirectives(_createElementVNode("input", {
                                            "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((cfg.tmdb_image_domain) = $event)),
                                            class: "ep-ios-inp"
                                          }, null, 512), [
                                            [_vModelText, cfg.tmdb_image_domain]
                                          ])
                                        ])
                                      ]),
                                      _: 1
                                    }, 8, ["host", "value"])
                                  ])
                                ], 64))
                              : _createCommentVNode("", true),
                            _createElementVNode("label", _hoisted_19, [
                              _cache[44] || (_cache[44] = _createElementVNode("span", null, "Emby 地址", -1)),
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[9] || (_cache[9] = $event => ((cfg.emby_server_url) = $event)),
                                class: "ep-ios-inp",
                                placeholder: "https://your-emby.com（生成播放链接/图片降级）"
                              }, null, 512), [
                                [_vModelText, cfg.emby_server_url]
                              ])
                            ]),
                            _createElementVNode("div", _hoisted_20, [
                              _createElementVNode("label", _hoisted_21, [
                                _cache[45] || (_cache[45] = _createElementVNode("span", null, "去重窗口", -1)),
                                _withDirectives(_createElementVNode("input", {
                                  "onUpdate:modelValue": _cache[10] || (_cache[10] = $event => ((cfg.dedup_window) = $event)),
                                  class: "ep-ios-inp ep-ios-sm",
                                  type: "number"
                                }, null, 512), [
                                  [
                                    _vModelText,
                                    cfg.dedup_window,
                                    void 0,
                                    { number: true }
                                  ]
                                ]),
                                _cache[46] || (_cache[46] = _createElementVNode("span", { class: "ep-ios-hint" }, "秒", -1))
                              ]),
                              _createElementVNode("label", _hoisted_22, [
                                _cache[47] || (_cache[47] = _createElementVNode("span", null, "剧集合并等待", -1)),
                                _withDirectives(_createElementVNode("input", {
                                  "onUpdate:modelValue": _cache[11] || (_cache[11] = $event => ((cfg.episode_cache_timeout) = $event)),
                                  class: "ep-ios-inp ep-ios-sm",
                                  type: "number"
                                }, null, 512), [
                                  [
                                    _vModelText,
                                    cfg.episode_cache_timeout,
                                    void 0,
                                    { number: true }
                                  ]
                                ]),
                                _cache[48] || (_cache[48] = _createElementVNode("span", { class: "ep-ios-hint" }, "秒", -1))
                              ])
                            ])
                          ])
                        ], 64))
                      : (group.value === 'watch')
                        ? (_openBlock(), _createElementBlock(_Fragment, { key: 1 }, [
                            _cache[54] || (_cache[54] = _createElementVNode("h3", { class: "ep-ios-det-title" }, "观看链接", -1)),
                            _createElementVNode("section", _hoisted_23, [
                              _createElementVNode("label", _hoisted_24, [
                                _withDirectives(_createElementVNode("input", {
                                  "onUpdate:modelValue": _cache[12] || (_cache[12] = $event => ((cfg.enable_watch_link) = $event)),
                                  type: "checkbox"
                                }, null, 512), [
                                  [_vModelCheckbox, cfg.enable_watch_link]
                                ]),
                                _cache[50] || (_cache[50] = _createElementVNode("span", {
                                  class: "ep-ios-track",
                                  "aria-hidden": "true"
                                }, [
                                  _createElementVNode("span")
                                ], -1)),
                                _cache[51] || (_cache[51] = _createElementVNode("span", null, "生成观看按钮/链接", -1))
                              ]),
                              (cfg.enable_watch_link)
                                ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                                    _createElementVNode("label", _hoisted_25, [
                                      _cache[52] || (_cache[52] = _createElementVNode("span", null, "播放链接类型", -1)),
                                      _withDirectives(_createElementVNode("select", {
                                        "onUpdate:modelValue": _cache[13] || (_cache[13] = $event => ((cfg.watch_link_type) = $event)),
                                        class: "ep-ios-inp"
                                      }, [
                                        (_openBlock(), _createElementBlock(_Fragment, null, _renderList(WATCH_TYPES, (o) => {
                                          return _createElementVNode("option", {
                                            key: o.v,
                                            value: o.v
                                          }, _toDisplayString(o.l), 9, _hoisted_26)
                                        }), 64))
                                      ], 512), [
                                        [_vModelSelect, cfg.watch_link_type]
                                      ])
                                    ]),
                                    _createElementVNode("label", _hoisted_27, [
                                      _cache[53] || (_cache[53] = _createElementVNode("span", null, "非HTTP中转前缀", -1)),
                                      _withDirectives(_createElementVNode("textarea", {
                                        "onUpdate:modelValue": _cache[14] || (_cache[14] = $event => ((cfg.link_redirect_prefix) = $event)),
                                        class: "ep-ios-inp",
                                        rows: "2",
                                        placeholder: "把 infuse:// 等包装成 http 按钮，支持 {url} 占位"
                                      }, null, 512), [
                                        [_vModelText, cfg.link_redirect_prefix]
                                      ])
                                    ])
                                  ], 64))
                                : _createCommentVNode("", true)
                            ])
                          ], 64))
                        : (group.value === 'tg')
                          ? (_openBlock(), _createElementBlock(_Fragment, { key: 2 }, [
                              _cache[59] || (_cache[59] = _createElementVNode("h3", { class: "ep-ios-det-title" }, "Telegram", -1)),
                              _createElementVNode("section", _hoisted_28, [
                                (tgChatName.value)
                                  ? (_openBlock(), _createElementBlock("div", _hoisted_29, "已识别：" + _toDisplayString(tgChatName.value), 1))
                                  : _createCommentVNode("", true),
                                _createElementVNode("label", _hoisted_30, [
                                  _cache[56] || (_cache[56] = _createElementVNode("span", null, "Bot Token", -1)),
                                  _createElementVNode("div", _hoisted_31, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[15] || (_cache[15] = $event => ((cfg.tg_bot_token) = $event)),
                                      class: "ep-ios-inp",
                                      type: secretVisible.tg_bot_token ? 'text' : 'password',
                                      placeholder: "@BotFather 获取，可填平台机器人 token"
                                    }, null, 8, _hoisted_32), [
                                      [_vModelDynamic, cfg.tg_bot_token]
                                    ]),
                                    _createElementVNode("button", {
                                      type: "button",
                                      "aria-label": "显示或隐藏 Bot Token",
                                      onClick: _cache[16] || (_cache[16] = $event => (secretVisible.tg_bot_token = !secretVisible.tg_bot_token))
                                    }, [...(_cache[55] || (_cache[55] = [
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
                                    ]))])
                                  ])
                                ]),
                                _createElementVNode("label", _hoisted_33, [
                                  _cache[57] || (_cache[57] = _createElementVNode("span", null, "Chat ID", -1)),
                                  _withDirectives(_createElementVNode("input", {
                                    "onUpdate:modelValue": _cache[17] || (_cache[17] = $event => ((cfg.tg_chat_id) = $event)),
                                    class: "ep-ios-inp",
                                    placeholder: "目标用户或群组 ID"
                                  }, null, 512), [
                                    [_vModelText, cfg.tg_chat_id]
                                  ])
                                ]),
                                _createElementVNode("label", _hoisted_34, [
                                  _cache[58] || (_cache[58] = _createElementVNode("span", null, "API Host", -1)),
                                  _withDirectives(_createElementVNode("input", {
                                    "onUpdate:modelValue": _cache[18] || (_cache[18] = $event => ((cfg.tg_api_host) = $event)),
                                    class: "ep-ios-inp",
                                    placeholder: "留空=官方；自建反代可改"
                                  }, null, 512), [
                                    [_vModelText, cfg.tg_api_host]
                                  ])
                                ])
                              ])
                            ], 64))
                          : (group.value === 'wx')
                            ? (_openBlock(), _createElementBlock(_Fragment, { key: 3 }, [
                                _cache[69] || (_cache[69] = _createElementVNode("h3", { class: "ep-ios-det-title" }, "企业微信", -1)),
                                _createElementVNode("section", _hoisted_35, [
                                  _createElementVNode("label", _hoisted_36, [
                                    _cache[60] || (_cache[60] = _createElementVNode("span", null, "Corp ID", -1)),
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[19] || (_cache[19] = $event => ((cfg.wx_corp_id) = $event)),
                                      class: "ep-ios-inp"
                                    }, null, 512), [
                                      [_vModelText, cfg.wx_corp_id]
                                    ])
                                  ]),
                                  _createElementVNode("label", _hoisted_37, [
                                    _cache[62] || (_cache[62] = _createElementVNode("span", null, "Corp Secret", -1)),
                                    _createElementVNode("div", _hoisted_38, [
                                      _withDirectives(_createElementVNode("input", {
                                        "onUpdate:modelValue": _cache[20] || (_cache[20] = $event => ((cfg.wx_corp_secret) = $event)),
                                        class: "ep-ios-inp",
                                        type: secretVisible.wx_corp_secret ? 'text' : 'password'
                                      }, null, 8, _hoisted_39), [
                                        [_vModelDynamic, cfg.wx_corp_secret]
                                      ]),
                                      _createElementVNode("button", {
                                        type: "button",
                                        "aria-label": "显示或隐藏 Corp Secret",
                                        onClick: _cache[21] || (_cache[21] = $event => (secretVisible.wx_corp_secret = !secretVisible.wx_corp_secret))
                                      }, [...(_cache[61] || (_cache[61] = [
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
                                      ]))])
                                    ])
                                  ]),
                                  _createElementVNode("div", _hoisted_40, [
                                    _createElementVNode("label", _hoisted_41, [
                                      _cache[63] || (_cache[63] = _createElementVNode("span", null, "Agent ID", -1)),
                                      _withDirectives(_createElementVNode("input", {
                                        "onUpdate:modelValue": _cache[22] || (_cache[22] = $event => ((cfg.wx_agent_id) = $event)),
                                        class: "ep-ios-inp"
                                      }, null, 512), [
                                        [_vModelText, cfg.wx_agent_id]
                                      ])
                                    ]),
                                    _createElementVNode("label", _hoisted_42, [
                                      _cache[64] || (_cache[64] = _createElementVNode("span", null, "接收用户", -1)),
                                      _withDirectives(_createElementVNode("input", {
                                        "onUpdate:modelValue": _cache[23] || (_cache[23] = $event => ((cfg.wx_user_id) = $event)),
                                        class: "ep-ios-inp",
                                        placeholder: "@all"
                                      }, null, 512), [
                                        [_vModelText, cfg.wx_user_id]
                                      ])
                                    ])
                                  ]),
                                  _createElementVNode("label", _hoisted_43, [
                                    _cache[65] || (_cache[65] = _createElementVNode("span", null, "消息类型", -1)),
                                    _withDirectives(_createElementVNode("select", {
                                      "onUpdate:modelValue": _cache[24] || (_cache[24] = $event => ((cfg.wx_msg_type) = $event)),
                                      class: "ep-ios-inp"
                                    }, [
                                      (_openBlock(), _createElementBlock(_Fragment, null, _renderList(WX_MSG_TYPES, (o) => {
                                        return _createElementVNode("option", {
                                          key: o.v,
                                          value: o.v
                                        }, _toDisplayString(o.l), 9, _hoisted_44)
                                      }), 64))
                                    ], 512), [
                                      [_vModelSelect, cfg.wx_msg_type]
                                    ])
                                  ]),
                                  _createElementVNode("label", _hoisted_45, [
                                    _cache[66] || (_cache[66] = _createElementVNode("span", null, "API 地址", -1)),
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[25] || (_cache[25] = $event => ((cfg.wx_proxy_url) = $event)),
                                      class: "ep-ios-inp",
                                      placeholder: "留空=官方；可直接填 wx.example.com，自动补 https://"
                                    }, null, 512), [
                                      [_vModelText, cfg.wx_proxy_url]
                                    ])
                                  ]),
                                  _createElementVNode("label", _hoisted_46, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[26] || (_cache[26] = $event => ((cfg.wx_no_proxy) = $event)),
                                      type: "checkbox"
                                    }, null, 512), [
                                      [_vModelCheckbox, cfg.wx_no_proxy]
                                    ]),
                                    _cache[67] || (_cache[67] = _createElementVNode("span", {
                                      class: "ep-ios-track",
                                      "aria-hidden": "true"
                                    }, [
                                      _createElementVNode("span")
                                    ], -1)),
                                    _cache[68] || (_cache[68] = _createElementVNode("span", null, "企微请求不走代理", -1))
                                  ])
                                ])
                              ], 64))
                            : (group.value === 'bark')
                              ? (_openBlock(), _createElementBlock(_Fragment, { key: 4 }, [
                                  _cache[72] || (_cache[72] = _createElementVNode("h3", { class: "ep-ios-det-title" }, "Bark", -1)),
                                  _createElementVNode("section", _hoisted_47, [
                                    _createElementVNode("label", _hoisted_48, [
                                      _cache[70] || (_cache[70] = _createElementVNode("span", null, "Bark 服务器", -1)),
                                      _withDirectives(_createElementVNode("input", {
                                        "onUpdate:modelValue": _cache[27] || (_cache[27] = $event => ((cfg.bark_server) = $event)),
                                        class: "ep-ios-inp"
                                      }, null, 512), [
                                        [_vModelText, cfg.bark_server]
                                      ])
                                    ]),
                                    _createElementVNode("label", _hoisted_49, [
                                      _cache[71] || (_cache[71] = _createElementVNode("span", null, "设备 Key", -1)),
                                      _withDirectives(_createElementVNode("textarea", {
                                        "onUpdate:modelValue": _cache[28] || (_cache[28] = $event => ((cfg.bark_keys) = $event)),
                                        class: "ep-ios-inp",
                                        rows: "2",
                                        placeholder: "多个 Key 用英文逗号分隔；留空不启用 Bark"
                                      }, null, 512), [
                                        [_vModelText, cfg.bark_keys]
                                      ])
                                    ])
                                  ])
                                ], 64))
                              : (group.value === 'tpl')
                                ? (_openBlock(), _createElementBlock(_Fragment, { key: 5 }, [
                                    _cache[80] || (_cache[80] = _createElementVNode("h3", { class: "ep-ios-det-title" }, "自定义推送模板（测试）", -1)),
                                    _createElementVNode("section", _hoisted_50, [
                                      _createElementVNode("label", _hoisted_51, [
                                        _withDirectives(_createElementVNode("input", {
                                          "onUpdate:modelValue": _cache[29] || (_cache[29] = $event => ((cfg.enable_custom_template) = $event)),
                                          type: "checkbox"
                                        }, null, 512), [
                                          [_vModelCheckbox, cfg.enable_custom_template]
                                        ]),
                                        _cache[73] || (_cache[73] = _createElementVNode("span", {
                                          class: "ep-ios-track",
                                          "aria-hidden": "true"
                                        }, [
                                          _createElementVNode("span")
                                        ], -1)),
                                        _cache[74] || (_cache[74] = _createElementVNode("span", null, "启用自定义推送模板（测试中，不建议生产）", -1))
                                      ]),
                                      (cfg.enable_custom_template)
                                        ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                                            _createElementVNode("p", { class: "ep-ios-tip" }, "变量：" + _toDisplayString(TPL_VARS) + "；留空用默认。"),
                                            _createElementVNode("label", _hoisted_52, [
                                              _cache[75] || (_cache[75] = _createElementVNode("span", null, "TG 模板(HTML)", -1)),
                                              _withDirectives(_createElementVNode("textarea", {
                                                "onUpdate:modelValue": _cache[30] || (_cache[30] = $event => ((cfg.tg_template) = $event)),
                                                class: "ep-ios-inp",
                                                rows: "4"
                                              }, null, 512), [
                                                [_vModelText, cfg.tg_template]
                                              ])
                                            ]),
                                            _createElementVNode("label", _hoisted_53, [
                                              _cache[76] || (_cache[76] = _createElementVNode("span", null, "企微标题", -1)),
                                              _withDirectives(_createElementVNode("textarea", {
                                                "onUpdate:modelValue": _cache[31] || (_cache[31] = $event => ((cfg.wx_title_template) = $event)),
                                                class: "ep-ios-inp",
                                                rows: "2"
                                              }, null, 512), [
                                                [_vModelText, cfg.wx_title_template]
                                              ])
                                            ]),
                                            _createElementVNode("label", _hoisted_54, [
                                              _cache[77] || (_cache[77] = _createElementVNode("span", null, "企微正文", -1)),
                                              _withDirectives(_createElementVNode("textarea", {
                                                "onUpdate:modelValue": _cache[32] || (_cache[32] = $event => ((cfg.wx_body_template) = $event)),
                                                class: "ep-ios-inp",
                                                rows: "3"
                                              }, null, 512), [
                                                [_vModelText, cfg.wx_body_template]
                                              ])
                                            ]),
                                            _createElementVNode("label", _hoisted_55, [
                                              _cache[78] || (_cache[78] = _createElementVNode("span", null, "Bark 标题", -1)),
                                              _withDirectives(_createElementVNode("textarea", {
                                                "onUpdate:modelValue": _cache[33] || (_cache[33] = $event => ((cfg.bark_title_template) = $event)),
                                                class: "ep-ios-inp",
                                                rows: "2"
                                              }, null, 512), [
                                                [_vModelText, cfg.bark_title_template]
                                              ])
                                            ]),
                                            _createElementVNode("label", _hoisted_56, [
                                              _cache[79] || (_cache[79] = _createElementVNode("span", null, "Bark 正文", -1)),
                                              _withDirectives(_createElementVNode("textarea", {
                                                "onUpdate:modelValue": _cache[34] || (_cache[34] = $event => ((cfg.bark_body_template) = $event)),
                                                class: "ep-ios-inp",
                                                rows: "3"
                                              }, null, 512), [
                                                [_vModelText, cfg.bark_body_template]
                                              ])
                                            ])
                                          ], 64))
                                        : _createCommentVNode("", true)
                                    ])
                                  ], 64))
                                : _createCommentVNode("", true),
                    _createElementVNode("div", _hoisted_57, [
                      _createElementVNode("button", {
                        class: "ep-ios-btn",
                        disabled: testing.value,
                        onClick: testPush
                      }, _toDisplayString(testing.value ? '发送中…' : '测试推送'), 9, _hoisted_58),
                      _createElementVNode("button", {
                        class: "ep-ios-btn ep-ios-primary ep-ios-lg",
                        disabled: saving.value,
                        onClick: save
                      }, _toDisplayString(saving.value ? '保存中…' : '保存配置'), 9, _hoisted_59)
                    ])
                  ])
                ], 512), [
                  [_vShow, tab.value === 'settings']
                ]),
                _withDirectives(_createElementVNode("div", _hoisted_60, [
                  _createElementVNode("div", _hoisted_61, [
                    _createElementVNode("span", _hoisted_62, "最近 " + _toDisplayString(recent.value.length) + " 条推送", 1),
                    _cache[81] || (_cache[81] = _createElementVNode("span", { class: "ep-ios-grow" }, null, -1)),
                    _createElementVNode("button", {
                      class: "ep-ios-btn",
                      disabled: testing.value,
                      onClick: testPush
                    }, _toDisplayString(testing.value ? '发送中…' : '测试推送'), 9, _hoisted_63),
                    _createElementVNode("button", {
                      class: "ep-ios-btn",
                      onClick: loadRecent
                    }, "刷新"),
                    _createElementVNode("button", {
                      class: "ep-ios-btn ep-ios-danger",
                      disabled: !recent.value.length || clearingRecent.value,
                      onClick: clearRecent
                    }, _toDisplayString(clearingRecent.value ? '正在处理…' : '清空'), 9, _hoisted_64)
                  ]),
                  (recentError.value)
                    ? (_openBlock(), _createBlock(_unref(ErrorState), {
                        key: 0,
                        message: recentError.value,
                        busy: recentLoading.value,
                        onRetry: loadRecent
                      }, null, 8, ["message", "busy"]))
                    : (recentLoading.value)
                      ? (_openBlock(), _createBlock(_unref(LoadingState), {
                          key: 1,
                          label: "正在读取推送记录…"
                        }))
                      : (!recent.value.length)
                        ? (_openBlock(), _createBlock(_unref(EmptyState), {
                            key: 2,
                            title: "暂无推送记录",
                            description: "Emby/Jellyfin 入库并成功推送后，这里会显示最近 10 条。"
                          }))
                        : (_openBlock(), _createElementBlock("div", _hoisted_65, [
                            (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(recent.value, (r, i) => {
                              return (_openBlock(), _createElementBlock("div", {
                                key: i,
                                class: "ep-ios-rcard"
                              }, [
                                _createElementVNode("div", {
                                  class: "ep-ios-rimg",
                                  style: _normalizeStyle(r.image_url ? { backgroundImage: `url(${r.image_url})` } : {})
                                }, [
                                  (!r.image_url)
                                    ? (_openBlock(), _createElementBlock("span", _hoisted_66, _toDisplayString(r.item_type === 'TV' ? '📺' : '🎬'), 1))
                                    : _createCommentVNode("", true)
                                ], 4),
                                _createElementVNode("div", _hoisted_67, [
                                  _createElementVNode("div", _hoisted_68, _toDisplayString(r.item_name), 1),
                                  (r.episode_text)
                                    ? (_openBlock(), _createElementBlock("div", _hoisted_69, _toDisplayString(r.episode_text), 1))
                                    : _createCommentVNode("", true),
                                  _createElementVNode("div", _hoisted_70, [
                                    _createElementVNode("span", _hoisted_71, _toDisplayString(r.item_type === 'TV' ? '剧集' : '电影'), 1),
                                    _createElementVNode("span", _hoisted_72, _toDisplayString(r.channels || '—'), 1)
                                  ]),
                                  _createElementVNode("div", _hoisted_73, _toDisplayString(r.time), 1)
                                ])
                              ]))
                            }), 128))
                          ]))
                ], 512), [
                  [_vShow, tab.value === 'recent']
                ])
              ], 64))
      ])
    ]),
    _: 1
  }))
}
}

};
const Config = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-53d854b6"]]);

export { Config as default };
