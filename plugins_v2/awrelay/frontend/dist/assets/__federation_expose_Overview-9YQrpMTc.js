import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import { u as useHostUi } from './hostUi-CgYmIcF_.js';

const _export_sfc = (sfc, props) => {
  const target = sfc.__vccOpts || sfc;
  for (const [key, val] of props) {
    target[key] = val;
  }
  return target;
};

const {renderSlot:_renderSlot,openBlock:_openBlock$1,createElementBlock:_createElementBlock$1} = await importShared('vue');


const _hoisted_1$1 = { class: "aw-ios-settings" };


const _sfc_main$1 = {
  __name: 'IosSettings',
  setup(__props) {

// Shared presentation only. The plugin retains its own state, APIs and actions.

return (_ctx, _cache) => {
  return (_openBlock$1(), _createElementBlock$1("div", _hoisted_1$1, [
    _renderSlot(_ctx.$slots, "default", {}, undefined, true)
  ]))
}
}

};
const IosSettings = /*#__PURE__*/_export_sfc(_sfc_main$1, [['__scopeId',"data-v-3b88f062"]]);

const {createCommentVNode:_createCommentVNode,createElementVNode:_createElementVNode,toDisplayString:_toDisplayString,normalizeClass:_normalizeClass,unref:_unref,openBlock:_openBlock,createBlock:_createBlock,createElementBlock:_createElementBlock,vModelText:_vModelText,withDirectives:_withDirectives,createTextVNode:_createTextVNode,renderList:_renderList,Fragment:_Fragment,withCtx:_withCtx} = await importShared('vue');


const _hoisted_1 = { class: "relay-workspace" };
const _hoisted_2 = ["disabled"];
const _hoisted_3 = { "aria-label": "AWRelay 功能" };
const _hoisted_4 = ["aria-current"];
const _hoisted_5 = ["aria-current"];
const _hoisted_6 = {
  key: 2,
  class: "overview"
};
const _hoisted_7 = {
  key: 3,
  "aria-label": "访客列表"
};
const _hoisted_8 = { class: "search" };
const _hoisted_9 = { class: "count" };
const _hoisted_10 = { key: 0 };
const _hoisted_11 = { class: "visitors" };
const _hoisted_12 = { class: "visitor-action" };
const _hoisted_13 = ["disabled", "onClick"];
const _hoisted_14 = { key: 1 };
const _hoisted_15 = ["disabled"];
const _hoisted_16 = ["disabled"];

const {computed,onMounted,ref} = await importShared('vue');

const _sfc_main = {
  __name: 'Overview',
  props: { pluginId: { type: String, required: true }, host: { type: Object, required: true } },
  setup(__props) {

const props = __props;
const { LoadingState, ErrorState, EmptyState, confirm } = useHostUi(props.host);
const status = ref(null), topics = ref([]), loading = ref(false), error = ref(''), busy = ref(null), search = ref(''), page = ref(1);
const active = computed(() => props.host.route?.path === '/topics' ? 'topics' : 'status');
const matches = computed(() => topics.value.filter(row => !search.value || String(row.name || '').toLowerCase().includes(search.value.toLowerCase()) || String(row.user_id).includes(search.value)));
const pages = computed(() => Math.max(1, Math.ceil(matches.value.length / 20)));
const currentPage = computed(() => Math.min(page.value, pages.value));
const visible = computed(() => matches.value.slice((currentPage.value - 1) * 20, currentPage.value * 20));
async function navigate(path) {
  try { await props.host.navigate(path); } catch (e) { error.value = '切换失败，请重试。'; }
}
async function load() {
  if (loading.value) return
  loading.value = true; error.value = '';
  try {
    const [overview, users] = await Promise.all([props.host.callApi('/status'), props.host.callApi('/topics')]);
    if (!overview || !Array.isArray(users?.topics)) throw new Error('返回数据格式异常')
    status.value = overview; topics.value = users.topics;
  } catch (e) { error.value = '读取访客状态失败：' + (e.message || e) + '。请点击刷新重试。'; }
  finally { loading.value = false; }
}
async function toggleBan(row) {
  if (busy.value !== null) return
  const banned = row.status !== '已封禁';
  if (!await confirm({ title: (banned ? '封禁' : '解除封禁') + '访客？', message: '访客「' + (row.name || row.user_id) + '」', confirmText: banned ? '封禁' : '解除封禁', danger: banned })) return
  busy.value = row.user_id;
  try {
    const result = await props.host.callApi('/ban', { method: 'POST', body: { user_id: row.user_id, banned } });
    if (!result?.ok) throw new Error('服务端未确认操作结果')
    row.status = banned ? '已封禁' : '正常';
    await load();
    props.host.toast.success(banned ? '已封禁' : '已解除封禁');
  } catch (e) { error.value = '操作未确认：' + (e.message || e) + '。先刷新核对，不要重复点击。'; }
  finally { busy.value = null; }
}
onMounted(load);

return (_ctx, _cache) => {
  return (_openBlock(), _createBlock(IosSettings, null, {
    default: _withCtx(() => [
      _createElementVNode("section", _hoisted_1, [
        _createCommentVNode(" THESIS: actionable visitor management, not settings. OWN-WORLD: inherited iOS host light/dark/transparent surfaces. STORY: inspect relay state and manage visitors explicitly. FIRST VIEWPORT: title, task navigation and real status or paginated visitor list. FORM: narrow Operate extension. FINISH: root batched visual review; no raster assets. "),
        _createElementVNode("header", null, [
          _cache[6] || (_cache[6] = _createElementVNode("div", null, [
            _createElementVNode("h1", null, "AWRelay 访客管理"),
            _createElementVNode("p", null, "查看中继状态，在访客列表中封禁或解除封禁。聊天回复仍在 Telegram 话题中进行。")
          ], -1)),
          _createElementVNode("button", {
            type: "button",
            disabled: loading.value || busy.value !== null,
            onClick: load
          }, _toDisplayString(loading.value ? '刷新中…' : '刷新'), 9, _hoisted_2)
        ]),
        _createElementVNode("nav", _hoisted_3, [
          _createElementVNode("button", {
            type: "button",
            class: _normalizeClass({ active: active.value === 'status' }),
            "aria-current": active.value === 'status' ? 'page' : undefined,
            onClick: _cache[0] || (_cache[0] = $event => (navigate('/')))
          }, "运行状态", 10, _hoisted_4),
          _createElementVNode("button", {
            type: "button",
            class: _normalizeClass({ active: active.value === 'topics' }),
            "aria-current": active.value === 'topics' ? 'page' : undefined,
            onClick: _cache[1] || (_cache[1] = $event => (navigate('/topics')))
          }, "访客话题", 10, _hoisted_5)
        ]),
        (error.value)
          ? (_openBlock(), _createBlock(_unref(ErrorState), {
              key: 0,
              title: "访客状态读取失败",
              message: error.value,
              busy: loading.value,
              onRetry: load
            }, null, 8, ["message", "busy"]))
          : _createCommentVNode("", true),
        (loading.value && !status.value)
          ? (_openBlock(), _createBlock(_unref(LoadingState), {
              key: 1,
              label: "正在读取访客状态…"
            }))
          : (active.value === 'status' && status.value)
            ? (_openBlock(), _createElementBlock("dl", _hoisted_6, [
                _createElementVNode("div", null, [
                  _cache[7] || (_cache[7] = _createElementVNode("dt", null, "消息中继", -1)),
                  _createElementVNode("dd", null, _toDisplayString(status.value.bot_status || '未知'), 1)
                ]),
                _createElementVNode("div", null, [
                  _cache[8] || (_cache[8] = _createElementVNode("dt", null, "目标群组", -1)),
                  _createElementVNode("dd", null, _toDisplayString(status.value.group_title || '尚未设置'), 1)
                ]),
                _createElementVNode("div", null, [
                  _cache[9] || (_cache[9] = _createElementVNode("dt", null, "访客话题", -1)),
                  _createElementVNode("dd", null, _toDisplayString(status.value.total_topics || 0), 1)
                ]),
                _createElementVNode("div", null, [
                  _cache[10] || (_cache[10] = _createElementVNode("dt", null, "已封禁访客", -1)),
                  _createElementVNode("dd", null, _toDisplayString(status.value.banned_users || 0), 1)
                ])
              ]))
            : (active.value === 'topics')
              ? (_openBlock(), _createElementBlock("section", _hoisted_7, [
                  _createElementVNode("label", _hoisted_8, [
                    _cache[11] || (_cache[11] = _createElementVNode("span", null, "查找访客", -1)),
                    _withDirectives(_createElementVNode("input", {
                      "onUpdate:modelValue": _cache[2] || (_cache[2] = $event => ((search).value = $event)),
                      type: "search",
                      placeholder: "输入昵称或用户 ID",
                      onInput: _cache[3] || (_cache[3] = $event => (page.value = 1))
                    }, null, 544), [
                      [_vModelText, search.value]
                    ])
                  ]),
                  _createElementVNode("p", _hoisted_9, [
                    _createTextVNode(_toDisplayString(matches.value.length) + " 个访客", 1),
                    (loading.value)
                      ? (_openBlock(), _createElementBlock("span", _hoisted_10, " · 刷新中…"))
                      : _createCommentVNode("", true)
                  ]),
                  _createElementVNode("ul", _hoisted_11, [
                    (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(visible.value, (row) => {
                      return (_openBlock(), _createElementBlock("li", {
                        key: row.user_id
                      }, [
                        _createElementVNode("div", null, [
                          _createElementVNode("strong", null, _toDisplayString(row.name || '未命名访客'), 1),
                          _createElementVNode("p", null, "用户 " + _toDisplayString(row.user_id) + " · 话题 " + _toDisplayString(row.topic_id || '—'), 1),
                          _createElementVNode("p", null, "最近活跃 " + _toDisplayString(row.last_active || '尚无记录'), 1)
                        ]),
                        _createElementVNode("div", _hoisted_12, [
                          _createElementVNode("span", null, _toDisplayString(row.status), 1),
                          _createElementVNode("button", {
                            type: "button",
                            class: _normalizeClass({ danger: row.status !== '已封禁' }),
                            disabled: busy.value !== null || loading.value,
                            onClick: $event => (toggleBan(row))
                          }, _toDisplayString(busy.value === row.user_id ? '处理中…' : row.status === '已封禁' ? '解除封禁' : '封禁'), 11, _hoisted_13)
                        ])
                      ]))
                    }), 128))
                  ]),
                  (!visible.value.length && !loading.value)
                    ? (_openBlock(), _createBlock(_unref(EmptyState), {
                        key: 0,
                        title: search.value ? '没有匹配的访客' : '暂无访客话题',
                        description: search.value ? '请换个关键词。' : '有人向机器人私聊后，记录会出现在这里。'
                      }, null, 8, ["title", "description"]))
                    : _createCommentVNode("", true),
                  (pages.value > 1)
                    ? (_openBlock(), _createElementBlock("footer", _hoisted_14, [
                        _createElementVNode("button", {
                          type: "button",
                          disabled: currentPage.value <= 1,
                          onClick: _cache[4] || (_cache[4] = $event => (page.value = currentPage.value - 1))
                        }, "上一页", 8, _hoisted_15),
                        _createElementVNode("span", null, _toDisplayString(currentPage.value) + " / " + _toDisplayString(pages.value), 1),
                        _createElementVNode("button", {
                          type: "button",
                          disabled: currentPage.value >= pages.value,
                          onClick: _cache[5] || (_cache[5] = $event => (page.value = currentPage.value + 1))
                        }, "下一页", 8, _hoisted_16)
                      ]))
                    : _createCommentVNode("", true)
                ]))
              : _createCommentVNode("", true)
      ])
    ]),
    _: 1
  }))
}
}

};
const Overview = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-f906300f"]]);

export { Overview as default };
