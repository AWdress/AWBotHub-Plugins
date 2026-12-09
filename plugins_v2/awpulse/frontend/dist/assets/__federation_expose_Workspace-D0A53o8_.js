import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import Config from './__federation_expose_Config-BUgmFEEx.js';

const {createCommentVNode:_createCommentVNode,createVNode:_createVNode,Fragment:_Fragment,openBlock:_openBlock,createElementBlock:_createElementBlock} = await importShared('vue');

const _sfc_main = {
  __name: 'Workspace',
  props: { pluginId: String, host: { type: Object, required: true } },
  setup(__props) {



return (_ctx, _cache) => {
  return (_openBlock(), _createElementBlock(_Fragment, null, [
    _createCommentVNode(" THESIS: 论坛自动化的操作工作台，配置与日常操作分开。\n  OWN-WORLD: 沿用 AWPulse 的 iOS 分组、系统字体与透明主题。\n  STORY: 启动或停止任务，检查回复、帖子和运行日志。\n  FIRST VIEWPORT: 工作台标题、操作分组和原生运行面板，执行按钮保持可见。\n  FORM: 现有 Operate 面板的指定扩展，无新视觉世界。\n  FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance "),
    _createVNode(Config, {
      "plugin-id": __props.pluginId,
      host: __props.host,
      workspace: ""
    }, null, 8, ["plugin-id", "host"])
  ], 64))
}
}

};

export { _sfc_main as default };
