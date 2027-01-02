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

const {computed: computed$2,defineComponent,h,watch: watch$1} = await importShared('vue');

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

const {createElementVNode:_createElementVNode,openBlock:_openBlock,createElementBlock:_createElementBlock,createTextVNode:_createTextVNode,normalizeClass:_normalizeClass,normalizeStyle:_normalizeStyle,unref:_unref,createBlock:_createBlock,createCommentVNode:_createCommentVNode,vModelCheckbox:_vModelCheckbox,withDirectives:_withDirectives,toDisplayString:_toDisplayString,vModelText:_vModelText,renderList:_renderList,Fragment:_Fragment,vModelSelect:_vModelSelect,withCtx:_withCtx,createVNode:_createVNode,withModifiers:_withModifiers} = await importShared('vue');


const _hoisted_1 = { class: "ssd" };
const _hoisted_2 = ["aria-pressed"];
const _hoisted_3 = ["aria-pressed"];
const _hoisted_4 = {
  key: 0,
  class: "ssd-settings"
};
const _hoisted_5 = ["disabled"];
const _hoisted_6 = {
  class: "ssd-section",
  "aria-labelledby": "ssd-lottery-title"
};
const _hoisted_7 = { class: "ssd-section-head" };
const _hoisted_8 = { class: "ssd-lottery-toggle" };
const _hoisted_9 = { class: "ssd-lottery-toggle-state" };
const _hoisted_10 = { class: "ssd-section-head ssd-section-row" };
const _hoisted_11 = { class: "ssd-lottery-toggle" };
const _hoisted_12 = { class: "ssd-lottery-toggle-state" };
const _hoisted_13 = {
  class: "ssd-field ssd-range-field",
  role: "group",
  "aria-labelledby": "ssd-lottery-delay-label"
};
const _hoisted_14 = { class: "ssd-number-field" };
const _hoisted_15 = {
  class: "ssd-section",
  "aria-labelledby": "ssd-transfer-title"
};
const _hoisted_16 = { class: "ssd-section-head" };
const _hoisted_17 = {
  class: "ssd-field",
  for: "ssd-transfer-mode"
};
const _hoisted_18 = ["value"];
const _hoisted_19 = {
  class: "ssd-field",
  for: "ssd-confirm-delay"
};
const _hoisted_20 = { class: "ssd-number-field" };
const _hoisted_21 = {
  key: 0,
  class: "ssd-warning",
  role: "note"
};
const _hoisted_22 = {
  class: "ssd-section",
  "aria-labelledby": "ssd-notify-title"
};
const _hoisted_23 = { class: "ssd-section-head" };
const _hoisted_24 = { class: "ssd-lottery-toggle" };
const _hoisted_25 = { class: "ssd-lottery-toggle-state" };
const _hoisted_26 = { class: "ssd-savebar" };
const _hoisted_27 = {
  key: 0,
  class: "ssd-error",
  role: "alert"
};
const _hoisted_28 = {
  key: 1,
  class: "ssd-save-result",
  role: "status"
};
const _hoisted_29 = ["disabled"];
const _hoisted_30 = {
  key: 1,
  class: "ssd-history-pane"
};
const _hoisted_31 = { class: "ssd-toolbar" };
const _hoisted_32 = {
  class: "ssd-filter",
  for: "ssd-history-filter"
};
const _hoisted_33 = ["disabled"];
const _hoisted_34 = { class: "ssd-history-notes" };
const _hoisted_35 = {
  key: 0,
  class: "ssd-tip"
};
const _hoisted_36 = {
  key: 0,
  class: "ssd-diagnostics"
};
const _hoisted_37 = { class: "ssd-toolbar" };
const _hoisted_38 = ["disabled"];
const _hoisted_39 = {
  key: 4,
  class: "ssd-records"
};
const _hoisted_40 = { class: "ssd-record-head" };
const _hoisted_41 = {
  key: 0,
  class: "ssd-lottery-id"
};
const _hoisted_42 = { class: "ssd-record-detail" };
const _hoisted_43 = { class: "ssd-record-meta" };

const {computed,onMounted,reactive,ref,watch} = await importShared('vue');


const _sfc_main = {
  __name: 'Config',
  props: {
  pluginId: { type: String, required: true },
  host: { type: Object, required: true },
},
  setup(__props) {

const props = __props;
const { LoadingState, ErrorState, EmptyState } = useHostUi(props.host);
const DEFAULTS = {
  lottery_enabled: false,
  redpack_enabled: false,
  notify_enabled: true,
  lottery_delay_min_seconds: 2,
  lottery_delay_max_seconds: 5,
  ssd_click_mode: 'off',
  confirm_delay_seconds: 0.5,
};
const MODES = [
  { value: 'off', label: '关闭（默认）' },
  { value: 'once', label: '单次确认' },
  { value: '5min', label: '5 分钟免确认' },
];
const cfg = reactive({ ...DEFAULTS });
const tab = ref('settings');
const loading = ref(true);
const ready = ref(false);
const saving = ref(false);
const loadError = ref('');
const saveResult = ref('');
watch(cfg, () => { saveResult.value = ''; }, { deep: true, flush: 'sync' });
const historyLoading = ref(false);
const historyLoaded = ref(false);
const historyError = ref('');
const history = ref([]);
const historyFilter = ref('all');
const runtime = ref(null);
const inspecting = ref(false);
const inspection = ref([]);
async function inspectRecent() {
  if (inspecting.value) return
  inspecting.value = true;
  try {
    const result = await props.host.callApi('/inspect', { method: 'POST', body: {} });
    inspection.value = result.results || [];
  } catch (error) {
    inspection.value = ['检查失败，' + errorText(error)];
  } finally { inspecting.value = false; }
}
const checks = computed(() => Object.entries(runtime.value?.last_check || {})
  .map(([kind, value]) => ({ ...value, kind, label: ({ lottery: '抽奖', redpack: '红包', transfer: '转账' })[kind] || '收件' }))
  .sort((a, b) => b.at - a.at));
const visibleHistory = computed(() => history.value.filter(item => historyFilter.value === 'all' || item.kind === historyFilter.value));
const formError = computed(() => {
  const lotteryMin = Number(cfg.lottery_delay_min_seconds);
  const lotteryMax = Number(cfg.lottery_delay_max_seconds);
  const confirm = Number(cfg.confirm_delay_seconds);
  if ([cfg.lottery_delay_min_seconds, cfg.lottery_delay_max_seconds].some(value => value == null || String(value).trim() === '' || !Number.isFinite(Number(value)) || Number(value) < 0 || Number(value) > 60)) return '最短和最长等待请填写 0～60 秒。'
  if (lotteryMin > lotteryMax) return '最短等待不能大于最长等待。'
  if (cfg.confirm_delay_seconds === '' || !Number.isFinite(confirm) || confirm < 0 || confirm > 10) return '确认等待时间请填写 0～10 秒。'
  if (!MODES.some(item => item.value === cfg.ssd_click_mode)) return '请选择有效的自动确认方式。'
  return ''
});
function errorText(error) { return String(error?.message || error || '未知错误') }
function asBoolean(value) { return value === true || value === 1 || typeof value === 'string' && value.trim().toLowerCase() === 'true' }

async function loadConfig() {
  if (saving.value) return
  loading.value = true;
  ready.value = false;
  loadError.value = '';
  try {
    const saved = await props.host.getConfig();
    if (saved != null && (typeof saved !== 'object' || Array.isArray(saved))) throw new Error('配置格式不正确')
    Object.assign(cfg, DEFAULTS, saved || {});
    if (saved && Object.hasOwn(saved, 'lottery_delay_seconds') && !Object.hasOwn(saved, 'lottery_delay_min_seconds') && !Object.hasOwn(saved, 'lottery_delay_max_seconds')) {
      cfg.lottery_delay_min_seconds = saved.lottery_delay_seconds;
      cfg.lottery_delay_max_seconds = saved.lottery_delay_seconds;
    }
    delete cfg.lottery_delay_seconds;
    cfg.lottery_enabled = asBoolean(cfg.lottery_enabled);
    cfg.redpack_enabled = asBoolean(cfg.redpack_enabled);
    cfg.notify_enabled = asBoolean(cfg.notify_enabled);
    ready.value = true;
  } catch (error) {
    loadError.value = '读取配置失败：' + errorText(error);
    props.host.toast.error(loadError.value);
  } finally { loading.value = false; }
}
async function save() {
  if (!ready.value || saving.value) return
  saveResult.value = '';
  if (formError.value) { props.host.toast.error(formError.value); return }
  saving.value = true;
  try {
    const values = {
      lottery_enabled: cfg.lottery_enabled,
      redpack_enabled: cfg.redpack_enabled,
      notify_enabled: cfg.notify_enabled,
      lottery_delay_min_seconds: Number(cfg.lottery_delay_min_seconds),
      lottery_delay_max_seconds: Number(cfg.lottery_delay_max_seconds),
      ssd_click_mode: cfg.ssd_click_mode,
      confirm_delay_seconds: Number(cfg.confirm_delay_seconds),
    };
    await props.host.saveConfig(values);
    saveResult.value = '配置已保存';
    props.host.toast.success(saveResult.value);
  } catch (error) {
    saveResult.value = '保存失败：' + errorText(error);
    props.host.toast.error(saveResult.value);
  } finally { saving.value = false; }
}
async function loadHistory() {
  if (historyLoading.value) return
  historyLoading.value = true;
  historyError.value = '';
  try {
    const result = await props.host.callApi('/history');
    if (!Array.isArray(result?.items)) throw new Error('记录格式不正确')
    history.value = result.items.slice(0, 100);
    historyLoaded.value = true;
    try { runtime.value = await props.host.callApi('/status'); } catch { runtime.value = null; }
  } catch (error) {
    historyError.value = '读取记录失败：' + errorText(error) + '。请点击“刷新记录”重试。';
    props.host.toast.error(historyError.value);
  } finally { historyLoading.value = false; }
}
function switchTab(value) {
  tab.value = value;
  if (value === 'history' && !historyLoaded.value) loadHistory();
}
function statusText(item) {
  const names = { prepared: '已登记，待核对', sent: '口令已发送', clicked: item.kind === 'lottery' ? '参与已点击' : item.kind === 'redpack' ? '领取已点击' : '确认已点击', uncertain: '结果待核对', failed: '执行失败', skipped: '已跳过' };
  return names[item.status] || String(item.status || '未知状态')
}
function kindText(kind) {
  return ({ lottery: '自动参与抽奖', redpack: '自动领红包', transfer: '自动确认转账' })[kind] || '活动操作'
}
function formatTime(value) {
  if (!value) return '时间未知'
  const date = typeof value === 'number' ? new Date(value < 1e12 ? value * 1000 : value) : new Date(value);
  if (Number.isNaN(date.getTime())) return String(value)
  return date.toLocaleString('zh-CN', { hour12: false })
}
onMounted(loadConfig);

return (_ctx, _cache) => {
  return (_openBlock(), _createBlock(IosSettings, null, {
    default: _withCtx(() => [
      _createElementVNode("div", _hoisted_1, [
        _createElementVNode("div", {
          class: "ssd-tabs",
          style: _normalizeStyle({ '--ssd-tab-index': tab.value === 'settings' ? 0 : 1 }),
          "aria-label": "SpringSunDay助手页面"
        }, [
          _createElementVNode("button", {
            type: "button",
            class: _normalizeClass(['ssd-tab', { on: tab.value === 'settings' }]),
            "aria-pressed": tab.value === 'settings',
            onClick: _cache[0] || (_cache[0] = $event => (switchTab('settings')))
          }, [...(_cache[11] || (_cache[11] = [
            _createElementVNode("svg", {
              viewBox: "0 0 24 24",
              "aria-hidden": "true"
            }, [
              _createElementVNode("path", { d: "M4 7h9m4 0h3M4 17h3m4 0h9" }),
              _createElementVNode("circle", {
                cx: "15",
                cy: "7",
                r: "2"
              }),
              _createElementVNode("circle", {
                cx: "9",
                cy: "17",
                r: "2"
              })
            ], -1),
            _createTextVNode("功能设置", -1)
          ]))], 10, _hoisted_2),
          _createElementVNode("button", {
            type: "button",
            class: _normalizeClass(['ssd-tab', { on: tab.value === 'history' }]),
            "aria-pressed": tab.value === 'history',
            onClick: _cache[1] || (_cache[1] = $event => (switchTab('history')))
          }, [...(_cache[12] || (_cache[12] = [
            _createElementVNode("svg", {
              viewBox: "0 0 24 24",
              "aria-hidden": "true"
            }, [
              _createElementVNode("path", { d: "M5 5h14v15H5zM9 3v4m6-4v4M9 11h6m-6 4h4" })
            ], -1),
            _createTextVNode("执行记录", -1)
          ]))], 10, _hoisted_3)
        ], 4),
        (tab.value === 'settings')
          ? (_openBlock(), _createElementBlock("div", _hoisted_4, [
              (loading.value)
                ? (_openBlock(), _createBlock(_unref(LoadingState), {
                    key: 0,
                    label: "正在读取配置…"
                  }))
                : (loadError.value)
                  ? (_openBlock(), _createBlock(_unref(ErrorState), {
                      key: 1,
                      title: "配置读取失败",
                      message: loadError.value + '。为保护原设置，读取成功前不能保存。',
                      "retry-label": "重新读取配置",
                      onRetry: loadConfig
                    }, null, 8, ["message"]))
                  : (_openBlock(), _createElementBlock("form", {
                      key: 2,
                      onSubmit: _withModifiers(save, ["prevent"])
                    }, [
                      _createElementVNode("fieldset", {
                        disabled: !ready.value || saving.value
                      }, [
                        _createElementVNode("section", _hoisted_6, [
                          _createElementVNode("div", _hoisted_7, [
                            _cache[14] || (_cache[14] = _createElementVNode("div", null, [
                              _createElementVNode("h3", { id: "ssd-lottery-title" }, "自动参与抽奖"),
                              _createElementVNode("p", {
                                id: "ssd-lottery-help",
                                class: "ssd-tip"
                              }, "发送口令或点击参与按钮，仅操作一次。")
                            ], -1)),
                            _createElementVNode("label", _hoisted_8, [
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((cfg.lottery_enabled) = $event)),
                                class: "ssd-lottery-toggle-input",
                                type: "checkbox",
                                role: "switch",
                                "aria-label": "开启自动参与抽奖"
                              }, null, 512), [
                                [_vModelCheckbox, cfg.lottery_enabled]
                              ]),
                              _cache[13] || (_cache[13] = _createElementVNode("span", {
                                class: "ssd-lottery-toggle-track",
                                "aria-hidden": "true"
                              }, null, -1)),
                              _createElementVNode("span", _hoisted_9, _toDisplayString(cfg.lottery_enabled ? '开启' : '关闭'), 1)
                            ])
                          ]),
                          _createElementVNode("div", _hoisted_10, [
                            _cache[16] || (_cache[16] = _createElementVNode("div", null, [
                              _createElementVNode("h3", { id: "ssd-redpack-title" }, "自动领红包"),
                              _createElementVNode("p", { class: "ssd-tip" }, "支持普通、拼手气及口令红包。")
                            ], -1)),
                            _createElementVNode("label", _hoisted_11, [
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((cfg.redpack_enabled) = $event)),
                                class: "ssd-lottery-toggle-input",
                                type: "checkbox",
                                role: "switch",
                                "aria-label": "开启自动领红包"
                              }, null, 512), [
                                [_vModelCheckbox, cfg.redpack_enabled]
                              ]),
                              _cache[15] || (_cache[15] = _createElementVNode("span", {
                                class: "ssd-lottery-toggle-track",
                                "aria-hidden": "true"
                              }, null, -1)),
                              _createElementVNode("span", _hoisted_12, _toDisplayString(cfg.redpack_enabled ? '开启' : '关闭'), 1)
                            ])
                          ]),
                          _createElementVNode("div", _hoisted_13, [
                            _cache[19] || (_cache[19] = _createElementVNode("div", { class: "ssd-field-label" }, [
                              _createElementVNode("span", { id: "ssd-lottery-delay-label" }, "参与前随机等待"),
                              _createElementVNode("span", { class: "ssd-field-note" }, "抽奖与红包共用")
                            ], -1)),
                            _createElementVNode("span", _hoisted_14, [
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((cfg.lottery_delay_min_seconds) = $event)),
                                type: "number",
                                min: "0",
                                max: "60",
                                step: "0.1",
                                "aria-label": "最短等待",
                                "aria-describedby": "ssd-lottery-help"
                              }, null, 512), [
                                [
                                  _vModelText,
                                  cfg.lottery_delay_min_seconds,
                                  void 0,
                                  { number: true }
                                ]
                              ]),
                              _cache[17] || (_cache[17] = _createElementVNode("span", null, "～", -1)),
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[5] || (_cache[5] = $event => ((cfg.lottery_delay_max_seconds) = $event)),
                                type: "number",
                                min: "0",
                                max: "60",
                                step: "0.1",
                                "aria-label": "最长等待",
                                "aria-describedby": "ssd-lottery-help"
                              }, null, 512), [
                                [
                                  _vModelText,
                                  cfg.lottery_delay_max_seconds,
                                  void 0,
                                  { number: true }
                                ]
                              ]),
                              _cache[18] || (_cache[18] = _createElementVNode("span", null, "秒", -1))
                            ])
                          ])
                        ]),
                        _createElementVNode("section", _hoisted_15, [
                          _createElementVNode("div", _hoisted_16, [
                            _cache[20] || (_cache[20] = _createElementVNode("div", null, [
                              _createElementVNode("h3", { id: "ssd-transfer-title" }, "自动确认转账"),
                              _createElementVNode("p", {
                                id: "ssd-transfer-help",
                                class: "ssd-tip"
                              }, "只确认本人转账，不发起转账。")
                            ], -1)),
                            _createElementVNode("span", {
                              class: _normalizeClass(["ssd-mode-state", { on: cfg.ssd_click_mode !== 'off' }])
                            }, _toDisplayString(cfg.ssd_click_mode === 'off' ? '已关闭' : '已开启'), 3)
                          ]),
                          _createVNode(_sfc_main$1, {
                            host: __props.host,
                            name: "ssd_click_mode",
                            spec: { type: 'select', label: '确认方式', options: MODES },
                            value: cfg.ssd_click_mode,
                            onUpdate: _cache[7] || (_cache[7] = $event => (cfg.ssd_click_mode = $event))
                          }, {
                            default: _withCtx(() => [
                              _createElementVNode("label", _hoisted_17, [
                                _cache[21] || (_cache[21] = _createElementVNode("span", { class: "ssd-field-label" }, "确认方式", -1)),
                                _withDirectives(_createElementVNode("select", {
                                  id: "ssd-transfer-mode",
                                  "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((cfg.ssd_click_mode) = $event)),
                                  "aria-describedby": "ssd-transfer-help"
                                }, [
                                  (_openBlock(), _createElementBlock(_Fragment, null, _renderList(MODES, (mode) => {
                                    return _createElementVNode("option", {
                                      key: mode.value,
                                      value: mode.value
                                    }, _toDisplayString(mode.label), 9, _hoisted_18)
                                  }), 64))
                                ], 512), [
                                  [_vModelSelect, cfg.ssd_click_mode]
                                ])
                              ])
                            ]),
                            _: 1
                          }, 8, ["host", "spec", "value"]),
                          _createElementVNode("label", _hoisted_19, [
                            _cache[23] || (_cache[23] = _createElementVNode("span", { class: "ssd-field-label" }, "点击前等待", -1)),
                            _createElementVNode("span", _hoisted_20, [
                              _withDirectives(_createElementVNode("input", {
                                id: "ssd-confirm-delay",
                                "onUpdate:modelValue": _cache[8] || (_cache[8] = $event => ((cfg.confirm_delay_seconds) = $event)),
                                type: "number",
                                min: "0",
                                max: "10",
                                step: "0.1",
                                "aria-describedby": "ssd-transfer-help"
                              }, null, 512), [
                                [
                                  _vModelText,
                                  cfg.confirm_delay_seconds,
                                  void 0,
                                  { number: true }
                                ]
                              ]),
                              _cache[22] || (_cache[22] = _createElementVNode("span", null, "秒", -1))
                            ])
                          ]),
                          (cfg.ssd_click_mode === '5min')
                            ? (_openBlock(), _createElementBlock("p", _hoisted_21, "后续 5 分钟转账可能不再提示确认。"))
                            : _createCommentVNode("", true)
                        ]),
                        _createElementVNode("section", _hoisted_22, [
                          _createElementVNode("div", _hoisted_23, [
                            _cache[25] || (_cache[25] = _createElementVNode("div", null, [
                              _createElementVNode("h3", { id: "ssd-notify-title" }, "抽奖与红包通知"),
                              _createElementVNode("p", { class: "ssd-tip" }, "通过平台通知渠道告知操作结果。")
                            ], -1)),
                            _createElementVNode("label", _hoisted_24, [
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[9] || (_cache[9] = $event => ((cfg.notify_enabled) = $event)),
                                class: "ssd-lottery-toggle-input",
                                type: "checkbox",
                                role: "switch",
                                "aria-label": "开启抽奖与红包通知"
                              }, null, 512), [
                                [_vModelCheckbox, cfg.notify_enabled]
                              ]),
                              _cache[24] || (_cache[24] = _createElementVNode("span", {
                                class: "ssd-lottery-toggle-track",
                                "aria-hidden": "true"
                              }, null, -1)),
                              _createElementVNode("span", _hoisted_25, _toDisplayString(cfg.notify_enabled ? '开启' : '关闭'), 1)
                            ])
                          ])
                        ])
                      ], 8, _hoisted_5),
                      _cache[26] || (_cache[26] = _createElementVNode("details", { class: "ssd-help" }, [
                        _createElementVNode("summary", null, [
                          _createElementVNode("span", null, "使用说明"),
                          _createElementVNode("svg", {
                            viewBox: "0 0 24 24",
                            "aria-hidden": "true"
                          }, [
                            _createElementVNode("path", { d: "m9 5 7 7-7 7" })
                          ])
                        ]),
                        _createElementVNode("div", { class: "ssd-help-content" }, [
                          _createElementVNode("p", null, "使用已登录的 Telegram 用户账号，仅处理 SpringSunDay 内置群的官方机器人消息。"),
                          _createElementVNode("p", null, "三选一按提示选择。图片和文字谜题使用平台 AI；无法确认时跳过并通知，不试点其他选项。"),
                          _createElementVNode("p", null, "跳过 / 开头或转账格式的口令；发送或点击结果不明时不重试。通知仅代表已操作，不等于中奖或到账。")
                        ])
                      ], -1)),
                      _createElementVNode("div", _hoisted_26, [
                        (formError.value)
                          ? (_openBlock(), _createElementBlock("p", _hoisted_27, _toDisplayString(formError.value), 1))
                          : (_openBlock(), _createElementBlock("p", _hoisted_28, _toDisplayString(saveResult.value), 1)),
                        _createElementVNode("button", {
                          type: "submit",
                          class: "ssd-button ssd-primary",
                          disabled: saving.value || !ready.value || !!formError.value
                        }, _toDisplayString(saving.value ? '正在保存…' : '保存配置'), 9, _hoisted_29)
                      ])
                    ], 32))
            ]))
          : (_openBlock(), _createElementBlock("div", _hoisted_30, [
              _createElementVNode("div", _hoisted_31, [
                _createElementVNode("label", _hoisted_32, [
                  _cache[28] || (_cache[28] = _createElementVNode("span", null, "记录类型", -1)),
                  _withDirectives(_createElementVNode("select", {
                    id: "ssd-history-filter",
                    "onUpdate:modelValue": _cache[10] || (_cache[10] = $event => ((historyFilter).value = $event))
                  }, [...(_cache[27] || (_cache[27] = [
                    _createElementVNode("option", { value: "all" }, "全部", -1),
                    _createElementVNode("option", { value: "lottery" }, "自动参与抽奖", -1),
                    _createElementVNode("option", { value: "redpack" }, "自动领红包", -1),
                    _createElementVNode("option", { value: "transfer" }, "自动确认转账", -1)
                  ]))], 512), [
                    [_vModelSelect, historyFilter.value]
                  ])
                ]),
                _createElementVNode("button", {
                  type: "button",
                  class: "ssd-button",
                  disabled: historyLoading.value,
                  onClick: loadHistory
                }, [
                  _cache[29] || (_cache[29] = _createElementVNode("svg", {
                    viewBox: "0 0 24 24",
                    "aria-hidden": "true"
                  }, [
                    _createElementVNode("path", { d: "M20 7v5h-5M4 17v-5h5M6 7a7 7 0 0 1 11.5-2L20 8M4 16l2.5 3A7 7 0 0 0 18 17" })
                  ], -1)),
                  _createTextVNode(_toDisplayString(historyLoading.value ? '读取中…' : '刷新记录'), 1)
                ], 8, _hoisted_33)
              ]),
              _createElementVNode("div", _hoisted_34, [
                _cache[30] || (_cache[30] = _createElementVNode("p", { class: "ssd-tip" }, "最近 100 条；结果以官方机器人为准。", -1)),
                (runtime.value)
                  ? (_openBlock(), _createElementBlock("p", _hoisted_35, "运行中：抽奖" + _toDisplayString(runtime.value.lottery_enabled ? '开启' : '关闭') + " · 红包" + _toDisplayString(runtime.value.redpack_enabled ? '开启' : '关闭') + " · 转账" + _toDisplayString(runtime.value.ssd_click_mode === 'off' ? '关闭' : MODES.find(item => item.value === runtime.value.ssd_click_mode)?.label || '未知') + " · 通知" + _toDisplayString(runtime.value.notify_enabled ? '开启' : '关闭'), 1))
                  : _createCommentVNode("", true)
              ]),
              (runtime.value?.received)
                ? (_openBlock(), _createElementBlock("div", _hoisted_36, [
                    _createElementVNode("div", _hoisted_37, [
                      _cache[31] || (_cache[31] = _createElementVNode("h3", null, "本次运行 · 官方消息", -1)),
                      _createElementVNode("button", {
                        type: "button",
                        class: "ssd-button",
                        disabled: inspecting.value,
                        onClick: inspectRecent
                      }, _toDisplayString(inspecting.value ? '检查中…' : '只读检查最近消息'), 9, _hoisted_38)
                    ]),
                    (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(runtime.value.received, (item, group) => {
                      return (_openBlock(), _createElementBlock("p", {
                        key: group,
                        class: "ssd-tip"
                      }, " 群 " + _toDisplayString(group) + " · " + _toDisplayString(item.count ? '最近收到 ' + formatTime(item.last_at) : '尚未收到'), 1))
                    }), 128)),
                    (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(checks.value, (item) => {
                      return (_openBlock(), _createElementBlock("p", {
                        key: item.kind,
                        class: "ssd-tip"
                      }, _toDisplayString(item.label) + " #" + _toDisplayString(item.message_id) + " · " + _toDisplayString(item.detail), 1))
                    }), 128)),
                    (inspection.value.length)
                      ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                          _cache[32] || (_cache[32] = _createElementVNode("h3", { class: "ssd-check-title" }, "每群最近 30 条 · 结果保留 1 分钟", -1)),
                          (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(inspection.value, (result) => {
                            return (_openBlock(), _createElementBlock("p", {
                              key: result,
                              class: "ssd-tip"
                            }, _toDisplayString(result), 1))
                          }), 128))
                        ], 64))
                      : _createCommentVNode("", true)
                  ]))
                : _createCommentVNode("", true),
              (historyLoading.value)
                ? (_openBlock(), _createBlock(_unref(LoadingState), {
                    key: 1,
                    label: "正在读取执行记录…"
                  }))
                : (historyError.value)
                  ? (_openBlock(), _createBlock(_unref(ErrorState), {
                      key: 2,
                      title: "记录读取失败",
                      message: historyError.value,
                      "retry-label": "刷新记录",
                      onRetry: loadHistory
                    }, null, 8, ["message"]))
                  : (!visibleHistory.value.length)
                    ? (_openBlock(), _createBlock(_unref(EmptyState), {
                        key: 3,
                        title: history.value.length ? '此类型暂无记录' : '暂无执行记录',
                        description: history.value.length ? '可切换记录类型查看其他操作。' : '开启功能并收到符合条件的新消息后，执行过程会显示在这里。'
                      }, null, 8, ["title", "description"]))
                    : (_openBlock(), _createElementBlock("ol", _hoisted_39, [
                        (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(visibleHistory.value, (item, index) => {
                          return (_openBlock(), _createElementBlock("li", {
                            key: item.key || `${item.kind}-${item.chat_id}-${item.message_id}-${index}`,
                            class: "ssd-record"
                          }, [
                            _createElementVNode("div", _hoisted_40, [
                              _createElementVNode("strong", null, [
                                _createTextVNode(_toDisplayString(kindText(item.kind)), 1),
                                (item.lottery_id || item.redpack_id)
                                  ? (_openBlock(), _createElementBlock("span", _hoisted_41, " · " + _toDisplayString(item.lottery_id || item.redpack_id), 1))
                                  : _createCommentVNode("", true)
                              ]),
                              _createElementVNode("span", {
                                class: _normalizeClass(['ssd-record-status', { 'ssd-status-warning': ['uncertain', 'failed'].includes(item.status) }])
                              }, _toDisplayString(statusText(item)), 3)
                            ]),
                            _createElementVNode("p", _hoisted_42, _toDisplayString(item.detail || '暂无补充说明'), 1),
                            _createElementVNode("div", _hoisted_43, [
                              _createElementVNode("span", null, "群 " + _toDisplayString(item.chat_id) + " · 消息 " + _toDisplayString(item.message_id), 1),
                              _createElementVNode("time", null, _toDisplayString(formatTime(item.updated_at || item.created_at)), 1)
                            ])
                          ]))
                        }), 128))
                      ]))
            ]))
      ])
    ]),
    _: 1
  }))
}
}

};
const Config = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-a88f9740"]]);

export { Config as default };
