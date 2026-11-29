import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import Config from './__federation_expose_Config-C8gf3QYl.js';

const {openBlock:_openBlock,createBlock:_createBlock} = await importShared('vue');

const _sfc_main = {
  __name: 'Workspace',
  props: { pluginId: { type: String, required: true }, host: { type: Object, required: true } },
  setup(__props) {

// Operate extension: existing maintenance console, repair workflow and history.
// Preserves iOS controls, transparent host tokens and explicit write confirmation.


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
