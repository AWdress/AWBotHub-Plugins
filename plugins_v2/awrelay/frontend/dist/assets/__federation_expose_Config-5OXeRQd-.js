import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import { u as useHostUi } from './hostUi-CgYmIcF_.js';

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

// Restored from the published unminified Config; retain all existing controls.
const Vue = await importShared('vue');

const _export_sfc = (sfc, props) => {
  const target = sfc.__vccOpts || sfc;
  for (const [key, val] of props) {
    target[key] = val;
  }
  return target;
};

const {normalizeClass:_normalizeClass,createElementVNode:_createElementVNode,vModelCheckbox:_vModelCheckbox,withDirectives:_withDirectives,vModelText:_vModelText,toDisplayString:_toDisplayString,openBlock:_openBlock,createElementBlock:_createElementBlock,createCommentVNode:_createCommentVNode,renderList:_renderList,Fragment:_Fragment} = Vue;


const _hoisted_1 = { class: "awrelay-config" };
const _hoisted_2 = { class: "tabs" };
const _hoisted_3 = { class: "tab-content" };
const _hoisted_4 = {
  key: 0,
  class: "settings"
};
const _hoisted_5 = { class: "section" };
const _hoisted_6 = { class: "row switch" };
const _hoisted_7 = { class: "row switch" };
const _hoisted_8 = { class: "row" };
const _hoisted_9 = {
  key: 0,
  class: "chat-names"
};
const _hoisted_10 = { class: "row" };
const _hoisted_11 = { class: "section" };
const _hoisted_12 = { class: "row switch" };
const _hoisted_13 = {
  key: 0,
  class: "muted"
};
const _hoisted_14 = { class: "section" };
const _hoisted_15 = { class: "row switch" };
const _hoisted_16 = {
  key: 0,
  class: "row"
};
const _hoisted_17 = { class: "section" };
const _hoisted_18 = { class: "row" };
const _hoisted_19 = { class: "row" };
const _hoisted_20 = { class: "section" };
const _hoisted_21 = { class: "row" };
const _hoisted_22 = ["disabled"];
const _hoisted_23 = {
  key: 1,
  class: "status"
};
const _hoisted_24 = { class: "card" };
const _hoisted_25 = { class: "kv" };
const _hoisted_26 = { class: "kv" };
const _hoisted_27 = { class: "kv" };
const _hoisted_28 = { class: "kv" };
const _hoisted_29 = { class: "kv" };
const _hoisted_30 = {
  key: 2,
  class: "topics"
};
const _hoisted_31 = { class: "toolbar" };
const _hoisted_32 = { class: "muted" };

const {ref,onMounted,onUnmounted} = Vue;



const _sfc_main = {
  __name: 'Config',
  props: {
  pluginId: { type: String, required: true },
  host: { type: Object, required: true },
},
  setup(__props) {

const props = __props;
const { LoadingState, ErrorState, DataTable, confirm } = useHostUi(props.host);
const loading = ref(true), loadError = ref(''), statusError = ref(''), topicsError = ref('');
const topicPage = ref(1), topicsLoading = ref(false), banning = ref(null);
const topicColumns = [{ key: 'name', label: '用户名' }, { key: 'user_id', label: '用户 ID' }, { key: 'topic_id', label: '话题 ID' }, { key: 'last_active', label: '最后活跃' }, { key: 'status', label: '状态' }, { key: 'actions', label: '操作' }];
const cfg = ref({
  enabled: false, group_id: '', admin_ids: '',
  startup_notify: true,
  captcha_enabled: true,
  spam_enabled: true, spam_keywords: 'USDT,博彩,兼职,t.me/,http://,https://',
  rate_limit_window: 10, rate_limit_count: 5,
  media_group_delay: 2.0,
});
const tab = ref('settings');
const saving = ref(false);
const status = ref({});
const resolvedGroupNames = Vue.computed(() => status.value.group_title
  ? filterChatNames([{ id: status.value.group_id, title: status.value.group_title }], cfg.value.group_id)
  : []);
const topics = ref([]);

let timer, alive = true;
onMounted(async () => {
  await loadConfig();
  if (!alive) return;
  await Promise.all([loadStatus(), loadTopics()]);
  if (!alive) return;
  timer = setInterval(loadStatus, 10000);
});
onUnmounted(() => { alive = false; clearInterval(timer); });

async function loadConfig() {
  loading.value = true; loadError.value = '';
  try {
    Object.assign(cfg.value, await props.host.getConfig() || {});
  } catch (e) {
    loadError.value = e.message || String(e);
    props.host.toast.error('读取配置失败：' + (e.message || e));
  } finally { loading.value = false; }
}

async function save() {
  if (loading.value || loadError.value) return;
  saving.value = true;
  try {
    await props.host.saveConfig({ ...cfg.value });
    await loadStatus();
    props.host.toast.success('配置已保存');
  } catch (e) {
    props.host.toast.error('保存失败：' + (e.message || e));
  } finally {
    saving.value = false;
  }
}

async function loadStatus() {
  try {
    const r = await props.host.callApi('/status');
    status.value = r;
    statusError.value = '';
  } catch (e) { statusError.value = e.message || String(e); props.host.toast.error('读取状态失败：' + (e.message || e)); }
}

async function loadTopics() {
  if (topicsLoading.value) return;
  topicsLoading.value = true; topicsError.value = '';
  try {
    const r = await props.host.callApi('/topics');
    topics.value = r.topics || [];
  } catch (e) { topicsError.value = e.message || String(e); props.host.toast.error('读取话题失败：' + (e.message || e)); }
  finally { topicsLoading.value = false; }
}

async function toggleBan(topic) {
  if (!alive || banning.value !== null) return;
  const banned = topic.status !== '已封禁';
  banning.value = topic.user_id;
  try {
    const accepted = await confirm({ title: banned ? '封禁访客？' : '解除封禁？', message: '访客「' + (topic.name || topic.user_id) + '」', confirmText: banned ? '封禁' : '解除封禁', danger: banned });
    if (!accepted || !alive) return;
    const result = await props.host.callApi('/ban', { method: 'POST', body: { user_id: topic.user_id, banned } });
    if (!alive) return;
    if (!result?.ok) throw new Error(result?.message || '后端未确认操作成功')
    topic.status = banned ? '已封禁' : '正常';
    await loadStatus();
    if (alive) props.host.toast.success(banned ? '已拉黑用户' : '已解除黑名单');
  } catch (e) { if (alive) props.host.toast.error('操作失败：' + (e.message || e)); }
  finally { banning.value = null; }
}

return (_ctx, _cache) => {
  return (_openBlock(), _createElementBlock("div", _hoisted_1, [
    loading.value ? (_openBlock(), Vue.createBlock(LoadingState, { label: '正在读取中继配置…' })) : _createCommentVNode('', true),
    loadError.value ? (_openBlock(), Vue.createBlock(ErrorState, { title: '配置读取失败', message: loadError.value, onRetry: loadConfig }, null, 16)) : _createCommentVNode('', true),
    tab.value === 'status' && statusError.value ? (_openBlock(), Vue.createBlock(ErrorState, { title: '状态读取失败', message: statusError.value, onRetry: loadStatus }, null, 16)) : _createCommentVNode('', true),
    _createElementVNode("div", _hoisted_2, [
      _createElementVNode("button", {
        class: _normalizeClass({ active: tab.value === 'settings' }),
        onClick: _cache[0] || (_cache[0] = $event => (tab.value = 'settings'))
      }, "⚙️ 设置", 2),
      _createElementVNode("button", {
        class: _normalizeClass({ active: tab.value === 'status' }),
        onClick: _cache[1] || (_cache[1] = $event => (tab.value = 'status'))
      }, "📊 运行状态", 2),
      _createElementVNode("button", {
        class: _normalizeClass({ active: tab.value === 'topics' }),
        onClick: _cache[2] || (_cache[2] = $event => (tab.value = 'topics'))
      }, "💬 话题列表", 2)
    ]),
    _createElementVNode("div", _hoisted_3, [
      (tab.value === 'settings')
        ? (_openBlock(), _createElementBlock("div", _hoisted_4, [
            _createElementVNode("div", _hoisted_5, [
              _cache[17] || (_cache[17] = _createElementVNode("h3", null, "基本设置", -1)),
              _createElementVNode("label", _hoisted_6, [
                _withDirectives(_createElementVNode("input", {
                  "onUpdate:modelValue": _cache[3] || (_cache[3] = $event => ((cfg.value.enabled) = $event)),
                  type: "checkbox"
                }, null, 512), [
                  [_vModelCheckbox, cfg.value.enabled]
                ]),
                _cache[13] || (_cache[13] = _createElementVNode("span", null, "启用 AWRelay", -1))
              ]),
              _createElementVNode("label", _hoisted_7, [
                _withDirectives(_createElementVNode("input", {
                  "onUpdate:modelValue": _cache[4] || (_cache[4] = $event => ((cfg.value.startup_notify) = $event)),
                  type: "checkbox"
                }, null, 512), [
                  [_vModelCheckbox, cfg.value.startup_notify]
                ]),
                _cache[14] || (_cache[14] = _createElementVNode("span", null, "启动时在中转群发通知", -1))
              ]),
              _createElementVNode("label", _hoisted_8, [
                _cache[15] || (_cache[15] = _createElementVNode("span", null, "话题群组 ID", -1)),
                _withDirectives(_createElementVNode("input", {
                  "onUpdate:modelValue": _cache[5] || (_cache[5] = $event => ((cfg.value.group_id) = $event)),
                  class: "inp",
                  placeholder: "超级群组 ID，如 -1001234567890"
                }, null, 512), [
                  [_vModelText, cfg.value.group_id]
                ])
              ]),
              (resolvedGroupNames.value.length)
                ? (_openBlock(), _createElementBlock("div", _hoisted_9, "已识别：" + _toDisplayString(resolvedGroupNames.value[0].title) + " (" + _toDisplayString(resolvedGroupNames.value[0].id) + ")", 1))
                : _createCommentVNode("", true),
              _createElementVNode("label", _hoisted_10, [
                _cache[16] || (_cache[16] = _createElementVNode("span", null, "管理员用户 ID", -1)),
                _withDirectives(_createElementVNode("input", {
                  "onUpdate:modelValue": _cache[6] || (_cache[6] = $event => ((cfg.value.admin_ids) = $event)),
                  class: "inp",
                  placeholder: "留空允许群内成员，多个 ID 用逗号分隔"
                }, null, 512), [
                  [_vModelText, cfg.value.admin_ids]
                ])
              ])
            ]),
            _createElementVNode("div", _hoisted_11, [
              _cache[19] || (_cache[19] = _createElementVNode("h3", null, "人机验证", -1)),
              _createElementVNode("label", _hoisted_12, [
                _withDirectives(_createElementVNode("input", {
                  "onUpdate:modelValue": _cache[7] || (_cache[7] = $event => ((cfg.value.captcha_enabled) = $event)),
                  type: "checkbox"
                }, null, 512), [
                  [_vModelCheckbox, cfg.value.captcha_enabled]
                ]),
                _cache[18] || (_cache[18] = _createElementVNode("span", null, "启用人机验证", -1))
              ]),
              (cfg.value.captcha_enabled)
                ? (_openBlock(), _createElementBlock("p", _hoisted_13, "插件会为每位待验证用户随机生成一道简单算术题。"))
                : _createCommentVNode("", true)
            ]),
            _createElementVNode("div", _hoisted_14, [
              _cache[22] || (_cache[22] = _createElementVNode("h3", null, "广告过滤", -1)),
              _createElementVNode("label", _hoisted_15, [
                _withDirectives(_createElementVNode("input", {
                  "onUpdate:modelValue": _cache[8] || (_cache[8] = $event => ((cfg.value.spam_enabled) = $event)),
                  type: "checkbox"
                }, null, 512), [
                  [_vModelCheckbox, cfg.value.spam_enabled]
                ]),
                _cache[20] || (_cache[20] = _createElementVNode("span", null, "启用广告过滤", -1))
              ]),
              (cfg.value.spam_enabled)
                ? (_openBlock(), _createElementBlock("label", _hoisted_16, [
                    _cache[21] || (_cache[21] = _createElementVNode("span", null, "关键词", -1)),
                    _withDirectives(_createElementVNode("textarea", {
                      "onUpdate:modelValue": _cache[9] || (_cache[9] = $event => ((cfg.value.spam_keywords) = $event)),
                      class: "inp",
                      rows: "3",
                      placeholder: "多个关键词用逗号分隔"
                    }, null, 512), [
                      [_vModelText, cfg.value.spam_keywords]
                    ])
                  ]))
                : _createCommentVNode("", true)
            ]),
            _createElementVNode("div", _hoisted_17, [
              _cache[25] || (_cache[25] = _createElementVNode("h3", null, "限流设置", -1)),
              _createElementVNode("label", _hoisted_18, [
                _cache[23] || (_cache[23] = _createElementVNode("span", null, "时间窗口(秒)", -1)),
                _withDirectives(_createElementVNode("input", {
                  "onUpdate:modelValue": _cache[10] || (_cache[10] = $event => ((cfg.value.rate_limit_window) = $event)),
                  type: "number",
                  class: "inp",
                  min: "1"
                }, null, 512), [
                  [
                    _vModelText,
                    cfg.value.rate_limit_window,
                    void 0,
                    { number: true }
                  ]
                ])
              ]),
              _createElementVNode("label", _hoisted_19, [
                _cache[24] || (_cache[24] = _createElementVNode("span", null, "窗口内最大消息数", -1)),
                _withDirectives(_createElementVNode("input", {
                  "onUpdate:modelValue": _cache[11] || (_cache[11] = $event => ((cfg.value.rate_limit_count) = $event)),
                  type: "number",
                  class: "inp",
                  min: "1"
                }, null, 512), [
                  [
                    _vModelText,
                    cfg.value.rate_limit_count,
                    void 0,
                    { number: true }
                  ]
                ])
              ])
            ]),
            _createElementVNode("div", _hoisted_20, [
              _cache[27] || (_cache[27] = _createElementVNode("h3", null, "其他", -1)),
              _createElementVNode("label", _hoisted_21, [
                _cache[26] || (_cache[26] = _createElementVNode("span", null, "媒体组聚合延迟(秒)", -1)),
                _withDirectives(_createElementVNode("input", {
                  "onUpdate:modelValue": _cache[12] || (_cache[12] = $event => ((cfg.value.media_group_delay) = $event)),
                  type: "number",
                  class: "inp",
                  min: "0",
                  step: "0.1"
                }, null, 512), [
                  [
                    _vModelText,
                    cfg.value.media_group_delay,
                    void 0,
                    { number: true }
                  ]
                ])
              ])
            ]),
            _createElementVNode("button", {
              onClick: save,
              class: "btn-primary",
              disabled: saving.value || loading.value || !!loadError.value
            }, _toDisplayString(saving.value ? '保存中...' : '保存配置'), 9, _hoisted_22)
          ]))
        : (tab.value === 'status')
          ? (_openBlock(), _createElementBlock("div", _hoisted_23, [
              _createElementVNode("div", _hoisted_24, [
                _cache[33] || (_cache[33] = _createElementVNode("h3", null, "服务状态", -1)),
                _createElementVNode("div", _hoisted_25, [
                  _cache[28] || (_cache[28] = _createElementVNode("span", null, "Bot 状态", -1)),
                  _createElementVNode("b", {
                    class: _normalizeClass(status.value.bot_running ? 'ok' : 'err')
                  }, _toDisplayString(status.value.bot_status || '未运行'), 3)
                ]),
                _createElementVNode("div", _hoisted_26, [
                  _cache[29] || (_cache[29] = _createElementVNode("span", null, "话题群组", -1)),
                  _createElementVNode("b", null, _toDisplayString(status.value.group_title || '-'), 1)
                ]),
                _createElementVNode("div", _hoisted_27, [
                  _cache[30] || (_cache[30] = _createElementVNode("span", null, "活跃用户数", -1)),
                  _createElementVNode("b", null, _toDisplayString(status.value.active_users || 0), 1)
                ]),
                _createElementVNode("div", _hoisted_28, [
                  _cache[31] || (_cache[31] = _createElementVNode("span", null, "总话题数", -1)),
                  _createElementVNode("b", null, _toDisplayString(status.value.total_topics || 0), 1)
                ]),
                _createElementVNode("div", _hoisted_29, [
                  _cache[32] || (_cache[32] = _createElementVNode("span", null, "黑名单用户", -1)),
                  _createElementVNode("b", null, _toDisplayString(status.value.banned_users || 0), 1)
                ])
              ])
            ]))
          : (_openBlock(), _createElementBlock("div", _hoisted_30, [
              _createElementVNode("div", _hoisted_31, [
                _createElementVNode("button", {
                  onClick: loadTopics,
                  class: "btn-sm"
                }, "刷新"),
                _createElementVNode("span", _hoisted_32, "共 " + _toDisplayString(topics.value.length) + " 个话题", 1)
              ]),
              // FULL_PROPS: this hand-maintained vnode participates in the
              // compiled block tree, so page/loading/rows must trigger updates.
              Vue.createVNode(DataTable, { columns: topicColumns, rows: topics.value, rowKey: 'user_id', page: topicPage.value, 'onUpdate:page': value => { topicPage.value = value; }, pageSize: 20, loading: topicsLoading.value, error: topicsError.value, caption: '访客话题', emptyTitle: '暂无话题', onRetry: loadTopics }, {
                'cell-name': ({ value }) => Vue.h('b', value),
                'cell-status': ({ row }) => Vue.h('span', { class: 'status-' + row.status }, row.status),
                'cell-actions': ({ row }) => Vue.h('button', { type: 'button', class: 'btn-sm', disabled: banning.value !== null, onClick: () => toggleBan(row) }, banning.value === row.user_id ? '处理中…' : row.status === '已封禁' ? '解除' : '拉黑'),
              }, 16)
            ]))
    ])
  ]))
}
}

};
const Config = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-02643790"]]);

export { Config as default };
