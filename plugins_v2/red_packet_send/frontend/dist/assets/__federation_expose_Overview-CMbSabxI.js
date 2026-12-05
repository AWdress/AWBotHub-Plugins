import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import Config, { _ as _export_sfc, I as IosSettings } from './__federation_expose_Config-CMiH2lrJ.js';

const {createCommentVNode:_createCommentVNode,createElementVNode:_createElementVNode,createVNode:_createVNode,withCtx:_withCtx,openBlock:_openBlock,createBlock:_createBlock} = await importShared('vue');


const _hoisted_1 = { class: "operation-page" };

const _sfc_main = {
  __name: 'Overview',
  props: { pluginId: { type: String, required: true }, host: { type: Object, required: true } },
  setup(__props) {



return (_ctx, _cache) => {
  return (_openBlock(), _createBlock(IosSettings, null, {
    default: _withCtx(() => [
      _createElementVNode("section", _hoisted_1, [
        _createCommentVNode(" THESIS: existing business tools outside the settings dialog. OWN-WORLD: inherited iOS and host light/dark/transparent tokens. STORY: inspect records then explicitly act. FIRST VIEWPORT: title, concise context, existing full-width business panel. FORM: narrow code-led Operate extension; no new visual identity. FINISH: root batched visual review; no shipping raster assets. "),
        _cache[0] || (_cache[0] = _createElementVNode("header", null, [
          _createElementVNode("h1", null, "红包活动"),
          _createElementVNode("p", null, "查看进行中活动、剩余份数和结算记录。创建红包仍在群里使用原命令。")
        ], -1)),
        _createVNode(Config, {
          "plugin-id": __props.pluginId,
          host: __props.host,
          operate: ""
        }, null, 8, ["plugin-id", "host"])
      ])
    ]),
    _: 1
  }))
}
}

};
const Overview = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-beab890a"]]);

export { Overview as default };
