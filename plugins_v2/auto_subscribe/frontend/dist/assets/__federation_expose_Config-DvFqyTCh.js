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

const {resolveDynamicComponent:_resolveDynamicComponent$1,openBlock:_openBlock$1,createBlock:_createBlock$1,createCommentVNode:_createCommentVNode$1,renderSlot:_renderSlot} = await importShared('vue');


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
    ? (_openBlock$1(), _createBlock$1(_resolveDynamicComponent$1(control.value), {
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

const {createElementVNode:_createElementVNode,openBlock:_openBlock,createElementBlock:_createElementBlock,createCommentVNode:_createCommentVNode,unref:_unref,createBlock:_createBlock,normalizeClass:_normalizeClass,normalizeStyle:_normalizeStyle,renderList:_renderList,Fragment:_Fragment,toDisplayString:_toDisplayString,vModelText:_vModelText,withDirectives:_withDirectives,vModelDynamic:_vModelDynamic,resolveDynamicComponent:_resolveDynamicComponent,vModelCheckbox:_vModelCheckbox,withCtx:_withCtx,createVNode:_createVNode,vModelSelect:_vModelSelect,createTextVNode:_createTextVNode,vShow:_vShow} = await importShared('vue');


const _hoisted_1 = { class: "as-ios" };
const _hoisted_2 = {
  key: 0,
  class: "as-workspace-head"
};
const _hoisted_3 = { class: "as-ios-layout" };
const _hoisted_4 = { class: "as-ios-sidebar" };
const _hoisted_5 = ["onClick"];
const _hoisted_6 = {
  key: 0,
  class: "as-ios-dot"
};
const _hoisted_7 = { class: "as-ios-side-foot" };
const _hoisted_8 = { class: "as-ios-detail" };
const _hoisted_9 = { class: "as-ios-card" };
const _hoisted_10 = { class: "as-ios-grid" };
const _hoisted_11 = { class: "as-ios-row" };
const _hoisted_12 = { class: "as-ios-row" };
const _hoisted_13 = { class: "as-ios-secret-field" };
const _hoisted_14 = ["type"];
const _hoisted_15 = ["disabled", "aria-label"];
const _hoisted_16 = { class: "as-ios-row" };
const _hoisted_17 = ["disabled"];
const _hoisted_18 = { class: "as-ios-card" };
const _hoisted_19 = { class: "as-ios-grid" };
const _hoisted_20 = { class: "as-ios-row" };
const _hoisted_21 = { class: "as-ios-row as-ios-switch" };
const _hoisted_22 = { class: "as-ios-toggle" };
const _hoisted_23 = { class: "as-ios-row as-ios-switch" };
const _hoisted_24 = { class: "as-ios-toggle" };
const _hoisted_25 = { class: "as-ios-row as-ios-switch" };
const _hoisted_26 = { class: "as-ios-toggle" };
const _hoisted_27 = { class: "as-ios-row as-ios-switch" };
const _hoisted_28 = { class: "as-ios-toggle" };
const _hoisted_29 = {
  key: 0,
  class: "as-ios-host-field"
};
const _hoisted_30 = { class: "as-ios-row" };
const _hoisted_31 = {
  key: 0,
  class: "as-ios-hint"
};
const _hoisted_32 = {
  key: 1,
  class: "as-ios-hint as-ios-flow-hint"
};
const _hoisted_33 = { class: "as-ios-row" };
const _hoisted_34 = ["disabled"];
const _hoisted_35 = {
  key: 2,
  class: "as-ios-output"
};
const _hoisted_36 = { class: "as-ios-card" };
const _hoisted_37 = { class: "as-ios-grid" };
const _hoisted_38 = { class: "as-ios-row" };
const _hoisted_39 = { class: "as-ios-row" };
const _hoisted_40 = { class: "as-ios-row" };
const _hoisted_41 = { class: "as-ios-row" };
const _hoisted_42 = ["value"];
const _hoisted_43 = { class: "as-ios-card" };
const _hoisted_44 = { class: "as-ios-row as-ios-switch" };
const _hoisted_45 = { class: "as-ios-toggle" };
const _hoisted_46 = { class: "as-ios-card" };
const _hoisted_47 = { class: "as-ios-fld" };
const _hoisted_48 = { class: "as-ios-fld" };
const _hoisted_49 = { class: "as-ios-secret-field" };
const _hoisted_50 = ["type"];
const _hoisted_51 = ["disabled", "aria-label"];
const _hoisted_52 = { class: "as-ios-fld" };
const _hoisted_53 = { class: "as-ios-secret-field" };
const _hoisted_54 = ["type"];
const _hoisted_55 = ["disabled", "aria-label"];
const _hoisted_56 = { class: "as-ios-row" };
const _hoisted_57 = { class: "as-ios-row" };
const _hoisted_58 = ["disabled"];
const _hoisted_59 = {
  key: 0,
  class: "as-ios-output",
  role: "status",
  "aria-live": "polite"
};
const _hoisted_60 = { class: "as-ios-card" };
const _hoisted_61 = { class: "as-ios-row as-ios-switch" };
const _hoisted_62 = { class: "as-ios-toggle" };
const _hoisted_63 = { class: "as-ios-row as-ios-switch" };
const _hoisted_64 = { class: "as-ios-toggle" };
const _hoisted_65 = { class: "as-ios-fld" };
const _hoisted_66 = { class: "as-ios-secret-field" };
const _hoisted_67 = ["type"];
const _hoisted_68 = ["disabled", "aria-label"];
const _hoisted_69 = { class: "as-ios-row" };
const _hoisted_70 = ["disabled"];
const _hoisted_71 = { class: "as-ios-card" };
const _hoisted_72 = { class: "as-ios-fld" };
const _hoisted_73 = ["value"];
const _hoisted_74 = { class: "as-ios-row" };
const _hoisted_75 = ["value"];
const _hoisted_76 = { class: "as-ios-row as-ios-rank-picker" };
const _hoisted_77 = ["value"];
const _hoisted_78 = { class: "as-ios-row as-ios-switch" };
const _hoisted_79 = { class: "as-ios-toggle" };
const _hoisted_80 = {
  key: 1,
  class: "as-ios-hint as-ios-flow-hint",
  role: "status"
};
const _hoisted_81 = {
  key: 2,
  class: "as-ios-charts-load-error",
  role: "alert"
};
const _hoisted_82 = { class: "as-ios-charts-error" };
const _hoisted_83 = {
  key: 3,
  class: "as-ios-card as-ios-charts-card"
};
const _hoisted_84 = { class: "as-ios-charts-heading" };
const _hoisted_85 = { class: "as-ios-card-h" };
const _hoisted_86 = { class: "as-ios-muted" };
const _hoisted_87 = { class: "as-ios-chips" };
const _hoisted_88 = ["checked", "onChange"];
const _hoisted_89 = {
  key: 0,
  class: "as-ios-hint as-ios-flow-hint"
};
const _hoisted_90 = {
  key: 4,
  class: "as-ios-fld"
};
const _hoisted_91 = { class: "as-ios-chips" };
const _hoisted_92 = ["onClick"];
const _hoisted_93 = {
  key: 5,
  class: "as-ios-charts-error",
  role: "alert"
};
const _hoisted_94 = { class: "as-ios-card" };
const _hoisted_95 = { class: "as-ios-row as-ios-switch" };
const _hoisted_96 = { class: "as-ios-toggle" };
const _hoisted_97 = { class: "as-ios-fld" };
const _hoisted_98 = { class: "as-ios-chips" };
const _hoisted_99 = ["checked", "onChange"];
const _hoisted_100 = { class: "as-ios-row" };
const _hoisted_101 = { class: "as-ios-row as-ios-top" };
const _hoisted_102 = { class: "as-ios-row as-ios-switch" };
const _hoisted_103 = { class: "as-ios-toggle" };
const _hoisted_104 = {
  key: 0,
  class: "as-ios-grid as-ios-subfilter"
};
const _hoisted_105 = { class: "as-ios-row" };
const _hoisted_106 = { class: "as-ios-row" };
const _hoisted_107 = { class: "as-ios-row" };
const _hoisted_108 = ["value"];
const _hoisted_109 = {
  key: 7,
  class: "as-ios-card"
};
const _hoisted_110 = { class: "as-ios-row as-ios-switch" };
const _hoisted_111 = { class: "as-ios-toggle" };
const _hoisted_112 = { class: "as-ios-grid" };
const _hoisted_113 = { class: "as-ios-row" };
const _hoisted_114 = ["value"];
const _hoisted_115 = { class: "as-ios-row" };
const _hoisted_116 = { class: "as-ios-row as-ios-switch" };
const _hoisted_117 = { class: "as-ios-toggle" };
const _hoisted_118 = { class: "as-ios-row as-ios-switch" };
const _hoisted_119 = { class: "as-ios-toggle" };
const _hoisted_120 = {
  key: 0,
  class: "as-ios-grid as-ios-subfilter"
};
const _hoisted_121 = { class: "as-ios-row" };
const _hoisted_122 = { class: "as-ios-row" };
const _hoisted_123 = {
  key: 8,
  class: "as-ios-card"
};
const _hoisted_124 = { class: "as-ios-row as-ios-switch" };
const _hoisted_125 = { class: "as-ios-toggle" };
const _hoisted_126 = { class: "as-ios-grid" };
const _hoisted_127 = { class: "as-ios-row as-ios-switch" };
const _hoisted_128 = { class: "as-ios-toggle" };
const _hoisted_129 = { class: "as-ios-row" };
const _hoisted_130 = ["value"];
const _hoisted_131 = { class: "as-ios-row" };
const _hoisted_132 = { class: "as-ios-fld" };
const _hoisted_133 = { class: "as-ios-chips" };
const _hoisted_134 = ["checked", "onChange"];
const _hoisted_135 = { class: "as-ios-fld" };
const _hoisted_136 = { class: "as-ios-chips as-ios-scroll" };
const _hoisted_137 = ["checked", "onChange"];
const _hoisted_138 = {
  key: 0,
  class: "as-ios-fld"
};
const _hoisted_139 = { class: "as-ios-chips" };
const _hoisted_140 = ["checked", "onChange"];
const _hoisted_141 = { class: "as-ios-row as-ios-switch" };
const _hoisted_142 = { class: "as-ios-toggle" };
const _hoisted_143 = { class: "as-ios-row as-ios-switch" };
const _hoisted_144 = { class: "as-ios-toggle" };
const _hoisted_145 = {
  key: 1,
  class: "as-ios-grid as-ios-subfilter"
};
const _hoisted_146 = { class: "as-ios-row" };
const _hoisted_147 = { class: "as-ios-row" };
const _hoisted_148 = { class: "as-ios-row" };
const _hoisted_149 = ["value"];
const _hoisted_150 = {
  key: 9,
  class: "as-ios-card"
};
const _hoisted_151 = { class: "as-ios-row as-ios-switch" };
const _hoisted_152 = { class: "as-ios-toggle" };
const _hoisted_153 = { class: "as-ios-row as-ios-switch" };
const _hoisted_154 = { class: "as-ios-toggle" };
const _hoisted_155 = { class: "as-ios-fld" };
const _hoisted_156 = { class: "as-ios-chips" };
const _hoisted_157 = ["checked", "onChange"];
const _hoisted_158 = { class: "as-ios-fld" };
const _hoisted_159 = { class: "as-ios-chips" };
const _hoisted_160 = ["checked", "onChange"];
const _hoisted_161 = { class: "as-ios-row" };
const _hoisted_162 = { class: "as-ios-row as-ios-switch" };
const _hoisted_163 = { class: "as-ios-toggle" };
const _hoisted_164 = {
  key: 0,
  class: "as-ios-grid as-ios-subfilter"
};
const _hoisted_165 = { class: "as-ios-row" };
const _hoisted_166 = { class: "as-ios-row" };
const _hoisted_167 = { class: "as-ios-row" };
const _hoisted_168 = ["value"];
const _hoisted_169 = ["open"];
const _hoisted_170 = { class: "as-ios-rank-settings-body" };
const _hoisted_171 = { class: "as-ios-card as-ios-charts-card" };
const _hoisted_172 = { class: "as-ios-grid as-ios-charts-grid" };
const _hoisted_173 = { class: "as-ios-fld" };
const _hoisted_174 = {
  class: "as-ios-row",
  for: "charts-limit"
};
const _hoisted_175 = ["aria-invalid"];
const _hoisted_176 = {
  key: 0,
  class: "as-ios-charts-error",
  role: "alert"
};
const _hoisted_177 = { class: "as-ios-fld" };
const _hoisted_178 = {
  class: "as-ios-row",
  for: "charts-cache"
};
const _hoisted_179 = ["aria-invalid"];
const _hoisted_180 = {
  key: 0,
  class: "as-ios-charts-error",
  role: "alert"
};
const _hoisted_181 = { class: "as-ios-card as-ios-charts-card" };
const _hoisted_182 = { class: "as-ios-fld" };
const _hoisted_183 = { class: "as-ios-lbl" };
const _hoisted_184 = { class: "as-ios-secret-field" };
const _hoisted_185 = ["type", "aria-invalid"];
const _hoisted_186 = ["disabled", "aria-label"];
const _hoisted_187 = {
  key: 0,
  class: "as-ios-charts-error",
  role: "alert"
};
const _hoisted_188 = { class: "as-ios-fld" };
const _hoisted_189 = { class: "as-ios-secret-field" };
const _hoisted_190 = ["type", "aria-invalid"];
const _hoisted_191 = ["disabled", "aria-label"];
const _hoisted_192 = {
  key: 0,
  class: "as-ios-charts-error",
  role: "alert"
};
const _hoisted_193 = { class: "as-ios-card as-ios-charts-card" };
const _hoisted_194 = { class: "as-ios-row as-ios-switch" };
const _hoisted_195 = { class: "as-ios-toggle" };
const _hoisted_196 = {
  key: 0,
  class: "as-ios-hint as-ios-flow-hint"
};
const _hoisted_197 = {
  key: 1,
  class: "as-ios-grid as-ios-subfilter as-ios-charts-grid"
};
const _hoisted_198 = { class: "as-ios-fld" };
const _hoisted_199 = { class: "as-ios-row" };
const _hoisted_200 = ["aria-invalid"];
const _hoisted_201 = {
  key: 0,
  class: "as-ios-charts-error",
  role: "alert"
};
const _hoisted_202 = { class: "as-ios-fld" };
const _hoisted_203 = { class: "as-ios-row" };
const _hoisted_204 = ["aria-invalid"];
const _hoisted_205 = {
  key: 0,
  class: "as-ios-charts-error",
  role: "alert"
};
const _hoisted_206 = { class: "as-ios-fld" };
const _hoisted_207 = { class: "as-ios-row" };
const _hoisted_208 = ["aria-invalid"];
const _hoisted_209 = ["value"];
const _hoisted_210 = {
  key: 0,
  class: "as-ios-charts-error",
  role: "alert"
};
const _hoisted_211 = ["disabled"];
const _hoisted_212 = { class: "as-ios-pane" };
const _hoisted_213 = {
  key: 0,
  class: "as-ios-toolbar"
};
const _hoisted_214 = ["disabled"];
const _hoisted_215 = ["disabled"];
const _hoisted_216 = {
  key: 1,
  class: "as-ios-output",
  role: "status"
};
const _hoisted_217 = {
  key: 2,
  class: "as-ios-output",
  role: "status"
};
const _hoisted_218 = { key: 0 };
const _hoisted_219 = { key: 1 };
const _hoisted_220 = {
  key: 2,
  class: "as-ios-muted as-ios-err"
};
const _hoisted_221 = { class: "as-ios-stats" };
const _hoisted_222 = { class: "as-ios-stat-l" };
const _hoisted_223 = { class: "as-ios-toolbar" };
const _hoisted_224 = { class: "as-ios-muted" };
const _hoisted_225 = ["value"];
const _hoisted_226 = ["onClick"];
const _hoisted_227 = { class: "as-ios-pane" };
const _hoisted_228 = ["onClick"];

const {ref,reactive,onBeforeUnmount,onMounted,computed,nextTick,watch} = await importShared('vue');


const _sfc_main = {
  __name: 'Config',
  props: {
  pluginId: { type: String, required: true },
  host: { type: Object, required: true },
  workspace: { type: Boolean, default: false },
},
  setup(__props) {

// 自动订阅助手 · 配置/管理界面（模块联邦暴露为 ./Config）。
// 平台注入 props { pluginId, host }；host: getConfig/saveConfig/callApi/toast/token。
// 三个页签：配置（左侧分组 + 右侧明细，宽屏 master-detail）/ 历史 / 订阅。
const props = __props;
const { LoadingState, ErrorState, EmptyState, DataTable, confirm } = useHostUi(props.host);
let alive = true;
onBeforeUnmount(() => { alive = false; });
const CronInput = computed(() => props.host.ui.CronInput);
const historyPage = ref(1), subsPage = ref(1), historyError = ref('');
const historyColumns = [{ key: 'title', label: '标题' }, { key: 'type', label: '类型' }, { key: 'status', label: '状态' }, { key: 'source', label: '来源' }, { key: 'time', label: '时间' }, { key: 'actions', label: '操作' }];
const subscriptionColumns = [{ key: 'title', label: '标题' }, { key: 'media_type', label: '类型' }, { key: 'year', label: '年份' }, { key: 'rating', label: '评分' }, { key: 'progress', label: '进度' }, { key: 'status', label: '状态' }, { key: 'actions', label: '操作' }];

// ── 静态选项（与后端取值一一对应）──
const DOUBAN_RANKS = [
  { v: 'movie-hot-gaia', l: '热门电影' }, { v: 'tv-hot', l: '热门电视剧' },
  { v: 'movie-real-time', l: '实时热门电影' }, { v: 'show-domestic', l: '热门综艺' },
  { v: 'movie-weekly', l: '一周口碑电影榜' }, { v: 'movie-ustop', l: '电影北美票房榜' },
  { v: 'movie-top250', l: '电影TOP250' },
];
const MEDIA_TYPES = [{ v: 'all', l: '全部' }, { v: 'movie', l: '仅电影' }, { v: 'tv', l: '仅剧集' }];
const MIKAN_SEASONS = [
  { v: '当前', l: '当前季度(自动)' }, { v: '冬', l: '冬季' }, { v: '春', l: '春季' },
  { v: '夏', l: '夏季' }, { v: '秋', l: '秋季' },
];
const NF_DATASETS = [{ v: 'all-weeks-global', l: '最新周榜' }, { v: 'most-popular', l: '史上最热(不分周)' }];
const NF_CATS = [
  { v: 'Films (English)', l: '英语电影' }, { v: 'Films (Non-English)', l: '非英语电影' },
  { v: 'TV (English)', l: '英语剧集' }, { v: 'TV (Non-English)', l: '非英语剧集' },
];
const NF_COUNTRY_TYPES = [{ v: 'Films', l: '电影' }, { v: 'TV', l: '剧集' }];
const MY_PLATFORMS = [
  { v: 'all', l: '全网' }, { v: 'tx', l: '腾讯视频' }, { v: 'iqiyi', l: '爱奇艺' },
  { v: 'youku', l: '优酷' }, { v: 'mgtv', l: '芒果TV' }, { v: 'letv', l: '乐视' },
  { v: 'pptv', l: 'PPTV' }, { v: 'sohu', l: '搜狐' },
];
const MY_TYPES = [
  { v: 'series', l: '电视剧+网络剧' }, { v: 'tv', l: '电视剧' },
  { v: 'web', l: '网络剧' }, { v: 'variety', l: '综艺' },
];
const STATUS_LABELS = {
  subscribed: '新增订阅', exists: '已订阅', in_library: '库中已有',
  unrecognized: '未识别', filtered: '已过滤', already_handled: '已处理', duplicate: '重复已合并', error: '失败',
};
const STATUS_COLORS = {
  subscribed: '#6ee7a8', exists: '#6ea8fe', in_library: '#b9c0cc',
  unrecognized: '#e0b34d', filtered: '#7a8291', already_handled: '#7a8291', duplicate: '#7a8291', error: '#ff6b6b',
};
// 历史顶部统计卡顺序。
const STAT_CARDS = ['subscribed', 'in_library', 'exists', 'filtered', 'unrecognized', 'error'];

// 配置分组（左侧导航）。en=对应启用开关键（有则显示启用小圆点）。
const GROUPS = [
  { key: 'global', label: '全局设置' },
  { key: 'missing', label: '本地缺集', en: 'auto_subscribe_missing' },
  { key: 'moviepilot', label: 'MoviePilot 接口', en: 'mp_api_enabled' },
  { key: 'ranks', label: '影视榜单' },
];
const LEGACY_SOURCES = [
  { id: 'douban', name: '豆瓣' }, { id: 'mikan', name: 'Mikan 新番' },
  { id: 'netflix', name: '奈飞' }, { id: 'maoyan', name: '猫眼' },
];

const DEFAULTS = {
  api_url: '', api_key: '', schedule: '0 8 * * *', notify: true, ai_assist_recognition: false,
  mp_api_enabled: false, mp_api_key: '', mp_whole_series: false,
  auto_fill_missing: false, auto_fill_missing_limit: 20,
  auto_subscribe_missing: false, auto_subscribe_missing_limit: 0,
  restore_cancelled_subscriptions: false,
  emby_server: '', emby_api_key: '', tmdb_key: '', missing_air_delay_days: 1,
  min_year: 0, min_vote: 0, min_popularity: 0, media_type: 'all',
  charts_enabled: false, charts_boards: ['guduo:剧集', 'tmdb:tv'], charts_limit: 20, charts_cache_hours: 6,
  charts_trakt_client_id: '', charts_filter_custom: false, charts_min_year: 0, charts_min_vote: 0, charts_media_type: 'all',
  douban_enabled: false, douban_ranks: ['movie-hot-gaia', 'tv-hot'],
  douban_rsshub: 'https://rsshub.app', douban_rss_custom: '',
  douban_filter_custom: false, douban_min_year: 0, douban_min_vote: 0, douban_media_type: 'all',
  mikan_enabled: false, mikan_season: '当前', mikan_year: 0, mikan_resolve_detail: true,
  mikan_filter_custom: false, mikan_min_year: 0, mikan_min_vote: 0,
  netflix_enabled: false, netflix_global: true, netflix_dataset: 'all-weeks-global',
  netflix_media_types: ['Films (English)', 'Films (Non-English)', 'TV (English)', 'TV (Non-English)'],
  netflix_countries: [], netflix_country_types: ['Films', 'TV'],
  netflix_limit: 10, netflix_rich: true,
  netflix_filter_custom: false, netflix_min_year: 0, netflix_min_vote: 0, netflix_media_type: 'all',
  maoyan_enabled: false, maoyan_movie_box: true, maoyan_web_platforms: [], maoyan_web_types: [],
  maoyan_num: 10, maoyan_filter_custom: false, maoyan_min_year: 0, maoyan_min_vote: 0, maoyan_media_type: 'all',
};

const workspacePaths = { history: '/', subs: '/subscriptions', settings: '/settings' };
const routeTab = () => Object.keys(workspacePaths).find(key => workspacePaths[key] === props.host.route?.path) || 'history';
const tab = ref(props.workspace ? routeTab() : 'settings');
const group = ref('global');
const rankSource = ref('douban');
const loading = ref(true);
const configReady = ref(false);
const saving = ref(false);
const running = ref(false);
const testing = ref(false);
const secretVisible = reactive({ api_key: false, emby_api_key: false, tmdb_key: false, mp_api_key: false, charts_trakt_client_id: false });
const secretLoading = reactive({ api_key: false, emby_api_key: false, tmdb_key: false, mp_api_key: false, charts_trakt_client_id: false });
const mpGenerating = ref(false);
const mpBasePath = ref(`/api/plugin/${encodeURIComponent(props.host.pluginId || props.pluginId)}/mp`);
const mpUsername = ref('forward');
const mpAddress = computed(() => `${globalThis.location?.origin || ''}${mpBasePath.value}`);
const libraryTesting = ref(false);
const libraryTestOutput = ref('');
const missingStats = ref({});
const cfg = reactive({ ...DEFAULTS, charts_boards: [...DEFAULTS.charts_boards] });
const countries = ref([]);
const chartsCatalog = ref([]);
const chartsLoading = ref(true);
const chartsLoadError = ref('');
const chartsErrors = ref({});
const chartsErrorSummary = ref(null);
const runOutput = ref('');

const history = ref([]);
const lastRun = ref('');
const histStats = ref({});
const historyLoading = ref(false);
const statusFilter = ref('all');
const subs = ref([]);
const subsLoading = ref(false);
const subsError = ref('');

const rankSources = computed(() => [
  ...LEGACY_SOURCES,
  ...chartsCatalog.value.filter(source => !LEGACY_SOURCES.some(legacy => legacy.id === source.id)),
]);
const currentChartSource = computed(() => chartsCatalog.value.find(source => source.id === rankSource.value));
function sourceEnabled(id) {
  const chart = chartsCatalog.value.find(source => source.id === id);
  return !!cfg[`${id}_enabled`] || !!(cfg.charts_enabled && chart && selectedInSource(chart))
}
const enabledCount = computed(() => rankSources.value.filter(source => sourceEnabled(source.id)).length);
const selectedCharts = computed(() => Array.isArray(cfg.charts_boards) ? cfg.charts_boards : []);
const knownCharts = computed(() => new Set(chartsCatalog.value.flatMap(source => source.boards.map(board => board.id))));
const unknownCharts = computed(() => selectedCharts.value.filter(id => !knownCharts.value.has(id)));
const usesTmdbCharts = computed(() => selectedCharts.value.some(id => String(id).startsWith('tmdb:')));
const usesAnimationCharts = computed(() => selectedCharts.value.some(id =>
  ['bangumi', 'bili', 'mal', 'anilist'].includes(String(id).split(':')[0]) || ['guduo:动漫', 'douban:tv_animation'].includes(id)
));
const needsChartsTmdb = computed(() => usesTmdbCharts.value || usesAnimationCharts.value);
const usesTraktCharts = computed(() => selectedCharts.value.some(id => String(id).startsWith('trakt:')));

onMounted(async () => {
  try {
    const saved = await props.host.getConfig();
    Object.assign(cfg, DEFAULTS, saved || {});
    cfg.charts_boards = Array.isArray(saved?.charts_boards) ? [...saved.charts_boards] : [...DEFAULTS.charts_boards];
    configReady.value = true;
  } catch (e) {
    props.host.toast.error('读取配置失败：' + (e.message || e));
  } finally {
    loading.value = false;
  }
  await loadMeta();
  if (props.workspace) switchTab(routeTab(), false);
});

async function loadMeta() {
  if (!chartsLoading.value) chartsLoading.value = true;
  chartsLoadError.value = '';
  try {
    const meta = await props.host.callApi('/meta');
    countries.value = meta.countries || [];
    mpBasePath.value = meta.mp_base_path || mpBasePath.value;
    mpUsername.value = meta.mp_username || mpUsername.value;
    const catalog = meta.charts_catalog;
    if (!Array.isArray(catalog) || !catalog.length || catalog.some(source =>
      !source || typeof source.id !== 'string' || typeof source.name !== 'string' || !Array.isArray(source.boards) || !source.boards.length ||
      source.boards.some(board => !board || typeof board.id !== 'string' || typeof board.name !== 'string')
    )) throw new Error('未收到有效的榜单目录，请确认插件已更新')
    chartsCatalog.value = catalog;
  } catch (e) {
    chartsLoadError.value = '榜单目录读取失败：' + (e.message || e);
  } finally { chartsLoading.value = false; }
}

function selectedInSource(source) {
  return source.boards.filter(board => selectedCharts.value.includes(board.id)).length
}

function toggleChart(id) {
  if (!Array.isArray(cfg.charts_boards)) cfg.charts_boards = [];
  toggle(cfg.charts_boards, id);
  chartsErrors.value = {};
}

function validateCharts() {
  const errors = {};
  if (cfg.charts_enabled) {
    if (chartsLoading.value || chartsLoadError.value || !chartsCatalog.value.length) errors.catalog = '请先成功读取榜单目录，再启用并保存。';
    else if (unknownCharts.value.length) errors.boards = '有已失效的榜单，请移除后重新选择。';
    if (!selectedCharts.value.length) errors.boards = '请至少选择一个榜单。';
    if (needsChartsTmdb.value && !String(cfg.tmdb_key || '').trim()) errors.tmdb = '所选 TMDB 或动画榜单需要 TMDB 密钥，请填写后保存。';
    if (usesTraktCharts.value && !String(cfg.charts_trakt_client_id || '').trim()) errors.trakt = '选择 Trakt 榜单时，请填写 Trakt Client ID。';
  }
  if (!Number.isInteger(cfg.charts_limit) || cfg.charts_limit < 1 || cfg.charts_limit > 100) errors.limit = '每榜条数请填写 1～100 的整数。';
  if (!Number.isInteger(cfg.charts_cache_hours) || cfg.charts_cache_hours < 1 || cfg.charts_cache_hours > 24) errors.cache = '缓存时间请填写 1～24 的整数。';
  if (cfg.charts_filter_custom) {
    if (!Number.isInteger(cfg.charts_min_year) || cfg.charts_min_year < 0 || cfg.charts_min_year > 9999) errors.year = '最低年份请填写 0～9999 的整数，0 表示不限。';
    if (!Number.isFinite(cfg.charts_min_vote) || cfg.charts_min_vote < 0 || cfg.charts_min_vote > 10) errors.vote = '最低评分请填写 0～10 的数字，0 表示不限。';
    if (!MEDIA_TYPES.some(option => option.v === cfg.charts_media_type)) errors.media = '请选择有效的媒体类型。';
  }
  chartsErrors.value = errors;
  return !Object.keys(errors).length
}

function toggle(arr, val) {
  const i = arr.indexOf(val);
  if (i >= 0) arr.splice(i, 1);
  else arr.push(val);
}

async function save() {
  if (!configReady.value || saving.value) {
    if (!configReady.value) props.host.toast.error('配置未成功读取，请重新打开配置页后再保存');
    return
  }
  saving.value = true;
  try {
    if (!validateCharts()) {
      tab.value = 'settings';
      group.value = 'ranks';
      await nextTick();
      chartsErrorSummary.value?.focus();
      throw new Error('影视榜单设置有误，请按页面提示修改')
    }
    if (cfg.auto_subscribe_missing && (!String(cfg.emby_server || '').trim() || !String(cfg.emby_api_key || '').trim() || !String(cfg.tmdb_key || '').trim())) {
      throw new Error('请在「本地缺集」填写 Emby 地址、Emby API Key 和 TMDB 密钥')
    }
    if (!Number.isInteger(cfg.missing_air_delay_days) || cfg.missing_air_delay_days < 0 || cfg.missing_air_delay_days > 30) {
      throw new Error('播出缓冲天数请填写 0～30 的整数')
    }
    if (cfg.mp_api_enabled && cfg.mp_api_key !== '********' && !/^[A-Za-z0-9._~-]{32,256}$/.test(cfg.mp_api_key)) {
      throw new Error('请在「MoviePilot 接口」生成专用密码，再保存配置')
    }
    await props.host.saveConfig({ ...cfg });
    props.host.toast.success('配置已保存');
  } catch (e) {
    props.host.toast.error('保存失败：' + (e.message || e));
  } finally {
    saving.value = false;
  }
}

async function toggleSecret(key) {
  if (secretLoading[key]) return
  if (secretVisible[key]) { secretVisible[key] = false; return }
  secretLoading[key] = true;
  try {
    if (cfg[key] === '********') cfg[key] = await props.host.revealSecret(key);
    secretVisible[key] = true;
  } catch (e) {
    props.host.toast.error('读取密钥失败：' + (e.message || e));
  } finally { secretLoading[key] = false; }
}

async function generateMpKey() {
  if (mpGenerating.value || !configReady.value) return
  mpGenerating.value = true;
  try {
    const result = await props.host.callApi('/mp/key', { method: 'POST', body: {} });
    if (!/^[A-Za-z0-9._~-]{32,256}$/.test(result.key || '')) throw new Error('返回的密码格式无效')
    cfg.mp_api_key = result.key;
    secretVisible.mp_api_key = false;
    props.host.toast.success('专用密码已生成，请保存配置；更换后需在 Forward 更新密码并重新登录');
  } catch (e) {
    props.host.toast.error('生成密码失败：' + (e.message || e));
  } finally { mpGenerating.value = false; }
}

async function testLibrary() {
  libraryTesting.value = true;
  libraryTestOutput.value = '正在检查已保存的 Emby 和 TMDB 连接…';
  try {
    const r = await props.host.callApi('/test-library');
    libraryTestOutput.value = r.message || (r.ok ? `连接正常，可读取 ${r.series_count || 0} 部 Emby 剧集` : '连接检查失败');
    if (!r.ok) props.host.toast.error(libraryTestOutput.value);
  } catch (e) {
    libraryTestOutput.value = '连接检查失败：' + (e.message || e);
    props.host.toast.error(libraryTestOutput.value);
  } finally { libraryTesting.value = false; }
}

async function testConn() {
  testing.value = true;
  try {
    const r = await props.host.callApi('/test');
    if (r.ok) props.host.toast.success('连接正常 ✅ ' + JSON.stringify(r.quota || {}));
    else props.host.toast.error('连接失败：' + (r.message || '未知'));
  } catch (e) {
    props.host.toast.error('连接失败：' + (e.message || e));
  } finally {
    testing.value = false;
  }
}

async function runNow() {
  running.value = true;
  runOutput.value = '运行中…';
  try {
    const r = await props.host.callApi('/run', { method: 'POST', body: {} });
    runOutput.value = r.summary || r.message || '完成';
    if (r.ok === false) props.host.toast.error('运行失败，详见下方');
    else props.host.toast.success(r.started ? '已在后台开始运行' : '已运行一轮');
  } catch (e) {
    runOutput.value = '运行失败：' + (e.message || e);
    props.host.toast.error('运行失败：' + (e.message || e));
  } finally {
    running.value = false;
  }
}

// ── 历史 ──
async function loadHistory() {
  historyLoading.value = true;
  historyError.value = '';
  try {
    const r = await props.host.callApi('/history');
    history.value = r.items || [];
    lastRun.value = r.last_run || '';
    histStats.value = r.stats || {};
    missingStats.value = r.missing || {};
  } catch (e) {
    historyError.value = '读取历史失败：' + (e.message || e);
    props.host.toast.error(historyError.value);
  } finally {
    historyLoading.value = false;
  }
}
const filteredHistory = computed(() =>
  statusFilter.value === 'all' ? history.value : history.value.filter(h => h.status === statusFilter.value)
);
watch(statusFilter, () => { historyPage.value = 1; });
function typeOfKey(key) { return String(key || '').startsWith('tv:') ? '剧集' : '电影' }
async function delHistory(key) {
  try {
    const r = await props.host.callApi('/history/delete', { method: 'POST', body: { key } });
    if (r.ok === false) throw new Error(r.message || '历史记录未删除')
    history.value = history.value.filter(h => h.key !== key);
  } catch (e) { props.host.toast.error('删除失败：' + (e.message || e)); }
}
async function clearHistory() {
  if (!await confirm({ title: '清空处理历史', message: '确定清空全部处理历史？不影响已在 NextFind 的订阅。', confirmText: '清空历史', danger: true })) return
  if (!alive) return
  try {
    const r = await props.host.callApi('/history/delete', { method: 'POST', body: { clear: true } });
    if (r.ok === false) throw new Error(r.message || '历史记录未清空')
    history.value = [];
    props.host.toast.success('已清空历史');
  } catch (e) { props.host.toast.error('清空失败：' + (e.message || e)); }
}

// ── 订阅 ──
async function loadSubs() {
  subsLoading.value = true;
  subsError.value = '';
  try {
    const r = await props.host.callApi('/subscriptions');
    subs.value = r.items || [];
    if (r.error) subsError.value = r.error;
  } catch (e) {
    subsError.value = e.message || String(e);
  } finally {
    subsLoading.value = false;
  }
}
async function removeSub(s) {
  if (!await confirm({ title: '取消订阅', message: `取消订阅《${s.title}》？`, confirmText: '取消订阅', danger: true })) return
  if (!alive) return
  try {
    const r = await props.host.callApi('/subscriptions/remove', {
      method: 'POST', body: { tmdb_id: s.tmdb_id, media_type: s.media_type },
    });
    if (r.ok) {
      subs.value = subs.value.filter(x => !(x.tmdb_id === s.tmdb_id && x.media_type === s.media_type));
      props.host.toast.success('已取消订阅');
    } else props.host.toast.error('取消失败：' + (r.message || ''));
  } catch (e) { props.host.toast.error('取消失败：' + (e.message || e)); }
}

function switchTab(t, navigate = true) {
  tab.value = t;
  if (t === 'history' && !history.value.length) loadHistory();
  if (t === 'subs' && !subs.value.length) loadSubs();
  if (props.workspace && navigate && props.host.route?.path !== workspacePaths[t]) {
    props.host.navigate(workspacePaths[t]).catch(error => props.host.toast.error('页面切换失败：' + error.message));
  }
}
watch(() => props.host.route?.path, () => { if (props.workspace) switchTab(routeTab(), false); });

return (_ctx, _cache) => {
  return (_openBlock(), _createBlock(IosSettings, null, {
    default: _withCtx(() => [
      _createElementVNode("div", _hoisted_1, [
        (__props.workspace)
          ? (_openBlock(), _createElementBlock("header", _hoisted_2, [...(_cache[73] || (_cache[73] = [
              _createElementVNode("h1", null, "订阅工作台", -1),
              _createElementVNode("p", null, "先查看运行结果，再管理订阅；连接与自动计划在“订阅配置”中。", -1)
            ]))]))
          : _createCommentVNode("", true),
        (loading.value)
          ? (_openBlock(), _createBlock(_unref(LoadingState), {
              key: 1,
              label: "正在读取 NextFind 助手配置…"
            }))
          : (_openBlock(), _createElementBlock(_Fragment, { key: 2 }, [
              (!configReady.value)
                ? (_openBlock(), _createBlock(_unref(ErrorState), {
                    key: 0,
                    title: "配置读取失败",
                    message: "已禁止保存以保护已有配置，请重新打开配置页重试。",
                    retryable: false
                  }))
                : _createCommentVNode("", true),
              _createElementVNode("div", {
                class: "as-ios-tabs",
                style: _normalizeStyle({ '--as-ios-tab-index': tab.value === 'settings' ? 0 : tab.value === 'history' ? 1 : 2 }),
                "aria-label": "NextFind 助手页面"
              }, [
                _createElementVNode("button", {
                  type: "button",
                  class: _normalizeClass(['as-ios-tab', { on: tab.value === 'settings' }]),
                  onClick: _cache[0] || (_cache[0] = $event => (switchTab('settings')))
                }, "订阅配置", 2),
                _createElementVNode("button", {
                  type: "button",
                  class: _normalizeClass(['as-ios-tab', { on: tab.value === 'history' }]),
                  onClick: _cache[1] || (_cache[1] = $event => (switchTab('history')))
                }, "订阅历史", 2),
                _createElementVNode("button", {
                  type: "button",
                  class: _normalizeClass(['as-ios-tab', { on: tab.value === 'subs' }]),
                  onClick: _cache[2] || (_cache[2] = $event => (switchTab('subs')))
                }, "订阅管理", 2)
              ], 4),
              _withDirectives(_createElementVNode("div", _hoisted_3, [
                _createElementVNode("aside", _hoisted_4, [
                  _cache[74] || (_cache[74] = _createElementVNode("div", { class: "as-ios-side-title" }, "设置分组", -1)),
                  (_openBlock(), _createElementBlock(_Fragment, null, _renderList(GROUPS, (g) => {
                    return _createElementVNode("button", {
                      type: "button",
                      key: g.key,
                      class: _normalizeClass(['as-ios-side-item', { on: group.value === g.key }]),
                      onClick: $event => (group.value = g.key)
                    }, [
                      _createElementVNode("span", null, _toDisplayString(g.label), 1),
                      ((g.key === 'ranks' && enabledCount.value > 0) || (g.en && cfg[g.en]))
                        ? (_openBlock(), _createElementBlock("span", _hoisted_6))
                        : _createCommentVNode("", true)
                    ], 10, _hoisted_5)
                  }), 64)),
                  _createElementVNode("div", _hoisted_7, "启用来源 " + _toDisplayString(enabledCount.value) + " / " + _toDisplayString(rankSources.value.length), 1)
                ]),
                _createElementVNode("div", _hoisted_8, [
                  (group.value === 'global')
                    ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                        _cache[100] || (_cache[100] = _createElementVNode("h3", { class: "as-ios-det-title" }, "全局设置", -1)),
                        _createElementVNode("section", _hoisted_9, [
                          _cache[78] || (_cache[78] = _createElementVNode("div", { class: "as-ios-card-h" }, "NextFind 连接", -1)),
                          _createElementVNode("div", _hoisted_10, [
                            _createElementVNode("label", _hoisted_11, [
                              _cache[75] || (_cache[75] = _createElementVNode("span", null, "地址", -1)),
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((cfg.api_url) = $event)),
                                class: "as-ios-inp",
                                placeholder: "https://你的域名/api/openapi"
                              }, null, 512), [
                                [_vModelText, cfg.api_url]
                              ])
                            ]),
                            _createElementVNode("label", _hoisted_12, [
                              _cache[77] || (_cache[77] = _createElementVNode("span", null, "密钥", -1)),
                              _createElementVNode("div", _hoisted_13, [
                                _withDirectives(_createElementVNode("input", {
                                  "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((cfg.api_key) = $event)),
                                  class: "as-ios-inp",
                                  type: secretVisible.api_key ? 'text' : 'password',
                                  placeholder: "X-API-Key"
                                }, null, 8, _hoisted_14), [
                                  [_vModelDynamic, cfg.api_key]
                                ]),
                                _createElementVNode("button", {
                                  type: "button",
                                  disabled: secretLoading.api_key,
                                  "aria-label": secretVisible.api_key ? '隐藏密钥' : '显示密钥',
                                  onClick: _cache[5] || (_cache[5] = $event => (toggleSecret('api_key')))
                                }, [...(_cache[76] || (_cache[76] = [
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
                                ]))], 8, _hoisted_15)
                              ])
                            ])
                          ]),
                          _createElementVNode("div", _hoisted_16, [
                            _createElementVNode("button", {
                              type: "button",
                              class: "as-ios-btn",
                              disabled: testing.value,
                              onClick: testConn
                            }, _toDisplayString(testing.value ? '测试中…' : '测试连接'), 9, _hoisted_17)
                          ])
                        ]),
                        _createElementVNode("section", _hoisted_18, [
                          _cache[89] || (_cache[89] = _createElementVNode("div", { class: "as-ios-card-h" }, "运行", -1)),
                          _createElementVNode("div", _hoisted_19, [
                            _createElementVNode("label", _hoisted_20, [
                              _cache[79] || (_cache[79] = _createElementVNode("span", null, "定时（Cron）", -1)),
                              (_openBlock(), _createBlock(_resolveDynamicComponent(CronInput.value), {
                                modelValue: cfg.schedule,
                                "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((cfg.schedule) = $event))
                              }, null, 8, ["modelValue"]))
                            ]),
                            _createElementVNode("label", _hoisted_21, [
                              _createElementVNode("span", _hoisted_22, [
                                _withDirectives(_createElementVNode("input", {
                                  "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((cfg.notify) = $event)),
                                  type: "checkbox",
                                  role: "switch"
                                }, null, 512), [
                                  [_vModelCheckbox, cfg.notify]
                                ]),
                                _cache[80] || (_cache[80] = _createElementVNode("span", {
                                  class: "as-ios-toggle-track",
                                  "aria-hidden": "true"
                                }, null, -1))
                              ]),
                              _cache[81] || (_cache[81] = _createElementVNode("span", null, "推送运行结果", -1))
                            ]),
                            _createElementVNode("label", _hoisted_23, [
                              _createElementVNode("span", _hoisted_24, [
                                _withDirectives(_createElementVNode("input", {
                                  "onUpdate:modelValue": _cache[8] || (_cache[8] = $event => ((cfg.ai_assist_recognition) = $event)),
                                  type: "checkbox",
                                  role: "switch"
                                }, null, 512), [
                                  [_vModelCheckbox, cfg.ai_assist_recognition]
                                ]),
                                _cache[82] || (_cache[82] = _createElementVNode("span", {
                                  class: "as-ios-toggle-track",
                                  "aria-hidden": "true"
                                }, null, -1))
                              ]),
                              _cache[83] || (_cache[83] = _createElementVNode("span", null, "平台 AI 辅助识别", -1))
                            ]),
                            _createElementVNode("label", _hoisted_25, [
                              _createElementVNode("span", _hoisted_26, [
                                _withDirectives(_createElementVNode("input", {
                                  "onUpdate:modelValue": _cache[9] || (_cache[9] = $event => ((cfg.auto_fill_missing) = $event)),
                                  type: "checkbox",
                                  role: "switch"
                                }, null, 512), [
                                  [_vModelCheckbox, cfg.auto_fill_missing]
                                ]),
                                _cache[84] || (_cache[84] = _createElementVNode("span", {
                                  class: "as-ios-toggle-track",
                                  "aria-hidden": "true"
                                }, null, -1))
                              ]),
                              _cache[85] || (_cache[85] = _createElementVNode("span", null, "自动补缺集", -1))
                            ]),
                            _createElementVNode("label", _hoisted_27, [
                              _createElementVNode("span", _hoisted_28, [
                                _withDirectives(_createElementVNode("input", {
                                  "onUpdate:modelValue": _cache[10] || (_cache[10] = $event => ((cfg.restore_cancelled_subscriptions) = $event)),
                                  type: "checkbox",
                                  role: "switch",
                                  "aria-describedby": "restore-cancelled-help"
                                }, null, 512), [
                                  [_vModelCheckbox, cfg.restore_cancelled_subscriptions]
                                ]),
                                _cache[86] || (_cache[86] = _createElementVNode("span", {
                                  class: "as-ios-toggle-track",
                                  "aria-hidden": "true"
                                }, null, -1))
                              ]),
                              _cache[87] || (_cache[87] = _createElementVNode("span", null, "已退订自动恢复", -1))
                            ]),
                            (cfg.auto_fill_missing)
                              ? (_openBlock(), _createElementBlock("div", _hoisted_29, [
                                  _createVNode(_sfc_main$1, {
                                    host: __props.host,
                                    name: "auto_fill_missing_limit",
                                    spec: { type: 'number', label: '每轮补缺上限', min: 1, max: 100 },
                                    value: cfg.auto_fill_missing_limit,
                                    onUpdate: _cache[12] || (_cache[12] = $event => (cfg.auto_fill_missing_limit = $event))
                                  }, {
                                    default: _withCtx(() => [
                                      _createElementVNode("label", _hoisted_30, [
                                        _cache[88] || (_cache[88] = _createElementVNode("span", null, "每轮补缺上限", -1)),
                                        _withDirectives(_createElementVNode("input", {
                                          "onUpdate:modelValue": _cache[11] || (_cache[11] = $event => ((cfg.auto_fill_missing_limit) = $event)),
                                          class: "as-ios-inp",
                                          type: "number",
                                          min: "1",
                                          max: "100"
                                        }, null, 512), [
                                          [
                                            _vModelText,
                                            cfg.auto_fill_missing_limit,
                                            void 0,
                                            { number: true }
                                          ]
                                        ])
                                      ])
                                    ]),
                                    _: 1
                                  }, 8, ["host", "value"])
                                ]))
                              : _createCommentVNode("", true)
                          ]),
                          (cfg.ai_assist_recognition)
                            ? (_openBlock(), _createElementBlock("div", _hoisted_31, "仅在常规搜索无结果时调用平台 AI 清洗片名、判断电影/剧集及季号；识别结果仍须经 NextFind 核验，平台 AI 不可用时自动降级。"))
                            : _createCommentVNode("", true),
                          (cfg.auto_fill_missing)
                            ? (_openBlock(), _createElementBlock("div", _hoisted_32, "检查已有剧集订阅的入库进度，将明确缺集的项目加入补缺队列，每轮按补缺上限处理。不新增订阅，也无需启用榜单源。"))
                            : _createCommentVNode("", true),
                          _cache[90] || (_cache[90] = _createElementVNode("div", {
                            id: "restore-cancelled-help",
                            class: "as-ios-hint as-ios-flow-hint"
                          }, "默认关闭：NextFind 因无资源取消订阅后，不再自动订回。开启后才恢复本插件创建且确认未收齐的旧订阅；主动取消仍不恢复。", -1)),
                          _cache[91] || (_cache[91] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "本地缺集自动订阅请在左侧「本地缺集」设置。先保存配置，再测试连接或立即运行。", -1)),
                          _createElementVNode("div", _hoisted_33, [
                            _createElementVNode("button", {
                              type: "button",
                              class: "as-ios-btn as-ios-primary",
                              disabled: running.value,
                              onClick: runNow
                            }, _toDisplayString(running.value ? '运行中…' : '立即运行一次'), 9, _hoisted_34)
                          ]),
                          (runOutput.value)
                            ? (_openBlock(), _createElementBlock("pre", _hoisted_35, _toDisplayString(runOutput.value), 1))
                            : _createCommentVNode("", true)
                        ]),
                        _createElementVNode("section", _hoisted_36, [
                          _cache[99] || (_cache[99] = _createElementVNode("div", { class: "as-ios-card-h" }, "全局过滤（各来源默认；可在来源内单独覆盖）", -1)),
                          _createElementVNode("div", _hoisted_37, [
                            _createElementVNode("label", _hoisted_38, [
                              _cache[92] || (_cache[92] = _createElementVNode("span", null, "年份≥", -1)),
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[13] || (_cache[13] = $event => ((cfg.min_year) = $event)),
                                class: "as-ios-inp",
                                type: "number"
                              }, null, 512), [
                                [
                                  _vModelText,
                                  cfg.min_year,
                                  void 0,
                                  { number: true }
                                ]
                              ]),
                              _cache[93] || (_cache[93] = _createElementVNode("span", { class: "as-ios-hint" }, "0=不限", -1))
                            ]),
                            _createElementVNode("label", _hoisted_39, [
                              _cache[94] || (_cache[94] = _createElementVNode("span", null, "评分≥", -1)),
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[14] || (_cache[14] = $event => ((cfg.min_vote) = $event)),
                                class: "as-ios-inp",
                                type: "number",
                                min: "0",
                                max: "10",
                                step: "0.5"
                              }, null, 512), [
                                [
                                  _vModelText,
                                  cfg.min_vote,
                                  void 0,
                                  { number: true }
                                ]
                              ]),
                              _cache[95] || (_cache[95] = _createElementVNode("span", { class: "as-ios-hint" }, "0=不限", -1))
                            ]),
                            _createElementVNode("label", _hoisted_40, [
                              _cache[96] || (_cache[96] = _createElementVNode("span", null, "热度≥", -1)),
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[15] || (_cache[15] = $event => ((cfg.min_popularity) = $event)),
                                class: "as-ios-inp",
                                type: "number"
                              }, null, 512), [
                                [
                                  _vModelText,
                                  cfg.min_popularity,
                                  void 0,
                                  { number: true }
                                ]
                              ]),
                              _cache[97] || (_cache[97] = _createElementVNode("span", { class: "as-ios-hint" }, "0=不限", -1))
                            ]),
                            _createElementVNode("label", _hoisted_41, [
                              _cache[98] || (_cache[98] = _createElementVNode("span", null, "媒体类型", -1)),
                              _withDirectives(_createElementVNode("select", {
                                "onUpdate:modelValue": _cache[16] || (_cache[16] = $event => ((cfg.media_type) = $event)),
                                class: "as-ios-inp"
                              }, [
                                (_openBlock(), _createElementBlock(_Fragment, null, _renderList(MEDIA_TYPES, (o) => {
                                  return _createElementVNode("option", {
                                    key: o.v,
                                    value: o.v
                                  }, _toDisplayString(o.l), 9, _hoisted_42)
                                }), 64))
                              ], 512), [
                                [_vModelSelect, cfg.media_type]
                              ])
                            ])
                          ])
                        ])
                      ], 64))
                    : (group.value === 'missing')
                      ? (_openBlock(), _createElementBlock(_Fragment, { key: 1 }, [
                          _cache[116] || (_cache[116] = _createElementVNode("h3", { class: "as-ios-det-title" }, "本地缺集", -1)),
                          _createElementVNode("section", _hoisted_43, [
                            _createElementVNode("label", _hoisted_44, [
                              _createElementVNode("span", _hoisted_45, [
                                _withDirectives(_createElementVNode("input", {
                                  "onUpdate:modelValue": _cache[17] || (_cache[17] = $event => ((cfg.auto_subscribe_missing) = $event)),
                                  type: "checkbox",
                                  role: "switch"
                                }, null, 512), [
                                  [_vModelCheckbox, cfg.auto_subscribe_missing]
                                ]),
                                _cache[101] || (_cache[101] = _createElementVNode("span", {
                                  class: "as-ios-toggle-track",
                                  "aria-hidden": "true"
                                }, null, -1))
                              ]),
                              _cache[102] || (_cache[102] = _createElementVNode("span", null, "本地缺集自动订阅", -1))
                            ]),
                            _cache[103] || (_cache[103] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "从 Emby 读取本地剧集，按季号和集号对比 TMDB 已播集。一次订阅全部未订阅的缺集剧集；不再使用 NextFind 本地缺集接口，也不调用 AI。", -1)),
                            _cache[104] || (_cache[104] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "已有订阅不会重复新增，已退订作品默认不订回。恢复旧订阅可在「全局设置」开启「已退订自动恢复」；搜索现有订阅的缺集请开启「自动补缺集」。", -1))
                          ]),
                          _createElementVNode("section", _hoisted_46, [
                            _cache[111] || (_cache[111] = _createElementVNode("div", { class: "as-ios-card-h" }, "Emby 与 TMDB 连接", -1)),
                            _createElementVNode("label", _hoisted_47, [
                              _cache[105] || (_cache[105] = _createElementVNode("span", { class: "as-ios-lbl" }, "Emby 服务地址", -1)),
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[18] || (_cache[18] = $event => ((cfg.emby_server) = $event)),
                                class: "as-ios-inp",
                                placeholder: "https://你的Emby域名"
                              }, null, 512), [
                                [_vModelText, cfg.emby_server]
                              ])
                            ]),
                            _cache[112] || (_cache[112] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "填写平台所在服务器能访问的 Emby 地址，支持反代域名和带 /emby 的地址。API Key 需能读取完整剧集库。", -1)),
                            _createElementVNode("label", _hoisted_48, [
                              _cache[107] || (_cache[107] = _createElementVNode("span", { class: "as-ios-lbl" }, "Emby API Key", -1)),
                              _createElementVNode("div", _hoisted_49, [
                                _withDirectives(_createElementVNode("input", {
                                  "onUpdate:modelValue": _cache[19] || (_cache[19] = $event => ((cfg.emby_api_key) = $event)),
                                  class: "as-ios-inp",
                                  type: secretVisible.emby_api_key ? 'text' : 'password',
                                  autocomplete: "off",
                                  placeholder: "在 Emby 控制台 → 高级 → API 密钥中创建"
                                }, null, 8, _hoisted_50), [
                                  [_vModelDynamic, cfg.emby_api_key]
                                ]),
                                _createElementVNode("button", {
                                  type: "button",
                                  disabled: secretLoading.emby_api_key,
                                  "aria-label": secretVisible.emby_api_key ? '隐藏 Emby API Key' : '显示 Emby API Key',
                                  onClick: _cache[20] || (_cache[20] = $event => (toggleSecret('emby_api_key')))
                                }, [...(_cache[106] || (_cache[106] = [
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
                                ]))], 8, _hoisted_51)
                              ])
                            ]),
                            _createElementVNode("label", _hoisted_52, [
                              _cache[109] || (_cache[109] = _createElementVNode("span", { class: "as-ios-lbl" }, "TMDB 密钥", -1)),
                              _createElementVNode("div", _hoisted_53, [
                                _withDirectives(_createElementVNode("input", {
                                  "onUpdate:modelValue": _cache[21] || (_cache[21] = $event => ((cfg.tmdb_key) = $event)),
                                  class: "as-ios-inp",
                                  type: secretVisible.tmdb_key ? 'text' : 'password',
                                  autocomplete: "off",
                                  placeholder: "TMDB API Key 或 API Read Access Token"
                                }, null, 8, _hoisted_54), [
                                  [_vModelDynamic, cfg.tmdb_key]
                                ]),
                                _createElementVNode("button", {
                                  type: "button",
                                  disabled: secretLoading.tmdb_key,
                                  "aria-label": secretVisible.tmdb_key ? '隐藏 TMDB 密钥' : '显示 TMDB 密钥',
                                  onClick: _cache[22] || (_cache[22] = $event => (toggleSecret('tmdb_key')))
                                }, [...(_cache[108] || (_cache[108] = [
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
                                ]))], 8, _hoisted_55)
                              ])
                            ]),
                            _cache[113] || (_cache[113] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "这些配置仅用于 NextFind 助手，不读取其他插件。仅检查 Emby 已有且带 TMDB ID 的剧集；电影、特别篇和季集号不明的条目不参与。", -1)),
                            _createElementVNode("label", _hoisted_56, [
                              _cache[110] || (_cache[110] = _createElementVNode("span", null, "播出缓冲天数", -1)),
                              _withDirectives(_createElementVNode("input", {
                                "onUpdate:modelValue": _cache[23] || (_cache[23] = $event => ((cfg.missing_air_delay_days) = $event)),
                                class: "as-ios-inp as-ios-sm",
                                type: "number",
                                min: "0",
                                max: "30"
                              }, null, 512), [
                                [
                                  _vModelText,
                                  cfg.missing_air_delay_days,
                                  void 0,
                                  { number: true }
                                ]
                              ])
                            ]),
                            _cache[114] || (_cache[114] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "默认 1 天：按北京时间只核对截至昨天已播出的集，避免当天未放送就判缺集。填 0 包含今天；未来集或没有明确播出日期的集不计入。", -1)),
                            _cache[115] || (_cache[115] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "先保存，再测试连接。测试只读取 Emby 和 TMDB，不新增订阅、不补缺，也不修改 Emby。", -1)),
                            _createElementVNode("div", _hoisted_57, [
                              _createElementVNode("button", {
                                type: "button",
                                class: "as-ios-btn",
                                disabled: libraryTesting.value,
                                onClick: testLibrary
                              }, _toDisplayString(libraryTesting.value ? '检查中…' : '测试 Emby / TMDB 连接'), 9, _hoisted_58)
                            ]),
                            (libraryTestOutput.value)
                              ? (_openBlock(), _createElementBlock("pre", _hoisted_59, _toDisplayString(libraryTestOutput.value), 1))
                              : _createCommentVNode("", true)
                          ])
                        ], 64))
                      : (group.value === 'moviepilot')
                        ? (_openBlock(), _createElementBlock(_Fragment, { key: 2 }, [
                            _cache[133] || (_cache[133] = _createElementVNode("h3", { class: "as-ios-det-title" }, "MoviePilot 订阅接口", -1)),
                            _createElementVNode("section", _hoisted_60, [
                              _createElementVNode("label", _hoisted_61, [
                                _createElementVNode("span", _hoisted_62, [
                                  _withDirectives(_createElementVNode("input", {
                                    "onUpdate:modelValue": _cache[24] || (_cache[24] = $event => ((cfg.mp_api_enabled) = $event)),
                                    type: "checkbox",
                                    role: "switch"
                                  }, null, 512), [
                                    [_vModelCheckbox, cfg.mp_api_enabled]
                                  ]),
                                  _cache[117] || (_cache[117] = _createElementVNode("span", {
                                    class: "as-ios-toggle-track",
                                    "aria-hidden": "true"
                                  }, null, -1))
                                ]),
                                _cache[118] || (_cache[118] = _createElementVNode("span", null, "接收第三方订阅，转交 NextFind（默认关闭）", -1))
                              ]),
                              _cache[123] || (_cache[123] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "提供 MoviePilot v2 风格的登录、查询、新增和取消订阅接口。使用上方「全局设置」中已保存的 NextFind 连接；不需要安装 MoviePilot。取消订阅不会删除已入库文件。", -1)),
                              _cache[124] || (_cache[124] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "NextFind 按整部作品订阅，不按季限制。默认拒绝指定季的请求；如果接受追整部剧，请开启下方选项。画质、站点、下载目录等 MoviePilot 专属筛选不支持，不能把它当作完整 MoviePilot 服务。", -1)),
                              _createElementVNode("label", _hoisted_63, [
                                _createElementVNode("span", _hoisted_64, [
                                  _withDirectives(_createElementVNode("input", {
                                    "onUpdate:modelValue": _cache[25] || (_cache[25] = $event => ((cfg.mp_whole_series) = $event)),
                                    type: "checkbox",
                                    role: "switch"
                                  }, null, 512), [
                                    [_vModelCheckbox, cfg.mp_whole_series]
                                  ]),
                                  _cache[119] || (_cache[119] = _createElementVNode("span", {
                                    class: "as-ios-toggle-track",
                                    "aria-hidden": "true"
                                  }, null, -1))
                                ]),
                                _cache[120] || (_cache[120] = _createElementVNode("span", null, "允许指定季的请求按整部剧订阅或取消（默认关闭）", -1))
                              ]),
                              _cache[125] || (_cache[125] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "开启后，Forward 订阅或移除某一季，会对应订阅或取消 NextFind 的整部剧追更。关闭时拒绝单季操作，不会悄悄扩大范围；媒体文件不会删除。", -1)),
                              _createElementVNode("label", _hoisted_65, [
                                _cache[122] || (_cache[122] = _createElementVNode("span", { class: "as-ios-lbl" }, "接口专用密码 / API Key", -1)),
                                _createElementVNode("div", _hoisted_66, [
                                  _withDirectives(_createElementVNode("input", {
                                    "onUpdate:modelValue": _cache[26] || (_cache[26] = $event => ((cfg.mp_api_key) = $event)),
                                    class: "as-ios-inp",
                                    type: secretVisible.mp_api_key ? 'text' : 'password',
                                    autocomplete: "new-password",
                                    placeholder: "点击下方按钮生成；不是平台登录密码或 NextFind 密钥"
                                  }, null, 8, _hoisted_67), [
                                    [_vModelDynamic, cfg.mp_api_key]
                                  ]),
                                  _createElementVNode("button", {
                                    type: "button",
                                    disabled: secretLoading.mp_api_key,
                                    "aria-label": secretVisible.mp_api_key ? '隐藏接口专用密码' : '显示接口专用密码',
                                    onClick: _cache[27] || (_cache[27] = $event => (toggleSecret('mp_api_key')))
                                  }, [...(_cache[121] || (_cache[121] = [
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
                                  ]))], 8, _hoisted_68)
                                ])
                              ]),
                              _createElementVNode("div", _hoisted_69, [
                                _createElementVNode("button", {
                                  type: "button",
                                  class: "as-ios-btn",
                                  disabled: mpGenerating.value || !configReady.value,
                                  onClick: generateMpKey
                                }, _toDisplayString(mpGenerating.value ? '生成中…' : (cfg.mp_api_key ? '生成新的专用密码' : '生成专用密码')), 9, _hoisted_70)
                              ]),
                              _cache[126] || (_cache[126] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "先生成密码，再启用并保存。密码默认隐藏，点眼睛查看和复制。更换后旧登录凭据立即失效，Forward 需要更新密码并重新登录。", -1))
                            ]),
                            _createElementVNode("section", _hoisted_71, [
                              _cache[129] || (_cache[129] = _createElementVNode("div", { class: "as-ios-card-h" }, "Forward 怎么填写", -1)),
                              _createElementVNode("label", _hoisted_72, [
                                _cache[127] || (_cache[127] = _createElementVNode("span", { class: "as-ios-lbl" }, "MoviePilot 服务器地址", -1)),
                                _createElementVNode("input", {
                                  class: "as-ios-inp",
                                  value: mpAddress.value,
                                  readonly: "",
                                  "aria-label": "Forward MoviePilot 服务器地址"
                                }, null, 8, _hoisted_73)
                              ]),
                              _cache[130] || (_cache[130] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "在 Forward「设置 → 服务 → 服务器订阅」填写这个完整地址，不再追加 /api/v1。请从你服务器的域名打开平台，再复制地址；手机须能访问该地址，外网请使用 HTTPS。", -1)),
                              _createElementVNode("label", _hoisted_74, [
                                _cache[128] || (_cache[128] = _createElementVNode("span", null, "用户名", -1)),
                                _createElementVNode("input", {
                                  class: "as-ios-inp",
                                  value: mpUsername.value,
                                  readonly: "",
                                  "aria-label": "Forward 用户名"
                                }, null, 8, _hoisted_75)
                              ]),
                              _cache[131] || (_cache[131] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "开启「是否需要登录」，用户名填上面的值，密码填本页的接口专用密码。需要同步取消追更时，可开启 Forward 的「同步移除订阅」；只取消 NextFind 订阅，不删除媒体文件。", -1)),
                              _cache[132] || (_cache[132] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "Forward 带季号的订阅和移除请求，需要上方允许按整部剧处理。取消后会核对 NextFind 列表，确认已移除才返回成功。同一 TMDB 编号同时对应电影和剧集时会拒绝操作，避免误取消。", -1))
                            ])
                          ], 64))
                        : (group.value === 'ranks')
                          ? (_openBlock(), _createElementBlock(_Fragment, { key: 3 }, [
                              _cache[207] || (_cache[207] = _createElementVNode("h3", { class: "as-ios-det-title" }, "影视榜单", -1)),
                              _cache[208] || (_cache[208] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "在这里选择来源和分类。同一作品按 TMDB 编号与媒体类型跨榜合并，电影和剧集不会混在一起；原有选择、过滤和开关保持不变。", -1)),
                              (Object.keys(chartsErrors.value).length)
                                ? (_openBlock(), _createElementBlock("div", {
                                    key: 0,
                                    ref_key: "chartsErrorSummary",
                                    ref: chartsErrorSummary,
                                    class: "as-ios-charts-error",
                                    role: "alert",
                                    tabindex: "-1"
                                  }, "未保存：请检查下方榜单选择与通用设置。", 512))
                                : _createCommentVNode("", true),
                              _createElementVNode("label", _hoisted_76, [
                                _cache[134] || (_cache[134] = _createElementVNode("span", null, "榜单来源", -1)),
                                _withDirectives(_createElementVNode("select", {
                                  "onUpdate:modelValue": _cache[28] || (_cache[28] = $event => ((rankSource).value = $event)),
                                  class: "as-ios-inp",
                                  "aria-describedby": "rank-source-hint"
                                }, [
                                  (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(rankSources.value, (source) => {
                                    return (_openBlock(), _createElementBlock("option", {
                                      key: source.id,
                                      value: source.id
                                    }, _toDisplayString(source.name) + _toDisplayString(sourceEnabled(source.id) ? ' · 已启用' : ''), 9, _hoisted_77))
                                  }), 128))
                                ], 512), [
                                  [_vModelSelect, rankSource.value]
                                ])
                              ]),
                              _cache[209] || (_cache[209] = _createElementVNode("div", {
                                id: "rank-source-hint",
                                class: "as-ios-hint as-ios-flow-hint"
                              }, "每个来源只显示一个入口。豆瓣直采与 RSS 放在一起；选其他来源可查看各自的榜单。", -1)),
                              _createElementVNode("label", _hoisted_78, [
                                _createElementVNode("span", _hoisted_79, [
                                  _withDirectives(_createElementVNode("input", {
                                    "onUpdate:modelValue": _cache[29] || (_cache[29] = $event => ((cfg.charts_enabled) = $event)),
                                    type: "checkbox",
                                    role: "switch"
                                  }, null, 512), [
                                    [_vModelCheckbox, cfg.charts_enabled]
                                  ]),
                                  _cache[135] || (_cache[135] = _createElementVNode("span", {
                                    class: "as-ios-toggle-track",
                                    "aria-hidden": "true"
                                  }, null, -1))
                                ]),
                                _cache[136] || (_cache[136] = _createElementVNode("span", null, "启用直采榜单（原「内置影视榜单」）", -1))
                              ]),
                              _cache[210] || (_cache[210] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "默认关闭。开启后只处理勾选的直采分类；RSS、蜜柑、奈飞和猫眼仍使用各自开关。", -1)),
                              (chartsLoading.value)
                                ? (_openBlock(), _createElementBlock("div", _hoisted_80, "正在读取可选榜单…"))
                                : (chartsLoadError.value)
                                  ? (_openBlock(), _createElementBlock("div", _hoisted_81, [
                                      _createElementVNode("div", _hoisted_82, _toDisplayString(chartsLoadError.value), 1),
                                      _cache[137] || (_cache[137] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "已有选择已保留。请重试读取；其他来源的设置仍可查看。", -1)),
                                      _createElementVNode("button", {
                                        type: "button",
                                        class: "as-ios-btn",
                                        onClick: loadMeta
                                      }, "重新读取榜单")
                                    ]))
                                  : (currentChartSource.value)
                                    ? (_openBlock(), _createElementBlock("section", _hoisted_83, [
                                        _createElementVNode("div", _hoisted_84, [
                                          _createElementVNode("h4", _hoisted_85, _toDisplayString(currentChartSource.value.name === '豆瓣热榜' ? '豆瓣直采' : currentChartSource.value.name), 1),
                                          _createElementVNode("span", _hoisted_86, "已选 " + _toDisplayString(selectedInSource(currentChartSource.value)) + " / " + _toDisplayString(currentChartSource.value.boards.length), 1)
                                        ]),
                                        _createElementVNode("div", _hoisted_87, [
                                          (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(currentChartSource.value.boards, (board) => {
                                            return (_openBlock(), _createElementBlock("label", {
                                              key: board.id,
                                              class: "as-ios-chip"
                                            }, [
                                              _createElementVNode("input", {
                                                type: "checkbox",
                                                checked: selectedCharts.value.includes(board.id),
                                                onChange: $event => (toggleChart(board.id))
                                              }, null, 40, _hoisted_88),
                                              _createTextVNode(_toDisplayString(board.name), 1)
                                            ]))
                                          }), 128))
                                        ]),
                                        (!cfg.charts_enabled && selectedInSource(currentChartSource.value))
                                          ? (_openBlock(), _createElementBlock("div", _hoisted_89, "已选分类尚未启用，不会运行。"))
                                          : _createCommentVNode("", true)
                                      ]))
                                    : _createCommentVNode("", true),
                              (!chartsLoading.value && !chartsLoadError.value && unknownCharts.value.length)
                                ? (_openBlock(), _createElementBlock("div", _hoisted_90, [
                                    _cache[138] || (_cache[138] = _createElementVNode("span", { class: "as-ios-charts-error" }, "这些旧选择已失效，请移除后重新选择：", -1)),
                                    _createElementVNode("div", _hoisted_91, [
                                      (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(unknownCharts.value, (id) => {
                                        return (_openBlock(), _createElementBlock("button", {
                                          key: id,
                                          type: "button",
                                          class: "as-ios-btn",
                                          onClick: $event => (toggleChart(id))
                                        }, "移除 " + _toDisplayString(id), 9, _hoisted_92))
                                      }), 128))
                                    ])
                                  ]))
                                : _createCommentVNode("", true),
                              (chartsErrors.value.catalog || chartsErrors.value.boards)
                                ? (_openBlock(), _createElementBlock("div", _hoisted_93, _toDisplayString(chartsErrors.value.catalog || chartsErrors.value.boards), 1))
                                : _createCommentVNode("", true),
                              (rankSource.value === 'douban')
                                ? (_openBlock(), _createElementBlock(_Fragment, { key: 6 }, [
                                    _cache[149] || (_cache[149] = _createElementVNode("h4", { class: "as-ios-det-title" }, "豆瓣 RSS 补充", -1)),
                                    _createElementVNode("section", _hoisted_94, [
                                      _createElementVNode("label", _hoisted_95, [
                                        _createElementVNode("span", _hoisted_96, [
                                          _withDirectives(_createElementVNode("input", {
                                            "onUpdate:modelValue": _cache[30] || (_cache[30] = $event => ((cfg.douban_enabled) = $event)),
                                            type: "checkbox",
                                            role: "switch"
                                          }, null, 512), [
                                            [_vModelCheckbox, cfg.douban_enabled]
                                          ]),
                                          _cache[139] || (_cache[139] = _createElementVNode("span", {
                                            class: "as-ios-toggle-track",
                                            "aria-hidden": "true"
                                          }, null, -1))
                                        ]),
                                        _cache[140] || (_cache[140] = _createElementVNode("span", null, "启用豆瓣 RSS 补充", -1))
                                      ]),
                                      (cfg.douban_enabled)
                                        ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                                            _createElementVNode("div", _hoisted_97, [
                                              _cache[141] || (_cache[141] = _createElementVNode("span", { class: "as-ios-lbl" }, "订阅榜单", -1)),
                                              _createElementVNode("div", _hoisted_98, [
                                                (_openBlock(), _createElementBlock(_Fragment, null, _renderList(DOUBAN_RANKS, (o) => {
                                                  return _createElementVNode("label", {
                                                    key: o.v,
                                                    class: "as-ios-chip"
                                                  }, [
                                                    _createElementVNode("input", {
                                                      type: "checkbox",
                                                      checked: cfg.douban_ranks.includes(o.v),
                                                      onChange: $event => (toggle(cfg.douban_ranks, o.v))
                                                    }, null, 40, _hoisted_99),
                                                    _createTextVNode(_toDisplayString(o.l), 1)
                                                  ])
                                                }), 64))
                                              ])
                                            ]),
                                            _createElementVNode("label", _hoisted_100, [
                                              _cache[142] || (_cache[142] = _createElementVNode("span", null, "RSSHub", -1)),
                                              _withDirectives(_createElementVNode("input", {
                                                "onUpdate:modelValue": _cache[31] || (_cache[31] = $event => ((cfg.douban_rsshub) = $event)),
                                                class: "as-ios-inp"
                                              }, null, 512), [
                                                [_vModelText, cfg.douban_rsshub]
                                              ])
                                            ]),
                                            _createElementVNode("label", _hoisted_101, [
                                              _cache[143] || (_cache[143] = _createElementVNode("span", null, "自定义RSS", -1)),
                                              _withDirectives(_createElementVNode("textarea", {
                                                "onUpdate:modelValue": _cache[32] || (_cache[32] = $event => ((cfg.douban_rss_custom) = $event)),
                                                class: "as-ios-inp",
                                                rows: "2",
                                                placeholder: "每行一个完整 RSS 地址"
                                              }, null, 512), [
                                                [_vModelText, cfg.douban_rss_custom]
                                              ])
                                            ]),
                                            _createElementVNode("label", _hoisted_102, [
                                              _createElementVNode("span", _hoisted_103, [
                                                _withDirectives(_createElementVNode("input", {
                                                  "onUpdate:modelValue": _cache[33] || (_cache[33] = $event => ((cfg.douban_filter_custom) = $event)),
                                                  type: "checkbox",
                                                  role: "switch"
                                                }, null, 512), [
                                                  [_vModelCheckbox, cfg.douban_filter_custom]
                                                ]),
                                                _cache[144] || (_cache[144] = _createElementVNode("span", {
                                                  class: "as-ios-toggle-track",
                                                  "aria-hidden": "true"
                                                }, null, -1))
                                              ]),
                                              _cache[145] || (_cache[145] = _createElementVNode("span", null, "独立过滤(否则用全局)", -1))
                                            ]),
                                            (cfg.douban_filter_custom)
                                              ? (_openBlock(), _createElementBlock("div", _hoisted_104, [
                                                  _createElementVNode("label", _hoisted_105, [
                                                    _cache[146] || (_cache[146] = _createElementVNode("span", null, "年份≥", -1)),
                                                    _withDirectives(_createElementVNode("input", {
                                                      "onUpdate:modelValue": _cache[34] || (_cache[34] = $event => ((cfg.douban_min_year) = $event)),
                                                      class: "as-ios-inp",
                                                      type: "number"
                                                    }, null, 512), [
                                                      [
                                                        _vModelText,
                                                        cfg.douban_min_year,
                                                        void 0,
                                                        { number: true }
                                                      ]
                                                    ])
                                                  ]),
                                                  _createElementVNode("label", _hoisted_106, [
                                                    _cache[147] || (_cache[147] = _createElementVNode("span", null, "评分≥", -1)),
                                                    _withDirectives(_createElementVNode("input", {
                                                      "onUpdate:modelValue": _cache[35] || (_cache[35] = $event => ((cfg.douban_min_vote) = $event)),
                                                      class: "as-ios-inp",
                                                      type: "number",
                                                      min: "0",
                                                      max: "10",
                                                      step: "0.5"
                                                    }, null, 512), [
                                                      [
                                                        _vModelText,
                                                        cfg.douban_min_vote,
                                                        void 0,
                                                        { number: true }
                                                      ]
                                                    ])
                                                  ]),
                                                  _createElementVNode("label", _hoisted_107, [
                                                    _cache[148] || (_cache[148] = _createElementVNode("span", null, "类型", -1)),
                                                    _withDirectives(_createElementVNode("select", {
                                                      "onUpdate:modelValue": _cache[36] || (_cache[36] = $event => ((cfg.douban_media_type) = $event)),
                                                      class: "as-ios-inp"
                                                    }, [
                                                      (_openBlock(), _createElementBlock(_Fragment, null, _renderList(MEDIA_TYPES, (o) => {
                                                        return _createElementVNode("option", {
                                                          key: o.v,
                                                          value: o.v
                                                        }, _toDisplayString(o.l), 9, _hoisted_108)
                                                      }), 64))
                                                    ], 512), [
                                                      [_vModelSelect, cfg.douban_media_type]
                                                    ])
                                                  ])
                                                ]))
                                              : _createCommentVNode("", true)
                                          ], 64))
                                        : _createCommentVNode("", true)
                                    ])
                                  ], 64))
                                : (rankSource.value === 'mikan')
                                  ? (_openBlock(), _createElementBlock("section", _hoisted_109, [
                                      _createElementVNode("label", _hoisted_110, [
                                        _createElementVNode("span", _hoisted_111, [
                                          _withDirectives(_createElementVNode("input", {
                                            "onUpdate:modelValue": _cache[37] || (_cache[37] = $event => ((cfg.mikan_enabled) = $event)),
                                            type: "checkbox",
                                            role: "switch"
                                          }, null, 512), [
                                            [_vModelCheckbox, cfg.mikan_enabled]
                                          ]),
                                          _cache[150] || (_cache[150] = _createElementVNode("span", {
                                            class: "as-ios-toggle-track",
                                            "aria-hidden": "true"
                                          }, null, -1))
                                        ]),
                                        _cache[151] || (_cache[151] = _createElementVNode("span", null, "启用 Mikan 新番", -1))
                                      ]),
                                      (cfg.mikan_enabled)
                                        ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                                            _createElementVNode("div", _hoisted_112, [
                                              _createElementVNode("label", _hoisted_113, [
                                                _cache[152] || (_cache[152] = _createElementVNode("span", null, "季度", -1)),
                                                _withDirectives(_createElementVNode("select", {
                                                  "onUpdate:modelValue": _cache[38] || (_cache[38] = $event => ((cfg.mikan_season) = $event)),
                                                  class: "as-ios-inp"
                                                }, [
                                                  (_openBlock(), _createElementBlock(_Fragment, null, _renderList(MIKAN_SEASONS, (o) => {
                                                    return _createElementVNode("option", {
                                                      key: o.v,
                                                      value: o.v
                                                    }, _toDisplayString(o.l), 9, _hoisted_114)
                                                  }), 64))
                                                ], 512), [
                                                  [_vModelSelect, cfg.mikan_season]
                                                ])
                                              ]),
                                              _createElementVNode("label", _hoisted_115, [
                                                _cache[153] || (_cache[153] = _createElementVNode("span", null, "年份", -1)),
                                                _withDirectives(_createElementVNode("input", {
                                                  "onUpdate:modelValue": _cache[39] || (_cache[39] = $event => ((cfg.mikan_year) = $event)),
                                                  class: "as-ios-inp",
                                                  type: "number"
                                                }, null, 512), [
                                                  [
                                                    _vModelText,
                                                    cfg.mikan_year,
                                                    void 0,
                                                    { number: true }
                                                  ]
                                                ]),
                                                _cache[154] || (_cache[154] = _createElementVNode("span", { class: "as-ios-hint" }, "0=当前年", -1))
                                              ])
                                            ]),
                                            _createElementVNode("label", _hoisted_116, [
                                              _createElementVNode("span", _hoisted_117, [
                                                _withDirectives(_createElementVNode("input", {
                                                  "onUpdate:modelValue": _cache[40] || (_cache[40] = $event => ((cfg.mikan_resolve_detail) = $event)),
                                                  type: "checkbox",
                                                  role: "switch"
                                                }, null, 512), [
                                                  [_vModelCheckbox, cfg.mikan_resolve_detail]
                                                ]),
                                                _cache[155] || (_cache[155] = _createElementVNode("span", {
                                                  class: "as-ios-toggle-track",
                                                  "aria-hidden": "true"
                                                }, null, -1))
                                              ]),
                                              _cache[156] || (_cache[156] = _createElementVNode("span", null, "抓详情补放送年(更准更慢)", -1))
                                            ]),
                                            _createElementVNode("label", _hoisted_118, [
                                              _createElementVNode("span", _hoisted_119, [
                                                _withDirectives(_createElementVNode("input", {
                                                  "onUpdate:modelValue": _cache[41] || (_cache[41] = $event => ((cfg.mikan_filter_custom) = $event)),
                                                  type: "checkbox",
                                                  role: "switch"
                                                }, null, 512), [
                                                  [_vModelCheckbox, cfg.mikan_filter_custom]
                                                ]),
                                                _cache[157] || (_cache[157] = _createElementVNode("span", {
                                                  class: "as-ios-toggle-track",
                                                  "aria-hidden": "true"
                                                }, null, -1))
                                              ]),
                                              _cache[158] || (_cache[158] = _createElementVNode("span", null, "独立过滤(否则用全局)", -1))
                                            ]),
                                            (cfg.mikan_filter_custom)
                                              ? (_openBlock(), _createElementBlock("div", _hoisted_120, [
                                                  _createElementVNode("label", _hoisted_121, [
                                                    _cache[159] || (_cache[159] = _createElementVNode("span", null, "年份≥", -1)),
                                                    _withDirectives(_createElementVNode("input", {
                                                      "onUpdate:modelValue": _cache[42] || (_cache[42] = $event => ((cfg.mikan_min_year) = $event)),
                                                      class: "as-ios-inp",
                                                      type: "number"
                                                    }, null, 512), [
                                                      [
                                                        _vModelText,
                                                        cfg.mikan_min_year,
                                                        void 0,
                                                        { number: true }
                                                      ]
                                                    ])
                                                  ]),
                                                  _createElementVNode("label", _hoisted_122, [
                                                    _cache[160] || (_cache[160] = _createElementVNode("span", null, "评分≥", -1)),
                                                    _withDirectives(_createElementVNode("input", {
                                                      "onUpdate:modelValue": _cache[43] || (_cache[43] = $event => ((cfg.mikan_min_vote) = $event)),
                                                      class: "as-ios-inp",
                                                      type: "number",
                                                      min: "0",
                                                      max: "10",
                                                      step: "0.5"
                                                    }, null, 512), [
                                                      [
                                                        _vModelText,
                                                        cfg.mikan_min_vote,
                                                        void 0,
                                                        { number: true }
                                                      ]
                                                    ])
                                                  ])
                                                ]))
                                              : _createCommentVNode("", true)
                                          ], 64))
                                        : _createCommentVNode("", true)
                                    ]))
                                  : (rankSource.value === 'netflix')
                                    ? (_openBlock(), _createElementBlock("section", _hoisted_123, [
                                        _createElementVNode("label", _hoisted_124, [
                                          _createElementVNode("span", _hoisted_125, [
                                            _withDirectives(_createElementVNode("input", {
                                              "onUpdate:modelValue": _cache[44] || (_cache[44] = $event => ((cfg.netflix_enabled) = $event)),
                                              type: "checkbox",
                                              role: "switch"
                                            }, null, 512), [
                                              [_vModelCheckbox, cfg.netflix_enabled]
                                            ]),
                                            _cache[161] || (_cache[161] = _createElementVNode("span", {
                                              class: "as-ios-toggle-track",
                                              "aria-hidden": "true"
                                            }, null, -1))
                                          ]),
                                          _cache[162] || (_cache[162] = _createElementVNode("span", null, "启用奈飞榜单", -1))
                                        ]),
                                        (cfg.netflix_enabled)
                                          ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                                              _createElementVNode("div", _hoisted_126, [
                                                _createElementVNode("label", _hoisted_127, [
                                                  _createElementVNode("span", _hoisted_128, [
                                                    _withDirectives(_createElementVNode("input", {
                                                      "onUpdate:modelValue": _cache[45] || (_cache[45] = $event => ((cfg.netflix_global) = $event)),
                                                      type: "checkbox",
                                                      role: "switch"
                                                    }, null, 512), [
                                                      [_vModelCheckbox, cfg.netflix_global]
                                                    ]),
                                                    _cache[163] || (_cache[163] = _createElementVNode("span", {
                                                      class: "as-ios-toggle-track",
                                                      "aria-hidden": "true"
                                                    }, null, -1))
                                                  ]),
                                                  _cache[164] || (_cache[164] = _createElementVNode("span", null, "全球榜", -1))
                                                ]),
                                                _createElementVNode("label", _hoisted_129, [
                                                  _cache[165] || (_cache[165] = _createElementVNode("span", null, "数据源", -1)),
                                                  _withDirectives(_createElementVNode("select", {
                                                    "onUpdate:modelValue": _cache[46] || (_cache[46] = $event => ((cfg.netflix_dataset) = $event)),
                                                    class: "as-ios-inp"
                                                  }, [
                                                    (_openBlock(), _createElementBlock(_Fragment, null, _renderList(NF_DATASETS, (o) => {
                                                      return _createElementVNode("option", {
                                                        key: o.v,
                                                        value: o.v
                                                      }, _toDisplayString(o.l), 9, _hoisted_130)
                                                    }), 64))
                                                  ], 512), [
                                                    [_vModelSelect, cfg.netflix_dataset]
                                                  ])
                                                ]),
                                                _createElementVNode("label", _hoisted_131, [
                                                  _cache[166] || (_cache[166] = _createElementVNode("span", null, "每榜前N", -1)),
                                                  _withDirectives(_createElementVNode("input", {
                                                    "onUpdate:modelValue": _cache[47] || (_cache[47] = $event => ((cfg.netflix_limit) = $event)),
                                                    class: "as-ios-inp",
                                                    type: "number"
                                                  }, null, 512), [
                                                    [
                                                      _vModelText,
                                                      cfg.netflix_limit,
                                                      void 0,
                                                      { number: true }
                                                    ]
                                                  ])
                                                ])
                                              ]),
                                              _createElementVNode("div", _hoisted_132, [
                                                _cache[167] || (_cache[167] = _createElementVNode("span", { class: "as-ios-lbl" }, "全球类型", -1)),
                                                _createElementVNode("div", _hoisted_133, [
                                                  (_openBlock(), _createElementBlock(_Fragment, null, _renderList(NF_CATS, (o) => {
                                                    return _createElementVNode("label", {
                                                      key: o.v,
                                                      class: "as-ios-chip"
                                                    }, [
                                                      _createElementVNode("input", {
                                                        type: "checkbox",
                                                        checked: cfg.netflix_media_types.includes(o.v),
                                                        onChange: $event => (toggle(cfg.netflix_media_types, o.v))
                                                      }, null, 40, _hoisted_134),
                                                      _createTextVNode(_toDisplayString(o.l), 1)
                                                    ])
                                                  }), 64))
                                                ])
                                              ]),
                                              _createElementVNode("div", _hoisted_135, [
                                                _cache[168] || (_cache[168] = _createElementVNode("span", { class: "as-ios-lbl" }, "国家/地区榜", -1)),
                                                _createElementVNode("div", _hoisted_136, [
                                                  (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(countries.value, (o) => {
                                                    return (_openBlock(), _createElementBlock("label", {
                                                      key: o.value,
                                                      class: "as-ios-chip"
                                                    }, [
                                                      _createElementVNode("input", {
                                                        type: "checkbox",
                                                        checked: cfg.netflix_countries.includes(o.value),
                                                        onChange: $event => (toggle(cfg.netflix_countries, o.value))
                                                      }, null, 40, _hoisted_137),
                                                      _createTextVNode(_toDisplayString(o.label), 1)
                                                    ]))
                                                  }), 128))
                                                ])
                                              ]),
                                              (cfg.netflix_countries.length)
                                                ? (_openBlock(), _createElementBlock("div", _hoisted_138, [
                                                    _cache[169] || (_cache[169] = _createElementVNode("span", { class: "as-ios-lbl" }, "国家榜类型", -1)),
                                                    _createElementVNode("div", _hoisted_139, [
                                                      (_openBlock(), _createElementBlock(_Fragment, null, _renderList(NF_COUNTRY_TYPES, (o) => {
                                                        return _createElementVNode("label", {
                                                          key: o.v,
                                                          class: "as-ios-chip"
                                                        }, [
                                                          _createElementVNode("input", {
                                                            type: "checkbox",
                                                            checked: cfg.netflix_country_types.includes(o.v),
                                                            onChange: $event => (toggle(cfg.netflix_country_types, o.v))
                                                          }, null, 40, _hoisted_140),
                                                          _createTextVNode(_toDisplayString(o.l), 1)
                                                        ])
                                                      }), 64))
                                                    ])
                                                  ]))
                                                : _createCommentVNode("", true),
                                              _createElementVNode("label", _hoisted_141, [
                                                _createElementVNode("span", _hoisted_142, [
                                                  _withDirectives(_createElementVNode("input", {
                                                    "onUpdate:modelValue": _cache[48] || (_cache[48] = $event => ((cfg.netflix_rich) = $event)),
                                                    type: "checkbox",
                                                    role: "switch"
                                                  }, null, 512), [
                                                    [_vModelCheckbox, cfg.netflix_rich]
                                                  ]),
                                                  _cache[170] || (_cache[170] = _createElementVNode("span", {
                                                    class: "as-ios-toggle-track",
                                                    "aria-hidden": "true"
                                                  }, null, -1))
                                                ]),
                                                _cache[171] || (_cache[171] = _createElementVNode("span", null, "富元数据(带年份，识别更准 · 推荐)", -1))
                                              ]),
                                              _createElementVNode("label", _hoisted_143, [
                                                _createElementVNode("span", _hoisted_144, [
                                                  _withDirectives(_createElementVNode("input", {
                                                    "onUpdate:modelValue": _cache[49] || (_cache[49] = $event => ((cfg.netflix_filter_custom) = $event)),
                                                    type: "checkbox",
                                                    role: "switch"
                                                  }, null, 512), [
                                                    [_vModelCheckbox, cfg.netflix_filter_custom]
                                                  ]),
                                                  _cache[172] || (_cache[172] = _createElementVNode("span", {
                                                    class: "as-ios-toggle-track",
                                                    "aria-hidden": "true"
                                                  }, null, -1))
                                                ]),
                                                _cache[173] || (_cache[173] = _createElementVNode("span", null, "独立过滤(否则用全局)", -1))
                                              ]),
                                              (cfg.netflix_filter_custom)
                                                ? (_openBlock(), _createElementBlock("div", _hoisted_145, [
                                                    _createElementVNode("label", _hoisted_146, [
                                                      _cache[174] || (_cache[174] = _createElementVNode("span", null, "年份≥", -1)),
                                                      _withDirectives(_createElementVNode("input", {
                                                        "onUpdate:modelValue": _cache[50] || (_cache[50] = $event => ((cfg.netflix_min_year) = $event)),
                                                        class: "as-ios-inp",
                                                        type: "number"
                                                      }, null, 512), [
                                                        [
                                                          _vModelText,
                                                          cfg.netflix_min_year,
                                                          void 0,
                                                          { number: true }
                                                        ]
                                                      ])
                                                    ]),
                                                    _createElementVNode("label", _hoisted_147, [
                                                      _cache[175] || (_cache[175] = _createElementVNode("span", null, "评分≥", -1)),
                                                      _withDirectives(_createElementVNode("input", {
                                                        "onUpdate:modelValue": _cache[51] || (_cache[51] = $event => ((cfg.netflix_min_vote) = $event)),
                                                        class: "as-ios-inp",
                                                        type: "number",
                                                        min: "0",
                                                        max: "10",
                                                        step: "0.5"
                                                      }, null, 512), [
                                                        [
                                                          _vModelText,
                                                          cfg.netflix_min_vote,
                                                          void 0,
                                                          { number: true }
                                                        ]
                                                      ])
                                                    ]),
                                                    _createElementVNode("label", _hoisted_148, [
                                                      _cache[176] || (_cache[176] = _createElementVNode("span", null, "类型", -1)),
                                                      _withDirectives(_createElementVNode("select", {
                                                        "onUpdate:modelValue": _cache[52] || (_cache[52] = $event => ((cfg.netflix_media_type) = $event)),
                                                        class: "as-ios-inp"
                                                      }, [
                                                        (_openBlock(), _createElementBlock(_Fragment, null, _renderList(MEDIA_TYPES, (o) => {
                                                          return _createElementVNode("option", {
                                                            key: o.v,
                                                            value: o.v
                                                          }, _toDisplayString(o.l), 9, _hoisted_149)
                                                        }), 64))
                                                      ], 512), [
                                                        [_vModelSelect, cfg.netflix_media_type]
                                                      ])
                                                    ])
                                                  ]))
                                                : _createCommentVNode("", true)
                                            ], 64))
                                          : _createCommentVNode("", true)
                                      ]))
                                    : (rankSource.value === 'maoyan')
                                      ? (_openBlock(), _createElementBlock("section", _hoisted_150, [
                                          _createElementVNode("label", _hoisted_151, [
                                            _createElementVNode("span", _hoisted_152, [
                                              _withDirectives(_createElementVNode("input", {
                                                "onUpdate:modelValue": _cache[53] || (_cache[53] = $event => ((cfg.maoyan_enabled) = $event)),
                                                type: "checkbox",
                                                role: "switch"
                                              }, null, 512), [
                                                [_vModelCheckbox, cfg.maoyan_enabled]
                                              ]),
                                              _cache[177] || (_cache[177] = _createElementVNode("span", {
                                                class: "as-ios-toggle-track",
                                                "aria-hidden": "true"
                                              }, null, -1))
                                            ]),
                                            _cache[178] || (_cache[178] = _createElementVNode("span", null, "启用猫眼榜单", -1))
                                          ]),
                                          (cfg.maoyan_enabled)
                                            ? (_openBlock(), _createElementBlock(_Fragment, { key: 0 }, [
                                                _createElementVNode("label", _hoisted_153, [
                                                  _createElementVNode("span", _hoisted_154, [
                                                    _withDirectives(_createElementVNode("input", {
                                                      "onUpdate:modelValue": _cache[54] || (_cache[54] = $event => ((cfg.maoyan_movie_box) = $event)),
                                                      type: "checkbox",
                                                      role: "switch"
                                                    }, null, 512), [
                                                      [_vModelCheckbox, cfg.maoyan_movie_box]
                                                    ]),
                                                    _cache[179] || (_cache[179] = _createElementVNode("span", {
                                                      class: "as-ios-toggle-track",
                                                      "aria-hidden": "true"
                                                    }, null, -1))
                                                  ]),
                                                  _cache[180] || (_cache[180] = _createElementVNode("span", null, "电影票房榜", -1))
                                                ]),
                                                _createElementVNode("div", _hoisted_155, [
                                                  _cache[181] || (_cache[181] = _createElementVNode("span", { class: "as-ios-lbl" }, "网播平台", -1)),
                                                  _createElementVNode("div", _hoisted_156, [
                                                    (_openBlock(), _createElementBlock(_Fragment, null, _renderList(MY_PLATFORMS, (o) => {
                                                      return _createElementVNode("label", {
                                                        key: o.v,
                                                        class: "as-ios-chip"
                                                      }, [
                                                        _createElementVNode("input", {
                                                          type: "checkbox",
                                                          checked: cfg.maoyan_web_platforms.includes(o.v),
                                                          onChange: $event => (toggle(cfg.maoyan_web_platforms, o.v))
                                                        }, null, 40, _hoisted_157),
                                                        _createTextVNode(_toDisplayString(o.l), 1)
                                                      ])
                                                    }), 64))
                                                  ])
                                                ]),
                                                _createElementVNode("div", _hoisted_158, [
                                                  _cache[182] || (_cache[182] = _createElementVNode("span", { class: "as-ios-lbl" }, "网播类型", -1)),
                                                  _createElementVNode("div", _hoisted_159, [
                                                    (_openBlock(), _createElementBlock(_Fragment, null, _renderList(MY_TYPES, (o) => {
                                                      return _createElementVNode("label", {
                                                        key: o.v,
                                                        class: "as-ios-chip"
                                                      }, [
                                                        _createElementVNode("input", {
                                                          type: "checkbox",
                                                          checked: cfg.maoyan_web_types.includes(o.v),
                                                          onChange: $event => (toggle(cfg.maoyan_web_types, o.v))
                                                        }, null, 40, _hoisted_160),
                                                        _createTextVNode(_toDisplayString(o.l), 1)
                                                      ])
                                                    }), 64))
                                                  ])
                                                ]),
                                                _createElementVNode("label", _hoisted_161, [
                                                  _cache[183] || (_cache[183] = _createElementVNode("span", null, "每榜条数", -1)),
                                                  _withDirectives(_createElementVNode("input", {
                                                    "onUpdate:modelValue": _cache[55] || (_cache[55] = $event => ((cfg.maoyan_num) = $event)),
                                                    class: "as-ios-inp",
                                                    type: "number"
                                                  }, null, 512), [
                                                    [
                                                      _vModelText,
                                                      cfg.maoyan_num,
                                                      void 0,
                                                      { number: true }
                                                    ]
                                                  ])
                                                ]),
                                                _createElementVNode("label", _hoisted_162, [
                                                  _createElementVNode("span", _hoisted_163, [
                                                    _withDirectives(_createElementVNode("input", {
                                                      "onUpdate:modelValue": _cache[56] || (_cache[56] = $event => ((cfg.maoyan_filter_custom) = $event)),
                                                      type: "checkbox",
                                                      role: "switch"
                                                    }, null, 512), [
                                                      [_vModelCheckbox, cfg.maoyan_filter_custom]
                                                    ]),
                                                    _cache[184] || (_cache[184] = _createElementVNode("span", {
                                                      class: "as-ios-toggle-track",
                                                      "aria-hidden": "true"
                                                    }, null, -1))
                                                  ]),
                                                  _cache[185] || (_cache[185] = _createElementVNode("span", null, "独立过滤(否则用全局)", -1))
                                                ]),
                                                (cfg.maoyan_filter_custom)
                                                  ? (_openBlock(), _createElementBlock("div", _hoisted_164, [
                                                      _createElementVNode("label", _hoisted_165, [
                                                        _cache[186] || (_cache[186] = _createElementVNode("span", null, "年份≥", -1)),
                                                        _withDirectives(_createElementVNode("input", {
                                                          "onUpdate:modelValue": _cache[57] || (_cache[57] = $event => ((cfg.maoyan_min_year) = $event)),
                                                          class: "as-ios-inp",
                                                          type: "number"
                                                        }, null, 512), [
                                                          [
                                                            _vModelText,
                                                            cfg.maoyan_min_year,
                                                            void 0,
                                                            { number: true }
                                                          ]
                                                        ])
                                                      ]),
                                                      _createElementVNode("label", _hoisted_166, [
                                                        _cache[187] || (_cache[187] = _createElementVNode("span", null, "评分≥", -1)),
                                                        _withDirectives(_createElementVNode("input", {
                                                          "onUpdate:modelValue": _cache[58] || (_cache[58] = $event => ((cfg.maoyan_min_vote) = $event)),
                                                          class: "as-ios-inp",
                                                          type: "number",
                                                          min: "0",
                                                          max: "10",
                                                          step: "0.5"
                                                        }, null, 512), [
                                                          [
                                                            _vModelText,
                                                            cfg.maoyan_min_vote,
                                                            void 0,
                                                            { number: true }
                                                          ]
                                                        ])
                                                      ]),
                                                      _createElementVNode("label", _hoisted_167, [
                                                        _cache[188] || (_cache[188] = _createElementVNode("span", null, "类型", -1)),
                                                        _withDirectives(_createElementVNode("select", {
                                                          "onUpdate:modelValue": _cache[59] || (_cache[59] = $event => ((cfg.maoyan_media_type) = $event)),
                                                          class: "as-ios-inp"
                                                        }, [
                                                          (_openBlock(), _createElementBlock(_Fragment, null, _renderList(MEDIA_TYPES, (o) => {
                                                            return _createElementVNode("option", {
                                                              key: o.v,
                                                              value: o.v
                                                            }, _toDisplayString(o.l), 9, _hoisted_168)
                                                          }), 64))
                                                        ], 512), [
                                                          [_vModelSelect, cfg.maoyan_media_type]
                                                        ])
                                                      ])
                                                    ]))
                                                  : _createCommentVNode("", true)
                                              ], 64))
                                            : _createCommentVNode("", true)
                                        ]))
                                      : _createCommentVNode("", true),
                              _createElementVNode("details", {
                                class: "as-ios-rank-settings",
                                open: Object.keys(chartsErrors.value).length > 0
                              }, [
                                _cache[206] || (_cache[206] = _createElementVNode("summary", null, [
                                  _createTextVNode("直采榜单通用设置"),
                                  _createElementVNode("span", { class: "as-ios-muted" }, "数量、缓存、密钥与过滤")
                                ], -1)),
                                _createElementVNode("div", _hoisted_170, [
                                  _createElementVNode("section", _hoisted_171, [
                                    _cache[193] || (_cache[193] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "这些设置用于直采榜单；RSS、蜜柑、奈飞和猫眼的专用设置保留在对应来源内。", -1)),
                                    _createElementVNode("div", _hoisted_172, [
                                      _createElementVNode("div", _hoisted_173, [
                                        _createElementVNode("label", _hoisted_174, [
                                          _cache[189] || (_cache[189] = _createElementVNode("span", null, "每榜前几名", -1)),
                                          _withDirectives(_createElementVNode("input", {
                                            id: "charts-limit",
                                            "onUpdate:modelValue": _cache[60] || (_cache[60] = $event => ((cfg.charts_limit) = $event)),
                                            class: "as-ios-inp",
                                            type: "number",
                                            min: "1",
                                            max: "100",
                                            "aria-invalid": !!chartsErrors.value.limit,
                                            "aria-describedby": "charts-limit-hint"
                                          }, null, 8, _hoisted_175), [
                                            [
                                              _vModelText,
                                              cfg.charts_limit,
                                              void 0,
                                              { number: true }
                                            ]
                                          ])
                                        ]),
                                        _cache[190] || (_cache[190] = _createElementVNode("div", {
                                          id: "charts-limit-hint",
                                          class: "as-ios-hint as-ios-flow-hint"
                                        }, "每个选中分类取前 1～100 名，默认 20 名。", -1)),
                                        (chartsErrors.value.limit)
                                          ? (_openBlock(), _createElementBlock("div", _hoisted_176, _toDisplayString(chartsErrors.value.limit), 1))
                                          : _createCommentVNode("", true)
                                      ]),
                                      _createElementVNode("div", _hoisted_177, [
                                        _createElementVNode("label", _hoisted_178, [
                                          _cache[191] || (_cache[191] = _createElementVNode("span", null, "缓存小时", -1)),
                                          _withDirectives(_createElementVNode("input", {
                                            id: "charts-cache",
                                            "onUpdate:modelValue": _cache[61] || (_cache[61] = $event => ((cfg.charts_cache_hours) = $event)),
                                            class: "as-ios-inp",
                                            type: "number",
                                            min: "1",
                                            max: "24",
                                            "aria-invalid": !!chartsErrors.value.cache,
                                            "aria-describedby": "charts-cache-hint"
                                          }, null, 8, _hoisted_179), [
                                            [
                                              _vModelText,
                                              cfg.charts_cache_hours,
                                              void 0,
                                              { number: true }
                                            ]
                                          ])
                                        ]),
                                        _cache[192] || (_cache[192] = _createElementVNode("div", {
                                          id: "charts-cache-hint",
                                          class: "as-ios-hint as-ios-flow-hint"
                                        }, "1～24 小时，默认 6 小时；期间运行复用缓存。", -1)),
                                        (chartsErrors.value.cache)
                                          ? (_openBlock(), _createElementBlock("div", _hoisted_180, _toDisplayString(chartsErrors.value.cache), 1))
                                          : _createCommentVNode("", true)
                                      ])
                                    ])
                                  ]),
                                  _createElementVNode("section", _hoisted_181, [
                                    _cache[197] || (_cache[197] = _createElementVNode("div", { class: "as-ios-card-h" }, "来源密钥", -1)),
                                    _createElementVNode("label", _hoisted_182, [
                                      _createElementVNode("span", _hoisted_183, "TMDB 密钥" + _toDisplayString(needsChartsTmdb.value ? '（所选榜单需要）' : '（当前所选榜单可不填）'), 1),
                                      _createElementVNode("div", _hoisted_184, [
                                        _withDirectives(_createElementVNode("input", {
                                          "onUpdate:modelValue": _cache[62] || (_cache[62] = $event => ((cfg.tmdb_key) = $event)),
                                          class: "as-ios-inp",
                                          type: secretVisible.tmdb_key ? 'text' : 'password',
                                          autocomplete: "off",
                                          placeholder: "与「本地缺集」共用同一个 TMDB 密钥",
                                          "aria-invalid": !!chartsErrors.value.tmdb
                                        }, null, 8, _hoisted_185), [
                                          [_vModelDynamic, cfg.tmdb_key]
                                        ]),
                                        _createElementVNode("button", {
                                          type: "button",
                                          disabled: secretLoading.tmdb_key,
                                          "aria-label": secretVisible.tmdb_key ? '隐藏 TMDB 密钥' : '显示 TMDB 密钥',
                                          onClick: _cache[63] || (_cache[63] = $event => (toggleSecret('tmdb_key')))
                                        }, [...(_cache[194] || (_cache[194] = [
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
                                        ]))], 8, _hoisted_186)
                                      ])
                                    ]),
                                    (chartsErrors.value.tmdb)
                                      ? (_openBlock(), _createElementBlock("div", _hoisted_187, _toDisplayString(chartsErrors.value.tmdb), 1))
                                      : _createCommentVNode("", true),
                                    _cache[198] || (_cache[198] = _createElementVNode("div", { class: "as-ios-hint as-ios-flow-hint" }, "TMDB 榜单及动画类榜单需要此密钥；动画类用它核对作品类型，避免误订阅。其他榜单可不填。修改这里也会同步到「本地缺集」。", -1)),
                                    (usesTraktCharts.value)
                                      ? (_openBlock(), _createElementBlock(_Fragment, { key: 1 }, [
                                          _createElementVNode("label", _hoisted_188, [
                                            _cache[196] || (_cache[196] = _createElementVNode("span", { class: "as-ios-lbl" }, "Trakt Client ID（所选榜单需要）", -1)),
                                            _createElementVNode("div", _hoisted_189, [
                                              _withDirectives(_createElementVNode("input", {
                                                "onUpdate:modelValue": _cache[64] || (_cache[64] = $event => ((cfg.charts_trakt_client_id) = $event)),
                                                class: "as-ios-inp",
                                                type: secretVisible.charts_trakt_client_id ? 'text' : 'password',
                                                autocomplete: "off",
                                                placeholder: "Trakt 应用的 Client ID，不是 Client Secret",
                                                "aria-invalid": !!chartsErrors.value.trakt
                                              }, null, 8, _hoisted_190), [
                                                [_vModelDynamic, cfg.charts_trakt_client_id]
                                              ]),
                                              _createElementVNode("button", {
                                                type: "button",
                                                disabled: secretLoading.charts_trakt_client_id,
                                                "aria-label": secretVisible.charts_trakt_client_id ? '隐藏 Trakt Client ID' : '显示 Trakt Client ID',
                                                onClick: _cache[65] || (_cache[65] = $event => (toggleSecret('charts_trakt_client_id')))
                                              }, [...(_cache[195] || (_cache[195] = [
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
                                              ]))], 8, _hoisted_191)
                                            ])
                                          ]),
                                          (chartsErrors.value.trakt)
                                            ? (_openBlock(), _createElementBlock("div", _hoisted_192, _toDisplayString(chartsErrors.value.trakt), 1))
                                            : _createCommentVNode("", true)
                                        ], 64))
                                      : _createCommentVNode("", true)
                                  ]),
                                  _createElementVNode("section", _hoisted_193, [
                                    _createElementVNode("label", _hoisted_194, [
                                      _createElementVNode("span", _hoisted_195, [
                                        _withDirectives(_createElementVNode("input", {
                                          "onUpdate:modelValue": _cache[66] || (_cache[66] = $event => ((cfg.charts_filter_custom) = $event)),
                                          type: "checkbox",
                                          role: "switch"
                                        }, null, 512), [
                                          [_vModelCheckbox, cfg.charts_filter_custom]
                                        ]),
                                        _cache[199] || (_cache[199] = _createElementVNode("span", {
                                          class: "as-ios-toggle-track",
                                          "aria-hidden": "true"
                                        }, null, -1))
                                      ]),
                                      _cache[200] || (_cache[200] = _createElementVNode("span", null, "使用独立过滤（默认关闭，沿用全局过滤）", -1))
                                    ]),
                                    (!cfg.charts_filter_custom)
                                      ? (_openBlock(), _createElementBlock("div", _hoisted_196, "年份、评分和类型沿用「全局设置」。开启后可单独设置下方三项；各来源热度单位不同，不使用全局热度阈值。"))
                                      : (_openBlock(), _createElementBlock("div", _hoisted_197, [
                                          _createElementVNode("div", _hoisted_198, [
                                            _createElementVNode("label", _hoisted_199, [
                                              _cache[201] || (_cache[201] = _createElementVNode("span", null, "最低年份", -1)),
                                              _withDirectives(_createElementVNode("input", {
                                                "onUpdate:modelValue": _cache[67] || (_cache[67] = $event => ((cfg.charts_min_year) = $event)),
                                                class: "as-ios-inp",
                                                type: "number",
                                                min: "0",
                                                max: "9999",
                                                "aria-invalid": !!chartsErrors.value.year
                                              }, null, 8, _hoisted_200), [
                                                [
                                                  _vModelText,
                                                  cfg.charts_min_year,
                                                  void 0,
                                                  { number: true }
                                                ]
                                              ])
                                            ]),
                                            _cache[202] || (_cache[202] = _createElementVNode("span", { class: "as-ios-hint as-ios-flow-hint" }, "0 表示不限年份", -1)),
                                            (chartsErrors.value.year)
                                              ? (_openBlock(), _createElementBlock("span", _hoisted_201, _toDisplayString(chartsErrors.value.year), 1))
                                              : _createCommentVNode("", true)
                                          ]),
                                          _createElementVNode("div", _hoisted_202, [
                                            _createElementVNode("label", _hoisted_203, [
                                              _cache[203] || (_cache[203] = _createElementVNode("span", null, "最低评分", -1)),
                                              _withDirectives(_createElementVNode("input", {
                                                "onUpdate:modelValue": _cache[68] || (_cache[68] = $event => ((cfg.charts_min_vote) = $event)),
                                                class: "as-ios-inp",
                                                type: "number",
                                                min: "0",
                                                max: "10",
                                                step: "0.5",
                                                "aria-invalid": !!chartsErrors.value.vote
                                              }, null, 8, _hoisted_204), [
                                                [
                                                  _vModelText,
                                                  cfg.charts_min_vote,
                                                  void 0,
                                                  { number: true }
                                                ]
                                              ])
                                            ]),
                                            _cache[204] || (_cache[204] = _createElementVNode("span", { class: "as-ios-hint as-ios-flow-hint" }, "0 表示不限评分", -1)),
                                            (chartsErrors.value.vote)
                                              ? (_openBlock(), _createElementBlock("span", _hoisted_205, _toDisplayString(chartsErrors.value.vote), 1))
                                              : _createCommentVNode("", true)
                                          ]),
                                          _createElementVNode("div", _hoisted_206, [
                                            _createElementVNode("label", _hoisted_207, [
                                              _cache[205] || (_cache[205] = _createElementVNode("span", null, "媒体类型", -1)),
                                              _withDirectives(_createElementVNode("select", {
                                                "onUpdate:modelValue": _cache[69] || (_cache[69] = $event => ((cfg.charts_media_type) = $event)),
                                                class: "as-ios-inp",
                                                "aria-invalid": !!chartsErrors.value.media
                                              }, [
                                                (_openBlock(), _createElementBlock(_Fragment, null, _renderList(MEDIA_TYPES, (option) => {
                                                  return _createElementVNode("option", {
                                                    key: option.v,
                                                    value: option.v
                                                  }, _toDisplayString(option.l), 9, _hoisted_209)
                                                }), 64))
                                              ], 8, _hoisted_208), [
                                                [_vModelSelect, cfg.charts_media_type]
                                              ])
                                            ]),
                                            (chartsErrors.value.media)
                                              ? (_openBlock(), _createElementBlock("span", _hoisted_210, _toDisplayString(chartsErrors.value.media), 1))
                                              : _createCommentVNode("", true)
                                          ])
                                        ]))
                                  ])
                                ])
                              ], 8, _hoisted_169)
                            ], 64))
                          : _createCommentVNode("", true),
                  _createElementVNode("div", {
                    class: _normalizeClass(["as-ios-savebar", { 'as-ios-charts-savebar': group.value === 'ranks' }])
                  }, [
                    _createElementVNode("button", {
                      type: "button",
                      class: "as-ios-btn as-ios-primary as-ios-lg",
                      disabled: saving.value || !configReady.value,
                      onClick: save
                    }, _toDisplayString(saving.value ? '保存中…' : '保存配置'), 9, _hoisted_211)
                  ], 2)
                ])
              ], 512), [
                [_vShow, tab.value === 'settings']
              ]),
              _withDirectives(_createElementVNode("div", _hoisted_212, [
                (__props.workspace)
                  ? (_openBlock(), _createElementBlock("div", _hoisted_213, [
                      _createElementVNode("button", {
                        class: "as-ios-btn",
                        disabled: running.value || !configReady.value,
                        onClick: runNow
                      }, _toDisplayString(running.value ? '正在启动…' : '立即运行订阅'), 9, _hoisted_214),
                      _createElementVNode("button", {
                        class: "as-ios-btn",
                        disabled: historyLoading.value,
                        onClick: loadHistory
                      }, "刷新记录", 8, _hoisted_215)
                    ]))
                  : _createCommentVNode("", true),
                (__props.workspace && runOutput.value)
                  ? (_openBlock(), _createElementBlock("p", _hoisted_216, _toDisplayString(runOutput.value), 1))
                  : _createCommentVNode("", true),
                (Object.keys(missingStats.value).length)
                  ? (_openBlock(), _createElementBlock("div", _hoisted_217, [
                      (missingStats.value.scan_error)
                        ? (_openBlock(), _createElementBlock("div", _hoisted_218, "上轮本地缺集：已读取 Emby 剧集 " + _toDisplayString(missingStats.value.scanned ?? '—') + " 部。扫描未完成，未执行缺集订阅。", 1))
                        : (_openBlock(), _createElementBlock("div", _hoisted_219, "上轮本地缺集：Emby 剧集 " + _toDisplayString(missingStats.value.scanned ?? '—') + " 部，缺集剧集 " + _toDisplayString(missingStats.value.checked || 0) + " 部，缺 " + _toDisplayString(missingStats.value.missing_episodes || 0) + " 集；新增 " + _toDisplayString(missingStats.value.added || 0) + " 部，已订阅跳过 " + _toDisplayString(missingStats.value.skipped || 0) + " 部，资料不全跳过 " + _toDisplayString(missingStats.value.unknown || 0) + " 部，失败 " + _toDisplayString(missingStats.value.failed || 0) + " 部。", 1)),
                      (missingStats.value.error)
                        ? (_openBlock(), _createElementBlock("div", _hoisted_220, _toDisplayString(missingStats.value.error), 1))
                        : _createCommentVNode("", true)
                    ]))
                  : _createCommentVNode("", true),
                _createElementVNode("div", _hoisted_221, [
                  (_openBlock(), _createElementBlock(_Fragment, null, _renderList(STAT_CARDS, (k) => {
                    return _createElementVNode("div", {
                      key: k,
                      class: "as-ios-stat",
                      style: _normalizeStyle({ borderColor: STATUS_COLORS[k] + '55' })
                    }, [
                      _createElementVNode("div", {
                        class: "as-ios-stat-n",
                        style: _normalizeStyle({ color: STATUS_COLORS[k] })
                      }, _toDisplayString(histStats.value[k] || 0), 5),
                      _createElementVNode("div", _hoisted_222, _toDisplayString(STATUS_LABELS[k]), 1)
                    ], 4)
                  }), 64))
                ]),
                _createElementVNode("div", _hoisted_223, [
                  _createElementVNode("span", _hoisted_224, "上次运行：" + _toDisplayString(lastRun.value || '—'), 1),
                  _cache[212] || (_cache[212] = _createElementVNode("span", { class: "as-ios-grow" }, null, -1)),
                  _withDirectives(_createElementVNode("select", {
                    "onUpdate:modelValue": _cache[70] || (_cache[70] = $event => ((statusFilter).value = $event)),
                    class: "as-ios-inp as-ios-sm"
                  }, [
                    _cache[211] || (_cache[211] = _createElementVNode("option", { value: "all" }, "全部状态", -1)),
                    (_openBlock(), _createElementBlock(_Fragment, null, _renderList(STATUS_LABELS, (l, k) => {
                      return _createElementVNode("option", {
                        key: k,
                        value: k
                      }, _toDisplayString(l), 9, _hoisted_225)
                    }), 64))
                  ], 512), [
                    [_vModelSelect, statusFilter.value]
                  ]),
                  _createElementVNode("button", {
                    type: "button",
                    class: "as-ios-btn",
                    onClick: loadHistory
                  }, "刷新"),
                  _createElementVNode("button", {
                    type: "button",
                    class: "as-ios-btn as-ios-danger",
                    onClick: clearHistory
                  }, "清空")
                ]),
                (historyLoading.value)
                  ? (_openBlock(), _createBlock(_unref(LoadingState), {
                      key: 3,
                      label: "正在读取订阅历史…"
                    }))
                  : (historyError.value)
                    ? (_openBlock(), _createBlock(_unref(ErrorState), {
                        key: 4,
                        title: "订阅历史读取失败",
                        message: historyError.value,
                        onRetry: loadHistory
                      }, null, 8, ["message"]))
                    : (!filteredHistory.value.length)
                      ? (_openBlock(), _createBlock(_unref(EmptyState), {
                          key: 5,
                          title: "暂无订阅历史记录",
                          description: "启用来源并运行后，这里会记录每次订阅结果。"
                        }))
                      : (_openBlock(), _createBlock(_unref(DataTable), {
                          key: 6,
                          page: historyPage.value,
                          "onUpdate:page": _cache[71] || (_cache[71] = $event => ((historyPage).value = $event)),
                          columns: historyColumns,
                          rows: filteredHistory.value,
                          "row-key": "key",
                          caption: "订阅历史记录"
                        }, {
                          "cell-type": _withCtx(({ row: h }) => [
                            _createTextVNode(_toDisplayString(typeOfKey(h.key)), 1)
                          ]),
                          "cell-status": _withCtx(({ row: h }) => [
                            _createElementVNode("span", {
                              style: _normalizeStyle({ color: STATUS_COLORS[h.status] || 'var(--ios-secondary)' })
                            }, _toDisplayString(STATUS_LABELS[h.status] || h.status), 5)
                          ]),
                          "cell-source": _withCtx(({ row: h }) => [
                            _createTextVNode(_toDisplayString(h.source || '—'), 1)
                          ]),
                          "cell-actions": _withCtx(({ row: h }) => [
                            _createElementVNode("button", {
                              type: "button",
                              class: "as-ios-btn as-ios-xs",
                              onClick: $event => (delHistory(h.key))
                            }, "删除", 8, _hoisted_226)
                          ]),
                          _: 1
                        }, 8, ["page", "rows"]))
              ], 512), [
                [_vShow, tab.value === 'history']
              ]),
              _withDirectives(_createElementVNode("div", _hoisted_227, [
                _createElementVNode("div", { class: "as-ios-toolbar" }, [
                  _cache[213] || (_cache[213] = _createElementVNode("span", { class: "as-ios-muted" }, "NextFind 活跃订阅", -1)),
                  _cache[214] || (_cache[214] = _createElementVNode("span", { class: "as-ios-grow" }, null, -1)),
                  _createElementVNode("button", {
                    type: "button",
                    class: "as-ios-btn",
                    onClick: loadSubs
                  }, "刷新")
                ]),
                (subsLoading.value)
                  ? (_openBlock(), _createBlock(_unref(LoadingState), {
                      key: 0,
                      label: "正在读取 NextFind 订阅…"
                    }))
                  : (subsError.value)
                    ? (_openBlock(), _createBlock(_unref(ErrorState), {
                        key: 1,
                        title: "订阅读取失败",
                        message: subsError.value,
                        onRetry: loadSubs
                      }, null, 8, ["message"]))
                    : (!subs.value.length)
                      ? (_openBlock(), _createBlock(_unref(EmptyState), {
                          key: 2,
                          title: "暂无本插件创建的订阅",
                          description: "启用来源运行后，订阅会出现在这里。"
                        }))
                      : (_openBlock(), _createBlock(_unref(DataTable), {
                          key: 3,
                          page: subsPage.value,
                          "onUpdate:page": _cache[72] || (_cache[72] = $event => ((subsPage).value = $event)),
                          columns: subscriptionColumns,
                          rows: subs.value,
                          "row-key": s => `${s.tmdb_id}:${s.media_type}`,
                          caption: "NextFind 活跃订阅"
                        }, {
                          "cell-media_type": _withCtx(({ row: s }) => [
                            _createTextVNode(_toDisplayString(s.media_type === 'tv' ? '剧集' : '电影'), 1)
                          ]),
                          "cell-year": _withCtx(({ row: s }) => [
                            _createTextVNode(_toDisplayString(s.year || '—'), 1)
                          ]),
                          "cell-rating": _withCtx(({ row: s }) => [
                            _createTextVNode(_toDisplayString(s.rating || '—'), 1)
                          ]),
                          "cell-progress": _withCtx(({ row: s }) => [
                            _createTextVNode(_toDisplayString(s.media_type === 'tv' ? `${s.local_episodes || 0}/${s.total_episodes || 0}` : (s.is_in_library ? '已入库' : '—')), 1)
                          ]),
                          "cell-status": _withCtx(({ row: s }) => [
                            _createTextVNode(_toDisplayString(s.sub_status || s.status || '—'), 1)
                          ]),
                          "cell-actions": _withCtx(({ row: s }) => [
                            _createElementVNode("button", {
                              type: "button",
                              class: "as-ios-btn as-ios-xs as-ios-danger",
                              onClick: $event => (removeSub(s))
                            }, "取消", 8, _hoisted_228)
                          ]),
                          _: 1
                        }, 8, ["page", "rows", "row-key"]))
              ], 512), [
                [_vShow, tab.value === 'subs']
              ])
            ], 64))
      ])
    ]),
    _: 1
  }))
}
}

};
const Config = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-4333ff03"]]);

export { Config as default };
