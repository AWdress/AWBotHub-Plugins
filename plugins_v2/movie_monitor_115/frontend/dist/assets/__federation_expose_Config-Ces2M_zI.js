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
    : _renderSlot(_ctx.$slots, "default", {}, undefined, undefined, 1)
}
}

};

// Name lookup responses may also contain other fields or historical chats.
// They are a title dictionary, never the selected/effective scope themselves.
function chatId(value) {
  const text = String(value ?? '').trim();
  if (!/^[+-]?\d+$/.test(text)) return null
  try { return BigInt(text).toString() } catch { return null }
}

function filterChatNames(items, raw, separators = /[,，\s]+/) {
  const names = new Map();
  for (const item of Array.isArray(items) ? items : []) {
    const id = chatId(item?.id);
    if (id !== null && !names.has(id)) names.set(id, item);
  }
  const tokens = Array.isArray(raw) ? raw : String(raw ?? '').split(separators);
  const selected = new Set(tokens.map(chatId).filter(id => id !== null));
  return [...selected].filter(id => names.has(id)).map(id => names.get(id))
}

const {unref:_unref,openBlock:_openBlock,createBlock:_createBlock,createCommentVNode:_createCommentVNode,normalizeClass:_normalizeClass,createElementVNode:_createElementVNode,normalizeStyle:_normalizeStyle,vModelText:_vModelText,withDirectives:_withDirectives,renderList:_renderList,Fragment:_Fragment,createElementBlock:_createElementBlock,toDisplayString:_toDisplayString,createTextVNode:_createTextVNode,vModelCheckbox:_vModelCheckbox,vModelDynamic:_vModelDynamic,withCtx:_withCtx,createVNode:_createVNode} = await importShared('vue');


const _hoisted_1 = { class: "movie-monitor-config" };
const _hoisted_2 = ["aria-pressed"];
const _hoisted_3 = ["aria-pressed"];
const _hoisted_4 = ["aria-pressed"];
const _hoisted_5 = { class: "tab-content" };
const _hoisted_6 = {
  key: 0,
  class: "settings"
};
const _hoisted_7 = { class: "section" };
const _hoisted_8 = { class: "row" };
const _hoisted_9 = {
  key: 0,
  class: "chat-names"
};
const _hoisted_10 = { class: "fld" };
const _hoisted_11 = { class: "chips" };
const _hoisted_12 = { class: "chip" };
const _hoisted_13 = ["checked"];
const _hoisted_14 = { class: "chip" };
const _hoisted_15 = ["checked"];
const _hoisted_16 = { class: "row switch" };
const _hoisted_17 = { class: "section" };
const _hoisted_18 = { class: "row" };
const _hoisted_19 = { class: "secret-field" };
const _hoisted_20 = ["type"];
const _hoisted_21 = { class: "row" };
const _hoisted_22 = { class: "section" };
const _hoisted_23 = { class: "row" };
const _hoisted_24 = { class: "row" };
const _hoisted_25 = { class: "secret-field" };
const _hoisted_26 = ["type"];
const _hoisted_27 = { class: "row switch" };
const _hoisted_28 = { class: "section" };
const _hoisted_29 = { class: "row" };
const _hoisted_30 = { class: "row" };
const _hoisted_31 = { class: "row switch" };
const _hoisted_32 = { class: "section" };
const _hoisted_33 = { class: "row" };
const _hoisted_34 = { class: "secret-field" };
const _hoisted_35 = ["type"];
const _hoisted_36 = ["disabled"];
const _hoisted_37 = {
  key: 1,
  class: "status"
};
const _hoisted_38 = { class: "card" };
const _hoisted_39 = { class: "kv" };
const _hoisted_40 = { class: "kv" };
const _hoisted_41 = { class: "kv" };
const _hoisted_42 = ["disabled"];
const _hoisted_43 = {
  key: 2,
  class: "logs"
};
const _hoisted_44 = { class: "toolbar" };
const _hoisted_45 = { class: "muted" };

const {ref,computed,onMounted} = await importShared('vue');


const _sfc_main = {
  __name: 'Config',
  props: { pluginId: { type: String, required: true }, host: { type: Object, required: true } },
  setup(__props) {

const props = __props;
const { LoadingState, ErrorState, DataTable } = useHostUi(props.host);
const loading = ref(true), loadError = ref(''), logsLoading = ref(false), logsError = ref(''), logPage = ref(1);
const logColumns = [{key:'time',label:'时间'},{key:'chat',label:'频道/群组'},{key:'title',label:'标题'},{key:'tmdb_id',label:'TMDB ID'},{key:'action',label:'操作'}];
const cfg = ref({
  monitor_ids: '', media_types: ['movie', 'tv'], only_complete_series: false,
  tmdb_api_key: '', tmdb_language: 'zh-CN',
  emby_url: '', emby_api_key: '', skip_emby_check: false,
  cms_bot_username: '', forward_label: '115 网盘', forward_to_saved: false,
  pan115_cookie: '',
});
const tab = ref('settings');
const saving = ref(false);
const secretVisible = ref({ tmdb_api_key: false, emby_api_key: false, pan115_cookie: false });
const status = ref({});
const testing = ref(false);
const testResult = ref(null);
const logs = ref([]);
const chatNames = ref([]);
const configuredChatNames = computed(() => filterChatNames(chatNames.value, cfg.value.monitor_ids));

const mediaTypes = computed({
  get: () => Array.isArray(cfg.value.media_types) ? cfg.value.media_types : [],
  set: (v) => { cfg.value.media_types = v; },
});

function toggleMedia(type) {
  const arr = mediaTypes.value;
  const i = arr.indexOf(type);
  if (i >= 0) arr.splice(i, 1); else arr.push(type);
}

async function load() {
  if (!loading.value) loading.value = true;
  loadError.value = '';
  try { const saved = await props.host.getConfig() || {}; for (const field of Object.keys(secretVisible.value)) { if (saved[field] === '********') saved[field] = await props.host.revealSecret(field); } Object.assign(cfg.value, saved); }
  catch (e) { loadError.value = '读取配置失败：' + (e.message || e); props.host.toast.error(loadError.value); }
  finally { loading.value = false; }
  await Promise.all([loadStatus(), loadLogs(), loadChatNames()]);
}
onMounted(load);

async function save() {
  saving.value = true;
  try {
    // 保留旧版运行开关的兼容值；插件整体启停由平台卡片管理。
    await props.host.saveConfig({ ...cfg.value, shareswitch: true });
    await loadChatNames();
    props.host.toast.success('配置已保存');
  } catch (e) {
    props.host.toast.error('保存失败：' + (e.message || e));
  } finally {
    saving.value = false;
  }
}

async function loadChatNames() {
  try {
    const r = await props.host.callApi('/chat_names');
    chatNames.value = r.items || [];
  } catch {}
}

async function loadStatus() {
  try {
    const r = await props.host.callApi('/status');
    status.value = r;
  } catch {}
}

async function testServices() {
  testing.value = true;
  testResult.value = null;
  try {
    const r = await props.host.callApi('/test', { method: 'POST' });
    testResult.value = r;
    loadStatus();
  } catch (e) {
    testResult.value = { ok: false, message: '测试失败：' + e.message };
  } finally {
    testing.value = false;
  }
}

async function loadLogs() {
  if (logsLoading.value) return
  logsLoading.value = true;
  logsError.value = '';
  try {
    const r = await props.host.callApi('/logs');
    logs.value = r.logs || [];
  } catch (error) { logsError.value = '读取记录失败：' + (error.message || error); }
  finally { logsLoading.value = false; }
}

return (_ctx, _cache) => {
  return (_openBlock(), _createBlock(IosSettings, null, {
    default: _withCtx(() => [
      _createElementVNode("div", _hoisted_1, [
        (loading.value)
          ? (_openBlock(), _createBlock(_unref(LoadingState), {
              key: 0,
              label: "正在读取影视监控配置…"
            }))
          : (loadError.value)
            ? (_openBlock(), _createBlock(_unref(ErrorState), {
                key: 1,
                message: loadError.value,
                onRetry: load
              }, null, 8, ["message"]))
            : (_openBlock(), _createElementBlock(_Fragment, { key: 2 }, [
                _createElementVNode("div", {
                  class: "tabs",
                  style: _normalizeStyle({ '--movie-tab-index': ['settings','status','logs'].indexOf(tab.value) }),
                  "aria-label": "影视监控页面"
                }, [
                  _createElementVNode("button", {
                    class: _normalizeClass({ active: tab.value === 'settings' }),
                    "aria-pressed": tab.value === 'settings',
                    onClick: _cache[0] || (_cache[0] = $event => (tab.value = 'settings'))
                  }, "功能设置", 10, _hoisted_2),
                  _createElementVNode("button", {
                    class: _normalizeClass({ active: tab.value === 'status' }),
                    "aria-pressed": tab.value === 'status',
                    onClick: _cache[1] || (_cache[1] = $event => (tab.value = 'status'))
                  }, "运行状态", 10, _hoisted_3),
                  _createElementVNode("button", {
                    class: _normalizeClass({ active: tab.value === 'logs' }),
                    "aria-pressed": tab.value === 'logs',
                    onClick: _cache[2] || (_cache[2] = $event => (tab.value = 'logs'))
                  }, "处理记录", 10, _hoisted_4)
                ], 4),
                _createElementVNode("div", _hoisted_5, [
                  (tab.value === 'settings')
                    ? (_openBlock(), _createElementBlock("div", _hoisted_6, [
                        _createElementVNode("div", _hoisted_7, [
                          _cache[27] || (_cache[27] = _createElementVNode("h3", null, "监控范围", -1)),
                          _createElementVNode("label", _hoisted_8, [
                            _cache[21] || (_cache[21] = _createElementVNode("span", null, "监控频道/群组", -1)),
                            _withDirectives(_createElementVNode("input", {
                              "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((cfg.value.monitor_ids) = $event)),
                              class: "inp",
                              placeholder: "留空=监控所有会话，多个 ID 用逗号分隔"
                            }, null, 512), [
                              [_vModelText, cfg.value.monitor_ids]
                            ])
                          ]),
                          (configuredChatNames.value.length)
                            ? (_openBlock(), _createElementBlock("div", _hoisted_9, [
                                _cache[22] || (_cache[22] = _createElementVNode("span", { class: "chat-label" }, "已识别：", -1)),
                                (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(configuredChatNames.value, (item) => {
                                  return (_openBlock(), _createElementBlock("span", {
                                    key: item.id,
                                    class: "chat-name"
                                  }, _toDisplayString(item.title) + " (" + _toDisplayString(item.id) + ")", 1))
                                }), 128))
                              ]))
                            : _createCommentVNode("", true),
                          _createElementVNode("div", _hoisted_10, [
                            _cache[25] || (_cache[25] = _createElementVNode("span", { class: "lbl" }, "转存类型", -1)),
                            _createElementVNode("div", _hoisted_11, [
                              _createElementVNode("label", _hoisted_12, [
                                _createElementVNode("input", {
                                  type: "checkbox",
                                  checked: mediaTypes.value.includes('movie'),
                                  onChange: _cache[4] || (_cache[4] = $event => (toggleMedia('movie')))
                                }, null, 40, _hoisted_13),
                                _cache[23] || (_cache[23] = _createTextVNode("电影", -1))
                              ]),
                              _createElementVNode("label", _hoisted_14, [
                                _createElementVNode("input", {
                                  type: "checkbox",
                                  checked: mediaTypes.value.includes('tv'),
                                  onChange: _cache[5] || (_cache[5] = $event => (toggleMedia('tv')))
                                }, null, 40, _hoisted_15),
                                _cache[24] || (_cache[24] = _createTextVNode("电视剧", -1))
                              ])
                            ])
                          ]),
                          _createElementVNode("label", _hoisted_16, [
                            _withDirectives(_createElementVNode("input", {
                              "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((cfg.value.only_complete_series) = $event)),
                              type: "checkbox",
                              role: "switch"
                            }, null, 512), [
                              [_vModelCheckbox, cfg.value.only_complete_series]
                            ]),
                            _cache[26] || (_cache[26] = _createElementVNode("span", null, "剧集仅转存完结", -1))
                          ])
                        ]),
                        _createElementVNode("div", _hoisted_17, [
                          _cache[31] || (_cache[31] = _createElementVNode("h3", null, "TMDB 配置", -1)),
                          _createElementVNode("label", _hoisted_18, [
                            _cache[29] || (_cache[29] = _createElementVNode("span", null, "API Key", -1)),
                            _createElementVNode("div", _hoisted_19, [
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((cfg.value.tmdb_api_key) = $event)),
                                type: secretVisible.value.tmdb_api_key ? 'text' : 'password',
                                class: "inp",
                                placeholder: "必填"
                              }, null, 8, _hoisted_20), [
                                [_vModelDynamic, cfg.value.tmdb_api_key]
                              ]),
                              _createElementVNode("button", {
                                type: "button",
                                "aria-label": "显示或隐藏 TMDB API Key",
                                onClick: _cache[8] || (_cache[8] = $event => (secretVisible.value.tmdb_api_key = !secretVisible.value.tmdb_api_key))
                              }, [...(_cache[28] || (_cache[28] = [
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
                          _createVNode(_sfc_main$1, {
                            host: __props.host,
                            name: "tmdb_language",
                            spec: {type:'string',label:'语言',placeholder:'zh-CN'},
                            value: cfg.value.tmdb_language,
                            onUpdate: _cache[10] || (_cache[10] = $event => (cfg.value.tmdb_language=$event))
                          }, {
                            default: _withCtx(() => [
                              _createElementVNode("label", _hoisted_21, [
                                _cache[30] || (_cache[30] = _createElementVNode("span", null, "语言", -1)),
                                _withDirectives(_createElementVNode("input", {
                                  "onUpdate:modelValue": _cache[9] || (_cache[9] = $event => ((cfg.value.tmdb_language) = $event)),
                                  class: "inp",
                                  placeholder: "zh-CN"
                                }, null, 512), [
                                  [_vModelText, cfg.value.tmdb_language]
                                ])
                              ])
                            ]),
                            _: 1
                          }, 8, ["host", "value"])
                        ]),
                        _createElementVNode("div", _hoisted_22, [
                          _cache[36] || (_cache[36] = _createElementVNode("h3", null, "Emby 配置", -1)),
                          _createElementVNode("label", _hoisted_23, [
                            _cache[32] || (_cache[32] = _createElementVNode("span", null, "地址", -1)),
                            _withDirectives(_createElementVNode("input", {
                              "onUpdate:modelValue": _cache[11] || (_cache[11] = $event => ((cfg.value.emby_url) = $event)),
                              class: "inp",
                              placeholder: "http://emby.local:8096"
                            }, null, 512), [
                              [_vModelText, cfg.value.emby_url]
                            ])
                          ]),
                          _createElementVNode("label", _hoisted_24, [
                            _cache[34] || (_cache[34] = _createElementVNode("span", null, "API Key", -1)),
                            _createElementVNode("div", _hoisted_25, [
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[12] || (_cache[12] = $event => ((cfg.value.emby_api_key) = $event)),
                                type: secretVisible.value.emby_api_key ? 'text' : 'password',
                                class: "inp"
                              }, null, 8, _hoisted_26), [
                                [_vModelDynamic, cfg.value.emby_api_key]
                              ]),
                              _createElementVNode("button", {
                                type: "button",
                                "aria-label": "显示或隐藏 Emby API Key",
                                onClick: _cache[13] || (_cache[13] = $event => (secretVisible.value.emby_api_key = !secretVisible.value.emby_api_key))
                              }, [...(_cache[33] || (_cache[33] = [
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
                          _createElementVNode("label", _hoisted_27, [
                            _withDirectives(_createElementVNode("input", {
                              "onUpdate:modelValue": _cache[14] || (_cache[14] = $event => ((cfg.value.skip_emby_check) = $event)),
                              type: "checkbox",
                              role: "switch"
                            }, null, 512), [
                              [_vModelCheckbox, cfg.value.skip_emby_check]
                            ]),
                            _cache[35] || (_cache[35] = _createElementVNode("span", null, "跳过 Emby 查重（直接转发所有链接）", -1))
                          ])
                        ]),
                        _createElementVNode("div", _hoisted_28, [
                          _cache[40] || (_cache[40] = _createElementVNode("h3", null, "转发设置", -1)),
                          _createElementVNode("label", _hoisted_29, [
                            _cache[37] || (_cache[37] = _createElementVNode("span", null, "CMS Bot 用户名", -1)),
                            _withDirectives(_createElementVNode("input", {
                              "onUpdate:modelValue": _cache[15] || (_cache[15] = $event => ((cfg.value.cms_bot_username) = $event)),
                              class: "inp",
                              placeholder: "如 @cmsbot"
                            }, null, 512), [
                              [_vModelText, cfg.value.cms_bot_username]
                            ])
                          ]),
                          _createElementVNode("label", _hoisted_30, [
                            _cache[38] || (_cache[38] = _createElementVNode("span", null, "转发标签", -1)),
                            _withDirectives(_createElementVNode("input", {
                              "onUpdate:modelValue": _cache[16] || (_cache[16] = $event => ((cfg.value.forward_label) = $event)),
                              class: "inp",
                              placeholder: "115 网盘"
                            }, null, 512), [
                              [_vModelText, cfg.value.forward_label]
                            ])
                          ]),
                          _createElementVNode("label", _hoisted_31, [
                            _withDirectives(_createElementVNode("input", {
                              "onUpdate:modelValue": _cache[17] || (_cache[17] = $event => ((cfg.value.forward_to_saved) = $event)),
                              type: "checkbox",
                              role: "switch"
                            }, null, 512), [
                              [_vModelCheckbox, cfg.value.forward_to_saved]
                            ]),
                            _cache[39] || (_cache[39] = _createElementVNode("span", null, "转发到 Saved Messages（自己的收藏）", -1))
                          ])
                        ]),
                        _createElementVNode("div", _hoisted_32, [
                          _cache[43] || (_cache[43] = _createElementVNode("h3", null, "115 网盘配置", -1)),
                          _createElementVNode("label", _hoisted_33, [
                            _cache[42] || (_cache[42] = _createElementVNode("span", null, "Cookie", -1)),
                            _createElementVNode("div", _hoisted_34, [
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[18] || (_cache[18] = $event => ((cfg.value.pan115_cookie) = $event)),
                                type: secretVisible.value.pan115_cookie ? 'text' : 'password',
                                class: "inp",
                                placeholder: "可选，用于获取文件名"
                              }, null, 8, _hoisted_35), [
                                [_vModelDynamic, cfg.value.pan115_cookie]
                              ]),
                              _createElementVNode("button", {
                                type: "button",
                                "aria-label": "显示或隐藏 115 Cookie",
                                onClick: _cache[19] || (_cache[19] = $event => (secretVisible.value.pan115_cookie = !secretVisible.value.pan115_cookie))
                              }, [...(_cache[41] || (_cache[41] = [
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
                          ])
                        ]),
                        _createElementVNode("button", {
                          onClick: save,
                          class: "btn-primary",
                          disabled: saving.value
                        }, _toDisplayString(saving.value ? '保存中...' : '保存配置'), 9, _hoisted_36)
                      ]))
                    : (tab.value === 'status')
                      ? (_openBlock(), _createElementBlock("div", _hoisted_37, [
                          _createElementVNode("div", _hoisted_38, [
                            _cache[47] || (_cache[47] = _createElementVNode("h3", null, "服务状态", -1)),
                            _createElementVNode("div", _hoisted_39, [
                              _cache[44] || (_cache[44] = _createElementVNode("span", null, "TMDB API", -1)),
                              _createElementVNode("b", {
                                class: _normalizeClass(status.value.tmdb_ok ? 'ok' : 'err')
                              }, _toDisplayString(status.value.tmdb_status || '未测试'), 3)
                            ]),
                            _createElementVNode("div", _hoisted_40, [
                              _cache[45] || (_cache[45] = _createElementVNode("span", null, "Emby 连接", -1)),
                              _createElementVNode("b", {
                                class: _normalizeClass(status.value.emby_ok ? 'ok' : 'err')
                              }, _toDisplayString(status.value.emby_status || '未测试'), 3)
                            ]),
                            _createElementVNode("div", _hoisted_41, [
                              _cache[46] || (_cache[46] = _createElementVNode("span", null, "Emby 库容量", -1)),
                              _createElementVNode("b", null, _toDisplayString(status.value.emby_items || 0) + " 项", 1)
                            ])
                          ]),
                          _createElementVNode("button", {
                            onClick: testServices,
                            class: "btn",
                            disabled: testing.value
                          }, _toDisplayString(testing.value ? '测试中...' : '测试连接'), 9, _hoisted_42),
                          (testResult.value)
                            ? (_openBlock(), _createElementBlock("p", {
                                key: 0,
                                class: _normalizeClass(["test-result", testResult.value.ok ? 'ok' : 'err'])
                              }, _toDisplayString(testResult.value.message), 3))
                            : _createCommentVNode("", true)
                        ]))
                      : (_openBlock(), _createElementBlock("div", _hoisted_43, [
                          _createElementVNode("div", _hoisted_44, [
                            _createElementVNode("button", {
                              onClick: loadLogs,
                              class: "btn-sm"
                            }, "刷新"),
                            _createElementVNode("span", _hoisted_45, "最近 " + _toDisplayString(logs.value.length) + " 条", 1)
                          ]),
                          _createVNode(_unref(DataTable), {
                            page: logPage.value,
                            "onUpdate:page": _cache[20] || (_cache[20] = $event => ((logPage).value = $event)),
                            columns: logColumns,
                            rows: logs.value,
                            loading: logsLoading.value,
                            error: logsError.value,
                            caption: "处理记录",
                            "empty-title": "暂无处理记录",
                            onRetry: loadLogs
                          }, {
                            "cell-chat": _withCtx(({ row }) => [
                              _createTextVNode(_toDisplayString(row.chat_title || row.chat_id || '-'), 1)
                            ]),
                            "cell-action": _withCtx(({ row }) => [
                              _createElementVNode("span", {
                                class: _normalizeClass('action-' + row.action)
                              }, _toDisplayString(row.action), 3)
                            ]),
                            _: 1
                          }, 8, ["page", "rows", "loading", "error"])
                        ]))
                ])
              ], 64))
      ])
    ]),
    _: 1
  }))
}
}

};
const Config = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-f804ae0a"]]);

export { Config as default };
