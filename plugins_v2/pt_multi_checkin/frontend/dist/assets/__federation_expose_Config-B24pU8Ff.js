import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import { _ as _export_sfc, u as useHostUi, I as IosSettings } from './hostUi-BENAqT8v.js';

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

const {createElementVNode:_createElementVNode,toDisplayString:_toDisplayString,createTextVNode:_createTextVNode,vModelCheckbox:_vModelCheckbox,withDirectives:_withDirectives,vModelText:_vModelText,withCtx:_withCtx,createVNode:_createVNode,openBlock:_openBlock,createElementBlock:_createElementBlock,createCommentVNode:_createCommentVNode,normalizeClass:_normalizeClass,normalizeStyle:_normalizeStyle,renderList:_renderList,Fragment:_Fragment,unref:_unref,createBlock:_createBlock} = await importShared('vue');


const _hoisted_1 = {
  key: 0,
  class: "pt-ios"
};
const _hoisted_2 = { class: "pt-ios-mast" };
const _hoisted_3 = { class: "pt-ios-title-block" };
const _hoisted_4 = { class: "pt-ios-mast-actions" };
const _hoisted_5 = ["disabled"];
const _hoisted_6 = ["disabled"];
const _hoisted_7 = {
  class: "pt-ios-control-rail",
  "aria-label": "签到设置"
};
const _hoisted_8 = { class: "pt-ios-toggles" };
const _hoisted_9 = { class: "pt-ios-toggle" };
const _hoisted_10 = { class: "pt-ios-toggle" };
const _hoisted_11 = { class: "pt-ios-toggle" };
const _hoisted_12 = { class: "pt-ios-schedule-fields" };
const _hoisted_13 = { class: "pt-ios-time-field" };
const _hoisted_14 = { class: "pt-ios-time-field" };
const _hoisted_15 = { class: "pt-ios-unit-field" };
const _hoisted_16 = ["aria-describedby", "aria-invalid"];
const _hoisted_17 = {
  key: 0,
  id: "failed-retry-error",
  class: "pt-ios-retry-note pt-ios-retry-error",
  role: "alert"
};
const _hoisted_18 = {
  key: 0,
  class: "pt-ios-run-status",
  "aria-live": "polite"
};
const _hoisted_19 = { class: "pt-ios-progress" };
const _hoisted_20 = { class: "pt-ios-sites-panel" };
const _hoisted_21 = { class: "pt-ios-section-head" };
const _hoisted_22 = { class: "pt-ios-section-actions" };
const _hoisted_23 = { class: "pt-ios-group-title" };
const _hoisted_24 = ["onClick"];
const _hoisted_25 = { class: "pt-ios-site-chips" };
const _hoisted_26 = ["value"];
const _hoisted_27 = { class: "pt-ios-site-badge" };
const _hoisted_28 = { class: "pt-ios-site-copy" };
const _hoisted_29 = { class: "pt-ios-site-name" };
const _hoisted_30 = { key: 0 };
const _hoisted_31 = ["title"];
const _hoisted_32 = {
  key: 0,
  class: "pt-ios-piggo-login",
  "aria-labelledby": "piggo-login-title"
};
const _hoisted_33 = { class: "pt-ios-piggo-fields" };
const _hoisted_34 = { for: "piggo-username" };
const _hoisted_35 = ["disabled"];
const _hoisted_36 = { for: "piggo-password" };
const _hoisted_37 = ["disabled", "placeholder"];
const _hoisted_38 = { class: "pt-ios-custom-sites" };
const _hoisted_39 = {
  key: 0,
  class: "pt-ios-custom-list"
};
const _hoisted_40 = ["onUpdate:modelValue"];
const _hoisted_41 = ["onUpdate:modelValue"];
const _hoisted_42 = ["onClick"];
const _hoisted_43 = { class: "pt-ios-save-bar" };
const _hoisted_44 = ["disabled"];
const _hoisted_45 = { class: "pt-ios-history-panel" };
const _hoisted_46 = { class: "pt-ios-section-head" };
const _hoisted_47 = ["disabled"];
const _hoisted_48 = {
  key: 0,
  class: "pt-ios-history"
};
const _hoisted_49 = { class: "pt-ios-history-panel pt-ios-log-panel" };
const _hoisted_50 = { class: "pt-ios-section-head" };
const _hoisted_51 = ["disabled"];
const _hoisted_52 = {
  key: 0,
  class: "pt-ios-runtime-logs"
};

const {computed,onBeforeUnmount,onMounted,reactive,ref} = await importShared('vue');


const _sfc_main = {
  __name: 'Config',
  props: { pluginId: { type: String, required: true }, host: { type: Object, required: true } },
  setup(__props) {

const props = __props;
const { LoadingState, ErrorState, EmptyState, confirm } = useHostUi(props.host);
const config = reactive({ auto_checkin: true, notify_result: true, headless: true, checkin_hour: 8, checkin_minute: 10, u2_checkin_hour: 9, u2_checkin_minute: 0, retry_count: 2, retry_interval: 20, failed_retry_count: 3, tjupt_ai_assist: true, tjupt_confirm_timeout: 300, selected_sites: [], custom_sites: [], piggo_username: '', piggo_password: '' });
const sites = ref([]), history = ref([]), logs = ref([]), cookieState = reactive({});
const status = reactive({ running: false, current: '', phase: '', message: '', completed: 0, total: 0, finished_at: '' });
const loading = ref(true), loadingError = ref(''), saving = ref(false), checking = ref(false);
const failedRetryInput = ref(null), failedRetryError = ref('');
let timer;
const groups = computed(() => Object.entries(sites.value.reduce((all, site) => ((all[site.group] ||= []).push(site), all), {})));
const progress = computed(() => status.total ? Math.round(status.completed / status.total * 100) : 0);
const piggoSelected = computed(() => sites.value.some(site => config.selected_sites.includes(site.key) && ['piggo.me', 'www.piggo.me'].includes(site.domain)));

function withoutLegacyPiggoToken(values) {
  const cleaned = { ...values };
  delete cleaned.piggo_token;
  return cleaned
}
async function saveValues(values) {
  const payload = withoutLegacyPiggoToken(values);
  const result = await props.host.saveConfig(payload);
  if (result?.ok === false) throw new Error(result.message || '配置未保存，请重试')
  // 已保存掩码照常提交以保留原密码；保存成功后不在页面状态中留存明文。
  config.piggo_password = (result?.values?.piggo_password ?? payload.piggo_password) ? '********' : '';
}

function withTimeout(promise, label, timeout = 12000) {
  return Promise.race([promise, new Promise((_, reject) => setTimeout(() => reject(new Error(`${label}超时，请确认插件已启用并重新加载`)), timeout))])
}
async function refresh() {
  const [statusResult, historyResult, logsResult] = await Promise.allSettled([
    withTimeout(props.host.callApi('/status'), '读取运行状态'),
    withTimeout(props.host.callApi('/history'), '读取运行记录'),
    withTimeout(props.host.callApi('/logs'), '读取运行日志'),
  ]);
  if (statusResult.status === 'fulfilled') Object.assign(status, statusResult.value);
  if (historyResult.status === 'fulfilled') history.value = historyResult.value.items || [];
  if (logsResult.status === 'fulfilled') logs.value = logsResult.value.items || [];
  if (status.running && !timer) timer = setInterval(refresh, 2500);
  if (!status.running && timer) { clearInterval(timer); timer = null; }
}
async function load() {
  loading.value = true; loadingError.value = '';
  try {
    const [saved, meta] = await Promise.all([
      withTimeout(props.host.getConfig(), '读取插件配置'),
      withTimeout(props.host.callApi('/meta'), '读取签到站点'),
    ]);
    Object.assign(config, withoutLegacyPiggoToken(meta.defaults), withoutLegacyPiggoToken(saved));
    if (config.failed_retry_count == null) config.failed_retry_count = 3;
    sites.value = meta.sites || [];
    if (!Array.isArray(config.selected_sites)) config.selected_sites = sites.value.map(site => site.key);
    const customKeys = sites.value.filter(site => site.group === '通用签到').map(site => site.key);
    if (customKeys.length && !customKeys.some(key => config.selected_sites.includes(key))) config.selected_sites.push(...customKeys);
    await refresh();
  } catch (error) { loadingError.value = error.message || String(error); props.host.toast.error(`读取失败：${loadingError.value}`); }
  finally { loading.value = false; }
}
async function save() {
  saving.value = true;
  try {
    if (!Number.isInteger(config.failed_retry_count) || config.failed_retry_count < 0 || config.failed_retry_count > 10) {
      failedRetryError.value = '失败后补签次数请填写 0～10 的整数，0 表示关闭补签。';
      failedRetryInput.value?.focus();
      throw new Error(failedRetryError.value)
    }
    failedRetryError.value = '';
    await saveValues({ ...config, piggo_username: config.piggo_username.trim(), selected_sites: [...config.selected_sites] });
    // 保存后重新取一次元数据，拿到后端为通用站点生成的稳定 key，并持久化选择状态。
    const meta = await props.host.callApi('/meta');
    sites.value = meta.sites || sites.value;
    const customKeys = sites.value.filter(site => site.group === '通用签到').map(site => site.key);
    const merged = [...new Set([...config.selected_sites, ...customKeys])];
    if (merged.length !== config.selected_sites.length) {
      config.selected_sites = merged;
      await saveValues({ ...config, selected_sites: merged });
    }
    props.host.toast.success('配置已保存');
  }
  catch (error) { props.host.toast.error(`保存失败：${error.message || error}`); }
  finally { saving.value = false; }
}
async function run() {
  const result = await props.host.callApi('/run', { method: 'POST' });
  result.ok ? props.host.toast.success(result.message) : props.host.toast.error(result.message);
  await refresh(); if (!timer) timer = setInterval(refresh, 2500);
}
async function checkCookies() {
  checking.value = true;
  try {
    Object.keys(cookieState).forEach(key => delete cookieState[key]);
    const data = await props.host.callApi('/cookies/check', { method: 'POST', body: { selected_sites: [...config.selected_sites] } })
    ;(data.items || []).forEach(item => { cookieState[item.key] = item; });
    props.host.toast[data.ok ? 'success' : 'warning'](data.ok ? '所选站点凭证已填写，实际有效性将在签到时验证' : (data.message || '部分站点缺少登录凭证，请查看站点提示'));
  }
  catch (error) { props.host.toast.error(`检查失败：${error.message || error}`); }
  finally { checking.value = false; }
}
function toggleGroup(items, enabled) { const keys = new Set(config.selected_sites); items.forEach(site => enabled ? keys.add(site.key) : keys.delete(site.key)); config.selected_sites = [...keys]; }
function addCustomSite() {
  if (!Array.isArray(config.custom_sites)) config.custom_sites = [];
  config.custom_sites.push({ name: '', url: '' });
}
function removeCustomSite(index) {
  config.custom_sites[index];
  const old = sites.value.filter(site => site.group === '通用签到')[index];
  if (old) config.selected_sites = config.selected_sites.filter(key => key !== old.key);
  config.custom_sites.splice(index, 1);
}
async function clearHistory() { if (!await confirm({ title: '清空签到记录？', message: '仅删除运行记录，不会更改站点设置。', confirmText: '清空记录', danger: true })) return; const result = await props.host.callApi('/history/clear', { method: 'POST' }); if (result.ok) { history.value = []; props.host.toast.success(result.message); } }
async function clearLogs() { if (!await confirm({ title: '清空运行日志？', message: '清空后无法恢复。', confirmText: '清空日志', danger: true })) return; const result = await props.host.callApi('/logs/clear', { method: 'POST' }); if (result.ok) { props.host.toast.success(result.message); await refresh(); } }
onMounted(load); onBeforeUnmount(() => timer && clearInterval(timer));

return (_ctx, _cache) => {
  return (_openBlock(), _createBlock(IosSettings, null, {
    default: _withCtx(() => [
      (!loading.value && !loadingError.value)
        ? (_openBlock(), _createElementBlock("main", _hoisted_1, [
            _createElementVNode("header", _hoisted_2, [
              _createElementVNode("div", _hoisted_3, [
                _cache[19] || (_cache[19] = _createElementVNode("span", {
                  class: "pt-ios-brand-mark",
                  "aria-hidden": "true"
                }, "PT", -1)),
                _createElementVNode("div", null, [
                  _cache[18] || (_cache[18] = _createElementVNode("h2", null, "多站签到", -1)),
                  _createElementVNode("p", null, [
                    _cache[17] || (_cache[17] = _createTextVNode("平台 Cookie 自动同步 · 猪猪支持账号登录 · 已选择 ", -1)),
                    _createElementVNode("b", null, _toDisplayString(config.selected_sites.length), 1),
                    _createTextVNode(" / " + _toDisplayString(sites.value.length) + " 个站点", 1)
                  ])
                ])
              ]),
              _createElementVNode("div", _hoisted_4, [
                _createElementVNode("button", {
                  type: "button",
                  class: "pt-ios-button pt-ios-quiet",
                  disabled: checking.value || !config.selected_sites.length,
                  onClick: checkCookies
                }, [
                  _cache[20] || (_cache[20] = _createElementVNode("span", {
                    class: "pt-ios-button-icon",
                    "aria-hidden": "true"
                  }, null, -1)),
                  _createTextVNode(_toDisplayString(checking.value ? '正在检查' : '检查凭证'), 1)
                ], 8, _hoisted_5),
                _createElementVNode("button", {
                  type: "button",
                  class: "pt-ios-button pt-ios-primary",
                  disabled: status.running || !config.selected_sites.length,
                  onClick: run
                }, [
                  _cache[21] || (_cache[21] = _createElementVNode("span", {
                    class: "pt-ios-play",
                    "aria-hidden": "true"
                  }, null, -1)),
                  _createTextVNode(_toDisplayString(status.running ? '签到进行中' : '立即签到'), 1)
                ], 8, _hoisted_6)
              ])
            ]),
            _createElementVNode("section", _hoisted_7, [
              _createElementVNode("div", _hoisted_8, [
                _createElementVNode("label", _hoisted_9, [
                  _withDirectives(_createElementVNode("input", {
                    "onUpdate:modelValue": _cache[0] || (_cache[0] = $event => ((config.auto_checkin) = $event)),
                    type: "checkbox",
                    role: "switch"
                  }, null, 512), [
                    [_vModelCheckbox, config.auto_checkin]
                  ]),
                  _cache[22] || (_cache[22] = _createElementVNode("i", null, null, -1)),
                  _cache[23] || (_cache[23] = _createElementVNode("span", null, "自动签到", -1))
                ]),
                _createElementVNode("label", _hoisted_10, [
                  _withDirectives(_createElementVNode("input", {
                    "onUpdate:modelValue": _cache[1] || (_cache[1] = $event => ((config.notify_result) = $event)),
                    type: "checkbox",
                    role: "switch"
                  }, null, 512), [
                    [_vModelCheckbox, config.notify_result]
                  ]),
                  _cache[24] || (_cache[24] = _createElementVNode("i", null, null, -1)),
                  _cache[25] || (_cache[25] = _createElementVNode("span", null, "结果推送", -1))
                ]),
                _createElementVNode("label", _hoisted_11, [
                  _withDirectives(_createElementVNode("input", {
                    "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((config.headless) = $event)),
                    type: "checkbox",
                    role: "switch"
                  }, null, 512), [
                    [_vModelCheckbox, config.headless]
                  ]),
                  _cache[26] || (_cache[26] = _createElementVNode("i", null, null, -1)),
                  _cache[27] || (_cache[27] = _createElementVNode("span", null, "浏览器静默运行", -1))
                ])
              ]),
              _createElementVNode("div", _hoisted_12, [
                _createElementVNode("label", null, [
                  _cache[29] || (_cache[29] = _createElementVNode("span", null, "其他站点执行", -1)),
                  _createElementVNode("span", _hoisted_13, [
                    _withDirectives(_createElementVNode("input", {
                      "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((config.checkin_hour) = $event)),
                      "aria-label": "其他站点执行小时",
                      type: "number",
                      min: "0",
                      max: "23"
                    }, null, 512), [
                      [
                        _vModelText,
                        config.checkin_hour,
                        void 0,
                        { number: true }
                      ]
                    ]),
                    _cache[28] || (_cache[28] = _createElementVNode("b", null, ":", -1)),
                    _withDirectives(_createElementVNode("input", {
                      "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((config.checkin_minute) = $event)),
                      "aria-label": "其他站点执行分钟",
                      type: "number",
                      min: "0",
                      max: "59"
                    }, null, 512), [
                      [
                        _vModelText,
                        config.checkin_minute,
                        void 0,
                        { number: true }
                      ]
                    ])
                  ])
                ]),
                _createElementVNode("label", null, [
                  _cache[31] || (_cache[31] = _createElementVNode("span", null, "U2 执行（≥09:00）", -1)),
                  _createElementVNode("span", _hoisted_14, [
                    _withDirectives(_createElementVNode("input", {
                      "onUpdate:modelValue": _cache[5] || (_cache[5] = $event => ((config.u2_checkin_hour) = $event)),
                      "aria-label": "U2 执行小时",
                      type: "number",
                      min: "9",
                      max: "23"
                    }, null, 512), [
                      [
                        _vModelText,
                        config.u2_checkin_hour,
                        void 0,
                        { number: true }
                      ]
                    ]),
                    _cache[30] || (_cache[30] = _createElementVNode("b", null, ":", -1)),
                    _withDirectives(_createElementVNode("input", {
                      "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((config.u2_checkin_minute) = $event)),
                      "aria-label": "U2 执行分钟",
                      type: "number",
                      min: "0",
                      max: "59"
                    }, null, 512), [
                      [
                        _vModelText,
                        config.u2_checkin_minute,
                        void 0,
                        { number: true }
                      ]
                    ])
                  ])
                ]),
                _createVNode(_sfc_main$1, {
                  host: __props.host,
                  name: "retry_count",
                  spec: { type: 'number', label: '单站即时重试', min: 0, max: 5, step: 1 },
                  value: config.retry_count,
                  onUpdate: _cache[8] || (_cache[8] = $event => (config.retry_count = $event))
                }, {
                  default: _withCtx(() => [
                    _createElementVNode("label", null, [
                      _cache[32] || (_cache[32] = _createElementVNode("span", null, "单站即时重试", -1)),
                      _withDirectives(_createElementVNode("input", {
                        "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((config.retry_count) = $event)),
                        type: "number",
                        min: "0",
                        max: "5"
                      }, null, 512), [
                        [
                          _vModelText,
                          config.retry_count,
                          void 0,
                          { number: true }
                        ]
                      ])
                    ])
                  ]),
                  _: 1
                }, 8, ["host", "value"]),
                _createElementVNode("label", null, [
                  _cache[34] || (_cache[34] = _createElementVNode("span", null, "即时重试间隔", -1)),
                  _createElementVNode("span", _hoisted_15, [
                    _withDirectives(_createElementVNode("input", {
                      "onUpdate:modelValue": _cache[9] || (_cache[9] = $event => ((config.retry_interval) = $event)),
                      type: "number",
                      min: "5",
                      max: "300"
                    }, null, 512), [
                      [
                        _vModelText,
                        config.retry_interval,
                        void 0,
                        { number: true }
                      ]
                    ]),
                    _cache[33] || (_cache[33] = _createElementVNode("i", null, "秒", -1))
                  ])
                ]),
                _createElementVNode("label", null, [
                  _cache[35] || (_cache[35] = _createElementVNode("span", null, "失败后补签次数", -1)),
                  _withDirectives(_createElementVNode("input", {
                    ref_key: "failedRetryInput",
                    ref: failedRetryInput,
                    "onUpdate:modelValue": _cache[10] || (_cache[10] = $event => ((config.failed_retry_count) = $event)),
                    type: "number",
                    min: "0",
                    max: "10",
                    step: "1",
                    "aria-describedby": failedRetryError.value ? 'failed-retry-help failed-retry-error' : 'failed-retry-help',
                    "aria-invalid": !!failedRetryError.value,
                    onInput: _cache[11] || (_cache[11] = $event => (failedRetryError.value = ''))
                  }, null, 40, _hoisted_16), [
                    [
                      _vModelText,
                      config.failed_retry_count,
                      void 0,
                      { number: true }
                    ]
                  ])
                ]),
                _cache[36] || (_cache[36] = _createElementVNode("p", {
                  id: "failed-retry-help",
                  class: "pt-ios-retry-note"
                }, "首次签到失败后，每隔 30 分钟只补签仍失败的站点；默认最多 3 次，0 为关闭。成功后不再补签。", -1)),
                (failedRetryError.value)
                  ? (_openBlock(), _createElementBlock("p", _hoisted_17, _toDisplayString(failedRetryError.value), 1))
                  : _createCommentVNode("", true)
              ])
            ]),
            (status.running || status.finished_at)
              ? (_openBlock(), _createElementBlock("section", _hoisted_18, [
                  _createElementVNode("span", {
                    class: _normalizeClass(['pt-ios-pulse', { active: status.running }])
                  }, null, 2),
                  _createElementVNode("div", null, [
                    _createElementVNode("b", null, _toDisplayString(status.running ? `${status.phase} · ${status.current}` : '最近任务已完成'), 1),
                    _createElementVNode("small", null, _toDisplayString(status.message || `${status.completed} / ${status.total} 个站点`), 1)
                  ]),
                  _createElementVNode("strong", null, _toDisplayString(progress.value) + "%", 1),
                  _createElementVNode("div", _hoisted_19, [
                    _createElementVNode("i", {
                      style: _normalizeStyle({ width: `${progress.value}%` })
                    }, null, 4)
                  ])
                ]))
              : _createCommentVNode("", true),
            _createElementVNode("section", _hoisted_20, [
              _createElementVNode("div", _hoisted_21, [
                _cache[38] || (_cache[38] = _createElementVNode("div", null, [
                  _createElementVNode("h3", null, "选择签到站点"),
                  _createElementVNode("p", null, "点击标签即可勾选。Cookie 由平台读取，猪猪需在下方填写登录凭证。")
                ], -1)),
                _createElementVNode("div", _hoisted_22, [
                  _createElementVNode("button", {
                    type: "button",
                    class: "pt-ios-link-button",
                    onClick: _cache[12] || (_cache[12] = $event => (toggleGroup(sites.value, true)))
                  }, "全选"),
                  _cache[37] || (_cache[37] = _createElementVNode("span", null, null, -1)),
                  _createElementVNode("button", {
                    type: "button",
                    class: "pt-ios-link-button",
                    onClick: _cache[13] || (_cache[13] = $event => (toggleGroup(sites.value, false)))
                  }, "清空")
                ])
              ]),
              (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(groups.value, ([group, items]) => {
                return (_openBlock(), _createElementBlock("div", {
                  key: group,
                  class: "pt-ios-site-group"
                }, [
                  _createElementVNode("div", _hoisted_23, [
                    _createElementVNode("span", null, _toDisplayString(group), 1),
                    _createElementVNode("small", null, _toDisplayString(items.filter(site => config.selected_sites.includes(site.key)).length) + "/" + _toDisplayString(items.length), 1),
                    _createElementVNode("button", {
                      type: "button",
                      onClick: $event => (toggleGroup(items, !items.every(site => config.selected_sites.includes(site.key))))
                    }, _toDisplayString(items.every(site => config.selected_sites.includes(site.key)) ? '取消本组' : '选择本组'), 9, _hoisted_24)
                  ]),
                  _createElementVNode("div", _hoisted_25, [
                    (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(items, (site) => {
                      return (_openBlock(), _createElementBlock("label", {
                        key: site.key,
                        class: _normalizeClass(['pt-ios-site-chip', { selected: config.selected_sites.includes(site.key), checked: cookieState[site.key]?.ok, missing: cookieState[site.key] && !cookieState[site.key].ok }])
                      }, [
                        _withDirectives(_createElementVNode("input", {
                          "onUpdate:modelValue": _cache[14] || (_cache[14] = $event => ((config.selected_sites) = $event)),
                          type: "checkbox",
                          value: site.key
                        }, null, 8, _hoisted_26), [
                          [_vModelCheckbox, config.selected_sites]
                        ]),
                        _cache[39] || (_cache[39] = _createElementVNode("span", { class: "pt-ios-checkmark" }, [
                          _createElementVNode("i")
                        ], -1)),
                        _createElementVNode("span", _hoisted_27, _toDisplayString(site.name.slice(0, 2).toUpperCase()), 1),
                        _createElementVNode("span", _hoisted_28, [
                          _createElementVNode("span", _hoisted_29, [
                            _createElementVNode("b", null, _toDisplayString(site.name), 1),
                            (site.status === 'pending')
                              ? (_openBlock(), _createElementBlock("em", _hoisted_30, "待适配"))
                              : _createCommentVNode("", true)
                          ]),
                          _createElementVNode("small", null, _toDisplayString(site.domain), 1)
                        ]),
                        (cookieState[site.key])
                          ? (_openBlock(), _createElementBlock("span", {
                              key: 0,
                              class: "pt-ios-cookie-dot",
                              title: cookieState[site.key].message
                            }, null, 8, _hoisted_31))
                          : _createCommentVNode("", true)
                      ], 2))
                    }), 128))
                  ])
                ]))
              }), 128)),
              (piggoSelected.value)
                ? (_openBlock(), _createElementBlock("section", _hoisted_32, [
                    _cache[42] || (_cache[42] = _createElementVNode("h3", { id: "piggo-login-title" }, "猪猪登录", -1)),
                    _cache[43] || (_cache[43] = _createElementVNode("p", { id: "piggo-login-help" }, "仅填写猪猪网站的用户名和密码。每轮签到使用新的浏览器会话，通过官网登录页面登录，不复用历史登录凭证。", -1)),
                    _createElementVNode("div", _hoisted_33, [
                      _createElementVNode("label", _hoisted_34, [
                        _cache[40] || (_cache[40] = _createTextVNode("猪猪用户名", -1)),
                        _withDirectives(_createElementVNode("input", {
                          id: "piggo-username",
                          "onUpdate:modelValue": _cache[15] || (_cache[15] = $event => ((config.piggo_username) = $event)),
                          disabled: saving.value,
                          autocomplete: "off",
                          spellcheck: "false",
                          "aria-describedby": "piggo-login-help",
                          placeholder: "填写猪猪网站的用户名"
                        }, null, 8, _hoisted_35), [
                          [_vModelText, config.piggo_username]
                        ])
                      ]),
                      _createElementVNode("label", _hoisted_36, [
                        _cache[41] || (_cache[41] = _createTextVNode("猪猪密码", -1)),
                        _withDirectives(_createElementVNode("input", {
                          id: "piggo-password",
                          "onUpdate:modelValue": _cache[16] || (_cache[16] = $event => ((config.piggo_password) = $event)),
                          disabled: saving.value,
                          type: "password",
                          autocomplete: "new-password",
                          "aria-describedby": "piggo-password-help",
                          placeholder: config.piggo_password === '********' ? '已保存，直接输入可替换' : '填写网站登录密码'
                        }, null, 8, _hoisted_37), [
                          [_vModelText, config.piggo_password]
                        ])
                      ])
                    ]),
                    _cache[44] || (_cache[44] = _createElementVNode("p", {
                      id: "piggo-password-help",
                      class: "pt-ios-piggo-note"
                    }, "密码保存后仅显示掩码。遇到验证码或二次验证时按日志提示处理，插件不会反复提交账号密码。登录与签到结果以官网确认为准。", -1))
                  ]))
                : _createCommentVNode("", true),
              _createElementVNode("div", _hoisted_38, [
                _createElementVNode("div", { class: "pt-ios-custom-head" }, [
                  _cache[45] || (_cache[45] = _createElementVNode("div", null, [
                    _createElementVNode("h3", null, "任意站点通用签到"),
                    _createElementVNode("p", null, "填写站点名称和地址，插件会优先访问 /attendance.php；Cookie 仍由平台按域名同步。")
                  ], -1)),
                  _createElementVNode("button", {
                    type: "button",
                    class: "pt-ios-link-button",
                    onClick: addCustomSite
                  }, "添加站点")
                ]),
                (config.custom_sites?.length)
                  ? (_openBlock(), _createElementBlock("div", _hoisted_39, [
                      (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(config.custom_sites, (item, index) => {
                        return (_openBlock(), _createElementBlock("div", {
                          key: index,
                          class: "pt-ios-custom-row"
                        }, [
                          _withDirectives(_createElementVNode("input", {
                            "onUpdate:modelValue": $event => ((item.name) = $event),
                            "aria-label": "站点名称或账号",
                            placeholder: "站点名称 / 账号"
                          }, null, 8, _hoisted_40), [
                            [_vModelText, item.name]
                          ]),
                          _withDirectives(_createElementVNode("input", {
                            "onUpdate:modelValue": $event => ((item.url) = $event),
                            "aria-label": "PT站点地址",
                            placeholder: "https://example.com"
                          }, null, 8, _hoisted_41), [
                            [_vModelText, item.url]
                          ]),
                          _createElementVNode("button", {
                            type: "button",
                            class: "pt-ios-link-button pt-ios-danger",
                            onClick: $event => (removeCustomSite(index))
                          }, "删除", 8, _hoisted_42)
                        ]))
                      }), 128))
                    ]))
                  : (_openBlock(), _createBlock(_unref(EmptyState), {
                      key: 1,
                      title: "尚未添加通用站点"
                    }))
              ]),
              _createElementVNode("footer", _hoisted_43, [
                _cache[46] || (_cache[46] = _createElementVNode("p", null, [
                  _createElementVNode("span", {
                    class: "pt-ios-shield",
                    "aria-hidden": "true"
                  }),
                  _createTextVNode("Cookie 只从平台读取，不会保存在插件配置中。")
                ], -1)),
                _createElementVNode("button", {
                  type: "button",
                  class: "pt-ios-button pt-ios-primary",
                  disabled: saving.value,
                  onClick: save
                }, _toDisplayString(saving.value ? '正在保存…' : '保存并应用'), 9, _hoisted_44)
              ])
            ]),
            _createElementVNode("section", _hoisted_45, [
              _createElementVNode("div", _hoisted_46, [
                _cache[47] || (_cache[47] = _createElementVNode("div", null, [
                  _createElementVNode("h3", null, "最近运行"),
                  _createElementVNode("p", null, "保留最近 30 次签到结果。")
                ], -1)),
                _createElementVNode("button", {
                  type: "button",
                  class: "pt-ios-link-button pt-ios-danger",
                  disabled: !history.value.length,
                  onClick: clearHistory
                }, "清空记录", 8, _hoisted_47)
              ]),
              (history.value.length)
                ? (_openBlock(), _createElementBlock("div", _hoisted_48, [
                    (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(history.value, (item) => {
                      return (_openBlock(), _createElementBlock("details", {
                        key: item.time
                      }, [
                        _createElementVNode("summary", null, [
                          _createElementVNode("span", {
                            class: _normalizeClass(['pt-ios-result-mark', item.ok ? 'success' : 'failed'])
                          }, null, 2),
                          _createElementVNode("b", null, _toDisplayString(item.summary), 1),
                          _createElementVNode("time", null, _toDisplayString(item.time), 1),
                          _cache[48] || (_cache[48] = _createElementVNode("span", { class: "pt-ios-chevron" }, null, -1))
                        ]),
                        _createElementVNode("ul", null, [
                          (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(item.sites, (site) => {
                            return (_openBlock(), _createElementBlock("li", {
                              key: site.key || site.site
                            }, [
                              _createElementVNode("span", null, _toDisplayString(site.site), 1),
                              _createElementVNode("em", {
                                class: _normalizeClass(site.ok ? 'pt-ios-success-text' : 'pt-ios-failed-text')
                              }, _toDisplayString(site.message), 3)
                            ]))
                          }), 128))
                        ])
                      ]))
                    }), 128))
                  ]))
                : (_openBlock(), _createBlock(_unref(EmptyState), {
                    key: 1,
                    title: "等待第一次签到",
                    description: "运行完成后，站点结果会显示在这里。"
                  }))
            ]),
            _createElementVNode("section", _hoisted_49, [
              _createElementVNode("div", _hoisted_50, [
                _cache[49] || (_cache[49] = _createElementVNode("div", null, [
                  _createElementVNode("h3", null, "运行日志"),
                  _createElementVNode("p", null, "实时显示本次签到过程，最多保留 200 条。")
                ], -1)),
                _createElementVNode("button", {
                  type: "button",
                  class: "pt-ios-link-button pt-ios-danger",
                  disabled: !logs.value.length,
                  onClick: clearLogs
                }, "清空日志", 8, _hoisted_51)
              ]),
              (logs.value.length)
                ? (_openBlock(), _createElementBlock("div", _hoisted_52, [
                    (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(logs.value, (item, index) => {
                      return (_openBlock(), _createElementBlock("div", {
                        key: `${item.time}-${index}`,
                        class: _normalizeClass(['pt-ios-log-row', item.level])
                      }, [
                        _createElementVNode("time", null, _toDisplayString(item.time), 1),
                        _createElementVNode("b", null, _toDisplayString(item.site || '系统'), 1),
                        _createElementVNode("span", null, _toDisplayString(item.message), 1)
                      ], 2))
                    }), 128))
                  ]))
                : (_openBlock(), _createBlock(_unref(EmptyState), {
                    key: 1,
                    title: "暂无运行日志",
                    description: "启动签到后，执行过程会实时显示在这里。"
                  }))
            ])
          ]))
        : (loading.value)
          ? (_openBlock(), _createBlock(_unref(LoadingState), {
              key: 1,
              label: "正在读取签到配置…"
            }))
          : (_openBlock(), _createBlock(_unref(ErrorState), {
              key: 2,
              title: "签到配置读取失败",
              message: loadingError.value,
              onRetry: load
            }, null, 8, ["message"]))
    ]),
    _: 1
  }))
}
}

};
const Config = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-28cad742"]]);

export { Config as default };
