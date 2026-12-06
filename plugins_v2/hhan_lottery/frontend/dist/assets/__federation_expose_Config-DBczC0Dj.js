import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import { _ as _export_sfc, u as useHostUi, I as IosSettings, L as LotteryPanel, R as ReadPanel } from './ReadPanel-_I-tROjv.js';

const {resolveDynamicComponent:_resolveDynamicComponent,openBlock:_openBlock$4,createBlock:_createBlock$4,createCommentVNode:_createCommentVNode$4,renderSlot:_renderSlot} = await importShared('vue');


const {computed: computed$2} = await importShared('vue');


const _sfc_main$4 = {
  __name: 'HostField',
  props: {
  host: { type: Object, required: true }, spec: { type: Object, required: true },
  name: { type: String, required: true }, value: { default: undefined },
  error: { type: String, default: '' },
},
  emits: ['update'],
  setup(__props) {

const props = __props;

const control = computed$2(() => props.host.ui?.FieldInput);

return (_ctx, _cache) => {
  return (control.value)
    ? (_openBlock$4(), _createBlock$4(_resolveDynamicComponent(control.value), {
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

const {unref:_unref$2,openBlock:_openBlock$3,createBlock:_createBlock$3,createCommentVNode:_createCommentVNode$3,createElementVNode:_createElementVNode$3,toDisplayString:_toDisplayString$2,createTextVNode:_createTextVNode,normalizeClass:_normalizeClass$3,vModelCheckbox:_vModelCheckbox$1,withDirectives:_withDirectives$2,vModelSelect:_vModelSelect,vModelText:_vModelText$1,withCtx:_withCtx$2,createVNode:_createVNode$1,Fragment:_Fragment$2,createElementBlock:_createElementBlock$2} = await importShared('vue');


const _hoisted_1$3 = { class: "hh-bonus" };
const _hoisted_2$3 = { class: "hh-bonus-layout" };
const _hoisted_3$2 = { class: "hh-bonus-card" };
const _hoisted_4$2 = { class: "hh-bonus-section-head" };
const _hoisted_5$2 = ["disabled"];
const _hoisted_6$2 = { class: "hh-bonus-switch-row" };
const _hoisted_7$2 = { class: "hh-bonus-switch-row" };
const _hoisted_8$2 = { class: "hh-bonus-switch-row" };
const _hoisted_9$1 = { class: "hh-bonus-fields" };
const _hoisted_10$1 = { class: "hh-bonus-card hh-bonus-guide" };
const _hoisted_11 = { class: "hh-bonus-example" };
const _hoisted_12 = { class: "hh-bonus-example" };
const _hoisted_13 = ["disabled"];

const {onMounted: onMounted$2,reactive: reactive$2,ref: ref$3} = await importShared('vue');


const _sfc_main$3 = {
  __name: 'BonusPanel',
  props: { pluginId: String, host: { type: Object, required: true } },
  setup(__props) {

const props = __props;
const { LoadingState, ErrorState } = useHostUi(props.host);
const loadError = ref$3('');
const cfg = reactive$2({ message_style: 'poster', bonus_enabled: true, auto_confirm_bonus_transfer: false, notify_cookie_error: true, single_command: '.hh', batch_command: '.hhs', cooldown_seconds: 10, result_delete: 90 });
const loading = ref$3(true);
const saving = ref$3(false);
const checking = ref$3(false);

async function save() {
  saving.value = true;
  try {
    cfg.single_command = String(cfg.single_command || '.hh').trim() || '.hh';
    cfg.batch_command = String(cfg.batch_command || '.hhs').trim() || '.hhs';
    cfg.cooldown_seconds = Math.max(0, Math.min(Number(cfg.cooldown_seconds) || 0, 600));
    cfg.result_delete = Math.max(10, Math.min(Number(cfg.result_delete) || 90, 600));
    await props.host.saveConfig({ ...cfg, message_style: cfg.message_style === 'receipt' ? 'receipt' : 'poster' });
    props.host.toast.success('赠豆配置已保存');
  } catch (error) { props.host.toast.error('保存失败：' + (error.message || error)); }
  finally { saving.value = false; }
}

async function checkCookie() {
  checking.value = true;
  try {
    const result = await props.host.callApi('/bonus/cookie/check')
    ;(result.ok ? props.host.toast.success : props.host.toast.error)(result.message);
  } catch (error) { props.host.toast.error('检查失败：' + (error.message || error)); }
  finally { checking.value = false; }
}

async function load() {
  loading.value = true; loadError.value = '';
  try { Object.assign(cfg, await props.host.getConfig() || {}); cfg.message_style = cfg.message_style === 'receipt' ? 'receipt' : 'poster'; }
  catch (error) { loadError.value = error.message || String(error); props.host.toast.error('读取配置失败：' + loadError.value); }
  finally { loading.value = false; }
}
onMounted$2(load);

return (_ctx, _cache) => {
  return (_openBlock$3(), _createElementBlock$2("section", _hoisted_1$3, [
    (loading.value)
      ? (_openBlock$3(), _createBlock$3(_unref$2(LoadingState), {
          key: 0,
          label: "正在读取配置…"
        }))
      : (loadError.value)
        ? (_openBlock$3(), _createBlock$3(_unref$2(ErrorState), {
            key: 1,
            title: "配置读取失败",
            message: loadError.value,
            onRetry: load
          }, null, 8, ["message"]))
        : (_openBlock$3(), _createElementBlock$2(_Fragment$2, { key: 2 }, [
            _createElementVNode$3("header", null, [
              _cache[10] || (_cache[10] = _createElementVNode$3("div", null, [
                _createElementVNode$3("p", { class: "hh-bonus-eyebrow" }, "HHANCLUB"),
                _createElementVNode$3("h2", null, "赠豆助手"),
                _createElementVNode$3("p", null, "通过自己的用户账号发送命令，支持单人和批量赠送。")
              ], -1)),
              _createElementVNode$3("span", {
                class: _normalizeClass$3(["hh-bonus-badge", { on: cfg.bonus_enabled }])
              }, [
                _cache[9] || (_cache[9] = _createElementVNode$3("i", null, null, -1)),
                _createTextVNode(_toDisplayString$2(cfg.bonus_enabled ? '命令已启用' : '命令已停用'), 1)
              ], 2)
            ]),
            _createElementVNode$3("div", _hoisted_2$3, [
              _createElementVNode$3("section", _hoisted_3$2, [
                _createElementVNode$3("div", _hoisted_4$2, [
                  _cache[11] || (_cache[11] = _createElementVNode$3("div", null, [
                    _createElementVNode$3("h3", null, "命令设置"),
                    _createElementVNode$3("p", null, "修改后立即保存，下一条消息开始生效。")
                  ], -1)),
                  _createElementVNode$3("button", {
                    class: "hh-bonus-primary",
                    disabled: saving.value,
                    onClick: save
                  }, _toDisplayString$2(saving.value ? '保存中…' : '保存设置'), 9, _hoisted_5$2)
                ]),
                _createElementVNode$3("label", _hoisted_6$2, [
                  _cache[12] || (_cache[12] = _createElementVNode$3("span", null, [
                    _createElementVNode$3("b", null, "启用赠豆命令"),
                    _createElementVNode$3("small", null, "监听用户账号发出的匹配命令")
                  ], -1)),
                  _withDirectives$2(_createElementVNode$3("input", {
                    "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((cfg.bonus_enabled) = $event)),
                    type: "checkbox",
                    role: "switch"
                  }, null, 512), [
                    [_vModelCheckbox$1, cfg.bonus_enabled]
                  ]),
                  _cache[13] || (_cache[13] = _createElementVNode$3("span", {
                    class: "hh-bonus-track",
                    "aria-hidden": "true"
                  }, [
                    _createElementVNode$3("span")
                  ], -1))
                ]),
                _createElementVNode$3("label", _hoisted_7$2, [
                  _cache[14] || (_cache[14] = _createElementVNode$3("span", null, [
                    _createElementVNode$3("b", null, "自动确认憨豆转赠"),
                    _createElementVNode$3("small", null, "仅确认官方机器人 8780479105 对本账号赠豆命令发出的二次确认")
                  ], -1)),
                  _withDirectives$2(_createElementVNode$3("input", {
                    "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((cfg.auto_confirm_bonus_transfer) = $event)),
                    type: "checkbox",
                    role: "switch"
                  }, null, 512), [
                    [_vModelCheckbox$1, cfg.auto_confirm_bonus_transfer]
                  ]),
                  _cache[15] || (_cache[15] = _createElementVNode$3("span", {
                    class: "hh-bonus-track",
                    "aria-hidden": "true"
                  }, [
                    _createElementVNode$3("span")
                  ], -1))
                ]),
                _createElementVNode$3("label", _hoisted_8$2, [
                  _cache[16] || (_cache[16] = _createElementVNode$3("span", null, [
                    _createElementVNode$3("b", null, "Cookie 异常时通知"),
                    _createElementVNode$3("small", null, "登录态失效时通过平台通知提醒")
                  ], -1)),
                  _withDirectives$2(_createElementVNode$3("input", {
                    "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((cfg.notify_cookie_error) = $event)),
                    type: "checkbox",
                    role: "switch"
                  }, null, 512), [
                    [_vModelCheckbox$1, cfg.notify_cookie_error]
                  ]),
                  _cache[17] || (_cache[17] = _createElementVNode$3("span", {
                    class: "hh-bonus-track",
                    "aria-hidden": "true"
                  }, [
                    _createElementVNode$3("span")
                  ], -1))
                ]),
                _createElementVNode$3("div", _hoisted_9$1, [
                  _createElementVNode$3("label", null, [
                    _cache[19] || (_cache[19] = _createElementVNode$3("span", null, "消息样式", -1)),
                    _withDirectives$2(_createElementVNode$3("select", {
                      "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((cfg.message_style) = $event))
                    }, [...(_cache[18] || (_cache[18] = [
                      _createElementVNode$3("option", { value: "poster" }, "典藏海报", -1),
                      _createElementVNode$3("option", { value: "receipt" }, "简洁票据", -1)
                    ]))], 512), [
                      [_vModelSelect, cfg.message_style]
                    ]),
                    _cache[20] || (_cache[20] = _createElementVNode$3("small", null, "图片仅保留顶部摘要，正文在同条图注；长名单仅展示前几名与总数。", -1))
                  ]),
                  _createVNode$1(_sfc_main$4, {
                    host: __props.host,
                    name: "single_command",
                    spec: { type: 'string', label: '单人命令', placeholder: '.hh' },
                    value: cfg.single_command,
                    onUpdate: _cache[5] || (_cache[5] = $event => (cfg.single_command = $event))
                  }, {
                    default: _withCtx$2(() => [
                      _createElementVNode$3("label", null, [
                        _cache[21] || (_cache[21] = _createElementVNode$3("span", null, "单人命令", -1)),
                        _withDirectives$2(_createElementVNode$3("input", {
                          "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((cfg.single_command) = $event)),
                          type: "text",
                          placeholder: ".hh"
                        }, null, 512), [
                          [_vModelText$1, cfg.single_command]
                        ])
                      ])
                    ]),
                    _: 1
                  }, 8, ["host", "value"]),
                  _createElementVNode$3("label", null, [
                    _cache[22] || (_cache[22] = _createElementVNode$3("span", null, "批量命令", -1)),
                    _withDirectives$2(_createElementVNode$3("input", {
                      "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((cfg.batch_command) = $event)),
                      type: "text",
                      placeholder: ".hhs"
                    }, null, 512), [
                      [_vModelText$1, cfg.batch_command]
                    ])
                  ]),
                  _createElementVNode$3("label", null, [
                    _cache[24] || (_cache[24] = _createElementVNode$3("span", null, "赠送冷却", -1)),
                    _createElementVNode$3("div", null, [
                      _withDirectives$2(_createElementVNode$3("input", {
                        "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((cfg.cooldown_seconds) = $event)),
                        type: "number",
                        min: "0",
                        max: "600"
                      }, null, 512), [
                        [
                          _vModelText$1,
                          cfg.cooldown_seconds,
                          void 0,
                          { number: true }
                        ]
                      ]),
                      _cache[23] || (_cache[23] = _createElementVNode$3("em", null, "秒", -1))
                    ])
                  ]),
                  _createElementVNode$3("label", null, [
                    _cache[26] || (_cache[26] = _createElementVNode$3("span", null, "结果保留", -1)),
                    _createElementVNode$3("div", null, [
                      _withDirectives$2(_createElementVNode$3("input", {
                        "onUpdate:modelValue": _cache[8] || (_cache[8] = $event => ((cfg.result_delete) = $event)),
                        type: "number",
                        min: "10",
                        max: "600"
                      }, null, 512), [
                        [
                          _vModelText$1,
                          cfg.result_delete,
                          void 0,
                          { number: true }
                        ]
                      ]),
                      _cache[25] || (_cache[25] = _createElementVNode$3("em", null, "秒", -1))
                    ])
                  ])
                ])
              ]),
              _createElementVNode$3("aside", _hoisted_10$1, [
                _cache[29] || (_cache[29] = _createElementVNode$3("h3", null, "命令格式", -1)),
                _createElementVNode$3("div", _hoisted_11, [
                  _cache[27] || (_cache[27] = _createElementVNode$3("span", null, "单人赠送", -1)),
                  _createElementVNode$3("code", null, _toDisplayString$2(cfg.single_command || '.hh') + " Alice 100 感谢分享", 1)
                ]),
                _createElementVNode$3("div", _hoisted_12, [
                  _cache[28] || (_cache[28] = _createElementVNode$3("span", null, "批量赠送", -1)),
                  _createElementVNode$3("code", null, _toDisplayString$2(cfg.batch_command || '.hhs') + " Alice Bob 100 感谢", 1)
                ]),
                _cache[30] || (_cache[30] = _createElementVNode$3("ul", null, [
                  _createElementVNode$3("li", null, "站点最低赠送 100 憨豆"),
                  _createElementVNode$3("li", null, "批量任务最多 50 位用户"),
                  _createElementVNode$3("li", null, "自动确认只识别官方机器人和“确认赠送”按钮")
                ], -1)),
                _createElementVNode$3("button", {
                  class: "hh-bonus-secondary",
                  disabled: checking.value,
                  onClick: checkCookie
                }, _toDisplayString$2(checking.value ? '检查中…' : '检查平台 Cookie'), 9, _hoisted_13)
              ])
            ])
          ], 64))
  ]))
}
}

};
const BonusPanel = /*#__PURE__*/_export_sfc(_sfc_main$3, [['__scopeId',"data-v-4a395551"]]);

const {unref:_unref$1,openBlock:_openBlock$2,createBlock:_createBlock$2,createCommentVNode:_createCommentVNode$2,createElementVNode:_createElementVNode$2,toDisplayString:_toDisplayString$1,normalizeClass:_normalizeClass$2,vModelCheckbox:_vModelCheckbox,withDirectives:_withDirectives$1,vModelText:_vModelText,withCtx:_withCtx$1,createVNode:_createVNode,Fragment:_Fragment$1,createElementBlock:_createElementBlock$1} = await importShared('vue');


const _hoisted_1$2 = { class: "hh-activity" };
const _hoisted_2$2 = { class: "hh-activity-layout" };
const _hoisted_3$1 = { class: "hh-activity-settings" };
const _hoisted_4$1 = { class: "hh-activity-section-head" };
const _hoisted_5$1 = ["disabled"];
const _hoisted_6$1 = { class: "hh-activity-switch-row" };
const _hoisted_7$1 = { class: "hh-activity-switch-row" };
const _hoisted_8$1 = { class: "hh-activity-delay-fields" };

const {computed: computed$1,onMounted: onMounted$1,reactive: reactive$1,ref: ref$2} = await importShared('vue');


const _sfc_main$2 = {
  __name: 'ActivityPanel',
  props: { pluginId: String, host: { type: Object, required: true } },
  setup(__props) {

const props = __props;
const { LoadingState, ErrorState } = useHostUi(props.host);
const loadError = ref$2('');
const cfg = reactive$1({
  auto_grab_random_packet: false,
  auto_join_official_lottery: false,
  random_packet_delay_min: 1,
  random_packet_delay_max: 5,
});
const loading = ref$2(true);
const saving = ref$2(false);
const enabledCount = computed$1(() => Number(cfg.auto_grab_random_packet) + Number(cfg.auto_join_official_lottery));

async function save() {
  saving.value = true;
  try {
    cfg.random_packet_delay_min = Math.max(0, Math.min(Number(cfg.random_packet_delay_min) || 0, 3600));
    cfg.random_packet_delay_max = Math.max(0, Math.min(Number(cfg.random_packet_delay_max) || 0, 3600));
    if (cfg.random_packet_delay_min > cfg.random_packet_delay_max) {
      ;[cfg.random_packet_delay_min, cfg.random_packet_delay_max] = [cfg.random_packet_delay_max, cfg.random_packet_delay_min];
    }
    await props.host.saveConfig({ ...cfg });
    props.host.toast.success('红包抽奖配置已保存');
  } catch (error) {
    props.host.toast.error('保存失败：' + (error.message || error));
  } finally {
    saving.value = false;
  }
}

async function load() {
  loading.value = true; loadError.value = '';
  try {
    Object.assign(cfg, await props.host.getConfig() || {});
  } catch (error) {
    loadError.value = error.message || String(error);
    props.host.toast.error('读取配置失败：' + (error.message || error));
  } finally {
    loading.value = false;
  }
}
onMounted$1(load);

return (_ctx, _cache) => {
  return (_openBlock$2(), _createElementBlock$1("section", _hoisted_1$2, [
    (loading.value)
      ? (_openBlock$2(), _createBlock$2(_unref$1(LoadingState), {
          key: 0,
          label: "正在读取配置…"
        }))
      : (loadError.value)
        ? (_openBlock$2(), _createBlock$2(_unref$1(ErrorState), {
            key: 1,
            title: "配置读取失败",
            message: loadError.value,
            onRetry: load
          }, null, 8, ["message"]))
        : (_openBlock$2(), _createElementBlock$1(_Fragment$1, { key: 2 }, [
            _createElementVNode$2("header", null, [
              _cache[6] || (_cache[6] = _createElementVNode$2("div", null, [
                _createElementVNode$2("h2", null, "抢红包与抽奖"),
                _createElementVNode$2("p", null, "自动识别 HHanClub 官方机器人发布的口令活动，并使用当前 Telegram 账号参与。")
              ], -1)),
              _createElementVNode$2("span", {
                class: _normalizeClass$2(["hh-activity-status", { on: enabledCount.value > 0 }])
              }, _toDisplayString$1(enabledCount.value ? `已启用 ${enabledCount.value} 项` : '全部关闭'), 3)
            ]),
            _createElementVNode$2("div", _hoisted_2$2, [
              _createElementVNode$2("section", _hoisted_3$1, [
                _createElementVNode$2("div", _hoisted_4$1, [
                  _cache[7] || (_cache[7] = _createElementVNode$2("div", null, [
                    _createElementVNode$2("h3", null, "自动参与"),
                    _createElementVNode$2("p", null, "两个功能相互独立，默认均为关闭。")
                  ], -1)),
                  _createElementVNode$2("button", {
                    class: "hh-activity-primary",
                    disabled: saving.value,
                    onClick: save
                  }, _toDisplayString$1(saving.value ? '保存中…' : '保存设置'), 9, _hoisted_5$1)
                ]),
                _createElementVNode$2("label", _hoisted_6$1, [
                  _cache[8] || (_cache[8] = _createElementVNode$2("span", null, [
                    _createElementVNode$2("b", null, "自动抢红包"),
                    _createElementVNode$2("small", null, "支持“普通红包”和“随机红包”，提取完整领取口令后发送")
                  ], -1)),
                  _withDirectives$1(_createElementVNode$2("input", {
                    "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((cfg.auto_grab_random_packet) = $event)),
                    type: "checkbox",
                    role: "switch"
                  }, null, 512), [
                    [_vModelCheckbox, cfg.auto_grab_random_packet]
                  ]),
                  _cache[9] || (_cache[9] = _createElementVNode$2("span", {
                    class: "hh-activity-track",
                    "aria-hidden": "true"
                  }, [
                    _createElementVNode$2("span")
                  ], -1))
                ]),
                _createElementVNode$2("label", _hoisted_7$1, [
                  _cache[10] || (_cache[10] = _createElementVNode$2("span", null, [
                    _createElementVNode$2("b", null, "自动参加抽奖"),
                    _createElementVNode$2("small", null, "只参加状态为“进行中”的抽奖，提取活动原始口令后发送")
                  ], -1)),
                  _withDirectives$1(_createElementVNode$2("input", {
                    "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((cfg.auto_join_official_lottery) = $event)),
                    type: "checkbox",
                    role: "switch"
                  }, null, 512), [
                    [_vModelCheckbox, cfg.auto_join_official_lottery]
                  ]),
                  _cache[11] || (_cache[11] = _createElementVNode$2("span", {
                    class: "hh-activity-track",
                    "aria-hidden": "true"
                  }, [
                    _createElementVNode$2("span")
                  ], -1))
                ]),
                _createElementVNode$2("div", _hoisted_8$1, [
                  _createVNode(_sfc_main$4, {
                    host: __props.host,
                    name: "random_packet_delay_min",
                    spec: { type: 'number', label: '最短等待（秒）', min: 0, max: 3600, step: 0.5 },
                    value: cfg.random_packet_delay_min,
                    onUpdate: _cache[3] || (_cache[3] = $event => (cfg.random_packet_delay_min = $event))
                  }, {
                    default: _withCtx$1(() => [
                      _createElementVNode$2("label", null, [
                        _cache[13] || (_cache[13] = _createElementVNode$2("span", null, "最短等待", -1)),
                        _createElementVNode$2("div", null, [
                          _withDirectives$1(_createElementVNode$2("input", {
                            "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((cfg.random_packet_delay_min) = $event)),
                            type: "number",
                            min: "0",
                            max: "3600",
                            step: "0.5"
                          }, null, 512), [
                            [
                              _vModelText,
                              cfg.random_packet_delay_min,
                              void 0,
                              { number: true }
                            ]
                          ]),
                          _cache[12] || (_cache[12] = _createElementVNode$2("em", null, "秒", -1))
                        ])
                      ])
                    ]),
                    _: 1
                  }, 8, ["host", "value"]),
                  _createVNode(_sfc_main$4, {
                    host: __props.host,
                    name: "random_packet_delay_max",
                    spec: { type: 'number', label: '最长等待（秒）', min: 0, max: 3600, step: 0.5 },
                    value: cfg.random_packet_delay_max,
                    onUpdate: _cache[5] || (_cache[5] = $event => (cfg.random_packet_delay_max = $event))
                  }, {
                    default: _withCtx$1(() => [
                      _createElementVNode$2("label", null, [
                        _cache[15] || (_cache[15] = _createElementVNode$2("span", null, "最长等待", -1)),
                        _createElementVNode$2("div", null, [
                          _withDirectives$1(_createElementVNode$2("input", {
                            "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((cfg.random_packet_delay_max) = $event)),
                            type: "number",
                            min: "0",
                            max: "3600",
                            step: "0.5"
                          }, null, 512), [
                            [
                              _vModelText,
                              cfg.random_packet_delay_max,
                              void 0,
                              { number: true }
                            ]
                          ]),
                          _cache[14] || (_cache[14] = _createElementVNode$2("em", null, "秒", -1))
                        ])
                      ])
                    ]),
                    _: 1
                  }, 8, ["host", "value"])
                ])
              ]),
              _cache[16] || (_cache[16] = _createElementVNode$2("aside", { class: "hh-activity-guide" }, [
                _createElementVNode$2("h3", null, "识别规则"),
                _createElementVNode$2("ul", null, [
                  _createElementVNode$2("li", null, "仅接受官方机器人 8780479105 的直接消息或 Telegram 原生转发消息"),
                  _createElementVNode$2("li", null, "不会根据正文中的机器人名称判断，避免伪造活动误触发"),
                  _createElementVNode$2("li", null, "已领完、已过期红包和非进行中抽奖会自动跳过"),
                  _createElementVNode$2("li", null, "同一账号在同一群的同一活动只参与一次，消息编辑不会重复参与")
                ]),
                _createElementVNode$2("p", { class: "hh-activity-note" }, "等待时间同时用于红包和抽奖。设置为 0 可立即发送口令。")
              ], -1))
            ])
          ], 64))
  ]))
}
}

};
const ActivityPanel = /*#__PURE__*/_export_sfc(_sfc_main$2, [['__scopeId',"data-v-32aeb256"]]);

const {unref:_unref,openBlock:_openBlock$1,createBlock:_createBlock$1,createCommentVNode:_createCommentVNode$1,createElementVNode:_createElementVNode$1,toDisplayString:_toDisplayString,vModelRadio:_vModelRadio,withDirectives:_withDirectives,normalizeClass:_normalizeClass$1,vModelDynamic:_vModelDynamic,createElementBlock:_createElementBlock,Fragment:_Fragment} = await importShared('vue');


const _hoisted_1$1 = { class: "hh-cookie" };
const _hoisted_2$1 = { class: "hh-cookie-source-badge" };
const _hoisted_3 = {
  class: "hh-cookie-source-grid",
  role: "radiogroup",
  "aria-label": "Cookie 来源"
};
const _hoisted_4 = { class: "hh-cookie-card-head" };
const _hoisted_5 = ["disabled"];
const _hoisted_6 = { class: "hh-cookie-secret-field" };
const _hoisted_7 = ["type", "disabled"];
const _hoisted_8 = ["disabled", "aria-label"];
const _hoisted_9 = ["disabled"];
const _hoisted_10 = ["disabled"];

const {computed,onMounted,reactive,ref: ref$1} = await importShared('vue');


const _sfc_main$1 = {
  __name: 'CookiePanel',
  props: { pluginId: String, host: { type: Object, required: true } },
  setup(__props) {

const props = __props;
const { LoadingState, ErrorState, confirm } = useHostUi(props.host);
const loadError = ref$1('');
const cfg = reactive({ cookie_source: 'platform', manual_cookie: '' });
const loading = ref$1(true);
const saving = ref$1(false);
const checking = ref$1(false);
const cookieVisible = ref$1(false);
const checked = ref$1(null);
const hasManual = computed(() => Boolean(String(cfg.manual_cookie || '').trim()));

async function save(showToast = true) {
  saving.value = true;
  try {
    cfg.cookie_source = cfg.cookie_source === 'manual' ? 'manual' : 'platform';
    cfg.manual_cookie = String(cfg.manual_cookie || '').trim().replace(/^cookie:\s*/i, '');
    if (cfg.cookie_source === 'manual' && !cfg.manual_cookie) throw new Error('请先填写手动 Cookie')
    await props.host.saveConfig({ ...cfg });
    checked.value = null;
    if (showToast) props.host.toast.success('登录设置已保存');
    return true
  } catch (error) { props.host.toast.error('保存失败：' + (error.message || error)); return false }
  finally { saving.value = false; }
}

async function check() {
  checking.value = true;
  try {
    if (!await save(false)) return
    const result = await props.host.callApi('/auth/check');
    checked.value = result
    ;(result.ok ? props.host.toast.success : props.host.toast.error)(result.message);
  } catch (_) { checked.value = { ok: false, message: '登录设置未通过检查' }; }
  finally { checking.value = false; }
}

async function clearManual() {
  if (!await confirm({ title: '清空已保存的手动 Cookie？', message: '清空后将切换为读取平台 Cookie。', confirmText: '清空手动 Cookie', danger: true })) return
  cfg.manual_cookie = '';
  if (cfg.cookie_source === 'manual') cfg.cookie_source = 'platform';
  try { await props.host.saveConfig({ ...cfg }); checked.value = null; props.host.toast.success('手动 Cookie 已清空，已切换到平台读取'); }
  catch (error) { props.host.toast.error('清空失败：' + (error.message || error)); }
}

async function load() {
  loading.value = true; loadError.value = '';
  try { const saved = await props.host.getConfig() || {}; if (saved.manual_cookie === '********') saved.manual_cookie = await props.host.revealSecret('manual_cookie'); Object.assign(cfg, saved); }
  catch (error) { loadError.value = error.message || String(error); props.host.toast.error('读取登录设置失败：' + loadError.value); }
  finally { loading.value = false; }
}
onMounted(load);

return (_ctx, _cache) => {
  return (_openBlock$1(), _createElementBlock("section", _hoisted_1$1, [
    (loading.value)
      ? (_openBlock$1(), _createBlock$1(_unref(LoadingState), {
          key: 0,
          label: "正在读取登录设置…"
        }))
      : (loadError.value)
        ? (_openBlock$1(), _createBlock$1(_unref(ErrorState), {
            key: 1,
            title: "登录设置读取失败",
            message: loadError.value,
            onRetry: load
          }, null, 8, ["message"]))
        : (_openBlock$1(), _createElementBlock(_Fragment, { key: 2 }, [
            _createElementVNode$1("header", null, [
              _cache[5] || (_cache[5] = _createElementVNode$1("div", null, [
                _createElementVNode$1("p", { class: "hh-cookie-eyebrow" }, "ACCOUNT ACCESS"),
                _createElementVNode$1("h2", null, "登录设置"),
                _createElementVNode$1("p", null, "选择憨憨小助手访问 HHanClub 时使用的 Cookie 来源。")
              ], -1)),
              _createElementVNode$1("span", _hoisted_2$1, _toDisplayString(cfg.cookie_source === 'manual' ? '手动 Cookie' : '平台同步'), 1)
            ]),
            _createElementVNode$1("div", _hoisted_3, [
              _createElementVNode$1("label", {
                class: _normalizeClass$1({ selected: cfg.cookie_source === 'platform' })
              }, [
                _withDirectives(_createElementVNode$1("input", {
                  "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((cfg.cookie_source) = $event)),
                  type: "radio",
                  value: "platform"
                }, null, 512), [
                  [_vModelRadio, cfg.cookie_source]
                ]),
                _cache[6] || (_cache[6] = _createElementVNode$1("span", { class: "hh-cookie-radio-dot" }, null, -1)),
                _cache[7] || (_cache[7] = _createElementVNode$1("span", null, [
                  _createElementVNode$1("b", null, "从平台读取"),
                  _createElementVNode$1("small", null, "使用 AWBotHub 已同步的 hhanclub.net Cookie")
                ], -1))
              ], 2),
              _createElementVNode$1("label", {
                class: _normalizeClass$1({ selected: cfg.cookie_source === 'manual' })
              }, [
                _withDirectives(_createElementVNode$1("input", {
                  "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((cfg.cookie_source) = $event)),
                  type: "radio",
                  value: "manual"
                }, null, 512), [
                  [_vModelRadio, cfg.cookie_source]
                ]),
                _cache[8] || (_cache[8] = _createElementVNode$1("span", { class: "hh-cookie-radio-dot" }, null, -1)),
                _cache[9] || (_cache[9] = _createElementVNode$1("span", null, [
                  _createElementVNode$1("b", null, "手动填写"),
                  _createElementVNode$1("small", null, "使用下方保存的 Cookie，适合平台同步不可用时")
                ], -1))
              ], 2)
            ]),
            _createElementVNode$1("section", {
              class: _normalizeClass$1(["hh-cookie-card", { inactive: cfg.cookie_source !== 'manual' }])
            }, [
              _createElementVNode$1("div", _hoisted_4, [
                _cache[10] || (_cache[10] = _createElementVNode$1("div", null, [
                  _createElementVNode$1("h3", null, "手动 Cookie"),
                  _createElementVNode$1("p", null, "从浏览器开发者工具复制完整 Cookie 值，不需要填写“Cookie:”前缀。")
                ], -1)),
                _createElementVNode$1("button", {
                  class: "hh-cookie-text-danger",
                  disabled: !hasManual.value,
                  onClick: clearManual
                }, "清空", 8, _hoisted_5)
              ]),
              _createElementVNode$1("div", _hoisted_6, [
                _withDirectives(_createElementVNode$1("input", {
                  "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((cfg.manual_cookie) = $event)),
                  type: cookieVisible.value ? 'text' : 'password',
                  autocomplete: "off",
                  spellcheck: "false",
                  placeholder: "name=value; name2=value2",
                  disabled: cfg.cookie_source !== 'manual'
                }, null, 8, _hoisted_7), [
                  [_vModelDynamic, cfg.manual_cookie]
                ]),
                _createElementVNode$1("button", {
                  type: "button",
                  disabled: !hasManual.value,
                  "aria-label": cookieVisible.value ? '隐藏 Cookie' : '显示 Cookie',
                  onClick: _cache[3] || (_cache[3] = $event => (cookieVisible.value = !cookieVisible.value))
                }, [...(_cache[11] || (_cache[11] = [
                  _createElementVNode$1("svg", {
                    viewBox: "0 0 24 24",
                    "aria-hidden": "true"
                  }, [
                    _createElementVNode$1("path", { d: "M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" }),
                    _createElementVNode$1("circle", {
                      cx: "12",
                      cy: "12",
                      r: "3"
                    })
                  ], -1)
                ]))], 8, _hoisted_8)
              ]),
              _cache[12] || (_cache[12] = _createElementVNode$1("p", { class: "hh-cookie-security" }, "Cookie 相当于账号登录凭证。请勿发送给他人，建议定期更新。", -1))
            ], 2),
            (checked.value)
              ? (_openBlock$1(), _createElementBlock("div", {
                  key: 0,
                  class: _normalizeClass$1(["hh-cookie-result", checked.value.ok ? 'hh-cookie-success' : 'hh-cookie-danger'])
                }, [
                  _createElementVNode$1("b", null, _toDisplayString(checked.value.ok ? '连接正常' : '连接失败'), 1),
                  _createElementVNode$1("span", null, _toDisplayString(checked.value.message), 1)
                ], 2))
              : _createCommentVNode$1("", true),
            _createElementVNode$1("footer", null, [
              _createElementVNode$1("button", {
                class: "hh-cookie-primary",
                disabled: saving.value || checking.value,
                onClick: _cache[4] || (_cache[4] = $event => (save()))
              }, _toDisplayString(saving.value ? '保存中…' : '保存设置'), 9, _hoisted_9),
              _createElementVNode$1("button", {
                class: "hh-cookie-secondary",
                disabled: saving.value || checking.value,
                onClick: check
              }, _toDisplayString(checking.value ? '检查中…' : '保存并检查连接'), 9, _hoisted_10)
            ])
          ], 64))
  ]))
}
}

};
const CookiePanel = /*#__PURE__*/_export_sfc(_sfc_main$1, [['__scopeId',"data-v-aa43022d"]]);

const {normalizeClass:_normalizeClass,createElementVNode:_createElementVNode,openBlock:_openBlock,createBlock:_createBlock,createCommentVNode:_createCommentVNode,withCtx:_withCtx} = await importShared('vue');


const _hoisted_1 = { class: "hh-config" };
const _hoisted_2 = {
  class: "hh-config-tabs",
  "aria-label": "插件功能"
};

const {ref} = await importShared('vue');


const _sfc_main = {
  __name: 'Config',
  props: { pluginId: { type: String, required: true }, host: { type: Object, required: true } },
  setup(__props) {


const tab = ref('bonus');

return (_ctx, _cache) => {
  return (_openBlock(), _createBlock(IosSettings, null, {
    default: _withCtx(() => [
      _createElementVNode("div", _hoisted_1, [
        _createElementVNode("nav", _hoisted_2, [
          _createElementVNode("button", {
            class: _normalizeClass({ active: tab.value === 'bonus' }),
            onClick: _cache[0] || (_cache[0] = $event => (tab.value = 'bonus'))
          }, "赠豆", 2),
          _createElementVNode("button", {
            class: _normalizeClass({ active: tab.value === 'activity' }),
            onClick: _cache[1] || (_cache[1] = $event => (tab.value = 'activity'))
          }, "抢红包/抽奖", 2),
          _createElementVNode("button", {
            class: _normalizeClass({ active: tab.value === 'lottery' }),
            onClick: _cache[2] || (_cache[2] = $event => (tab.value = 'lottery'))
          }, "幸运转盘", 2),
          _createElementVNode("button", {
            class: _normalizeClass({ active: tab.value === 'read' }),
            onClick: _cache[3] || (_cache[3] = $event => (tab.value = 'read'))
          }, "消息管理", 2),
          _createElementVNode("button", {
            class: _normalizeClass({ active: tab.value === 'auth' }),
            onClick: _cache[4] || (_cache[4] = $event => (tab.value = 'auth'))
          }, "登录设置", 2)
        ]),
        (tab.value === 'bonus')
          ? (_openBlock(), _createBlock(BonusPanel, {
              key: 0,
              "plugin-id": __props.pluginId,
              host: __props.host
            }, null, 8, ["plugin-id", "host"]))
          : (tab.value === 'activity')
            ? (_openBlock(), _createBlock(ActivityPanel, {
                key: 1,
                "plugin-id": __props.pluginId,
                host: __props.host
              }, null, 8, ["plugin-id", "host"]))
            : (tab.value === 'lottery')
              ? (_openBlock(), _createBlock(LotteryPanel, {
                  key: 2,
                  "plugin-id": __props.pluginId,
                  host: __props.host
                }, null, 8, ["plugin-id", "host"]))
              : (tab.value === 'read')
                ? (_openBlock(), _createBlock(ReadPanel, {
                    key: 3,
                    "plugin-id": __props.pluginId,
                    host: __props.host
                  }, null, 8, ["plugin-id", "host"]))
                : (_openBlock(), _createBlock(CookiePanel, {
                    key: 4,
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
const Config = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-0c6bebae"]]);

export { Config as default };
