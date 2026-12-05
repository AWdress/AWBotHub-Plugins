import { importShared } from './__federation_fn_import-JrT3xvdd.js';

const _export_sfc = (sfc, props) => {
  const target = sfc.__vccOpts || sfc;
  for (const [key, val] of props) {
    target[key] = val;
  }
  return target;
};

const {renderSlot:_renderSlot,openBlock:_openBlock$2,createElementBlock:_createElementBlock$2} = await importShared('vue');


const _hoisted_1$2 = { class: "aw-ios-settings" };


const _sfc_main$2 = {
  __name: 'IosSettings',
  setup(__props) {

// Shared presentation only. The plugin retains its own state, APIs and actions.

return (_ctx, _cache) => {
  return (_openBlock$2(), _createElementBlock$2("div", _hoisted_1$2, [
    _renderSlot(_ctx.$slots, "default", {}, undefined, true)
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

const {unref:_unref$1,openBlock:_openBlock$1,createBlock:_createBlock$1,createCommentVNode:_createCommentVNode$1,createElementVNode:_createElementVNode$1,toDisplayString:_toDisplayString$1,createTextVNode:_createTextVNode$1,normalizeClass:_normalizeClass$1,normalizeStyle:_normalizeStyle$1,renderList:_renderList$1,Fragment:_Fragment$1,createElementBlock:_createElementBlock$1,vModelCheckbox:_vModelCheckbox$1,withDirectives:_withDirectives$1,vModelSelect:_vModelSelect,vModelText:_vModelText$1} = await importShared('vue');


const _hoisted_1$1 = { class: "hh-lottery" };
const _hoisted_2$1 = { class: "hh-lottery-progress-card" };
const _hoisted_3$1 = { class: "hh-lottery-progress-top" };
const _hoisted_4$1 = { class: "hh-lottery-track" };
const _hoisted_5$1 = { class: "hh-lottery-live-stats" };
const _hoisted_6$1 = { class: "hh-lottery-stats-head" };
const _hoisted_7$1 = { class: "hh-lottery-balance-line" };
const _hoisted_8$1 = { key: 0 };
const _hoisted_9$1 = { class: "hh-lottery-stats-head" };
const _hoisted_10$1 = { class: "hh-lottery-balance-line" };
const _hoisted_11$1 = { key: 0 };
const _hoisted_12$1 = { class: "hh-lottery-grid" };
const _hoisted_13$1 = { class: "hh-lottery-card hh-lottery-settings" };
const _hoisted_14$1 = { class: "hh-lottery-card-heading" };
const _hoisted_15$1 = { class: "hh-lottery-toggle-row hh-lottery-switch" };
const _hoisted_16$1 = { class: "hh-lottery-settings-columns" };
const _hoisted_17$1 = { class: "hh-lottery-setting-group" };
const _hoisted_18$1 = { key: 0 };
const _hoisted_19$1 = { key: 1 };
const _hoisted_20$1 = {
  key: 2,
  class: "hh-lottery-mode-note"
};
const _hoisted_21$1 = { class: "hh-lottery-switch" };
const _hoisted_22$1 = { class: "hh-lottery-switch" };
const _hoisted_23$1 = {
  key: 3,
  class: "hh-lottery-stacked-field"
};
const _hoisted_24$1 = {
  key: 4,
  class: "hh-lottery-mode-note"
};
const _hoisted_25$1 = { class: "hh-lottery-setting-group" };
const _hoisted_26$1 = { class: "hh-lottery-feature-toggle hh-lottery-switch" };
const _hoisted_27$1 = {
  key: 0,
  class: "hh-lottery-stop-box hh-lottery-prize-notice-box"
};
const _hoisted_28$1 = { class: "hh-lottery-prize-options" };
const _hoisted_29$1 = { class: "hh-lottery-check" };
const _hoisted_30$1 = { class: "hh-lottery-check" };
const _hoisted_31$1 = { class: "hh-lottery-check" };
const _hoisted_32$1 = { class: "hh-lottery-input-unit" };
const _hoisted_33$1 = { class: "hh-lottery-feature-toggle hh-lottery-switch" };
const _hoisted_34$1 = {
  key: 1,
  class: "hh-lottery-stop-box"
};
const _hoisted_35 = { class: "hh-lottery-prize-options" };
const _hoisted_36 = { class: "hh-lottery-check" };
const _hoisted_37 = { class: "hh-lottery-check" };
const _hoisted_38 = { class: "hh-lottery-check" };
const _hoisted_39 = { class: "hh-lottery-notification-options" };
const _hoisted_40 = { class: "hh-lottery-switch" };
const _hoisted_41 = { class: "hh-lottery-switch" };
const _hoisted_42 = { class: "hh-lottery-settings-actions" };
const _hoisted_43 = ["disabled"];
const _hoisted_44 = { class: "hh-lottery-card hh-lottery-result" };
const _hoisted_45 = ["disabled"];
const _hoisted_46 = ["disabled"];
const _hoisted_47 = ["disabled"];
const _hoisted_48 = ["disabled"];

const {computed: computed$1,onBeforeUnmount: onBeforeUnmount$1,onMounted: onMounted$1,reactive: reactive$1,ref: ref$1} = await importShared('vue');


const _sfc_main$1 = {
  __name: 'LotteryPanel',
  props: { pluginId: String, host: { type: Object, required: true } },
  setup(__props) {

const props = __props;
const { LoadingState, ErrorState, EmptyState } = useHostUi(props.host);
const loading = ref$1(true), loadError = ref$1('');
const cfg = reactive$1({ enabled: true, notify_result: true, notify_cookie_error: true, lottery_mode: 'fixed', lottery_count: 10, interval_seconds: 7, reserve_beans: 0, sync_every_draws: 20, auto_clean_lottery_mail: false, prize_notify_enabled: true, prize_notify_vip: true, prize_notify_invite: true, prize_notify_big_beans: true, prize_notify_keywords: '', prize_notify_cooldown: 300, stop_on_prize: false, stop_on_vip: true, stop_on_invite: true, stop_on_big_beans: true, big_bean_threshold: 500000, stop_prize_keywords: '', scheduled_stop_enabled: false, scheduled_stop_at: '' });
const status = ref$1({ running: false, completed: 0, target: 0, detail: '', last_prize: '', last_result: '', current_stats: {}, cumulative_stats: {} });
const busy = ref$1('');
const saving = ref$1(false);
const apiError = ref$1('');
let timer;

const progress = computed$1(() => status.value.target ? Math.min(100, Math.round(status.value.completed / status.value.target * 100)) : 0);
const stateText = computed$1(() => apiError.value ? '状态连接失败' : (status.value.running ? `正在抽奖 ${status.value.completed}/${status.value.target}` : (status.value.detail || '等待开始')));
const currentStats = computed$1(() => status.value.current_stats || {});
const cumulativeStats = computed$1(() => status.value.cumulative_stats || {});
const formatNumber = value => new Intl.NumberFormat('zh-CN').format(Number(value) || 0);
const formatSigned = value => `${Number(value) > 0 ? '+' : ''}${formatNumber(value)}`;
const profitTone = value => Number(value) > 0 ? 'positive' : Number(value) < 0 ? 'negative' : 'neutral';
const prizeRows = value => Object.entries(value?.prizes || {}).sort((a, b) => Number(b[1]) - Number(a[1])).slice(0, 20);

async function refresh() {
  try {
    const result = await props.host.callApi('/lottery/status', { method: 'POST', body: {} });
    if (!result || typeof result !== 'object' || !Object.hasOwn(result, 'running') || !Object.hasOwn(result, 'current_stats')) throw new Error('状态接口响应缺少运行字段')
    status.value = result;
    apiError.value = String(result.setup_error || '');
  } catch (error) {
    apiError.value = error?.message || String(error);
  }
}
async function save(showToast = true) {
  if (saving.value) return
  saving.value = true;
  try {
    cfg.lottery_mode = ['fixed', 'balance', 'reserve'].includes(cfg.lottery_mode) ? cfg.lottery_mode : 'fixed';
    cfg.lottery_count = Math.max(1, Math.trunc(Number(cfg.lottery_count) || 10));
    cfg.interval_seconds = Math.max(3, Math.min(Number(cfg.interval_seconds) || 7, 30));
    cfg.reserve_beans = Math.max(0, Math.trunc(Number(cfg.reserve_beans) || 0));
    cfg.sync_every_draws = Math.max(1, Math.min(200, Math.trunc(Number(cfg.sync_every_draws) || 20)));
    cfg.big_bean_threshold = Math.max(1, Math.trunc(Number(cfg.big_bean_threshold) || 500000));
    cfg.prize_notify_cooldown = Math.max(0, Math.min(86400, Math.trunc(Number(cfg.prize_notify_cooldown) || 300)));
    cfg.scheduled_stop_at = String(cfg.scheduled_stop_at || '');
    await props.host.saveConfig({ ...cfg });
    if (showToast) props.host.toast.success('转盘配置已保存');
  } catch (error) {
    if (showToast) props.host.toast.error(error.message || String(error));
    throw error
  } finally {
    saving.value = false;
  }
}
async function action(name, path, method = 'POST') {
  busy.value = name;
  try {
    if (name === 'run') await save(false);
    const result = await props.host.callApi(path, { method, body: method === 'POST' ? {} : undefined })
    ;(result.ok ? props.host.toast.success : props.host.toast.error)(result.message || '操作完成');
    await refresh();
  } catch (error) { props.host.toast.error(error.message || String(error)); }
  finally { busy.value = ''; }
}

async function load() {
  loading.value = true; loadError.value = '';
  try {
    Object.assign(cfg, await props.host.getConfig());
    await refresh();
  } catch (error) { loadError.value = error.message || String(error); }
  finally { loading.value = false; }
}
onMounted$1(async () => {
  await load();
  timer = setInterval(refresh, 1500);
});
onBeforeUnmount$1(() => clearInterval(timer));

return (_ctx, _cache) => {
  return (_openBlock$1(), _createElementBlock$1("section", _hoisted_1$1, [
    (loading.value)
      ? (_openBlock$1(), _createBlock$1(_unref$1(LoadingState), {
          key: 0,
          label: "正在读取转盘配置…"
        }))
      : (loadError.value)
        ? (_openBlock$1(), _createBlock$1(_unref$1(ErrorState), {
            key: 1,
            title: "转盘配置读取失败",
            message: loadError.value,
            onRetry: load
          }, null, 8, ["message"]))
        : (_openBlock$1(), _createElementBlock$1(_Fragment$1, { key: 2 }, [
            _createElementVNode$1("header", null, [
              _cache[30] || (_cache[30] = _createElementVNode$1("div", null, [
                _createElementVNode$1("p", { class: "hh-lottery-eyebrow" }, "HHANCLUB"),
                _createElementVNode$1("h2", null, "幸运转盘"),
                _createElementVNode$1("p", { class: "hh-lottery-sub" }, "可指定任意正整数次数，或按当前余额自动抽完。")
              ], -1)),
              _createElementVNode$1("span", {
                class: _normalizeClass$1(["hh-lottery-state", { live: status.value.running }])
              }, [
                _cache[29] || (_cache[29] = _createElementVNode$1("i", null, null, -1)),
                _createTextVNode$1(_toDisplayString$1(stateText.value), 1)
              ], 2)
            ]),
            (apiError.value)
              ? (_openBlock$1(), _createBlock$1(_unref$1(ErrorState), {
                  key: 0,
                  title: "转盘状态读取失败",
                  message: apiError.value,
                  onRetry: refresh
                }, null, 8, ["message"]))
              : _createCommentVNode$1("", true),
            _createElementVNode$1("div", _hoisted_2$1, [
              _createElementVNode$1("div", _hoisted_3$1, [
                _createElementVNode$1("strong", null, [
                  _createTextVNode$1(_toDisplayString$1(status.value.completed) + " ", 1),
                  _createElementVNode$1("small", null, "/ " + _toDisplayString$1(status.value.target || (cfg.lottery_mode === 'balance' ? '待计算' : cfg.lottery_count)) + " 次", 1)
                ]),
                _createElementVNode$1("span", null, _toDisplayString$1(progress.value) + "%", 1)
              ]),
              _createElementVNode$1("div", _hoisted_4$1, [
                _createElementVNode$1("i", {
                  style: _normalizeStyle$1({ width: progress.value + '%' })
                }, null, 4)
              ]),
              _createElementVNode$1("p", null, _toDisplayString$1(status.value.last_prize ? `最近奖品：${status.value.last_prize}` : '开始后这里会实时显示进度与最近奖品。'), 1),
              _createElementVNode$1("div", _hoisted_5$1, [
                _createElementVNode$1("section", null, [
                  _createElementVNode$1("div", _hoisted_6$1, [
                    _cache[31] || (_cache[31] = _createElementVNode$1("h3", null, "当前任务", -1)),
                    _createElementVNode$1("span", null, _toDisplayString$1(formatNumber(currentStats.value.count)) + " 次 · 消耗 " + _toDisplayString$1(formatNumber(currentStats.value.cost)), 1)
                  ]),
                  _createElementVNode$1("div", _hoisted_7$1, [
                    _createElementVNode$1("span", null, "憨豆奖品 " + _toDisplayString$1(formatNumber(currentStats.value.beans)), 1),
                    _createElementVNode$1("b", {
                      class: _normalizeClass$1(["hh-lottery-profit", profitTone(currentStats.value.profit)])
                    }, "净盈亏 " + _toDisplayString$1(formatSigned(currentStats.value.profit)), 3)
                  ]),
                  (prizeRows(currentStats.value).length)
                    ? (_openBlock$1(), _createElementBlock$1("ul", _hoisted_8$1, [
                        (_openBlock$1(true), _createElementBlock$1(_Fragment$1, null, _renderList$1(prizeRows(currentStats.value), ([name, count]) => {
                          return (_openBlock$1(), _createElementBlock$1("li", { key: name }, [
                            _createElementVNode$1("span", null, _toDisplayString$1(name), 1),
                            _createElementVNode$1("b", null, "× " + _toDisplayString$1(formatNumber(count)), 1)
                          ]))
                        }), 128))
                      ]))
                    : (_openBlock$1(), _createBlock$1(_unref$1(EmptyState), {
                        key: 1,
                        title: "本轮暂无奖品",
                        description: "本轮奖品将在这里实时累积。"
                      }))
                ]),
                _createElementVNode$1("section", null, [
                  _createElementVNode$1("div", _hoisted_9$1, [
                    _cache[32] || (_cache[32] = _createElementVNode$1("h3", null, "累计奖品", -1)),
                    _createElementVNode$1("span", null, _toDisplayString$1(formatNumber(cumulativeStats.value.count)) + " 次 · 消耗 " + _toDisplayString$1(formatNumber(cumulativeStats.value.cost)), 1)
                  ]),
                  _createElementVNode$1("div", _hoisted_10$1, [
                    _createElementVNode$1("span", null, "憨豆奖品 " + _toDisplayString$1(formatNumber(cumulativeStats.value.beans)), 1),
                    _createElementVNode$1("b", {
                      class: _normalizeClass$1(["hh-lottery-profit", profitTone(cumulativeStats.value.profit)])
                    }, "净盈亏 " + _toDisplayString$1(formatSigned(cumulativeStats.value.profit)), 3)
                  ]),
                  (prizeRows(cumulativeStats.value).length)
                    ? (_openBlock$1(), _createElementBlock$1("ul", _hoisted_11$1, [
                        (_openBlock$1(true), _createElementBlock$1(_Fragment$1, null, _renderList$1(prizeRows(cumulativeStats.value), ([name, count]) => {
                          return (_openBlock$1(), _createElementBlock$1("li", { key: name }, [
                            _createElementVNode$1("span", null, _toDisplayString$1(name), 1),
                            _createElementVNode$1("b", null, "× " + _toDisplayString$1(formatNumber(count)), 1)
                          ]))
                        }), 128))
                      ]))
                    : (_openBlock$1(), _createBlock$1(_unref$1(EmptyState), {
                        key: 1,
                        title: "暂无累计记录",
                        description: "完成第一次抽奖后显示累计记录。"
                      }))
                ])
              ])
            ]),
            _createElementVNode$1("div", _hoisted_12$1, [
              _createElementVNode$1("div", _hoisted_13$1, [
                _createElementVNode$1("div", _hoisted_14$1, [
                  _cache[35] || (_cache[35] = _createElementVNode$1("div", null, [
                    _createElementVNode$1("h3", null, "抽奖设置"),
                    _createElementVNode$1("p", null, "配置抽取策略、停止条件与结果通知。")
                  ], -1)),
                  _createElementVNode$1("label", _hoisted_15$1, [
                    _cache[33] || (_cache[33] = _createElementVNode$1("span", null, [
                      _createElementVNode$1("b", null, "启用转盘"),
                      _createElementVNode$1("small", null, "允许启动新任务")
                    ], -1)),
                    _withDirectives$1(_createElementVNode$1("input", {
                      "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((cfg.enabled) = $event)),
                      type: "checkbox"
                    }, null, 512), [
                      [_vModelCheckbox$1, cfg.enabled]
                    ]),
                    _cache[34] || (_cache[34] = _createElementVNode$1("span", {
                      class: "hh-lottery-switch-track",
                      "aria-hidden": "true"
                    }, [
                      _createElementVNode$1("span")
                    ], -1))
                  ])
                ]),
                _createElementVNode$1("div", _hoisted_16$1, [
                  _createElementVNode$1("section", _hoisted_17$1, [
                    _cache[47] || (_cache[47] = _createElementVNode$1("h4", null, "抽取与计划", -1)),
                    _createElementVNode$1("label", null, [
                      _cache[37] || (_cache[37] = _createElementVNode$1("span", null, "抽奖方式", -1)),
                      _withDirectives$1(_createElementVNode$1("select", {
                        "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((cfg.lottery_mode) = $event))
                      }, [...(_cache[36] || (_cache[36] = [
                        _createElementVNode$1("option", { value: "fixed" }, "指定次数", -1),
                        _createElementVNode$1("option", { value: "balance" }, "按余额抽完", -1),
                        _createElementVNode$1("option", { value: "reserve" }, "保留余额抽取", -1)
                      ]))], 512), [
                        [_vModelSelect, cfg.lottery_mode]
                      ])
                    ]),
                    (cfg.lottery_mode === 'fixed')
                      ? (_openBlock$1(), _createElementBlock$1("label", _hoisted_18$1, [
                          _cache[38] || (_cache[38] = _createElementVNode$1("span", null, "抽奖次数", -1)),
                          _withDirectives$1(_createElementVNode$1("input", {
                            "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((cfg.lottery_count) = $event)),
                            type: "number",
                            min: "1",
                            step: "1"
                          }, null, 512), [
                            [
                              _vModelText$1,
                              cfg.lottery_count,
                              void 0,
                              { number: true }
                            ]
                          ])
                        ]))
                      : (cfg.lottery_mode === 'reserve')
                        ? (_openBlock$1(), _createElementBlock$1("label", _hoisted_19$1, [
                            _cache[39] || (_cache[39] = _createElementVNode$1("span", null, "保留憨豆", -1)),
                            _withDirectives$1(_createElementVNode$1("input", {
                              "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((cfg.reserve_beans) = $event)),
                              type: "number",
                              min: "0",
                              step: "1000"
                            }, null, 512), [
                              [
                                _vModelText$1,
                                cfg.reserve_beans,
                                void 0,
                                { number: true }
                              ]
                            ])
                          ]))
                        : (_openBlock$1(), _createElementBlock$1("p", _hoisted_20$1, "启动时读取余额与单次消耗，自动计算本次可抽次数。")),
                    _createElementVNode$1("label", null, [
                      _cache[40] || (_cache[40] = _createElementVNode$1("span", null, "抽奖间隔（秒）", -1)),
                      _withDirectives$1(_createElementVNode$1("input", {
                        "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((cfg.interval_seconds) = $event)),
                        type: "number",
                        min: "3",
                        max: "30"
                      }, null, 512), [
                        [
                          _vModelText$1,
                          cfg.interval_seconds,
                          void 0,
                          { number: true }
                        ]
                      ])
                    ]),
                    _createElementVNode$1("label", null, [
                      _cache[41] || (_cache[41] = _createElementVNode$1("span", null, "余额校准间隔", -1)),
                      _withDirectives$1(_createElementVNode$1("input", {
                        "onUpdate:modelValue": _cache[5] || (_cache[5] = $event => ((cfg.sync_every_draws) = $event)),
                        type: "number",
                        min: "1",
                        max: "200"
                      }, null, 512), [
                        [
                          _vModelText$1,
                          cfg.sync_every_draws,
                          void 0,
                          { number: true }
                        ]
                      ])
                    ]),
                    _createElementVNode$1("label", _hoisted_21$1, [
                      _withDirectives$1(_createElementVNode$1("input", {
                        "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((cfg.auto_clean_lottery_mail) = $event)),
                        type: "checkbox"
                      }, null, 512), [
                        [_vModelCheckbox$1, cfg.auto_clean_lottery_mail]
                      ]),
                      _cache[42] || (_cache[42] = _createElementVNode$1("span", {
                        class: "hh-lottery-switch-track",
                        "aria-hidden": "true"
                      }, [
                        _createElementVNode$1("span")
                      ], -1)),
                      _cache[43] || (_cache[43] = _createElementVNode$1("span", null, "校准时清理转盘通知", -1))
                    ]),
                    _cache[48] || (_cache[48] = _createElementVNode$1("div", { class: "hh-lottery-group-divider" }, null, -1)),
                    _createElementVNode$1("label", _hoisted_22$1, [
                      _withDirectives$1(_createElementVNode$1("input", {
                        "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((cfg.scheduled_stop_enabled) = $event)),
                        type: "checkbox"
                      }, null, 512), [
                        [_vModelCheckbox$1, cfg.scheduled_stop_enabled]
                      ]),
                      _cache[44] || (_cache[44] = _createElementVNode$1("span", {
                        class: "hh-lottery-switch-track",
                        "aria-hidden": "true"
                      }, [
                        _createElementVNode$1("span")
                      ], -1)),
                      _cache[45] || (_cache[45] = _createElementVNode$1("span", null, "到指定日期时间自动停止", -1))
                    ]),
                    (cfg.scheduled_stop_enabled)
                      ? (_openBlock$1(), _createElementBlock$1("label", _hoisted_23$1, [
                          _cache[46] || (_cache[46] = _createElementVNode$1("span", null, "停止日期时间", -1)),
                          _withDirectives$1(_createElementVNode$1("input", {
                            "onUpdate:modelValue": _cache[8] || (_cache[8] = $event => ((cfg.scheduled_stop_at) = $event)),
                            type: "datetime-local"
                          }, null, 512), [
                            [_vModelText$1, cfg.scheduled_stop_at]
                          ])
                        ]))
                      : _createCommentVNode$1("", true),
                    (cfg.scheduled_stop_enabled)
                      ? (_openBlock$1(), _createElementBlock$1("p", _hoisted_24$1, "计划会持久化，平台重启后继续剩余任务，并按时停止。"))
                      : _createCommentVNode$1("", true)
                  ]),
                  _createElementVNode$1("section", _hoisted_25$1, [
                    _cache[69] || (_cache[69] = _createElementVNode$1("h4", null, "大奖与通知", -1)),
                    _createElementVNode$1("label", _hoisted_26$1, [
                      _cache[49] || (_cache[49] = _createElementVNode$1("span", null, [
                        _createElementVNode$1("b", null, "实时大奖通知"),
                        _createElementVNode$1("small", null, "命中后立即推送富文本表格")
                      ], -1)),
                      _withDirectives$1(_createElementVNode$1("input", {
                        "onUpdate:modelValue": _cache[9] || (_cache[9] = $event => ((cfg.prize_notify_enabled) = $event)),
                        type: "checkbox"
                      }, null, 512), [
                        [_vModelCheckbox$1, cfg.prize_notify_enabled]
                      ]),
                      _cache[50] || (_cache[50] = _createElementVNode$1("span", {
                        class: "hh-lottery-switch-track",
                        "aria-hidden": "true"
                      }, [
                        _createElementVNode$1("span")
                      ], -1))
                    ]),
                    (cfg.prize_notify_enabled)
                      ? (_openBlock$1(), _createElementBlock$1("div", _hoisted_27$1, [
                          _createElementVNode$1("div", _hoisted_28$1, [
                            _createElementVNode$1("label", _hoisted_29$1, [
                              _withDirectives$1(_createElementVNode$1("input", {
                                "onUpdate:modelValue": _cache[10] || (_cache[10] = $event => ((cfg.prize_notify_vip) = $event)),
                                type: "checkbox"
                              }, null, 512), [
                                [_vModelCheckbox$1, cfg.prize_notify_vip]
                              ]),
                              _cache[51] || (_cache[51] = _createTextVNode$1(" VIP", -1))
                            ]),
                            _createElementVNode$1("label", _hoisted_30$1, [
                              _withDirectives$1(_createElementVNode$1("input", {
                                "onUpdate:modelValue": _cache[11] || (_cache[11] = $event => ((cfg.prize_notify_invite) = $event)),
                                type: "checkbox"
                              }, null, 512), [
                                [_vModelCheckbox$1, cfg.prize_notify_invite]
                              ]),
                              _cache[52] || (_cache[52] = _createTextVNode$1(" 邀请", -1))
                            ]),
                            _createElementVNode$1("label", _hoisted_31$1, [
                              _withDirectives$1(_createElementVNode$1("input", {
                                "onUpdate:modelValue": _cache[12] || (_cache[12] = $event => ((cfg.prize_notify_big_beans) = $event)),
                                type: "checkbox"
                              }, null, 512), [
                                [_vModelCheckbox$1, cfg.prize_notify_big_beans]
                              ]),
                              _cache[53] || (_cache[53] = _createTextVNode$1(" 大额憨豆", -1))
                            ])
                          ]),
                          _createElementVNode$1("label", null, [
                            _cache[54] || (_cache[54] = _createElementVNode$1("span", null, "大额门槛", -1)),
                            _withDirectives$1(_createElementVNode$1("input", {
                              "onUpdate:modelValue": _cache[13] || (_cache[13] = $event => ((cfg.big_bean_threshold) = $event)),
                              type: "number",
                              min: "1",
                              step: "10000"
                            }, null, 512), [
                              [
                                _vModelText$1,
                                cfg.big_bean_threshold,
                                void 0,
                                { number: true }
                              ]
                            ])
                          ]),
                          _createElementVNode$1("label", null, [
                            _cache[55] || (_cache[55] = _createElementVNode$1("span", null, "通知关键词", -1)),
                            _withDirectives$1(_createElementVNode$1("input", {
                              "onUpdate:modelValue": _cache[14] || (_cache[14] = $event => ((cfg.prize_notify_keywords) = $event)),
                              type: "text",
                              placeholder: "逗号分隔"
                            }, null, 512), [
                              [_vModelText$1, cfg.prize_notify_keywords]
                            ])
                          ]),
                          _createElementVNode$1("label", null, [
                            _cache[57] || (_cache[57] = _createElementVNode$1("span", null, "相同奖品冷却", -1)),
                            _createElementVNode$1("div", _hoisted_32$1, [
                              _withDirectives$1(_createElementVNode$1("input", {
                                "onUpdate:modelValue": _cache[15] || (_cache[15] = $event => ((cfg.prize_notify_cooldown) = $event)),
                                type: "number",
                                min: "0",
                                max: "86400"
                              }, null, 512), [
                                [
                                  _vModelText$1,
                                  cfg.prize_notify_cooldown,
                                  void 0,
                                  { number: true }
                                ]
                              ]),
                              _cache[56] || (_cache[56] = _createElementVNode$1("em", null, "秒", -1))
                            ])
                          ])
                        ]))
                      : _createCommentVNode$1("", true),
                    _createElementVNode$1("label", _hoisted_33$1, [
                      _cache[58] || (_cache[58] = _createElementVNode$1("span", null, [
                        _createElementVNode$1("b", null, "命中大奖后自动停止"),
                        _createElementVNode$1("small", null, "关闭时只通知，不中断任务")
                      ], -1)),
                      _withDirectives$1(_createElementVNode$1("input", {
                        "onUpdate:modelValue": _cache[16] || (_cache[16] = $event => ((cfg.stop_on_prize) = $event)),
                        type: "checkbox"
                      }, null, 512), [
                        [_vModelCheckbox$1, cfg.stop_on_prize]
                      ]),
                      _cache[59] || (_cache[59] = _createElementVNode$1("span", {
                        class: "hh-lottery-switch-track",
                        "aria-hidden": "true"
                      }, [
                        _createElementVNode$1("span")
                      ], -1))
                    ]),
                    (cfg.stop_on_prize)
                      ? (_openBlock$1(), _createElementBlock$1("div", _hoisted_34$1, [
                          _createElementVNode$1("div", _hoisted_35, [
                            _createElementVNode$1("label", _hoisted_36, [
                              _withDirectives$1(_createElementVNode$1("input", {
                                "onUpdate:modelValue": _cache[17] || (_cache[17] = $event => ((cfg.stop_on_vip) = $event)),
                                type: "checkbox"
                              }, null, 512), [
                                [_vModelCheckbox$1, cfg.stop_on_vip]
                              ]),
                              _cache[60] || (_cache[60] = _createTextVNode$1(" VIP", -1))
                            ]),
                            _createElementVNode$1("label", _hoisted_37, [
                              _withDirectives$1(_createElementVNode$1("input", {
                                "onUpdate:modelValue": _cache[18] || (_cache[18] = $event => ((cfg.stop_on_invite) = $event)),
                                type: "checkbox"
                              }, null, 512), [
                                [_vModelCheckbox$1, cfg.stop_on_invite]
                              ]),
                              _cache[61] || (_cache[61] = _createTextVNode$1(" 邀请", -1))
                            ]),
                            _createElementVNode$1("label", _hoisted_38, [
                              _withDirectives$1(_createElementVNode$1("input", {
                                "onUpdate:modelValue": _cache[19] || (_cache[19] = $event => ((cfg.stop_on_big_beans) = $event)),
                                type: "checkbox"
                              }, null, 512), [
                                [_vModelCheckbox$1, cfg.stop_on_big_beans]
                              ]),
                              _cache[62] || (_cache[62] = _createTextVNode$1(" 大额憨豆", -1))
                            ])
                          ]),
                          _createElementVNode$1("label", null, [
                            _cache[63] || (_cache[63] = _createElementVNode$1("span", null, "大额门槛", -1)),
                            _withDirectives$1(_createElementVNode$1("input", {
                              "onUpdate:modelValue": _cache[20] || (_cache[20] = $event => ((cfg.big_bean_threshold) = $event)),
                              type: "number",
                              min: "1",
                              step: "10000"
                            }, null, 512), [
                              [
                                _vModelText$1,
                                cfg.big_bean_threshold,
                                void 0,
                                { number: true }
                              ]
                            ])
                          ]),
                          _createElementVNode$1("label", null, [
                            _cache[64] || (_cache[64] = _createElementVNode$1("span", null, "自定义关键词", -1)),
                            _withDirectives$1(_createElementVNode$1("input", {
                              "onUpdate:modelValue": _cache[21] || (_cache[21] = $event => ((cfg.stop_prize_keywords) = $event)),
                              type: "text",
                              placeholder: "逗号分隔"
                            }, null, 512), [
                              [_vModelText$1, cfg.stop_prize_keywords]
                            ])
                          ])
                        ]))
                      : _createCommentVNode$1("", true),
                    _createElementVNode$1("div", _hoisted_39, [
                      _createElementVNode$1("label", _hoisted_40, [
                        _withDirectives$1(_createElementVNode$1("input", {
                          "onUpdate:modelValue": _cache[22] || (_cache[22] = $event => ((cfg.notify_result) = $event)),
                          type: "checkbox"
                        }, null, 512), [
                          [_vModelCheckbox$1, cfg.notify_result]
                        ]),
                        _cache[65] || (_cache[65] = _createElementVNode$1("span", {
                          class: "hh-lottery-switch-track",
                          "aria-hidden": "true"
                        }, [
                          _createElementVNode$1("span")
                        ], -1)),
                        _cache[66] || (_cache[66] = _createElementVNode$1("span", null, "完成结果", -1))
                      ]),
                      _createElementVNode$1("label", _hoisted_41, [
                        _withDirectives$1(_createElementVNode$1("input", {
                          "onUpdate:modelValue": _cache[23] || (_cache[23] = $event => ((cfg.notify_cookie_error) = $event)),
                          type: "checkbox"
                        }, null, 512), [
                          [_vModelCheckbox$1, cfg.notify_cookie_error]
                        ]),
                        _cache[67] || (_cache[67] = _createElementVNode$1("span", {
                          class: "hh-lottery-switch-track",
                          "aria-hidden": "true"
                        }, [
                          _createElementVNode$1("span")
                        ], -1)),
                        _cache[68] || (_cache[68] = _createElementVNode$1("span", null, "Cookie 异常", -1))
                      ])
                    ])
                  ])
                ]),
                _createElementVNode$1("div", _hoisted_42, [
                  _createElementVNode$1("button", {
                    class: "hh-lottery-secondary",
                    disabled: saving.value,
                    onClick: _cache[24] || (_cache[24] = $event => (save()))
                  }, _toDisplayString$1(saving.value ? '保存中…' : '保存设置'), 9, _hoisted_43)
                ])
              ]),
              _createElementVNode$1("div", _hoisted_44, [
                _cache[70] || (_cache[70] = _createElementVNode$1("div", { class: "hh-lottery-result-heading" }, [
                  _createElementVNode$1("h3", null, "最近结果"),
                  _createElementVNode$1("span", null, "自动刷新")
                ], -1)),
                _createElementVNode$1("pre", null, _toDisplayString$1(status.value.last_result || '还没有抽奖记录。'), 1)
              ])
            ]),
            _createElementVNode$1("footer", null, [
              _createElementVNode$1("button", {
                class: "hh-lottery-primary",
                disabled: busy.value || status.value.running || !cfg.enabled,
                onClick: _cache[25] || (_cache[25] = $event => (action('run', '/lottery/run')))
              }, _toDisplayString$1(busy.value === 'run' ? '正在启动…' : '开始抽奖'), 9, _hoisted_45),
              _createElementVNode$1("button", {
                class: "hh-lottery-danger",
                disabled: busy.value || !status.value.running,
                onClick: _cache[26] || (_cache[26] = $event => (action('stop', '/lottery/stop')))
              }, "停止抽奖", 8, _hoisted_46),
              _createElementVNode$1("button", {
                class: "hh-lottery-secondary",
                disabled: busy.value,
                onClick: _cache[27] || (_cache[27] = $event => (action('cookie', '/lottery/cookie/check', 'GET')))
              }, "检查 Cookie 与余额", 8, _hoisted_47),
              _createElementVNode$1("button", {
                class: "hh-lottery-secondary",
                disabled: busy.value || status.value.running,
                onClick: _cache[28] || (_cache[28] = $event => (action('mail', '/lottery/mail/clean')))
              }, "清理转盘通知", 8, _hoisted_48)
            ])
          ], 64))
  ]))
}
}

};
const LotteryPanel = /*#__PURE__*/_export_sfc(_sfc_main$1, [['__scopeId',"data-v-9440c35c"]]);

const {unref:_unref,openBlock:_openBlock,createBlock:_createBlock,createCommentVNode:_createCommentVNode,createElementBlock:_createElementBlock,createElementVNode:_createElementVNode,toDisplayString:_toDisplayString,createTextVNode:_createTextVNode,normalizeClass:_normalizeClass,Fragment:_Fragment,normalizeStyle:_normalizeStyle,vModelCheckbox:_vModelCheckbox,withDirectives:_withDirectives,vModelText:_vModelText,renderList:_renderList} = await importShared('vue');


const _hoisted_1 = { class: "hh-read" };
const _hoisted_2 = { class: "hh-read-header" };
const _hoisted_3 = { class: "hh-read-title-wrap" };
const _hoisted_4 = ["innerHTML"];
const _hoisted_5 = {
  class: "hh-read-run-area",
  "aria-labelledby": "run-heading"
};
const _hoisted_6 = { class: "hh-read-run-copy" };
const _hoisted_7 = { class: "hh-read-meta" };
const _hoisted_8 = { class: "hh-read-actions" };
const _hoisted_9 = ["disabled"];
const _hoisted_10 = ["innerHTML"];
const _hoisted_11 = ["disabled"];
const _hoisted_12 = ["innerHTML"];
const _hoisted_13 = ["disabled"];
const _hoisted_14 = ["innerHTML"];
const _hoisted_15 = ["disabled"];
const _hoisted_16 = ["innerHTML"];
const _hoisted_17 = ["aria-valuenow"];
const _hoisted_18 = { class: "hh-read-content-grid" };
const _hoisted_19 = {
  class: "hh-read-settings",
  "aria-labelledby": "settings-heading"
};
const _hoisted_20 = { class: "hh-read-section-head" };
const _hoisted_21 = ["disabled"];
const _hoisted_22 = { class: "hh-read-toggle-row" };
const _hoisted_23 = { class: "hh-read-toggle-row" };
const _hoisted_24 = { class: "hh-read-field-grid" };
const _hoisted_25 = { class: "hh-read-input-unit" };
const _hoisted_26 = { class: "hh-read-input-unit" };
const _hoisted_27 = {
  class: "hh-read-history-area",
  "aria-labelledby": "history-heading"
};
const _hoisted_28 = { class: "hh-read-section-head" };
const _hoisted_29 = { class: "hh-read-head-actions" };
const _hoisted_30 = ["innerHTML"];
const _hoisted_31 = ["disabled"];
const _hoisted_32 = ["innerHTML"];
const _hoisted_33 = {
  key: 1,
  class: "hh-read-history-list"
};
const _hoisted_34 = { class: "hh-read-history-meta" };

const {computed,onBeforeUnmount,onMounted,reactive,ref} = await importShared('vue');


const _sfc_main = {
  __name: 'ReadPanel',
  props: {
  pluginId: { type: String, required: true },
  host: { type: Object, required: true },
},
  setup(__props) {

const props = __props;
const { LoadingState, ErrorState, EmptyState, confirm } = useHostUi(props.host);

const cfg = reactive({ enabled: true, notify_result: true, page_delay: 1, max_pages: 200 });
const status = ref({
  running: false, phase: 'idle', message: '正在读取状态…', current_page: 0,
  total_pages: 0, processed: 0, started_at: '', finished_at: '', stop_requested: false,
});
const history = ref([]);
const loading = ref(true);
const saving = ref(false);
const starting = ref(false);
const deleting = ref(false);
const stopping = ref(false);
const checking = ref(false);
const clearing = ref(false);
const apiError = ref('');
const loadError = ref('');
let timer = null;

const phaseLabel = computed(() => ({
  idle: '待运行', checking: '检查登录', searching: '查找未读', processing: '处理中',
  completed: '已完成', stopped: '已停止', failed: '运行失败',
}[status.value.phase] || '待运行'));

const progress = computed(() => {
  const total = Number(status.value.total_pages || 0);
  const current = Number(status.value.current_page || 0);
  if (!total) return 0
  return Math.max(0, Math.min(100, Math.round(current / total * 100)))
});

const statusTone = computed(() => {
  if (status.value.running) return 'active'
  if (status.value.phase === 'failed') return 'danger'
  if (status.value.phase === 'completed') return 'success'
  return 'neutral'
});

function iconPath(name) {
  const paths = {
    inbox: '<path d="M4 5.5h16v13H4z"/><path d="M4 14h4l2 2h4l2-2h4"/>',
    play: '<path d="m8 5 11 7-11 7z"/>',
    stop: '<rect x="6" y="6" width="12" height="12" rx="1"/>',
    shield: '<path d="M12 3 5.5 5.8v5.1c0 4.3 2.8 7.8 6.5 9.1 3.7-1.3 6.5-4.8 6.5-9.1V5.8z"/><path d="m9 12 2 2 4-4"/>',
    trash: '<path d="M4 7h16M9 7V4h6v3m-8 0 1 13h8l1-13M10 11v5m4-5v5"/>',
    refresh: '<path d="M20 7v5h-5M4 17v-5h5"/><path d="M6.1 9a7 7 0 0 1 11.3-2.4L20 9M4 15l2.6 2.4A7 7 0 0 0 17.9 15"/>',
  };
  return paths[name] || ''
}

async function loadStatus() {
  try {
    const result = await props.host.callApi('/read/status', { method: 'POST', body: {} });
    if (!result || typeof result !== 'object' || !Object.hasOwn(result, 'running') || !Object.hasOwn(result, 'phase')) throw new Error('状态接口响应缺少运行字段')
    status.value = result;
    apiError.value = '';
  } catch (error) { apiError.value = error?.message || String(error); }
}

async function loadHistory() {
  try { history.value = (await props.host.callApi('/read/history', { method: 'POST', body: {} })).items || []; }
  catch (error) { props.host.toast.error('读取运行记录失败：' + (error.message || error)); }
}

async function save() {
  saving.value = true;
  try {
    cfg.page_delay = Math.max(0.2, Math.min(Number(cfg.page_delay) || 1, 10));
    cfg.max_pages = Math.max(1, Math.min(Number(cfg.max_pages) || 200, 1000));
    await props.host.saveConfig({ ...cfg });
    props.host.toast.success('配置已保存');
  } catch (error) {
    props.host.toast.error('保存失败：' + (error.message || error));
  } finally { saving.value = false; }
}

async function run() {
  starting.value = true;
  try {
    await props.host.saveConfig({ ...cfg });
    const result = await props.host.callApi('/read/run', { method: 'POST', body: {} });
    result.ok ? props.host.toast.success(result.message) : props.host.toast.error(result.message);
    await loadStatus();
  } catch (error) {
    props.host.toast.error('启动失败：' + (error.message || error));
  } finally { starting.value = false; }
}

async function runDelete() {
  if (!await confirm({ title: '删除收件箱全部消息？', message: 'HHanClub 收件箱中的已读和未读消息都会被永久删除，此操作无法撤销。', confirmText: '删除全部消息', danger: true })) return
  deleting.value = true;
  try {
    await props.host.saveConfig({ ...cfg });
    const result = await props.host.callApi('/read/delete', { method: 'POST', body: {} });
    result.ok ? props.host.toast.success(result.message) : props.host.toast.error(result.message);
    await loadStatus();
  } catch (error) {
    props.host.toast.error('启动删除失败：' + (error.message || error));
  } finally { deleting.value = false; }
}

async function stop() {
  stopping.value = true;
  try {
    const result = await props.host.callApi('/read/stop', { method: 'POST', body: {} });
    result.ok ? props.host.toast.success(result.message) : props.host.toast.error(result.message);
    await loadStatus();
  } catch (error) {
    props.host.toast.error('停止失败：' + (error.message || error));
  } finally { stopping.value = false; }
}

async function checkCookie() {
  checking.value = true;
  try {
    const result = await props.host.callApi('/read/cookie/check');
    result.ok ? props.host.toast.success(result.message) : props.host.toast.error(result.message);
  } catch (error) {
    props.host.toast.error('检查失败：' + (error.message || error));
  } finally { checking.value = false; }
}

async function clearHistory() {
  if (!await confirm({ title: '清空最近运行记录？', message: '清空后无法恢复。', confirmText: '清空记录', danger: true })) return
  clearing.value = true;
  try {
    const result = await props.host.callApi('/read/history/clear', { method: 'POST', body: {} });
    history.value = [];
    props.host.toast.success(result.message);
  } catch (error) {
    props.host.toast.error('清空失败：' + (error.message || error));
  } finally { clearing.value = false; }
}

function historyStatus(item) {
  return ({ completed: '完成', stopped: '停止', failed: '失败' }[item.status] || item.status)
}

function operationLabel(item) { return item.operation === 'delete' ? '删除' : '已读' }

async function load() {
  loading.value = true; loadError.value = '';
  try {
    Object.assign(cfg, await props.host.getConfig() || {});
    await Promise.all([loadStatus(), loadHistory()]);
  } catch (error) {
    loadError.value = error.message || String(error);
    props.host.toast.error('读取插件数据失败：' + (error.message || error));
  } finally { loading.value = false; }
}
onMounted(async () => {
  await load();
  timer = window.setInterval(async () => {
    const wasRunning = status.value.running;
    await loadStatus();
    if (wasRunning && !status.value.running) await loadHistory();
  }, 1500);
});

onBeforeUnmount(() => { if (timer) window.clearInterval(timer); });

return (_ctx, _cache) => {
  return (_openBlock(), _createElementBlock("div", _hoisted_1, [
    (loading.value)
      ? (_openBlock(), _createBlock(_unref(LoadingState), {
          key: 0,
          label: "正在读取消息管理设置…"
        }))
      : (loadError.value)
        ? (_openBlock(), _createBlock(_unref(ErrorState), {
            key: 1,
            title: "消息管理设置读取失败",
            message: loadError.value,
            onRetry: load
          }, null, 8, ["message"]))
        : (_openBlock(), _createElementBlock(_Fragment, { key: 2 }, [
            (apiError.value)
              ? (_openBlock(), _createBlock(_unref(ErrorState), {
                  key: 0,
                  title: "消息管理状态读取失败",
                  message: apiError.value,
                  onRetry: loadStatus
                }, null, 8, ["message"]))
              : _createCommentVNode("", true),
            _createElementVNode("header", _hoisted_2, [
              _createElementVNode("div", _hoisted_3, [
                (_openBlock(), _createElementBlock("svg", {
                  class: "hh-read-title-icon",
                  viewBox: "0 0 24 24",
                  "aria-hidden": "true",
                  innerHTML: iconPath('inbox')
                }, null, 8, _hoisted_4)),
                _cache[4] || (_cache[4] = _createElementVNode("div", null, [
                  _createElementVNode("h2", null, "消息管理"),
                  _createElementVNode("p", null, "可以将未读消息批量设为已读，或删除收件箱全部消息。")
                ], -1))
              ]),
              _createElementVNode("span", {
                class: _normalizeClass(["hh-read-state", statusTone.value])
              }, [
                _cache[5] || (_cache[5] = _createElementVNode("i", null, null, -1)),
                _createTextVNode(_toDisplayString(phaseLabel.value), 1)
              ], 2)
            ]),
            _createElementVNode("section", _hoisted_5, [
              _createElementVNode("div", _hoisted_6, [
                _cache[6] || (_cache[6] = _createElementVNode("span", {
                  id: "run-heading",
                  class: "hh-read-section-label"
                }, "当前任务", -1)),
                _createElementVNode("strong", null, _toDisplayString(status.value.message), 1),
                _createElementVNode("span", _hoisted_7, [
                  (status.value.total_pages)
                    ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                        _createTextVNode("第 " + _toDisplayString(status.value.current_page) + "/" + _toDisplayString(status.value.total_pages) + " 页 · ", 1)
                      ], 64))
                    : _createCommentVNode("", true),
                  _createTextVNode(" 已处理 " + _toDisplayString(status.value.processed) + " 条 ", 1)
                ])
              ]),
              _createElementVNode("div", _hoisted_8, [
                (!status.value.running)
                  ? (_openBlock(), _createElementBlock("button", {
                      key: 0,
                      class: "hh-read-button hh-read-primary",
                      disabled: starting.value || !cfg.enabled,
                      onClick: run
                    }, [
                      (_openBlock(), _createElementBlock("svg", {
                        viewBox: "0 0 24 24",
                        "aria-hidden": "true",
                        innerHTML: iconPath('play')
                      }, null, 8, _hoisted_10)),
                      _createTextVNode(" " + _toDisplayString(starting.value ? '启动中…' : '开始全部已读'), 1)
                    ], 8, _hoisted_9))
                  : _createCommentVNode("", true),
                (!status.value.running)
                  ? (_openBlock(), _createElementBlock("button", {
                      key: 1,
                      class: "hh-read-button hh-read-danger",
                      disabled: deleting.value || !cfg.enabled,
                      onClick: runDelete
                    }, [
                      (_openBlock(), _createElementBlock("svg", {
                        viewBox: "0 0 24 24",
                        "aria-hidden": "true",
                        innerHTML: iconPath('trash')
                      }, null, 8, _hoisted_12)),
                      _createTextVNode(" " + _toDisplayString(deleting.value ? '启动中…' : '删除全部消息'), 1)
                    ], 8, _hoisted_11))
                  : (_openBlock(), _createElementBlock("button", {
                      key: 2,
                      class: "hh-read-button hh-read-danger",
                      disabled: stopping.value || status.value.stop_requested,
                      onClick: stop
                    }, [
                      (_openBlock(), _createElementBlock("svg", {
                        viewBox: "0 0 24 24",
                        "aria-hidden": "true",
                        innerHTML: iconPath('stop')
                      }, null, 8, _hoisted_14)),
                      _createTextVNode(" " + _toDisplayString(status.value.stop_requested ? '等待停止…' : stopping.value ? '提交中…' : '停止任务'), 1)
                    ], 8, _hoisted_13)),
                _createElementVNode("button", {
                  class: "hh-read-button",
                  disabled: checking.value || status.value.running,
                  onClick: checkCookie
                }, [
                  (_openBlock(), _createElementBlock("svg", {
                    viewBox: "0 0 24 24",
                    "aria-hidden": "true",
                    innerHTML: iconPath('shield')
                  }, null, 8, _hoisted_16)),
                  _createTextVNode(" " + _toDisplayString(checking.value ? '检查中…' : '检查 Cookie'), 1)
                ], 8, _hoisted_15)
              ]),
              _createElementVNode("div", {
                class: "hh-read-progress",
                role: "progressbar",
                "aria-valuenow": progress.value,
                "aria-valuemin": "0",
                "aria-valuemax": "100"
              }, [
                _createElementVNode("span", {
                  style: _normalizeStyle({ transform: `scaleX(${progress.value / 100})` })
                }, null, 4)
              ], 8, _hoisted_17)
            ]),
            _createElementVNode("div", _hoisted_18, [
              _createElementVNode("section", _hoisted_19, [
                _createElementVNode("div", _hoisted_20, [
                  _cache[7] || (_cache[7] = _createElementVNode("div", null, [
                    _createElementVNode("h3", { id: "settings-heading" }, "运行设置"),
                    _createElementVNode("p", null, "开始任务时会先自动保存这些设置。")
                  ], -1)),
                  _createElementVNode("button", {
                    class: "hh-read-button hh-read-compact",
                    disabled: saving.value,
                    onClick: save
                  }, _toDisplayString(saving.value ? '保存中…' : '保存'), 9, _hoisted_21)
                ]),
                _createElementVNode("label", _hoisted_22, [
                  _cache[8] || (_cache[8] = _createElementVNode("span", null, [
                    _createElementVNode("b", null, "启用插件"),
                    _createElementVNode("small", null, "关闭后不能启动新任务")
                  ], -1)),
                  _withDirectives(_createElementVNode("input", {
                    "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((cfg.enabled) = $event)),
                    type: "checkbox",
                    role: "switch"
                  }, null, 512), [
                    [_vModelCheckbox, cfg.enabled]
                  ]),
                  _cache[9] || (_cache[9] = _createElementVNode("span", {
                    class: "hh-read-track",
                    "aria-hidden": "true"
                  }, [
                    _createElementVNode("span")
                  ], -1))
                ]),
                _createElementVNode("label", _hoisted_23, [
                  _cache[10] || (_cache[10] = _createElementVNode("span", null, [
                    _createElementVNode("b", null, "完成后推送结果"),
                    _createElementVNode("small", null, "通过平台通知渠道发送处理汇总")
                  ], -1)),
                  _withDirectives(_createElementVNode("input", {
                    "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((cfg.notify_result) = $event)),
                    type: "checkbox",
                    role: "switch"
                  }, null, 512), [
                    [_vModelCheckbox, cfg.notify_result]
                  ]),
                  _cache[11] || (_cache[11] = _createElementVNode("span", {
                    class: "hh-read-track",
                    "aria-hidden": "true"
                  }, [
                    _createElementVNode("span")
                  ], -1))
                ]),
                _createElementVNode("div", _hoisted_24, [
                  _createElementVNode("label", null, [
                    _cache[13] || (_cache[13] = _createElementVNode("span", null, "翻页间隔", -1)),
                    _createElementVNode("div", _hoisted_25, [
                      _withDirectives(_createElementVNode("input", {
                        "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((cfg.page_delay) = $event)),
                        type: "number",
                        min: "0.2",
                        max: "10",
                        step: "0.1"
                      }, null, 512), [
                        [
                          _vModelText,
                          cfg.page_delay,
                          void 0,
                          { number: true }
                        ]
                      ]),
                      _cache[12] || (_cache[12] = _createElementVNode("em", null, "秒", -1))
                    ])
                  ]),
                  _createElementVNode("label", null, [
                    _cache[15] || (_cache[15] = _createElementVNode("span", null, "最多扫描", -1)),
                    _createElementVNode("div", _hoisted_26, [
                      _withDirectives(_createElementVNode("input", {
                        "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((cfg.max_pages) = $event)),
                        type: "number",
                        min: "1",
                        max: "1000"
                      }, null, 512), [
                        [
                          _vModelText,
                          cfg.max_pages,
                          void 0,
                          { number: true }
                        ]
                      ]),
                      _cache[14] || (_cache[14] = _createElementVNode("em", null, "页", -1))
                    ])
                  ])
                ]),
                _cache[16] || (_cache[16] = _createElementVNode("p", { class: "hh-read-notice" }, [
                  _createElementVNode("b", null, "全部已读"),
                  _createTextVNode("只处理带 "),
                  _createElementVNode("code", null, "icon-unread.svg"),
                  _createTextVNode(" 标记的消息；"),
                  _createElementVNode("b", null, "删除全部消息"),
                  _createTextVNode("会清空当前收件箱中的已读和未读消息，且无法撤销。")
                ], -1))
              ]),
              _createElementVNode("section", _hoisted_27, [
                _createElementVNode("div", _hoisted_28, [
                  _cache[17] || (_cache[17] = _createElementVNode("div", null, [
                    _createElementVNode("h3", { id: "history-heading" }, "最近运行"),
                    _createElementVNode("p", null, "保留最近 20 次处理结果。")
                  ], -1)),
                  _createElementVNode("div", _hoisted_29, [
                    _createElementVNode("button", {
                      class: "hh-read-icon-button",
                      title: "刷新记录",
                      "aria-label": "刷新记录",
                      onClick: loadHistory
                    }, [
                      (_openBlock(), _createElementBlock("svg", {
                        viewBox: "0 0 24 24",
                        "aria-hidden": "true",
                        innerHTML: iconPath('refresh')
                      }, null, 8, _hoisted_30))
                    ]),
                    _createElementVNode("button", {
                      class: "hh-read-icon-button hh-read-danger-text",
                      title: "清空记录",
                      "aria-label": "清空记录",
                      disabled: clearing.value || !history.value.length,
                      onClick: clearHistory
                    }, [
                      (_openBlock(), _createElementBlock("svg", {
                        viewBox: "0 0 24 24",
                        "aria-hidden": "true",
                        innerHTML: iconPath('trash')
                      }, null, 8, _hoisted_32))
                    ], 8, _hoisted_31)
                  ])
                ]),
                (!history.value.length)
                  ? (_openBlock(), _createBlock(_unref(EmptyState), {
                      key: 0,
                      title: "还没有运行记录",
                      description: "首次执行后，处理数量和结果会显示在这里。"
                    }))
                  : (_openBlock(), _createElementBlock("div", _hoisted_33, [
                      (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(history.value, (item, index) => {
                        return (_openBlock(), _createElementBlock("article", {
                          key: item.time + index,
                          class: "hh-read-history-item"
                        }, [
                          _createElementVNode("span", {
                            class: _normalizeClass(["hh-read-history-status", item.status])
                          }, _toDisplayString(historyStatus(item)), 3),
                          _createElementVNode("div", null, [
                            _createElementVNode("b", null, _toDisplayString(operationLabel(item)) + " · " + _toDisplayString(item.processed) + " 条消息", 1),
                            _createElementVNode("span", null, _toDisplayString(item.detail), 1)
                          ]),
                          _createElementVNode("div", _hoisted_34, [
                            _createElementVNode("time", null, _toDisplayString(item.time), 1),
                            _createElementVNode("span", null, _toDisplayString(item.pages) + " 页", 1)
                          ])
                        ]))
                      }), 128))
                    ]))
              ])
            ])
          ], 64))
  ]))
}
}

};
const ReadPanel = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-1dd18f0f"]]);

export { IosSettings as I, LotteryPanel as L, ReadPanel as R, _export_sfc as _, useHostUi as u };
