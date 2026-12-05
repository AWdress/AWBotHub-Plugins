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

const {unref:_unref,openBlock:_openBlock,createBlock:_createBlock,createCommentVNode:_createCommentVNode,createElementVNode:_createElementVNode,createElementBlock:_createElementBlock,createTextVNode:_createTextVNode,normalizeClass:_normalizeClass,normalizeStyle:_normalizeStyle,renderList:_renderList,Fragment:_Fragment,toDisplayString:_toDisplayString,vModelCheckbox:_vModelCheckbox,withDirectives:_withDirectives,vModelSelect:_vModelSelect,vModelText:_vModelText,withCtx:_withCtx,createVNode:_createVNode,vShow:_vShow} = await importShared('vue');


const _hoisted_1 = { class: "ai-ios" };
const _hoisted_2 = ["aria-pressed"];
const _hoisted_3 = ["aria-pressed"];
const _hoisted_4 = {
  key: 2,
  class: "ai-ios-layout"
};
const _hoisted_5 = {
  class: "ai-ios-sidebar",
  "aria-label": "设置分组"
};
const _hoisted_6 = ["aria-pressed", "onClick"];
const _hoisted_7 = {
  key: 0,
  class: "ai-ios-dot",
  "aria-label": "已开启"
};
const _hoisted_8 = { class: "ai-ios-detail" };
const _hoisted_9 = { class: "ai-ios-group" };
const _hoisted_10 = { class: "ai-ios-row ai-ios-switch" };
const _hoisted_11 = { class: "ai-ios-toggle" };
const _hoisted_12 = { class: "ai-ios-grid" };
const _hoisted_13 = { class: "ai-ios-row" };
const _hoisted_14 = { class: "ai-ios-row" };
const _hoisted_15 = { class: "ai-ios-group" };
const _hoisted_16 = { class: "ai-ios-row ai-ios-switch" };
const _hoisted_17 = { class: "ai-ios-toggle" };
const _hoisted_18 = { class: "ai-ios-row ai-ios-switch" };
const _hoisted_19 = { class: "ai-ios-toggle" };
const _hoisted_20 = {
  key: 0,
  class: "ai-ios-row ai-ios-stacked"
};
const _hoisted_21 = {
  key: 1,
  class: "ai-ios-chat-names",
  "aria-live": "polite"
};
const _hoisted_22 = { class: "ai-ios-row ai-ios-stacked" };
const _hoisted_23 = { class: "ai-ios-host-field" };
const _hoisted_24 = { class: "ai-ios-row" };
const _hoisted_25 = { class: "ai-ios-group" };
const _hoisted_26 = { class: "ai-ios-row ai-ios-switch" };
const _hoisted_27 = { class: "ai-ios-toggle" };
const _hoisted_28 = { class: "ai-ios-row ai-ios-stacked" };
const _hoisted_29 = {
  key: 0,
  class: "ai-ios-chat-names",
  "aria-live": "polite"
};
const _hoisted_30 = { class: "ai-ios-grid" };
const _hoisted_31 = { class: "ai-ios-row" };
const _hoisted_32 = { class: "ai-ios-row" };
const _hoisted_33 = { class: "ai-ios-group" };
const _hoisted_34 = { class: "ai-ios-row ai-ios-switch" };
const _hoisted_35 = { class: "ai-ios-toggle" };
const _hoisted_36 = { class: "ai-ios-row ai-ios-switch" };
const _hoisted_37 = { class: "ai-ios-toggle" };
const _hoisted_38 = {
  key: 0,
  class: "ai-ios-row ai-ios-stacked"
};
const _hoisted_39 = { class: "ai-ios-group" };
const _hoisted_40 = { class: "ai-ios-row ai-ios-switch" };
const _hoisted_41 = { class: "ai-ios-toggle" };
const _hoisted_42 = {
  class: "ai-ios-template-field",
  for: "ai-reply-template"
};
const _hoisted_43 = ["placeholder", "aria-invalid"];
const _hoisted_44 = {
  key: 0,
  id: "ai-reply-template-error",
  class: "ai-ios-field-error",
  role: "alert"
};
const _hoisted_45 = {
  class: "ai-ios-template-field",
  for: "ai-explain-reply-template"
};
const _hoisted_46 = ["placeholder", "aria-invalid"];
const _hoisted_47 = {
  key: 1,
  id: "ai-explain-reply-template-error",
  class: "ai-ios-field-error",
  role: "alert"
};
const _hoisted_48 = { class: "ai-ios-group" };
const _hoisted_49 = { class: "ai-ios-row ai-ios-stacked" };
const _hoisted_50 = {
  key: 0,
  class: "ai-ios-chat-names",
  "aria-live": "polite"
};
const _hoisted_51 = { class: "ai-ios-savebar" };
const _hoisted_52 = ["disabled"];
const _hoisted_53 = { class: "ai-ios-pane" };
const _hoisted_54 = { class: "ai-ios-toolbar" };
const _hoisted_55 = { class: "ai-ios-muted" };
const _hoisted_56 = ["disabled"];
const _hoisted_57 = ["disabled"];
const _hoisted_58 = {
  key: 3,
  class: "ai-ios-mem-layout"
};
const _hoisted_59 = { class: "ai-ios-mem-list" };
const _hoisted_60 = ["onClick"];
const _hoisted_61 = { class: "ai-ios-mem-h" };
const _hoisted_62 = { class: "ai-ios-mem-type" };
const _hoisted_63 = { class: "ai-ios-mem-id" };
const _hoisted_64 = { class: "ai-ios-mem-last" };
const _hoisted_65 = { class: "ai-ios-mem-meta" };
const _hoisted_66 = ["disabled", "onClick"];
const _hoisted_67 = { class: "ai-ios-mem-detail" };
const _hoisted_68 = {
  key: 3,
  class: "ai-ios-chat"
};
const _hoisted_69 = { class: "ai-ios-bubble-role" };
const _hoisted_70 = { class: "ai-ios-bubble-text" };

const {computed,nextTick,onBeforeUnmount,onMounted,reactive,ref} = await importShared('vue');


const _sfc_main = {
  __name: 'Config',
  props: {
  pluginId: { type: String, required: true },
  host: { type: Object, required: true },
  operate: { type: Boolean, default: false },
},
  setup(__props) {

const props = __props;
const { LoadingState, ErrorState, EmptyState, confirm } = useHostUi(props.host);
let alive = true;
onBeforeUnmount(() => { alive = false; });

const DEFAULTS = {
  enable_image_generation: true,
  image_size: '1024x1024', image_quality: 'auto',
  enable_private_chat: true, enable_group_chat: true, group_chat_ids: '',
  system_prompt: (
    '# Role\n你是一个相处了很久的普通网友。\n\n' +
    '# Rules\n' +
    '1. 语气口语化、随性、接地气，就像在微信或QQ上聊天。\n' +
    '2. 每次回复必须精简，严禁长篇大论。\n' +
    '3. 绝对不能超过 20 个字。\n' +
    '4. 绝对不要在回复中模仿、复述或带入用户的动作动作。\n' +
    '5. 偶尔可以在句末加一个合适的 emoji（如 😂、🤷‍♂️、👀），不要过多。'
  ),
  max_history: 10,
  enable_proactive: false, proactive_chat_ids: '',
  proactive_min_minutes: 60, proactive_max_minutes: 180,
  enable_explain_command: true, enable_explain_prompt: false,
  explain_prompt: (
    '你是一个群聊消息解读助手。请根据用户【回复的消息内容】进行解释与答疑，简明清晰。\n' +
    "输出结构：\n1) 这句话/这段话的主要意思\n2) 语气/态度\n3) 可能的隐含信息（没有就写'无'）\n\n" +
    '需要解释的消息内容：{content}'
  ),
  white_list_chats: '',
  enable_rich_reply: true,
  reply_template: '{answer}',
  explain_reply_template: '**问题**\n> {question}\n\n**回答**\n{answer}',
};

const GROUPS = [
  { key: 'image', label: 'AI 生图', en: 'enable_image_generation' },
  { key: 'human', label: '人形回复', en: 'enable_private_chat' },
  { key: 'proactive', label: '主动搭话', en: 'enable_proactive' },
  { key: 'explain', label: '解释命令', en: 'enable_explain_command' },
  { key: 'reply', label: '回复格式', en: 'enable_rich_reply' },
  { key: 'scope', label: '范围' },
];

const tab = ref(props.operate ? 'memory' : 'settings');
const group = ref('image');
const loading = ref(true);
const configReady = ref(false);
const loadError = ref('');
const saving = ref(false);
const cfg = reactive({ ...DEFAULTS });
const chatNames = ref([]);
const groupChatNames = computed(() => filterChatNames(chatNames.value, cfg.group_chat_ids));
const proactiveChatNames = computed(() => filterChatNames(chatNames.value, cfg.proactive_chat_ids));
const whitelistChatNames = computed(() => filterChatNames(chatNames.value, cfg.white_list_chats));
const replyInput = ref(null);
const explainReplyInput = ref(null);

function templateError(value) {
  const text = String(value ?? '');
  return text.trim() && !text.includes('{answer}')
    ? '请保留 {answer}，它用于显示 AI 的完整回答；留空可恢复默认模板。'
    : ''
}
const replyError = computed(() => templateError(cfg.reply_template));
const explainReplyError = computed(() => templateError(cfg.explain_reply_template));

const histories = ref([]);
const proactiveNext = ref('');
const histLoading = ref(false);
const historyLoaded = ref(false);
const activeChat = ref(null);
const chatMessages = ref([]);
const msgLoading = ref(false);
const historyError = ref('');
const messageError = ref('');
const clearing = ref(false);
let historyRequest = 0;

function errorText(error) {
  return String(error?.message || error || '未知错误')
}

async function loadConfig() {
  if (saving.value) return
  loading.value = true;
  configReady.value = false;
  loadError.value = '';
  try {
    const saved = await props.host.getConfig();
    if (saved != null && (typeof saved !== 'object' || Array.isArray(saved))) {
      throw new Error('配置返回格式不正确，请重试')
    }
    Object.assign(cfg, DEFAULTS, saved || {});
    configReady.value = true;
    await loadChatNames();
  } catch (error) {
    loadError.value = '读取配置失败：' + errorText(error);
    props.host.toast.error(loadError.value);
  } finally {
    loading.value = false;
  }
}
onMounted(async () => {
  if (props.operate) { loading.value = false; await loadHistories(); return }
  await loadConfig();
});

async function loadChatNames() {
  try {
    const result = await props.host.callApi('/chat_names');
    chatNames.value = Array.isArray(result?.items) ? result.items : [];
  } catch {
    // 群名仅用于辅助识别，读取失败不妨碍保存已加载的配置。
  }
}

async function save() {
  if (!configReady.value || saving.value) return
  if (replyError.value || explainReplyError.value) {
    group.value = 'reply';
    await nextTick()
    ;(replyError.value ? replyInput.value : explainReplyInput.value)?.focus();
    props.host.toast.error('模板未保存：请保留 {answer}，或留空使用默认模板。');
    return
  }
  saving.value = true;
  try {
    const values = {
      ...cfg,
      reply_template: String(cfg.reply_template ?? '').trim() ? cfg.reply_template : DEFAULTS.reply_template,
      explain_reply_template: String(cfg.explain_reply_template ?? '').trim() ? cfg.explain_reply_template : DEFAULTS.explain_reply_template,
    };
    await props.host.saveConfig(values);
    Object.assign(cfg, values);
    await loadChatNames();
    props.host.toast.success('配置已保存');
  } catch (error) {
    props.host.toast.error('保存失败：' + errorText(error));
  } finally {
    saving.value = false;
  }
}

async function loadHistories() {
  if (histLoading.value || clearing.value) return
  histLoading.value = true;
  historyError.value = '';
  try {
    const result = await props.host.callApi('/histories');
    histories.value = Array.isArray(result?.items) ? result.items : [];
    proactiveNext.value = result?.proactive_next || '';
    historyLoaded.value = true;
  } catch (error) {
    historyError.value = '读取会话列表失败：' + errorText(error);
    props.host.toast.error(historyError.value);
  } finally {
    histLoading.value = false;
  }
}

async function openChat(item) {
  const request = ++historyRequest;
  activeChat.value = item;
  msgLoading.value = true;
  messageError.value = '';
  chatMessages.value = [];
  try {
    const result = await props.host.callApi('/history?chat_id=' + encodeURIComponent(item.chat_id));
    if (request === historyRequest) chatMessages.value = Array.isArray(result?.messages) ? result.messages : [];
  } catch (error) {
    if (request === historyRequest) {
      messageError.value = '读取会话历史失败：' + errorText(error);
      props.host.toast.error(messageError.value);
    }
  } finally {
    if (request === historyRequest) msgLoading.value = false;
  }
}

async function clearChat(item) {
  if (clearing.value || !await confirm({ title: '清空对话记忆', message: `清空会话 ${item.chat_title || item.chat_id} 的对话记忆？`, confirmText: '清空', danger: true })) return
  if (clearing.value || !alive) return
  clearing.value = true;
  try {
    const result = await props.host.callApi('/history/clear', { method: 'POST', body: { chat_id: item.chat_id } });
    if (result?.ok === false) throw new Error(result.message || '未能清空会话')
    histories.value = histories.value.filter(x => x.chat_id !== item.chat_id);
    if (activeChat.value?.chat_id === item.chat_id) {
      historyRequest++;
      activeChat.value = null;
      chatMessages.value = [];
      msgLoading.value = false;
    }
    props.host.toast.success('已清空');
  } catch (error) {
    props.host.toast.error('清空失败：' + errorText(error));
  } finally {
    clearing.value = false;
  }
}

async function clearAll() {
  if (clearing.value || !await confirm({ title: '清空全部对话记忆', message: '清空全部会话的对话记忆？此操作无法撤销。', confirmText: '全部清空', danger: true })) return
  if (clearing.value || !alive) return
  clearing.value = true;
  try {
    const result = await props.host.callApi('/history/clear', { method: 'POST', body: { all: true } });
    if (result?.ok === false) throw new Error(result.message || '未能清空会话')
    historyRequest++;
    histories.value = [];
    activeChat.value = null;
    chatMessages.value = [];
    msgLoading.value = false;
    props.host.toast.success('已清空全部');
  } catch (error) {
    props.host.toast.error('清空失败：' + errorText(error));
  } finally {
    clearing.value = false;
  }
}

function switchTab(value) {
  tab.value = value;
  if (value === 'memory' && !historyLoaded.value) loadHistories();
}

return (_ctx, _cache) => {
  return (_openBlock(), _createBlock(IosSettings, null, {
    default: _withCtx(() => [
      _createElementVNode("div", _hoisted_1, [
        (loading.value)
          ? (_openBlock(), _createBlock(_unref(LoadingState), {
              key: 0,
              label: "正在读取 AI 助手配置…"
            }))
          : (_openBlock(), _createElementBlock(_Fragment, { key: 1 }, [
              (!__props.operate)
                ? (_openBlock(), _createElementBlock("div", {
                    key: 0,
                    class: "ai-ios-tabs",
                    style: _normalizeStyle({ '--ai-ios-tab-index': tab.value === 'settings' ? 0 : 1 }),
                    "aria-label": "AI 助手页面"
                  }, [
                    _createElementVNode("button", {
                      type: "button",
                      class: _normalizeClass(['ai-ios-tab', { on: tab.value === 'settings' }]),
                      "aria-pressed": tab.value === 'settings',
                      onClick: _cache[0] || (_cache[0] = $event => (switchTab('settings')))
                    }, [...(_cache[23] || (_cache[23] = [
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
                      class: _normalizeClass(['ai-ios-tab', { on: tab.value === 'memory' }]),
                      "aria-pressed": tab.value === 'memory',
                      onClick: _cache[1] || (_cache[1] = $event => (switchTab('memory')))
                    }, [...(_cache[24] || (_cache[24] = [
                      _createElementVNode("svg", {
                        viewBox: "0 0 24 24",
                        "aria-hidden": "true"
                      }, [
                        _createElementVNode("path", { d: "M4 4h16v12H9l-5 4zM8 8h8m-8 4h5" })
                      ], -1),
                      _createTextVNode("对话记忆", -1)
                    ]))], 10, _hoisted_3)
                  ], 4))
                : _createCommentVNode("", true),
              (loadError.value)
                ? (_openBlock(), _createBlock(_unref(ErrorState), {
                    key: 1,
                    title: "配置未读取成功",
                    message: loadError.value + '。未加载成功前不能保存，以免覆盖原设置。',
                    "retry-label": "重新读取配置",
                    onRetry: loadConfig
                  }, null, 8, ["message"]))
                : _createCommentVNode("", true),
              (!__props.operate && tab.value === 'settings')
                ? (_openBlock(), _createElementBlock("div", _hoisted_4, [
                    _createElementVNode("aside", _hoisted_5, [
                      (_openBlock(), _createElementBlock(_Fragment, null, _renderList(GROUPS, (item) => {
                        return _createElementVNode("button", {
                          key: item.key,
                          type: "button",
                          class: _normalizeClass(['ai-ios-side-item', { on: group.value === item.key }]),
                          "aria-pressed": group.value === item.key,
                          onClick: $event => (group.value = item.key)
                        }, [
                          _createElementVNode("span", null, _toDisplayString(item.label), 1),
                          (item.en && cfg[item.en])
                            ? (_openBlock(), _createElementBlock("span", _hoisted_7))
                            : _createCommentVNode("", true)
                        ], 10, _hoisted_6)
                      }), 64))
                    ]),
                    _createElementVNode("div", _hoisted_8, [
                      (group.value === 'image')
                        ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                            _cache[33] || (_cache[33] = _createElementVNode("h3", { class: "ai-ios-title" }, "AI 生图", -1)),
                            _createElementVNode("section", _hoisted_9, [
                              _createElementVNode("label", _hoisted_10, [
                                _createElementVNode("span", _hoisted_11, [
                                  _withDirectives(_createElementVNode("input", {
                                    "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((cfg.enable_image_generation) = $event)),
                                    type: "checkbox",
                                    role: "switch"
                                  }, null, 512), [
                                    [_vModelCheckbox, cfg.enable_image_generation]
                                  ]),
                                  _cache[25] || (_cache[25] = _createElementVNode("span", {
                                    class: "ai-ios-toggle-track",
                                    "aria-hidden": "true"
                                  }, null, -1))
                                ]),
                                _cache[26] || (_cache[26] = _createElementVNode("span", null, "启用 AI 生图命令", -1))
                              ]),
                              _cache[32] || (_cache[32] = _createElementVNode("p", { class: "ai-ios-tip" }, "发送 /生图 画面描述。需要参考图时，回复图片发送 /生图 修改要求，或把命令写在图片说明中。", -1)),
                              (cfg.enable_image_generation)
                                ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                                    _createElementVNode("div", _hoisted_12, [
                                      _createElementVNode("label", _hoisted_13, [
                                        _cache[28] || (_cache[28] = _createElementVNode("span", null, "图片尺寸", -1)),
                                        _withDirectives(_createElementVNode("select", {
                                          "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((cfg.image_size) = $event)),
                                          class: "ai-ios-input"
                                        }, [...(_cache[27] || (_cache[27] = [
                                          _createElementVNode("option", { value: "1024x1024" }, "1024 × 1024", -1),
                                          _createElementVNode("option", { value: "1536x1024" }, "1536 × 1024（横图）", -1),
                                          _createElementVNode("option", { value: "1024x1536" }, "1024 × 1536（竖图）", -1),
                                          _createElementVNode("option", { value: "1792x1024" }, "1792 × 1024（DALL·E 3 横图）", -1),
                                          _createElementVNode("option", { value: "1024x1792" }, "1024 × 1792（DALL·E 3 竖图）", -1)
                                        ]))], 512), [
                                          [_vModelSelect, cfg.image_size]
                                        ])
                                      ]),
                                      _createElementVNode("label", _hoisted_14, [
                                        _cache[30] || (_cache[30] = _createElementVNode("span", null, "生成质量", -1)),
                                        _withDirectives(_createElementVNode("select", {
                                          "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((cfg.image_quality) = $event)),
                                          class: "ai-ios-input"
                                        }, [...(_cache[29] || (_cache[29] = [
                                          _createElementVNode("option", { value: "auto" }, "自动", -1),
                                          _createElementVNode("option", { value: "low" }, "低", -1),
                                          _createElementVNode("option", { value: "medium" }, "中", -1),
                                          _createElementVNode("option", { value: "high" }, "高", -1),
                                          _createElementVNode("option", { value: "standard" }, "标准（DALL·E）", -1),
                                          _createElementVNode("option", { value: "hd" }, "高清（DALL·E）", -1)
                                        ]))], 512), [
                                          [_vModelSelect, cfg.image_quality]
                                        ])
                                      ])
                                    ]),
                                    _cache[31] || (_cache[31] = _createElementVNode("p", { class: "ai-ios-tip" }, "复用平台 AI 设置；参考图需模型支持图片编辑。图片不超过 12MB，GIF 使用第一帧。不确定时质量选“自动”、尺寸选 1024 × 1024。", -1))
                                  ], 64))
                                : _createCommentVNode("", true)
                            ])
                          ], 64))
                        : (group.value === 'human')
                          ? (_openBlock(), _createElementBlock(_Fragment, { key: 1 }, [
                              _cache[43] || (_cache[43] = _createElementVNode("h3", { class: "ai-ios-title" }, "人形回复", -1)),
                              _createElementVNode("section", _hoisted_15, [
                                _createElementVNode("label", _hoisted_16, [
                                  _createElementVNode("span", _hoisted_17, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[5] || (_cache[5] = $event => ((cfg.enable_private_chat) = $event)),
                                      type: "checkbox",
                                      role: "switch"
                                    }, null, 512), [
                                      [_vModelCheckbox, cfg.enable_private_chat]
                                    ]),
                                    _cache[34] || (_cache[34] = _createElementVNode("span", {
                                      class: "ai-ios-toggle-track",
                                      "aria-hidden": "true"
                                    }, null, -1))
                                  ]),
                                  _cache[35] || (_cache[35] = _createElementVNode("span", null, "私聊回复（私聊里直接对话）", -1))
                                ]),
                                _createElementVNode("label", _hoisted_18, [
                                  _createElementVNode("span", _hoisted_19, [
                                    _withDirectives(_createElementVNode("input", {
                                      "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((cfg.enable_group_chat) = $event)),
                                      type: "checkbox",
                                      role: "switch"
                                    }, null, 512), [
                                      [_vModelCheckbox, cfg.enable_group_chat]
                                    ]),
                                    _cache[36] || (_cache[36] = _createElementVNode("span", {
                                      class: "ai-ios-toggle-track",
                                      "aria-hidden": "true"
                                    }, null, -1))
                                  ]),
                                  _cache[37] || (_cache[37] = _createElementVNode("span", null, "群聊回复（群里 @你 或回复你的消息时对话）", -1))
                                ]),
                                (cfg.enable_group_chat)
                                  ? (_openBlock(), _createElementBlock("label", _hoisted_20, [
                                      _cache[38] || (_cache[38] = _createElementVNode("span", null, "生效群组", -1)),
                                      _withDirectives(_createElementVNode("textarea", {
                                        "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((cfg.group_chat_ids) = $event)),
                                        class: "ai-ios-input",
                                        rows: "2",
                                        placeholder: "群ID逗号分隔，留空=所有群"
                                      }, null, 512), [
                                        [_vModelText, cfg.group_chat_ids]
                                      ])
                                    ]))
                                  : _createCommentVNode("", true),
                                (cfg.enable_group_chat && groupChatNames.value.length)
                                  ? (_openBlock(), _createElementBlock("div", _hoisted_21, [
                                      _cache[39] || (_cache[39] = _createTextVNode("已识别：", -1)),
                                      (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(groupChatNames.value, (item) => {
                                        return (_openBlock(), _createElementBlock("span", {
                                          key: item.id
                                        }, _toDisplayString(item.title) + " (" + _toDisplayString(item.id) + ")", 1))
                                      }), 128))
                                    ]))
                                  : _createCommentVNode("", true),
                                _createElementVNode("label", _hoisted_22, [
                                  _cache[40] || (_cache[40] = _createElementVNode("span", null, "人设", -1)),
                                  _withDirectives(_createElementVNode("textarea", {
                                    "onUpdate:modelValue": _cache[8] || (_cache[8] = $event => ((cfg.system_prompt) = $event)),
                                    class: "ai-ios-input",
                                    rows: "8",
                                    placeholder: "系统提示词"
                                  }, null, 512), [
                                    [_vModelText, cfg.system_prompt]
                                  ])
                                ]),
                                _createElementVNode("div", _hoisted_23, [
                                  _createVNode(_sfc_main$1, {
                                    host: __props.host,
                                    name: "max_history",
                                    spec: { type: 'number', label: '记忆条数', min: 0, max: 40, help: '每会话保留多少条历史，0 表示不记忆。' },
                                    value: cfg.max_history,
                                    onUpdate: _cache[10] || (_cache[10] = $event => (cfg.max_history = $event))
                                  }, {
                                    default: _withCtx(() => [
                                      _createElementVNode("label", _hoisted_24, [
                                        _cache[41] || (_cache[41] = _createElementVNode("span", null, "记忆条数", -1)),
                                        _withDirectives(_createElementVNode("input", {
                                          "onUpdate:modelValue": _cache[9] || (_cache[9] = $event => ((cfg.max_history) = $event)),
                                          class: "ai-ios-input ai-ios-small",
                                          type: "number",
                                          min: "0",
                                          max: "40"
                                        }, null, 512), [
                                          [
                                            _vModelText,
                                            cfg.max_history,
                                            void 0,
                                            { number: true }
                                          ]
                                        ]),
                                        _cache[42] || (_cache[42] = _createElementVNode("span", { class: "ai-ios-hint" }, "每会话保留多少条历史，0=不记忆", -1))
                                      ])
                                    ]),
                                    _: 1
                                  }, 8, ["host", "value"])
                                ])
                              ])
                            ], 64))
                          : (group.value === 'proactive')
                            ? (_openBlock(), _createElementBlock(_Fragment, { key: 2 }, [
                                _cache[53] || (_cache[53] = _createElementVNode("h3", { class: "ai-ios-title" }, "随机主动搭话", -1)),
                                _createElementVNode("section", _hoisted_25, [
                                  _createElementVNode("label", _hoisted_26, [
                                    _createElementVNode("span", _hoisted_27, [
                                      _withDirectives(_createElementVNode("input", {
                                        "onUpdate:modelValue": _cache[11] || (_cache[11] = $event => ((cfg.enable_proactive) = $event)),
                                        type: "checkbox",
                                        role: "switch"
                                      }, null, 512), [
                                        [_vModelCheckbox, cfg.enable_proactive]
                                      ]),
                                      _cache[44] || (_cache[44] = _createElementVNode("span", {
                                        class: "ai-ios-toggle-track",
                                        "aria-hidden": "true"
                                      }, null, -1))
                                    ]),
                                    _cache[45] || (_cache[45] = _createElementVNode("span", null, "开启随机主动搭话", -1))
                                  ]),
                                  _cache[52] || (_cache[52] = _createElementVNode("p", { class: "ai-ios-tip" }, "在下方群组里每隔随机时间挑一条群友近期消息主动接话开启话题；群友回复你后走人形对话续聊（需“群聊回复”开着）。开启后请重载或重新启用插件。", -1)),
                                  (cfg.enable_proactive)
                                    ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                                        _createElementVNode("label", _hoisted_28, [
                                          _cache[46] || (_cache[46] = _createElementVNode("span", null, "搭话群组", -1)),
                                          _withDirectives(_createElementVNode("textarea", {
                                            "onUpdate:modelValue": _cache[12] || (_cache[12] = $event => ((cfg.proactive_chat_ids) = $event)),
                                            class: "ai-ios-input",
                                            rows: "2",
                                            placeholder: "群ID逗号分隔，必填"
                                          }, null, 512), [
                                            [_vModelText, cfg.proactive_chat_ids]
                                          ])
                                        ]),
                                        (proactiveChatNames.value.length)
                                          ? (_openBlock(), _createElementBlock("div", _hoisted_29, [
                                              _cache[47] || (_cache[47] = _createTextVNode("已识别：", -1)),
                                              (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(proactiveChatNames.value, (item) => {
                                                return (_openBlock(), _createElementBlock("span", {
                                                  key: item.id
                                                }, _toDisplayString(item.title) + " (" + _toDisplayString(item.id) + ")", 1))
                                              }), 128))
                                            ]))
                                          : _createCommentVNode("", true),
                                        _createElementVNode("div", _hoisted_30, [
                                          _createElementVNode("label", _hoisted_31, [
                                            _cache[48] || (_cache[48] = _createElementVNode("span", null, "间隔最小", -1)),
                                            _withDirectives(_createElementVNode("input", {
                                              "onUpdate:modelValue": _cache[13] || (_cache[13] = $event => ((cfg.proactive_min_minutes) = $event)),
                                              class: "ai-ios-input ai-ios-small",
                                              type: "number",
                                              min: "5",
                                              max: "720"
                                            }, null, 512), [
                                              [
                                                _vModelText,
                                                cfg.proactive_min_minutes,
                                                void 0,
                                                { number: true }
                                              ]
                                            ]),
                                            _cache[49] || (_cache[49] = _createElementVNode("span", { class: "ai-ios-hint" }, "分钟", -1))
                                          ]),
                                          _createElementVNode("label", _hoisted_32, [
                                            _cache[50] || (_cache[50] = _createElementVNode("span", null, "间隔最大", -1)),
                                            _withDirectives(_createElementVNode("input", {
                                              "onUpdate:modelValue": _cache[14] || (_cache[14] = $event => ((cfg.proactive_max_minutes) = $event)),
                                              class: "ai-ios-input ai-ios-small",
                                              type: "number",
                                              min: "5",
                                              max: "1440"
                                            }, null, 512), [
                                              [
                                                _vModelText,
                                                cfg.proactive_max_minutes,
                                                void 0,
                                                { number: true }
                                              ]
                                            ]),
                                            _cache[51] || (_cache[51] = _createElementVNode("span", { class: "ai-ios-hint" }, "分钟", -1))
                                          ])
                                        ])
                                      ], 64))
                                    : _createCommentVNode("", true)
                                ])
                              ], 64))
                            : (group.value === 'explain')
                              ? (_openBlock(), _createElementBlock(_Fragment, { key: 3 }, [
                                  _cache[60] || (_cache[60] = _createElementVNode("h3", { class: "ai-ios-title" }, "/ai 解释命令", -1)),
                                  _createElementVNode("section", _hoisted_33, [
                                    _createElementVNode("label", _hoisted_34, [
                                      _createElementVNode("span", _hoisted_35, [
                                        _withDirectives(_createElementVNode("input", {
                                          "onUpdate:modelValue": _cache[15] || (_cache[15] = $event => ((cfg.enable_explain_command) = $event)),
                                          type: "checkbox",
                                          role: "switch"
                                        }, null, 512), [
                                          [_vModelCheckbox, cfg.enable_explain_command]
                                        ]),
                                        _cache[54] || (_cache[54] = _createElementVNode("span", {
                                          class: "ai-ios-toggle-track",
                                          "aria-hidden": "true"
                                        }, null, -1))
                                      ]),
                                      _cache[55] || (_cache[55] = _createElementVNode("span", null, "启用 /ai 解释命令", -1))
                                    ]),
                                    _cache[59] || (_cache[59] = _createElementVNode("p", { class: "ai-ios-tip" }, "回复一条消息（或图片）再发 /ai，让 AI 解释/解答（单次，无记忆）。", -1)),
                                    (cfg.enable_explain_command)
                                      ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                                          _createElementVNode("label", _hoisted_36, [
                                            _createElementVNode("span", _hoisted_37, [
                                              _withDirectives(_createElementVNode("input", {
                                                "onUpdate:modelValue": _cache[16] || (_cache[16] = $event => ((cfg.enable_explain_prompt) = $event)),
                                                type: "checkbox",
                                                role: "switch"
                                              }, null, 512), [
                                                [_vModelCheckbox, cfg.enable_explain_prompt]
                                              ]),
                                              _cache[56] || (_cache[56] = _createElementVNode("span", {
                                                class: "ai-ios-toggle-track",
                                                "aria-hidden": "true"
                                              }, null, -1))
                                            ]),
                                            _cache[57] || (_cache[57] = _createElementVNode("span", null, "用解释模板（否则直接把内容交给 AI）", -1))
                                          ]),
                                          (cfg.enable_explain_prompt)
                                            ? (_openBlock(), _createElementBlock("label", _hoisted_38, [
                                                _cache[58] || (_cache[58] = _createElementVNode("span", null, "解释模板", -1)),
                                                _withDirectives(_createElementVNode("textarea", {
                                                  "onUpdate:modelValue": _cache[17] || (_cache[17] = $event => ((cfg.explain_prompt) = $event)),
                                                  class: "ai-ios-input",
                                                  rows: "6",
                                                  placeholder: "用 {content} 占位被解释的内容"
                                                }, null, 512), [
                                                  [_vModelText, cfg.explain_prompt]
                                                ])
                                              ]))
                                            : _createCommentVNode("", true)
                                        ], 64))
                                      : _createCommentVNode("", true)
                                  ])
                                ], 64))
                              : (group.value === 'reply')
                                ? (_openBlock(), _createElementBlock(_Fragment, { key: 4 }, [
                                    _cache[70] || (_cache[70] = _createElementVNode("h3", { class: "ai-ios-title" }, "回复格式", -1)),
                                    _createElementVNode("section", _hoisted_39, [
                                      _createElementVNode("label", _hoisted_40, [
                                        _createElementVNode("span", _hoisted_41, [
                                          _withDirectives(_createElementVNode("input", {
                                            "onUpdate:modelValue": _cache[18] || (_cache[18] = $event => ((cfg.enable_rich_reply) = $event)),
                                            type: "checkbox",
                                            role: "switch"
                                          }, null, 512), [
                                            [_vModelCheckbox, cfg.enable_rich_reply]
                                          ]),
                                          _cache[61] || (_cache[61] = _createElementVNode("span", {
                                            class: "ai-ios-toggle-track",
                                            "aria-hidden": "true"
                                          }, null, -1))
                                        ]),
                                        _cache[62] || (_cache[62] = _createElementVNode("span", null, "优先使用 Telegram 原生富文本", -1))
                                      ]),
                                      _cache[65] || (_cache[65] = _createElementVNode("p", { class: "ai-ios-tip" }, "默认开启。非会员或原生能力不可用时，自动降级为可读的普通格式，保留正文和完整链接；网络发送结果不明确时不自动重发，避免重复消息。", -1)),
                                      _cache[66] || (_cache[66] = _createElementVNode("p", { class: "ai-ios-tip" }, "模板支持 Markdown 粗体、引用、代码块和表格；关闭原生富文本后仍会使用可读格式。这里控制回答的显示样式，不改变模型人设。", -1)),
                                      _createElementVNode("label", _hoisted_42, [
                                        _cache[63] || (_cache[63] = _createElementVNode("span", null, "普通回复模板", -1)),
                                        _withDirectives(_createElementVNode("textarea", {
                                          id: "ai-reply-template",
                                          ref_key: "replyInput",
                                          ref: replyInput,
                                          "onUpdate:modelValue": _cache[19] || (_cache[19] = $event => ((cfg.reply_template) = $event)),
                                          class: "ai-ios-input ai-ios-code-input",
                                          rows: "5",
                                          placeholder: DEFAULTS.reply_template,
                                          "aria-invalid": !!replyError.value,
                                          "aria-describedby": "ai-reply-template-hint ai-reply-template-error"
                                        }, null, 8, _hoisted_43), [
                                          [_vModelText, cfg.reply_template]
                                        ])
                                      ]),
                                      _cache[67] || (_cache[67] = _createElementVNode("p", {
                                        id: "ai-reply-template-hint",
                                        class: "ai-ios-tip"
                                      }, "用 {answer} 放入完整回答，{question} 放入本次问题；留空使用默认模板。", -1)),
                                      (replyError.value)
                                        ? (_openBlock(), _createElementBlock("p", _hoisted_44, _toDisplayString(replyError.value), 1))
                                        : _createCommentVNode("", true),
                                      _createElementVNode("label", _hoisted_45, [
                                        _cache[64] || (_cache[64] = _createElementVNode("span", null, "/ai 解释回复模板", -1)),
                                        _withDirectives(_createElementVNode("textarea", {
                                          id: "ai-explain-reply-template",
                                          ref_key: "explainReplyInput",
                                          ref: explainReplyInput,
                                          "onUpdate:modelValue": _cache[20] || (_cache[20] = $event => ((cfg.explain_reply_template) = $event)),
                                          class: "ai-ios-input ai-ios-code-input",
                                          rows: "8",
                                          placeholder: DEFAULTS.explain_reply_template,
                                          "aria-invalid": !!explainReplyError.value,
                                          "aria-describedby": "ai-explain-reply-template-hint ai-explain-reply-template-error"
                                        }, null, 8, _hoisted_46), [
                                          [_vModelText, cfg.explain_reply_template]
                                        ])
                                      ]),
                                      _cache[68] || (_cache[68] = _createElementVNode("p", {
                                        id: "ai-explain-reply-template-hint",
                                        class: "ai-ios-tip"
                                      }, "用 {question} 引用原消息，{answer} 放入完整回答；留空恢复默认的“问题／回答”排版。", -1)),
                                      (explainReplyError.value)
                                        ? (_openBlock(), _createElementBlock("p", _hoisted_47, _toDisplayString(explainReplyError.value), 1))
                                        : _createCommentVNode("", true),
                                      _cache[69] || (_cache[69] = _createElementVNode("p", { class: "ai-ios-tip" }, "模型回答中的完整网址会保留。链接来自模型文本，不代表插件已联网搜索或核验来源。", -1))
                                    ])
                                  ], 64))
                                : (group.value === 'scope')
                                  ? (_openBlock(), _createElementBlock(_Fragment, { key: 5 }, [
                                      _cache[73] || (_cache[73] = _createElementVNode("h3", { class: "ai-ios-title" }, "生效范围", -1)),
                                      _createElementVNode("section", _hoisted_48, [
                                        _createElementVNode("label", _hoisted_49, [
                                          _cache[71] || (_cache[71] = _createElementVNode("span", null, "会话白名单", -1)),
                                          _withDirectives(_createElementVNode("textarea", {
                                            "onUpdate:modelValue": _cache[21] || (_cache[21] = $event => ((cfg.white_list_chats) = $event)),
                                            class: "ai-ios-input",
                                            rows: "2",
                                            placeholder: "会话ID逗号分隔，留空=所有会话"
                                          }, null, 512), [
                                            [_vModelText, cfg.white_list_chats]
                                          ])
                                        ]),
                                        (whitelistChatNames.value.length)
                                          ? (_openBlock(), _createElementBlock("div", _hoisted_50, [
                                              _cache[72] || (_cache[72] = _createTextVNode("已识别：", -1)),
                                              (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(whitelistChatNames.value, (item) => {
                                                return (_openBlock(), _createElementBlock("span", {
                                                  key: item.id
                                                }, _toDisplayString(item.title) + " (" + _toDisplayString(item.id) + ")", 1))
                                              }), 128))
                                            ]))
                                          : _createCommentVNode("", true)
                                      ])
                                    ], 64))
                                  : _createCommentVNode("", true),
                      _createElementVNode("div", _hoisted_51, [
                        _createElementVNode("button", {
                          type: "button",
                          class: "ai-ios-button ai-ios-primary ai-ios-large",
                          disabled: saving.value || !configReady.value,
                          onClick: save
                        }, _toDisplayString(saving.value ? '保存中…' : '保存配置'), 9, _hoisted_52)
                      ])
                    ])
                  ]))
                : _createCommentVNode("", true),
              _withDirectives(_createElementVNode("div", _hoisted_53, [
                _createElementVNode("div", _hoisted_54, [
                  _createElementVNode("span", _hoisted_55, "下次主动搭话：" + _toDisplayString(proactiveNext.value || '—'), 1),
                  _cache[74] || (_cache[74] = _createElementVNode("span", { class: "ai-ios-grow" }, null, -1)),
                  _createElementVNode("button", {
                    type: "button",
                    class: "ai-ios-button",
                    disabled: histLoading.value || clearing.value,
                    onClick: loadHistories
                  }, "刷新", 8, _hoisted_56),
                  _createElementVNode("button", {
                    type: "button",
                    class: "ai-ios-button ai-ios-danger",
                    disabled: !histories.value.length || clearing.value || histLoading.value,
                    onClick: clearAll
                  }, _toDisplayString(clearing.value ? '清空中…' : '全部清空'), 9, _hoisted_57)
                ]),
                (histLoading.value)
                  ? (_openBlock(), _createBlock(_unref(LoadingState), {
                      key: 0,
                      label: "正在读取对话记忆…"
                    }))
                  : (historyError.value)
                    ? (_openBlock(), _createBlock(_unref(ErrorState), {
                        key: 1,
                        title: "会话列表读取失败",
                        message: historyError.value,
                        onRetry: loadHistories
                      }, null, 8, ["message"]))
                    : (!histories.value.length)
                      ? (_openBlock(), _createBlock(_unref(EmptyState), {
                          key: 2,
                          title: "暂无对话记忆",
                          description: "私聊或在群中 @你 对话后，会在这里记录会话记忆。"
                        }))
                      : (_openBlock(), _createElementBlock("div", _hoisted_58, [
                          _createElementVNode("div", _hoisted_59, [
                            (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(histories.value, (item) => {
                              return (_openBlock(), _createElementBlock("div", {
                                key: item.chat_id,
                                class: _normalizeClass(['ai-ios-mem-item', { on: activeChat.value?.chat_id === item.chat_id }])
                              }, [
                                _createElementVNode("button", {
                                  type: "button",
                                  class: "ai-ios-mem-open",
                                  onClick: $event => (openChat(item))
                                }, [
                                  _createElementVNode("span", _hoisted_61, [
                                    _createElementVNode("span", _hoisted_62, _toDisplayString(item.is_private ? '私聊' : '群'), 1),
                                    _createElementVNode("span", _hoisted_63, _toDisplayString(item.chat_title || item.chat_id) + " (" + _toDisplayString(item.chat_id) + ")", 1)
                                  ]),
                                  _createElementVNode("span", _hoisted_64, _toDisplayString(item.last || '—'), 1)
                                ], 8, _hoisted_60),
                                _createElementVNode("div", _hoisted_65, [
                                  _createTextVNode(_toDisplayString(item.count) + " 条 · ", 1),
                                  _createElementVNode("button", {
                                    type: "button",
                                    class: "ai-ios-link",
                                    disabled: clearing.value,
                                    onClick: $event => (clearChat(item))
                                  }, "清空", 8, _hoisted_66)
                                ])
                              ], 2))
                            }), 128))
                          ]),
                          _createElementVNode("div", _hoisted_67, [
                            (!activeChat.value)
                              ? (_openBlock(), _createBlock(_unref(EmptyState), {
                                  key: 0,
                                  title: "选择一个会话",
                                  description: "选择左侧会话查看对话历史。"
                                }))
                              : (msgLoading.value)
                                ? (_openBlock(), _createBlock(_unref(LoadingState), {
                                    key: 1,
                                    label: "正在读取会话历史…"
                                  }))
                                : (messageError.value)
                                  ? (_openBlock(), _createBlock(_unref(ErrorState), {
                                      key: 2,
                                      title: "会话历史读取失败",
                                      message: messageError.value,
                                      onRetry: _cache[22] || (_cache[22] = $event => (openChat(activeChat.value)))
                                    }, null, 8, ["message"]))
                                  : (_openBlock(), _createElementBlock("div", _hoisted_68, [
                                      (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(chatMessages.value, (message, index) => {
                                        return (_openBlock(), _createElementBlock("div", {
                                          key: index,
                                          class: _normalizeClass(['ai-ios-bubble', message.role])
                                        }, [
                                          _createElementVNode("div", _hoisted_69, _toDisplayString(message.role === 'user' ? '对方' : '我'), 1),
                                          _createElementVNode("div", _hoisted_70, _toDisplayString(message.content), 1)
                                        ], 2))
                                      }), 128))
                                    ]))
                          ])
                        ]))
              ], 512), [
                [_vShow, tab.value === 'memory']
              ])
            ], 64))
      ])
    ]),
    _: 1
  }))
}
}

};
const Config = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-0e43d672"]]);

export { IosSettings as I, _export_sfc as _, Config as default };
