import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import Config from './__federation_expose_Config-BDam4u7A.js';

const {openBlock:_openBlock,createBlock:_createBlock} = await importShared('vue');

const _sfc_main = {
  __name: 'Workspace',
  props: { pluginId: { type: String, required: true }, host: { type: Object, required: true } },
  setup(__props) {

// THESIS: Operate existing subscription results, not a settings-only landing.
// OWN-WORLD: Existing iOS grouped controls and host transparent theme tokens.
// STORY: Results first, subscriptions second, saved connection settings separate.
// FIRST VIEWPORT: Workbench heading, local navigation and existing history table.
// FORM: Narrow extension of the established configuration/operations surface.


return (_ctx, _cache) => {
  return (_openBlock(), _createBlock(Config, {
    "plugin-id": __props.pluginId,
    host: __props.host,
    workspace: ""
  }, null, 8, ["plugin-id", "host"]))
}
}

};

export { _sfc_main as default };
