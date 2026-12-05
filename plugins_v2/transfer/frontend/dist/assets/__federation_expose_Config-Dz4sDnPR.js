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

const {createElementVNode:_createElementVNode,openBlock:_openBlock,createElementBlock:_createElementBlock,createCommentVNode:_createCommentVNode,unref:_unref,createBlock:_createBlock,normalizeClass:_normalizeClass,normalizeStyle:_normalizeStyle,renderList:_renderList,Fragment:_Fragment,toDisplayString:_toDisplayString,createTextVNode:_createTextVNode,vModelSelect:_vModelSelect,withDirectives:_withDirectives,vModelText:_vModelText,withCtx:_withCtx,createVNode:_createVNode,vModelCheckbox:_vModelCheckbox,vShow:_vShow} = await importShared('vue');


const _hoisted_1 = { class: "tf" };
const _hoisted_2 = {
  key: 0,
  class: "tf-heading"
};
const _hoisted_3 = ["aria-pressed"];
const _hoisted_4 = ["aria-pressed"];
const _hoisted_5 = {
  key: 2,
  class: "tf-layout"
};
const _hoisted_6 = {
  class: "tf-sidebar",
  "aria-label": "设置分组"
};
const _hoisted_7 = ["aria-pressed", "onClick"];
const _hoisted_8 = { class: "tf-detail" };
const _hoisted_9 = { class: "tf-site-list" };
const _hoisted_10 = { class: "tf-site-head" };
const _hoisted_11 = { class: "tf-site-bonus" };
const _hoisted_12 = {
  key: 0,
  class: "tf-site-note"
};
const _hoisted_13 = { class: "tf-site-controls" };
const _hoisted_14 = ["checked", "aria-label", "disabled", "onChange"];
const _hoisted_15 = { class: "tf-group" };
const _hoisted_16 = { class: "tf-row" };
const _hoisted_17 = ["value"];
const _hoisted_18 = {
  key: 0,
  class: "tf-tip tf-row-note"
};
const _hoisted_19 = {
  key: 1,
  class: "tf-tip tf-row-note"
};
const _hoisted_20 = {
  key: 2,
  class: "tf-tip tf-row-note"
};
const _hoisted_21 = { class: "tf-row tf-row-separated" };
const _hoisted_22 = { class: "tf-row tf-row-separated" };
const _hoisted_23 = { class: "tf-group" };
const _hoisted_24 = { class: "tf-range" };
const _hoisted_25 = { class: "tf-row" };
const _hoisted_26 = { class: "tf-unit" };
const _hoisted_27 = { class: "tf-row" };
const _hoisted_28 = { class: "tf-unit" };
const _hoisted_29 = { class: "tf-group" };
const _hoisted_30 = { class: "tf-switch-row tf-row-separated" };
const _hoisted_31 = { class: "tf-savebar" };
const _hoisted_32 = ["disabled"];
const _hoisted_33 = {
  class: "tf-pane",
  "aria-label": "排行榜与最近流水"
};
const _hoisted_34 = { class: "tf-toolbar" };
const _hoisted_35 = ["disabled"];
const _hoisted_36 = {
  key: 0,
  value: ""
};
const _hoisted_37 = ["value"];
const _hoisted_38 = ["aria-pressed", "disabled"];
const _hoisted_39 = ["aria-pressed", "disabled"];
const _hoisted_40 = ["disabled"];
const _hoisted_41 = ["disabled"];
const _hoisted_42 = { class: "tf-rank" };
const _hoisted_43 = {
  key: 0,
  class: "tf-history"
};

const {ref,reactive,onMounted,computed} = await importShared('vue');

const _sfc_main = {
  __name: 'Config',
  props: { pluginId: { type: String, required: true }, host: { type: Object, required: true }, operate: { type: Boolean, default: false } },
  setup(__props) {

// 从已发布的 2.0.11 未压缩组件恢复可维护源码，保留现有站点/榜单/延迟/流水功能。
// SSD 确认配置独立交由 SSD 助手，排行榜只监听官方成功回执。
const props = __props;
const { LoadingState, ErrorState, DataTable, confirm } = useHostUi(props.host);
const SITES = [
  { key: 'site_audiences', label: 'Audiences', bonus: '爆米花' },
  { key: 'site_hddolby', label: 'HDDolby', bonus: '鲸币' },
  { key: 'site_azusa', label: 'Azusa', bonus: '魔力值' },
  { key: 'site_zm', label: 'ZmPT', bonus: '电力', note: '致谢/榜单自动延后约11秒发出' },
  { key: 'site_springsunday', label: 'SpringSunday', bonus: '茉莉', note: '含两个群' },
  { key: 'site_hdsky', label: 'HDSky', bonus: '银元' },
  { key: 'site_hhanclub', label: 'HHanClub', bonus: '憨豆', note: '仅记录官方机器人确认成功的赠送' },
  { key: 'site_mocktest', label: 'MockTest', bonus: '测试', note: '默认关' },
];
const TOGGLES = [{ v: 'on', l: '启用' }, { v: 'notify', l: '群内致谢' }, { v: 'lb_in', l: '打赏榜' }, { v: 'lb_out', l: '赏赐榜' }];
const RANK_OUTPUTS = [{ v: 'image', l: '图片（默认）' }, { v: 'rich_table', l: '富文本表格（Premium）' }, { v: 'text', l: '文本' }];
const DEFAULTS = {
  site_audiences: ['on', 'notify', 'lb_in', 'lb_out'], site_hddolby: ['on', 'notify', 'lb_in', 'lb_out'],
  site_azusa: ['on', 'notify', 'lb_in', 'lb_out'], site_zm: ['on', 'notify', 'lb_in', 'lb_out'],
  site_springsunday: ['on', 'notify', 'lb_in', 'lb_out'], site_hdsky: ['on', 'notify', 'lb_in', 'lb_out'],
  site_hhanclub: ['on', 'notify', 'lb_in', 'lb_out'], site_mocktest: [],
  rank_output: 'image', rank_size: 10, rank_command: '转账排行', notify_delay_min: 0, notify_delay_max: 0, owner_notify: false,
};
const GROUPS = [{ key: 'sites', label: '站点' }, { key: 'rank', label: '排行榜' }, { key: 'delay', label: '致谢延迟' }, { key: 'adv', label: '进阶' }];
const tab = ref(props.operate ? 'rank' : 'settings');
const group = ref('sites');
const loading = ref(true);
const configReady = ref(false);
const loadError = ref('');
const saving = ref(false);
const cfg = reactive({ ...DEFAULTS });
const sites = ref([]);
const lbSite = ref('');
const lbDir = ref('in');
const lbRows = ref([]);
const lbLoading = ref(false);
const resetting = ref(false);
const confirmingReset = ref(false);
const recent = ref([]);
const rankPage = ref(1);
const recentPage = ref(1);
const rankError = ref('');
let rankRequest = 0;
const bonusOf = computed(() => sites.value.find(item => item.name === lbSite.value)?.bonus || '');
const rankColumns = computed(() => [
  { key: 'rank', label: '名次', numeric: true }, { key: 'user_name', label: '用户' },
  { key: 'total', label: '累计' + bonusOf.value, numeric: true }, { key: 'count', label: '笔数', numeric: true },
]);
const recentColumns = [
  { key: 'site', label: '站点' }, { key: 'direction', label: '方向', format: value => value === 'in' ? '转入' : '转出' },
  { key: 'user_name', label: '用户' }, { key: 'amount', label: '金额', numeric: true },
  { key: 'ts', label: '时间', format: value => fmtTime(value) },
];
function errorText(error) { return String(error?.message || error || '未知错误') }
async function loadConfig() {
  if (saving.value) return
  loading.value = true;
  configReady.value = false;
  loadError.value = '';
  try {
    const saved = await props.host.getConfig();
    if (saved != null && (typeof saved !== 'object' || Array.isArray(saved))) throw new Error('配置格式不正确')
    Object.assign(cfg, DEFAULTS, saved || {});
    // 不再把已迁走的自动确认字段写回排行榜配置。
    delete cfg['ssd_click_mode'];
    if (!RANK_OUTPUTS.some(item => item.v === cfg.rank_output)) cfg.rank_output = 'text';
    for (const site of SITES) if (!Array.isArray(cfg[site.key])) cfg[site.key] = [];
    configReady.value = true;
  } catch (error) {
    loadError.value = '读取配置失败：' + errorText(error);
    props.host.toast.error(loadError.value);
  } finally { loading.value = false; }
}
onMounted(async () => {
  if (props.operate) { loading.value = false; await loadSites(); return }
  await loadConfig();
});
function has(key, value) { return (cfg[key] || []).includes(value) }
function toggle(key, value) {
  const values = (cfg[key] || []).slice();
  const index = values.indexOf(value);
  if (index >= 0) values.splice(index, 1);
  else values.push(value);
  cfg[key] = values;
}
async function save() {
  if (!configReady.value || saving.value) return
  saving.value = true;
  try { await props.host.saveConfig({ ...cfg }); props.host.toast.success('配置已保存'); }
  catch (error) { props.host.toast.error('保存失败：' + errorText(error)); }
  finally { saving.value = false; }
}
async function loadSites() {
  try {
    const result = await props.host.callApi('/sites');
    sites.value = Array.isArray(result?.sites) ? result.sites : [];
    if (!lbSite.value && sites.value.length) lbSite.value = (sites.value.find(item => item.has_data) || sites.value[0]).name;
    await Promise.all([loadLeaderboard(), loadRecent()]);
  } catch (error) { rankError.value = '读取站点失败：' + errorText(error); props.host.toast.error(rankError.value); }
}
async function loadLeaderboard() {
  const request = ++rankRequest;
  if (!lbSite.value) { lbRows.value = []; return }
  lbLoading.value = true;
  rankError.value = '';
  try {
    const result = await props.host.callApi(`/leaderboard?site=${encodeURIComponent(lbSite.value)}&dir=${lbDir.value}&limit=${cfg.rank_size || 10}`);
    if (request === rankRequest) { lbRows.value = Array.isArray(result?.items) ? result.items : []; rankPage.value = 1; }
  } catch (error) {
    if (request === rankRequest) { rankError.value = '读取排行榜失败：' + errorText(error); props.host.toast.error(rankError.value); }
  } finally { if (request === rankRequest) lbLoading.value = false; }
}
async function loadRecent() {
  try { const result = await props.host.callApi('/recent'); recent.value = Array.isArray(result?.items) ? result.items : []; }
  catch { /* 流水拉取失败不妨碍查看排行榜。 */ }
}
async function resetSite() {
  if (resetting.value || confirmingReset.value || lbLoading.value || !lbSite.value) return
  const site = lbSite.value;
  confirmingReset.value = true;
  let approved = false;
  try { approved = await confirm({ title: '清空站点记录', message: `清空站点「${site}」的全部转账记录与排行榜？此操作不可恢复。`, confirmText: '确定清空', cancelText: '保留记录', danger: true }); }
  finally { confirmingReset.value = false; }
  if (!approved) return
  resetting.value = true;
  try {
    const result = await props.host.callApi('/reset', { method: 'POST', body: { site } });
    if (result?.ok !== true) throw new Error(result?.message || '服务器未确认清空结果')
    lbRows.value = [];
    props.host.toast.success('已清空');
    await loadSites();
  } catch (error) { props.host.toast.error('清空结果未确认：' + errorText(error) + '。请先刷新核对。'); }
  finally { resetting.value = false; }
}
function fmtTime(value) { return String(value || '').replace('T', ' ').slice(0, 16) }
function switchTab(value) { tab.value = value; if (value === 'rank' && !sites.value.length) loadSites(); }

return (_ctx, _cache) => {
  return (_openBlock(), _createBlock(IosSettings, null, {
    default: _withCtx(() => [
      _createElementVNode("div", _hoisted_1, [
        (!__props.operate)
          ? (_openBlock(), _createElementBlock("header", _hoisted_2, [...(_cache[14] || (_cache[14] = [
              _createElementVNode("div", null, [
                _createElementVNode("h2", null, "多站点转账"),
                _createElementVNode("p", null, "按站点管理致谢与排行榜，查看官方成功回执记录。")
              ], -1)
            ]))]))
          : _createCommentVNode("", true),
        (loading.value)
          ? (_openBlock(), _createBlock(_unref(LoadingState), {
              key: 1,
              label: "正在读取配置…"
            }))
          : (_openBlock(), _createElementBlock(_Fragment, { key: 2 }, [
              (!__props.operate)
                ? (_openBlock(), _createElementBlock("nav", {
                    key: 0,
                    class: "tf-tabs",
                    style: _normalizeStyle({ '--tf-tab-index': tab.value === 'rank' ? 1 : 0 }),
                    "aria-label": "多站点转账页面"
                  }, [
                    _createElementVNode("button", {
                      type: "button",
                      class: _normalizeClass(['tf-tab', { on: tab.value === 'settings' }]),
                      "aria-pressed": tab.value === 'settings',
                      onClick: _cache[0] || (_cache[0] = $event => (switchTab('settings')))
                    }, "配置", 10, _hoisted_3),
                    _createElementVNode("button", {
                      type: "button",
                      class: _normalizeClass(['tf-tab', { on: tab.value === 'rank' }]),
                      "aria-pressed": tab.value === 'rank',
                      onClick: _cache[1] || (_cache[1] = $event => (switchTab('rank')))
                    }, "排行榜", 10, _hoisted_4)
                  ], 4))
                : _createCommentVNode("", true),
              (loadError.value)
                ? (_openBlock(), _createBlock(_unref(ErrorState), {
                    key: 1,
                    title: "配置读取失败",
                    message: loadError.value + '。读取成功前不能保存，以免覆盖原设置。',
                    "retry-label": "重新读取配置",
                    onRetry: loadConfig
                  }, null, 8, ["message"]))
                : _createCommentVNode("", true),
              (!__props.operate && tab.value === 'settings')
                ? (_openBlock(), _createElementBlock("div", _hoisted_5, [
                    _createElementVNode("aside", _hoisted_6, [
                      _cache[16] || (_cache[16] = _createElementVNode("div", { class: "tf-side-title" }, "设置分组", -1)),
                      (_openBlock(), _createElementBlock(_Fragment, null, _renderList(GROUPS, (item) => {
                        return _createElementVNode("button", {
                          key: item.key,
                          type: "button",
                          class: _normalizeClass(['tf-side-item', { on: group.value === item.key }]),
                          "aria-pressed": group.value === item.key,
                          onClick: $event => (group.value = item.key)
                        }, [
                          _createTextVNode(_toDisplayString(item.label), 1),
                          _cache[15] || (_cache[15] = _createElementVNode("svg", {
                            viewBox: "0 0 16 16",
                            fill: "none",
                            "aria-hidden": "true"
                          }, [
                            _createElementVNode("path", {
                              d: "m6 3 5 5-5 5",
                              stroke: "currentColor",
                              "stroke-width": "1.6",
                              "stroke-linecap": "round",
                              "stroke-linejoin": "round"
                            })
                          ], -1))
                        ], 10, _hoisted_7)
                      }), 64))
                    ]),
                    _createElementVNode("main", _hoisted_8, [
                      (group.value === 'sites')
                        ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                            _cache[17] || (_cache[17] = _createElementVNode("div", { class: "tf-section-heading" }, [
                              _createElementVNode("h3", null, "站点开关"),
                              _createElementVNode("p", { class: "tf-tip" }, "群组/转账 bot 已内置，这里按站点开关功能：启用=监听记录；群内致谢=收/发后群里回一句；打赏榜/赏赐榜=致谢里附转入/转出排行榜。")
                            ], -1)),
                            _createElementVNode("div", _hoisted_9, [
                              (_openBlock(), _createElementBlock(_Fragment, null, _renderList(SITES, (site) => {
                                return _createElementVNode("section", {
                                  key: site.key,
                                  class: "tf-site"
                                }, [
                                  _createElementVNode("div", _hoisted_10, [
                                    _createElementVNode("h4", null, _toDisplayString(site.label), 1),
                                    _createElementVNode("span", _hoisted_11, _toDisplayString(site.bonus), 1),
                                    (site.note)
                                      ? (_openBlock(), _createElementBlock("span", _hoisted_12, _toDisplayString(site.note), 1))
                                      : _createCommentVNode("", true)
                                  ]),
                                  _createElementVNode("div", _hoisted_13, [
                                    (_openBlock(), _createElementBlock(_Fragment, null, _renderList(TOGGLES, (option) => {
                                      return _createElementVNode("label", {
                                        key: option.v,
                                        class: _normalizeClass(['tf-site-option', { on: has(site.key, option.v) }])
                                      }, [
                                        _createElementVNode("span", null, _toDisplayString(option.l), 1),
                                        _createElementVNode("input", {
                                          type: "checkbox",
                                          role: "switch",
                                          checked: has(site.key, option.v),
                                          "aria-label": site.label + ' · ' + option.l,
                                          disabled: !configReady.value || saving.value,
                                          onChange: $event => (toggle(site.key, option.v))
                                        }, null, 40, _hoisted_14)
                                      ], 2)
                                    }), 64))
                                  ])
                                ])
                              }), 64))
                            ])
                          ], 64))
                        : (group.value === 'rank')
                          ? (_openBlock(), _createElementBlock(_Fragment, { key: 1 }, [
                              _cache[22] || (_cache[22] = _createElementVNode("div", { class: "tf-section-heading" }, [
                                _createElementVNode("h3", null, "排行榜")
                              ], -1)),
                              _createElementVNode("section", _hoisted_15, [
                                _createElementVNode("label", _hoisted_16, [
                                  _cache[18] || (_cache[18] = _createElementVNode("span", null, "输出形式", -1)),
                                  _withDirectives(_createElementVNode("select", {
                                    "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((cfg.rank_output) = $event)),
                                    class: "tf-input"
                                  }, [
                                    (_openBlock(), _createElementBlock(_Fragment, null, _renderList(RANK_OUTPUTS, (option) => {
                                      return _createElementVNode("option", {
                                        key: option.v,
                                        value: option.v
                                      }, _toDisplayString(option.l), 9, _hoisted_17)
                                    }), 64))
                                  ], 512), [
                                    [_vModelSelect, cfg.rank_output]
                                  ])
                                ]),
                                (cfg.rank_output === 'rich_table')
                                  ? (_openBlock(), _createElementBlock("p", _hoisted_18, "仅 Telegram Premium 会员账号可使用原生富文本表格；普通账号或发送失败时，会自动回退为正常文本排行榜。"))
                                  : (cfg.rank_output === 'image')
                                    ? (_openBlock(), _createElementBlock("p", _hoisted_19, "图片生成或发送失败时会自动回退为文本排行榜。"))
                                    : (_openBlock(), _createElementBlock("p", _hoisted_20, "文本模式兼容所有账号。")),
                                _createElementVNode("label", _hoisted_21, [
                                  _cache[19] || (_cache[19] = _createElementVNode("span", null, "排行榜人数", -1)),
                                  _withDirectives(_createElementVNode("input", {
                                    "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((cfg.rank_size) = $event)),
                                    class: "tf-input tf-small",
                                    type: "number",
                                    min: "3",
                                    max: "30"
                                  }, null, 512), [
                                    [
                                      _vModelText,
                                      cfg.rank_size,
                                      void 0,
                                      { number: true }
                                    ]
                                  ])
                                ]),
                                _createVNode(_sfc_main$1, {
                                  host: __props.host,
                                  name: "rank_command",
                                  spec: { type: 'string', label: '命令词' },
                                  value: cfg.rank_command,
                                  onUpdate: _cache[5] || (_cache[5] = $event => (cfg.rank_command = $event))
                                }, {
                                  default: _withCtx(() => [
                                    _createElementVNode("label", _hoisted_22, [
                                      _cache[20] || (_cache[20] = _createElementVNode("span", null, "命令词", -1)),
                                      _withDirectives(_createElementVNode("input", {
                                        "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((cfg.rank_command) = $event)),
                                        class: "tf-input"
                                      }, null, 512), [
                                        [_vModelText, cfg.rank_command]
                                      ])
                                    ])
                                  ]),
                                  _: 1
                                }, 8, ["host", "value"]),
                                _cache[21] || (_cache[21] = _createElementVNode("p", { class: "tf-tip tf-row-note" }, "在任意聊天发「.命令词 [站点] [in/out]」拉排行榜，如 .转账排行 hdsky in。", -1))
                              ])
                            ], 64))
                          : (group.value === 'delay')
                            ? (_openBlock(), _createElementBlock(_Fragment, { key: 2 }, [
                                _cache[28] || (_cache[28] = _createElementVNode("div", { class: "tf-section-heading" }, [
                                  _createElementVNode("h3", null, "致谢延迟")
                                ], -1)),
                                _createElementVNode("section", _hoisted_23, [
                                  _cache[27] || (_cache[27] = _createElementVNode("p", { class: "tf-tip tf-group-note" }, "记录到转账后等待若干秒再发致谢，模拟人工（0=不等）。", -1)),
                                  _createElementVNode("div", _hoisted_24, [
                                    _createElementVNode("label", _hoisted_25, [
                                      _cache[24] || (_cache[24] = _createElementVNode("span", null, "最小", -1)),
                                      _createElementVNode("div", _hoisted_26, [
                                        _withDirectives(_createElementVNode("input", {
                                          "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((cfg.notify_delay_min) = $event)),
                                          class: "tf-input tf-small",
                                          type: "number",
                                          min: "0",
                                          max: "300"
                                        }, null, 512), [
                                          [
                                            _vModelText,
                                            cfg.notify_delay_min,
                                            void 0,
                                            { number: true }
                                          ]
                                        ]),
                                        _cache[23] || (_cache[23] = _createElementVNode("span", null, "秒", -1))
                                      ])
                                    ]),
                                    _createElementVNode("label", _hoisted_27, [
                                      _cache[26] || (_cache[26] = _createElementVNode("span", null, "最大", -1)),
                                      _createElementVNode("div", _hoisted_28, [
                                        _withDirectives(_createElementVNode("input", {
                                          "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((cfg.notify_delay_max) = $event)),
                                          class: "tf-input tf-small",
                                          type: "number",
                                          min: "0",
                                          max: "300"
                                        }, null, 512), [
                                          [
                                            _vModelText,
                                            cfg.notify_delay_max,
                                            void 0,
                                            { number: true }
                                          ]
                                        ]),
                                        _cache[25] || (_cache[25] = _createElementVNode("span", null, "秒", -1))
                                      ])
                                    ])
                                  ])
                                ])
                              ], 64))
                            : (group.value === 'adv')
                              ? (_openBlock(), _createElementBlock(_Fragment, { key: 3 }, [
                                  _cache[31] || (_cache[31] = _createElementVNode("div", { class: "tf-section-heading" }, [
                                    _createElementVNode("h3", null, "进阶")
                                  ], -1)),
                                  _createElementVNode("section", _hoisted_29, [
                                    _cache[30] || (_cache[30] = _createElementVNode("p", { class: "tf-tip tf-group-note" }, "SSD 自动确认转账已移到「SSD 助手」，请在新插件中单独开启。本插件不再点击确认，继续依据成功回执记账和发送排行榜。", -1)),
                                    _createElementVNode("label", _hoisted_30, [
                                      _cache[29] || (_cache[29] = _createElementVNode("span", null, "每笔转账推送给平台主人", -1)),
                                      _withDirectives(_createElementVNode("input", {
                                        "onUpdate:modelValue": _cache[8] || (_cache[8] = $event => ((cfg.owner_notify) = $event)),
                                        type: "checkbox",
                                        role: "switch"
                                      }, null, 512), [
                                        [_vModelCheckbox, cfg.owner_notify]
                                      ])
                                    ])
                                  ])
                                ], 64))
                              : _createCommentVNode("", true),
                      _createElementVNode("footer", _hoisted_31, [
                        _cache[32] || (_cache[32] = _createElementVNode("p", null, "修改后请保存，配置仅在保存后生效。", -1)),
                        _createElementVNode("button", {
                          type: "button",
                          class: "tf-button tf-primary",
                          disabled: saving.value || !configReady.value,
                          onClick: save
                        }, _toDisplayString(saving.value ? '保存中…' : '保存配置'), 9, _hoisted_32)
                      ])
                    ])
                  ]))
                : _createCommentVNode("", true),
              _withDirectives(_createElementVNode("section", _hoisted_33, [
                _createElementVNode("div", _hoisted_34, [
                  _withDirectives(_createElementVNode("select", {
                    "onUpdate:modelValue": _cache[9] || (_cache[9] = $event => ((lbSite).value = $event)),
                    class: "tf-input tf-site-select",
                    "aria-label": "排行榜站点",
                    disabled: resetting.value,
                    onChange: loadLeaderboard
                  }, [
                    (!sites.value.length)
                      ? (_openBlock(), _createElementBlock("option", _hoisted_36, "（无数据）"))
                      : _createCommentVNode("", true),
                    (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(sites.value, (site) => {
                      return (_openBlock(), _createElementBlock("option", {
                        key: site.name,
                        value: site.name
                      }, _toDisplayString(site.name) + _toDisplayString(site.has_data ? '' : '（空）'), 9, _hoisted_37))
                    }), 128))
                  ], 40, _hoisted_35), [
                    [_vModelSelect, lbSite.value]
                  ]),
                  _createElementVNode("div", {
                    class: "tf-direction",
                    style: _normalizeStyle({ '--tf-direction-index': lbDir.value === 'out' ? 1 : 0 }),
                    "aria-label": "排行榜方向"
                  }, [
                    _createElementVNode("button", {
                      type: "button",
                      class: _normalizeClass(['tf-direction-button', { on: lbDir.value === 'in' }]),
                      "aria-pressed": lbDir.value === 'in',
                      disabled: resetting.value,
                      onClick: _cache[10] || (_cache[10] = $event => {lbDir.value = 'in'; loadLeaderboard();})
                    }, "打赏榜(转入)", 10, _hoisted_38),
                    _createElementVNode("button", {
                      type: "button",
                      class: _normalizeClass(['tf-direction-button', { on: lbDir.value === 'out' }]),
                      "aria-pressed": lbDir.value === 'out',
                      disabled: resetting.value,
                      onClick: _cache[11] || (_cache[11] = $event => {lbDir.value = 'out'; loadLeaderboard();})
                    }, "赏赐榜(转出)", 10, _hoisted_39)
                  ], 4),
                  _cache[33] || (_cache[33] = _createElementVNode("span", { class: "tf-grow" }, null, -1)),
                  _createElementVNode("button", {
                    type: "button",
                    class: "tf-button",
                    disabled: lbLoading.value || resetting.value,
                    onClick: loadSites
                  }, "刷新", 8, _hoisted_40),
                  _createElementVNode("button", {
                    type: "button",
                    class: "tf-button tf-danger",
                    disabled: !lbSite.value || lbLoading.value || resetting.value,
                    onClick: resetSite
                  }, _toDisplayString(resetting.value?'清空中…':'清空该站'), 9, _hoisted_41)
                ]),
                _createVNode(_unref(DataTable), {
                  page: rankPage.value,
                  "onUpdate:page": _cache[12] || (_cache[12] = $event => ((rankPage).value = $event)),
                  columns: rankColumns.value,
                  rows: lbRows.value,
                  "row-key": "rank",
                  loading: lbLoading.value,
                  error: rankError.value,
                  caption: "转账排行榜",
                  "empty-title": `该站点暂无${lbDir.value === 'in' ? '转入' : '转出'}数据`,
                  onRetry: loadSites
                }, {
                  "cell-rank": _withCtx(({ value }) => [
                    _createElementVNode("span", _hoisted_42, _toDisplayString(value), 1)
                  ]),
                  _: 1
                }, 8, ["page", "columns", "rows", "loading", "error", "empty-title"]),
                (recent.value.length)
                  ? (_openBlock(), _createElementBlock("div", _hoisted_43, [
                      _createElementVNode("h3", null, [
                        _cache[34] || (_cache[34] = _createTextVNode("最近流水", -1)),
                        _createElementVNode("span", null, _toDisplayString(recent.value.length) + " 条", 1)
                      ]),
                      _createVNode(_unref(DataTable), {
                        page: recentPage.value,
                        "onUpdate:page": _cache[13] || (_cache[13] = $event => ((recentPage).value = $event)),
                        columns: recentColumns,
                        rows: recent.value,
                        caption: "最近转账流水",
                        "empty-title": "暂无转账流水"
                      }, null, 8, ["page", "rows"])
                    ]))
                  : _createCommentVNode("", true)
              ], 512), [
                [_vShow, tab.value === 'rank']
              ])
            ], 64))
      ])
    ]),
    _: 1
  }))
}
}

};
const Config = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-25bcadb9"]]);

export { IosSettings as I, _export_sfc as _, Config as default };
