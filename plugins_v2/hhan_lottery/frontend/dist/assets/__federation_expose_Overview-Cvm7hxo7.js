import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import { _ as _export_sfc, R as ReadPanel, L as LotteryPanel, I as IosSettings } from './ReadPanel-_I-tROjv.js';

const {createCommentVNode:_createCommentVNode,createElementVNode:_createElementVNode,renderList:_renderList,Fragment:_Fragment,openBlock:_openBlock,createElementBlock:_createElementBlock,toDisplayString:_toDisplayString,normalizeClass:_normalizeClass,resolveDynamicComponent:_resolveDynamicComponent,createBlock:_createBlock,withCtx:_withCtx} = await importShared('vue');


const _hoisted_1 = { class: "hhan-workspace" };
const _hoisted_2 = { "aria-label": "憨憨功能" };
const _hoisted_3 = ["aria-current", "onClick"];

const {computed} = await importShared('vue');


const _sfc_main = {
  __name: 'Overview',
  props: { pluginId: { type: String, required: true }, host: { type: Object, required: true } },
  setup(__props) {

const props = __props;
const views = [
  { path: '/', label: '消息管理', component: ReadPanel },
  { path: '/lottery', label: '幸运转盘', component: LotteryPanel },
];
const active = computed(() => views.find(item => item.path === (props.host.route?.path || '/')) || views[0]);
async function navigate(path) {
  try { await props.host.navigate(path); }
  catch (error) { props.host.toast.error('切换页面失败：' + (error.message || error)); }
}

return (_ctx, _cache) => {
  return (_openBlock(), _createBlock(IosSettings, null, {
    default: _withCtx(() => [
      _createElementVNode("section", _hoisted_1, [
        _createCommentVNode(" THESIS: task operations, not a settings-dialog wrapper. OWN-WORLD: existing iOS and host theme tokens. STORY: select a task, inspect progress, explicitly run or stop. FIRST VIEWPORT: title and two task tabs above the existing task panel. FORM: narrow Operate extension. FINISH: root batched visual review; no raster assets. "),
        _cache[0] || (_cache[0] = _createElementVNode("header", null, [
          _createElementVNode("h1", null, "憨憨小助手"),
          _createElementVNode("p", null, "运行任务、查看进度与处理记录。登录凭据仍在插件配置中管理。")
        ], -1)),
        _createElementVNode("nav", _hoisted_2, [
          (_openBlock(), _createElementBlock(_Fragment, null, _renderList(views, (item) => {
            return _createElementVNode("button", {
              key: item.path,
              type: "button",
              "aria-current": active.value.path === item.path ? 'page' : undefined,
              class: _normalizeClass({ active: active.value.path === item.path }),
              onClick: $event => (navigate(item.path))
            }, _toDisplayString(item.label), 11, _hoisted_3)
          }), 64))
        ]),
        (_openBlock(), _createBlock(_resolveDynamicComponent(active.value.component), {
          key: active.value.path,
          "plugin-id": __props.pluginId,
          host: __props.host
        }, null, 8, ["plugin-id", "host"]))
      ])
    ]),
    _: 1
  }))
}
}

};
const Overview = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-f93d2e8d"]]);

export { Overview as default };
