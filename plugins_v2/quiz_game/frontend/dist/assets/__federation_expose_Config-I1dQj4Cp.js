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

const {normalizeClass:_normalizeClass,createElementVNode:_createElementVNode,normalizeStyle:_normalizeStyle,unref:_unref,openBlock:_openBlock,createBlock:_createBlock,createCommentVNode:_createCommentVNode,vModelText:_vModelText,withDirectives:_withDirectives,renderList:_renderList,Fragment:_Fragment,createElementBlock:_createElementBlock,toDisplayString:_toDisplayString,vModelSelect:_vModelSelect,vModelCheckbox:_vModelCheckbox,vModelDynamic:_vModelDynamic,withCtx:_withCtx,createVNode:_createVNode} = await importShared('vue');


const _hoisted_1 = { class: "quiz-game-config" };
const _hoisted_2 = ["aria-pressed"];
const _hoisted_3 = ["aria-pressed"];
const _hoisted_4 = { class: "tab-content" };
const _hoisted_5 = {
  key: 2,
  class: "settings"
};
const _hoisted_6 = { class: "section" };
const _hoisted_7 = { class: "row" };
const _hoisted_8 = {
  key: 0,
  class: "chat-names"
};
const _hoisted_9 = { class: "row row-top" };
const _hoisted_10 = { class: "section" };
const _hoisted_11 = { class: "row" };
const _hoisted_12 = { class: "row switch" };
const _hoisted_13 = {
  key: 0,
  class: "row indent"
};
const _hoisted_14 = { class: "range-control" };
const _hoisted_15 = {
  key: 1,
  class: "tip indent-tip"
};
const _hoisted_16 = {
  key: 1,
  class: "row"
};
const _hoisted_17 = { class: "secret-field" };
const _hoisted_18 = ["type"];
const _hoisted_19 = ["aria-label"];
const _hoisted_20 = { class: "section" };
const _hoisted_21 = { class: "row" };
const _hoisted_22 = { class: "row switch" };
const _hoisted_23 = { class: "row indent" };
const _hoisted_24 = { class: "row indent" };
const _hoisted_25 = { class: "section" };
const _hoisted_26 = { class: "row" };
const _hoisted_27 = { class: "row" };
const _hoisted_28 = { class: "row" };
const _hoisted_29 = { class: "row" };
const _hoisted_30 = ["disabled"];
const _hoisted_31 = {
  key: 3,
  class: "history"
};
const _hoisted_32 = { class: "toolbar" };
const _hoisted_33 = { class: "muted" };
const _hoisted_34 = { class: "gold" };

const {ref,computed,onMounted} = await importShared('vue');


const _sfc_main = {
  __name: 'Config',
  props: {
  pluginId: { type: String, required: true },
  host: { type: Object, required: true },
},
  setup(__props) {

const props = __props;
const { LoadingState, ErrorState, DataTable } = useHostUi(props.host);
const cfg = ref({
  message_style: 'poster',
  valid_groups: '', blacklist_users: '', source: 'ai',
  tianapi_key: '',
  base_reward: 500, streak_enabled: true, streak_multiplier: 1.5, max_streak: 5,
  question_count: 5, timeout: 60, auto_delete_delay: 30,
  ai_image_enabled: false, ai_image_ratio: 30,
});
const tab = ref('settings');
const saving = ref(false);
const loading = ref(true);
const loadError = ref('');
const history = ref([]);
const historyLoading = ref(false);
const historyError = ref('');
const historyPage = ref(1);
const historyColumns = [
  { key: 'time', label: '时间' }, { key: 'group', label: '群组' },
  { key: 'question', label: '题目' }, { key: 'answer', label: '答案' },
  { key: 'player', label: '回答者', format: value => value || '—' },
  { key: 'reward', label: '奖励', numeric: true },
];
const chatNames = ref([]);
const configuredChatNames = computed(() => filterChatNames(chatNames.value, cfg.value.valid_groups));
const secretVisible = ref(false);

onMounted(async () => {
  await loadConfig();
  await Promise.all([loadHistory(), loadChatNames()]);
});

async function loadConfig() {
  if (saving.value) return
  loading.value = true;
  loadError.value = '';
  try {
    const saved = await props.host.getConfig() || {};
    if (saved.tianapi_key === '********') saved.tianapi_key = await props.host.revealSecret('tianapi_key');
    Object.assign(cfg.value, saved);
    cfg.value.message_style = cfg.value.message_style === 'receipt' ? 'receipt' : 'poster';
  } catch (e) {
    loadError.value = '读取配置失败：' + (e.message || e);
    props.host.toast.error(loadError.value);
  } finally {
    loading.value = false;
  }
}

async function save() {
  if (saving.value || loading.value || loadError.value) return
  saving.value = true;
  try {
    await props.host.saveConfig({ ...cfg.value, message_style: cfg.value.message_style === 'receipt' ? 'receipt' : 'poster' });
    await loadChatNames();
    props.host.toast.success('配置已保存');
  } catch (e) {
    props.host.toast.error('保存失败：' + (e.message || e));
  } finally {
    saving.value = false;
  }
}

async function loadHistory() {
  if (historyLoading.value) return
  historyLoading.value = true;
  historyError.value = '';
  try {
    const r = await props.host.callApi('/history');
    history.value = r.history || [];
    historyPage.value = 1;
  } catch (e) {
    historyError.value = '读取答题记录失败：' + (e.message || e);
    props.host.toast.error(historyError.value);
  } finally {
    historyLoading.value = false;
  }
}

async function loadChatNames() {
  try {
    const r = await props.host.callApi('/chat_names');
    chatNames.value = r.items || [];
  } catch (e) {
    props.host.toast.error('读取群组名称失败：' + (e.message || e));
  }
}

return (_ctx, _cache) => {
  return (_openBlock(), _createBlock(IosSettings, null, {
    default: _withCtx(() => [
      _createElementVNode("div", _hoisted_1, [
        _createElementVNode("div", {
          class: "tabs",
          style: _normalizeStyle({ '--quiz-tab-index': tab.value === 'settings' ? 0 : 1 }),
          "aria-label": "群答题页面"
        }, [
          _createElementVNode("button", {
            class: _normalizeClass({ active: tab.value === 'settings' }),
            "aria-pressed": tab.value === 'settings',
            onClick: _cache[0] || (_cache[0] = $event => (tab.value = 'settings'))
          }, "功能设置", 10, _hoisted_2),
          _createElementVNode("button", {
            class: _normalizeClass({ active: tab.value === 'history' }),
            "aria-pressed": tab.value === 'history',
            onClick: _cache[1] || (_cache[1] = $event => (tab.value = 'history'))
          }, "答题记录", 10, _hoisted_3)
        ], 4),
        _createElementVNode("div", _hoisted_4, [
          (loading.value && tab.value === 'settings')
            ? (_openBlock(), _createBlock(_unref(LoadingState), {
                key: 0,
                label: "正在读取配置…"
              }))
            : (loadError.value && tab.value === 'settings')
              ? (_openBlock(), _createBlock(_unref(ErrorState), {
                  key: 1,
                  title: "配置读取失败",
                  message: loadError.value,
                  "retry-label": "重新读取配置",
                  onRetry: loadConfig
                }, null, 8, ["message"]))
              : (tab.value === 'settings')
                ? (_openBlock(), _createElementBlock("div", _hoisted_5, [
                    _cache[44] || (_cache[44] = _createElementVNode("section", {
                      class: "section command-guide",
                      "aria-labelledby": "command-guide-title"
                    }, [
                      _createElementVNode("div", { class: "guide-heading" }, [
                        _createElementVNode("div", null, [
                          _createElementVNode("h3", { id: "command-guide-title" }, "命令与玩法"),
                          _createElementVNode("p", null, "命令仅由插件绑定的本人账号发送，群友只需直接发送答案。")
                        ]),
                        _createElementVNode("span", { class: "guide-badge" }, "本人命令")
                      ]),
                      _createElementVNode("div", { class: "command-list" }, [
                        _createElementVNode("div", { class: "command-item" }, [
                          _createElementVNode("code", null, "开启答题"),
                          _createElementVNode("span", null, "按下方设置的题目数量生成题目并开始，也支持“开始答题”。")
                        ]),
                        _createElementVNode("div", { class: "command-item" }, [
                          _createElementVNode("code", null, "结束答题"),
                          _createElementVNode("span", null, "立即结束本场，并清理题目、奖励等答题消息。")
                        ])
                      ]),
                      _createElementVNode("p", { class: "guide-note" }, "最先答对的群友获奖，答错会收到短暂提示；单题超时会公布答案并继续下一题。完成全部题目或由本人发送结束命令后，系统会清理本场消息。")
                    ], -1)),
                    _createElementVNode("div", _hoisted_6, [
                      _cache[22] || (_cache[22] = _createElementVNode("h3", null, "群组设置", -1)),
                      _createElementVNode("label", _hoisted_7, [
                        _cache[19] || (_cache[19] = _createElementVNode("span", null, "允许的群组", -1)),
                        _withDirectives(_createElementVNode("input", {
                          "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((cfg.value.valid_groups) = $event)),
                          class: "inp",
                          placeholder: "留空=不限制，多个 ID 用逗号分隔"
                        }, null, 512), [
                          [_vModelText, cfg.value.valid_groups]
                        ])
                      ]),
                      (configuredChatNames.value.length)
                        ? (_openBlock(), _createElementBlock("div", _hoisted_8, [
                            _cache[20] || (_cache[20] = _createElementVNode("span", { class: "chat-label" }, "已识别：", -1)),
                            (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(configuredChatNames.value, (item) => {
                              return (_openBlock(), _createElementBlock("span", {
                                key: item.id,
                                class: "chat-name"
                              }, _toDisplayString(item.title) + " (" + _toDisplayString(item.id) + ")", 1))
                            }), 128))
                          ]))
                        : _createCommentVNode("", true),
                      _createElementVNode("label", _hoisted_9, [
                        _cache[21] || (_cache[21] = _createElementVNode("span", null, "答题黑名单", -1)),
                        _withDirectives(_createElementVNode("textarea", {
                          "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((cfg.value.blacklist_users) = $event)),
                          class: "inp textarea",
                          rows: "4",
                          placeholder: "用户 ID 或 @username，支持逗号或换行分隔"
                        }, null, 512), [
                          [_vModelText, cfg.value.blacklist_users]
                        ])
                      ]),
                      _cache[23] || (_cache[23] = _createElementVNode("p", { class: "tip" }, "黑名单用户的答案将被静默忽略，不提示、不计分，也不会发放奖励。", -1))
                    ]),
                    _createElementVNode("div", _hoisted_10, [
                      _cache[31] || (_cache[31] = _createElementVNode("h3", null, "出题源", -1)),
                      _createElementVNode("label", _hoisted_11, [
                        _cache[25] || (_cache[25] = _createElementVNode("span", null, "出题方式", -1)),
                        _withDirectives(_createElementVNode("select", {
                          "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((cfg.value.source) = $event)),
                          class: "inp"
                        }, [...(_cache[24] || (_cache[24] = [
                          _createElementVNode("option", { value: "ai" }, "AI 模型", -1),
                          _createElementVNode("option", { value: "tianapi" }, "天行数据", -1)
                        ]))], 512), [
                          [_vModelSelect, cfg.value.source]
                        ])
                      ]),
                      (cfg.value.source === 'ai')
                        ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                            _cache[28] || (_cache[28] = _createElementVNode("p", { class: "tip" }, "使用平台统一 AI 服务（在「系统设置→AI 服务」配置）。", -1)),
                            _createElementVNode("label", _hoisted_12, [
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[5] || (_cache[5] = $event => ((cfg.value.ai_image_enabled) = $event)),
                                type: "checkbox",
                                role: "switch"
                              }, null, 512), [
                                [_vModelCheckbox, cfg.value.ai_image_enabled]
                              ]),
                              _cache[26] || (_cache[26] = _createElementVNode("span", null, "启用 AI 图文题", -1))
                            ]),
                            (cfg.value.ai_image_enabled)
                              ? (_openBlock(), _createElementBlock("label", _hoisted_13, [
                                  _cache[27] || (_cache[27] = _createElementVNode("span", null, "配图题比例", -1)),
                                  _createElementVNode("div", _hoisted_14, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((cfg.value.ai_image_ratio) = $event)),
                                      type: "range",
                                      min: "0",
                                      max: "100",
                                      step: "10"
                                    }, null, 512), [
                                      [
                                        _vModelText,
                                        cfg.value.ai_image_ratio,
                                        void 0,
                                        { number: true }
                                      ]
                                    ]),
                                    _createElementVNode("output", null, _toDisplayString(cfg.value.ai_image_ratio) + "%", 1)
                                  ])
                                ]))
                              : _createCommentVNode("", true),
                            (cfg.value.ai_image_enabled)
                              ? (_openBlock(), _createElementBlock("p", _hoisted_15, "仅为部分题目生成无文字配图；平台生图不可用或生成失败时自动使用纯文字题。"))
                              : _createCommentVNode("", true)
                          ], 64))
                        : _createCommentVNode("", true),
                      (cfg.value.source === 'tianapi')
                        ? (_openBlock(), _createElementBlock("label", _hoisted_16, [
                            _cache[30] || (_cache[30] = _createElementVNode("span", null, "天行数据 Key", -1)),
                            _createElementVNode("div", _hoisted_17, [
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((cfg.value.tianapi_key) = $event)),
                                type: secretVisible.value ? 'text' : 'password',
                                class: "inp"
                              }, null, 8, _hoisted_18), [
                                [_vModelDynamic, cfg.value.tianapi_key]
                              ]),
                              _createElementVNode("button", {
                                type: "button",
                                "aria-label": secretVisible.value ? '隐藏天行数据 Key' : '显示天行数据 Key',
                                onClick: _cache[8] || (_cache[8] = $event => (secretVisible.value = !secretVisible.value))
                              }, [...(_cache[29] || (_cache[29] = [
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
                              ]))], 8, _hoisted_19)
                            ])
                          ]))
                        : _createCommentVNode("", true)
                    ]),
                    _createElementVNode("div", _hoisted_20, [
                      _cache[36] || (_cache[36] = _createElementVNode("h3", null, "奖励设置", -1)),
                      _createElementVNode("label", _hoisted_21, [
                        _cache[32] || (_cache[32] = _createElementVNode("span", null, "基础奖励(魔力)", -1)),
                        _withDirectives(_createElementVNode("input", {
                          "onUpdate:modelValue": _cache[9] || (_cache[9] = $event => ((cfg.value.base_reward) = $event)),
                          type: "number",
                          class: "inp",
                          min: "1"
                        }, null, 512), [
                          [
                            _vModelText,
                            cfg.value.base_reward,
                            void 0,
                            { number: true }
                          ]
                        ])
                      ]),
                      _createElementVNode("label", _hoisted_22, [
                        _withDirectives(_createElementVNode("input", {
                          "onUpdate:modelValue": _cache[10] || (_cache[10] = $event => ((cfg.value.streak_enabled) = $event)),
                          type: "checkbox",
                          role: "switch"
                        }, null, 512), [
                          [_vModelCheckbox, cfg.value.streak_enabled]
                        ]),
                        _cache[33] || (_cache[33] = _createElementVNode("span", null, "启用连胜加成", -1))
                      ]),
                      (cfg.value.streak_enabled)
                        ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                            _createElementVNode("label", _hoisted_23, [
                              _cache[34] || (_cache[34] = _createElementVNode("span", null, "连胜倍率", -1)),
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[11] || (_cache[11] = $event => ((cfg.value.streak_multiplier) = $event)),
                                type: "number",
                                class: "inp",
                                min: "1",
                                step: "0.1"
                              }, null, 512), [
                                [
                                  _vModelText,
                                  cfg.value.streak_multiplier,
                                  void 0,
                                  { number: true }
                                ]
                              ])
                            ]),
                            _createElementVNode("label", _hoisted_24, [
                              _cache[35] || (_cache[35] = _createElementVNode("span", null, "最大连胜", -1)),
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[12] || (_cache[12] = $event => ((cfg.value.max_streak) = $event)),
                                type: "number",
                                class: "inp",
                                min: "1"
                              }, null, 512), [
                                [
                                  _vModelText,
                                  cfg.value.max_streak,
                                  void 0,
                                  { number: true }
                                ]
                              ])
                            ])
                          ], 64))
                        : _createCommentVNode("", true)
                    ]),
                    _createElementVNode("div", _hoisted_25, [
                      _cache[42] || (_cache[42] = _createElementVNode("h3", null, "答题规则", -1)),
                      _createElementVNode("label", _hoisted_26, [
                        _cache[38] || (_cache[38] = _createElementVNode("span", null, "消息样式", -1)),
                        _withDirectives(_createElementVNode("select", {
                          "onUpdate:modelValue": _cache[13] || (_cache[13] = $event => ((cfg.value.message_style) = $event)),
                          class: "inp"
                        }, [...(_cache[37] || (_cache[37] = [
                          _createElementVNode("option", { value: "poster" }, "典藏海报", -1),
                          _createElementVNode("option", { value: "receipt" }, "简洁票据", -1)
                        ]))], 512), [
                          [_vModelSelect, cfg.value.message_style]
                        ])
                      ]),
                      _cache[43] || (_cache[43] = _createElementVNode("p", { class: "tip" }, "结果图片仅保留顶部摘要，正文放在同条消息图注；长名单仅展示前几名与总数。", -1)),
                      _createVNode(_sfc_main$1, {
                        host: __props.host,
                        name: "question_count",
                        spec: { type: 'number', label: '每场题目数量', min: 1, max: 20 },
                        value: cfg.value.question_count,
                        onUpdate: _cache[15] || (_cache[15] = $event => (cfg.value.question_count = $event))
                      }, {
                        default: _withCtx(() => [
                          _createElementVNode("label", _hoisted_27, [
                            _cache[39] || (_cache[39] = _createElementVNode("span", null, "每场题目数量", -1)),
                            _withDirectives(_createElementVNode("input", {
                              "onUpdate:modelValue": _cache[14] || (_cache[14] = $event => ((cfg.value.question_count) = $event)),
                              type: "number",
                              class: "inp",
                              min: "1",
                              max: "20"
                            }, null, 512), [
                              [
                                _vModelText,
                                cfg.value.question_count,
                                void 0,
                                { number: true }
                              ]
                            ])
                          ])
                        ]),
                        _: 1
                      }, 8, ["host", "value"]),
                      _createElementVNode("label", _hoisted_28, [
                        _cache[40] || (_cache[40] = _createElementVNode("span", null, "答题超时(秒)", -1)),
                        _withDirectives(_createElementVNode("input", {
                          "onUpdate:modelValue": _cache[16] || (_cache[16] = $event => ((cfg.value.timeout) = $event)),
                          type: "number",
                          class: "inp",
                          min: "10"
                        }, null, 512), [
                          [
                            _vModelText,
                            cfg.value.timeout,
                            void 0,
                            { number: true }
                          ]
                        ])
                      ]),
                      _createElementVNode("label", _hoisted_29, [
                        _cache[41] || (_cache[41] = _createElementVNode("span", null, "自动删除延迟(秒)", -1)),
                        _withDirectives(_createElementVNode("input", {
                          "onUpdate:modelValue": _cache[17] || (_cache[17] = $event => ((cfg.value.auto_delete_delay) = $event)),
                          type: "number",
                          class: "inp",
                          min: "0"
                        }, null, 512), [
                          [
                            _vModelText,
                            cfg.value.auto_delete_delay,
                            void 0,
                            { number: true }
                          ]
                        ])
                      ])
                    ]),
                    _createElementVNode("button", {
                      onClick: save,
                      class: "btn-primary",
                      disabled: saving.value
                    }, _toDisplayString(saving.value ? '保存中...' : '保存配置'), 9, _hoisted_30)
                  ]))
                : (_openBlock(), _createElementBlock("div", _hoisted_31, [
                    _createElementVNode("div", _hoisted_32, [
                      _createElementVNode("button", {
                        onClick: loadHistory,
                        class: "btn-sm"
                      }, "刷新"),
                      _createElementVNode("span", _hoisted_33, "最近 " + _toDisplayString(history.value.length) + " 条", 1)
                    ]),
                    _createVNode(_unref(DataTable), {
                      page: historyPage.value,
                      "onUpdate:page": _cache[18] || (_cache[18] = $event => ((historyPage).value = $event)),
                      columns: historyColumns,
                      rows: history.value,
                      loading: historyLoading.value,
                      error: historyError.value,
                      caption: "答题记录",
                      "empty-title": "暂无答题记录",
                      onRetry: loadHistory
                    }, {
                      "cell-answer": _withCtx(({ value }) => [
                        _createElementVNode("b", null, _toDisplayString(value), 1)
                      ]),
                      "cell-reward": _withCtx(({ value }) => [
                        _createElementVNode("span", _hoisted_34, _toDisplayString(value || 0), 1)
                      ]),
                      _: 1
                    }, 8, ["page", "rows", "loading", "error"])
                  ]))
        ])
      ])
    ]),
    _: 1
  }))
}
}

};
const Config = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-fc90b14b"]]);

export { Config as default };
