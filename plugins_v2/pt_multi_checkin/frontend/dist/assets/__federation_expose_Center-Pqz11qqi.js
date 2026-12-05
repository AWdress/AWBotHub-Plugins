import { importShared } from './__federation_fn_import-JrT3xvdd.js';
import { _ as _export_sfc, u as useHostUi, I as IosSettings } from './hostUi-BENAqT8v.js';

const {createCommentVNode:_createCommentVNode,createElementVNode:_createElementVNode,toDisplayString:_toDisplayString,renderList:_renderList,Fragment:_Fragment,openBlock:_openBlock,createElementBlock:_createElementBlock,normalizeClass:_normalizeClass,unref:_unref,createBlock:_createBlock,withCtx:_withCtx} = await importShared('vue');


const _hoisted_1 = { class: "pc-center" };
const _hoisted_2 = { class: "pc-header" };
const _hoisted_3 = { class: "pc-actions" };
const _hoisted_4 = ["disabled"];
const _hoisted_5 = ["disabled"];
const _hoisted_6 = {
  class: "pc-tabs",
  "aria-label": "签到中心分组"
};
const _hoisted_7 = ["aria-current", "onClick"];
const _hoisted_8 = {
  key: 2,
  class: "pc-section",
  "aria-labelledby": "pc-unknown-heading"
};
const _hoisted_9 = {
  key: 3,
  class: "pc-section",
  "aria-labelledby": "pc-task-heading"
};
const _hoisted_10 = { class: "pc-section-title" };
const _hoisted_11 = { id: "pc-task-heading" };
const _hoisted_12 = { class: "pc-state" };
const _hoisted_13 = ["value", "aria-label"];
const _hoisted_14 = { class: "pc-message" };
const _hoisted_15 = {
  key: 4,
  class: "pc-section",
  "aria-labelledby": "pc-results-heading"
};
const _hoisted_16 = ["open"];
const _hoisted_17 = {
  key: 5,
  class: "pc-section",
  "aria-labelledby": "pc-logs-heading"
};
const _hoisted_18 = {
  key: 1,
  class: "pc-logs"
};

const {computed,onBeforeUnmount,onMounted,ref,watch} = await importShared('vue');


const _sfc_main = {
  __name: 'Center',
  props: { pluginId: String, host: { type: Object, required: true } },
  setup(__props) {

const props = __props;
const { LoadingState, ErrorState, EmptyState } = useHostUi(props.host);
const tabs = [{ path: '/', label: '当前任务' }, { path: '/results', label: '签到结果' }, { path: '/logs', label: '运行日志' }];
const active = computed(() => tabs.some(item => item.path === props.host.route?.path) ? props.host.route.path : '/');
const status = ref({}), history = ref([]), logs = ref([]);
const loading = ref(true), busy = ref(false), error = ref('');
const confirmed = ref(false), reading = ref(false);
let timer, alive = true;
const progress = computed(() => status.value.total > 0 ? Math.min(100, Math.round((status.value.completed || 0) / status.value.total * 100)) : 0);
async function refresh() {
  if (reading.value || busy.value) return
  reading.value = true; error.value = '';
  try {
    const [current, records, lines] = await Promise.all([
      props.host.callApi('/status'), props.host.callApi('/history'), props.host.callApi('/logs'),
    ]);
    if (!alive) return
    if (current?.ok === false || typeof current?.running !== 'boolean') throw new Error('签到状态无效')
    status.value = current || {}; history.value = records?.items || []; logs.value = lines?.items || [];
    confirmed.value = true;
  } catch { if (alive) { confirmed.value = false; error.value = '读取签到状态失败，当前运行状态未确认。请刷新重试；不会自动重新签到。'; } }
  finally {
    reading.value = false;
    if (alive) { loading.value = false; clearTimeout(timer); timer = setTimeout(refresh, status.value.running ? 4000 : 30000); }
  }
}
async function run() {
  if (busy.value || reading.value || !confirmed.value || status.value.running) return
  busy.value = true; confirmed.value = false; error.value = '';
  try {
    const result = await props.host.callApi('/run', { method: 'POST' });
    if (result?.ok !== true) throw new Error(result?.message || '未能确认启动结果')
    if (!alive) return
    props.host.toast.success(result?.message || '签到任务已开始');
    busy.value = false;
    await refresh();
  } catch (cause) {
    if (!alive) return
    error.value = '未能确认任务是否开始，请先刷新状态；请勿重复启动。';
    props.host.toast.error(cause.message || error.value);
  }
  finally { if (alive) busy.value = false; }
}
function navigate(path) { props.host.navigate(path); }
watch(() => props.host.route?.path, () => { void refresh(); });
onMounted(refresh);
onBeforeUnmount(() => { alive = false; clearTimeout(timer); });

return (_ctx, _cache) => {
  return (_openBlock(), _createBlock(IosSettings, null, {
    default: _withCtx(() => [
      _createCommentVNode(" THESIS: 已保存配置驱动的签到操作中心，不把敏感设置搬进任务页。\n    OWN-WORLD: 沿用插件 iOS 分组、系统字体和平台透明主题。\n    STORY: 查看当前执行，按需启动，再检查站点结果与日志。\n    FIRST VIEWPORT: 标题与执行按钮，分段导航，下方是实时任务状态。\n    FORM: 现有 Operate 面板的指定扩展，无新视觉世界。\n    FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance "),
      _createElementVNode("main", _hoisted_1, [
        _createElementVNode("header", _hoisted_2, [
          _cache[1] || (_cache[1] = _createElementVNode("div", null, [
            _createElementVNode("h2", null, "签到中心"),
            _createElementVNode("p", null, "按已保存的站点设置执行；账号、站点和定时安排仍在插件设置中管理。")
          ], -1)),
          _createElementVNode("div", _hoisted_3, [
            _createElementVNode("button", {
              type: "button",
              disabled: reading.value || busy.value,
              onClick: refresh
            }, _toDisplayString(reading.value ? '读取中…' : '刷新状态'), 9, _hoisted_4),
            _createElementVNode("button", {
              type: "button",
              class: "pc-primary",
              disabled: loading.value || busy.value || reading.value || !confirmed.value || status.value.running,
              onClick: run
            }, _toDisplayString(busy.value ? '正在启动…' : !confirmed.value ? '状态未确认' : status.value.running ? '签到进行中' : '立即签到'), 9, _hoisted_5)
          ])
        ]),
        _createElementVNode("nav", _hoisted_6, [
          (_openBlock(), _createElementBlock(_Fragment, null, _renderList(tabs, (tab) => {
            return _createElementVNode("button", {
              key: tab.path,
              type: "button",
              "aria-current": active.value === tab.path ? 'page' : undefined,
              class: _normalizeClass({ active: active.value === tab.path }),
              onClick: $event => (navigate(tab.path))
            }, _toDisplayString(tab.label), 11, _hoisted_7)
          }), 64))
        ]),
        (error.value)
          ? (_openBlock(), _createBlock(_unref(ErrorState), {
              key: 0,
              title: "签到状态未确认",
              message: error.value,
              busy: reading.value || busy.value,
              onRetry: refresh
            }, null, 8, ["message", "busy"]))
          : _createCommentVNode("", true),
        (loading.value)
          ? (_openBlock(), _createBlock(_unref(LoadingState), {
              key: 1,
              label: "正在读取签到状态…"
            }))
          : (active.value === '/' && !confirmed.value)
            ? (_openBlock(), _createElementBlock("section", _hoisted_8, [...(_cache[2] || (_cache[2] = [
                _createElementVNode("header", { class: "pc-section-title" }, [
                  _createElementVNode("h3", { id: "pc-unknown-heading" }, "签到状态未确认"),
                  _createElementVNode("span", { class: "pc-badge" }, "未确认")
                ], -1),
                _createElementVNode("p", { class: "pc-message" }, "请先刷新状态，确认当前没有运行中的任务后再启动签到。", -1)
              ]))]))
            : (active.value === '/')
              ? (_openBlock(), _createElementBlock("section", _hoisted_9, [
                  _createElementVNode("header", _hoisted_10, [
                    _createElementVNode("h3", _hoisted_11, _toDisplayString(status.value.running ? '当前签到任务' : '等待下一次签到'), 1),
                    _createElementVNode("span", {
                      class: _normalizeClass(['pc-badge', { running: status.value.running }])
                    }, _toDisplayString(status.value.running ? '运行中' : '空闲'), 3)
                  ]),
                  _createElementVNode("dl", _hoisted_12, [
                    _createElementVNode("div", null, [
                      _cache[3] || (_cache[3] = _createElementVNode("dt", null, "执行阶段", -1)),
                      _createElementVNode("dd", null, _toDisplayString(status.value.phase || '尚未开始'), 1)
                    ]),
                    _createElementVNode("div", null, [
                      _cache[4] || (_cache[4] = _createElementVNode("dt", null, "当前站点", -1)),
                      _createElementVNode("dd", null, _toDisplayString(status.value.current || '—'), 1)
                    ]),
                    _createElementVNode("div", null, [
                      _cache[5] || (_cache[5] = _createElementVNode("dt", null, "处理进度", -1)),
                      _createElementVNode("dd", null, _toDisplayString(status.value.completed || 0) + " / " + _toDisplayString(status.value.total || 0), 1)
                    ]),
                    _createElementVNode("div", null, [
                      _cache[6] || (_cache[6] = _createElementVNode("dt", null, "最近结束", -1)),
                      _createElementVNode("dd", null, _toDisplayString(status.value.finished_at || history.value[0]?.time || '暂无记录'), 1)
                    ])
                  ]),
                  (status.value.running)
                    ? (_openBlock(), _createElementBlock("progress", {
                        key: 0,
                        value: progress.value,
                        max: "100",
                        "aria-label": `签到进度 ${progress.value}%`
                      }, null, 8, _hoisted_13))
                    : _createCommentVNode("", true),
                  _createElementVNode("p", _hoisted_14, _toDisplayString(status.value.message || '手动执行与定时任务共用当前配置。任务未结束时，请勿重复启动。'), 1),
                  (history.value.length)
                    ? (_openBlock(), _createElementBlock("button", {
                        key: 1,
                        type: "button",
                        class: "pc-text-button",
                        onClick: _cache[0] || (_cache[0] = $event => (navigate('/results')))
                      }, "查看最近签到结果"))
                    : _createCommentVNode("", true)
                ]))
              : (active.value === '/results')
                ? (_openBlock(), _createElementBlock("section", _hoisted_15, [
                    _cache[7] || (_cache[7] = _createElementVNode("h3", { id: "pc-results-heading" }, "最近签到结果", -1)),
                    (!history.value.length)
                      ? (_openBlock(), _createBlock(_unref(EmptyState), {
                          key: 0,
                          title: "还没有签到记录",
                          description: "执行完成后，结果会显示在这里。"
                        }))
                      : _createCommentVNode("", true),
                    (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(history.value, (record, index) => {
                      return (_openBlock(), _createElementBlock("details", {
                        key: `${record.time}-${index}`,
                        class: "pc-result",
                        open: index === 0
                      }, [
                        _createElementVNode("summary", null, [
                          _createElementVNode("span", {
                            class: _normalizeClass(['pc-badge', record.ok ? 'success' : 'warning'])
                          }, _toDisplayString(record.ok ? '全部成功' : '有未成功站点'), 3),
                          _createElementVNode("b", null, _toDisplayString(record.summary), 1),
                          _createElementVNode("time", null, _toDisplayString(record.time), 1)
                        ]),
                        _createElementVNode("ul", null, [
                          (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(record.sites || [], (site, siteIndex) => {
                            return (_openBlock(), _createElementBlock("li", {
                              key: site.key || `${site.site}-${siteIndex}`
                            }, [
                              _createElementVNode("b", null, _toDisplayString(site.site), 1),
                              _createElementVNode("span", {
                                class: _normalizeClass(site.ok ? 'pc-success' : 'pc-warning')
                              }, _toDisplayString(site.message), 3)
                            ]))
                          }), 128))
                        ])
                      ], 8, _hoisted_16))
                    }), 128))
                  ]))
                : (_openBlock(), _createElementBlock("section", _hoisted_17, [
                    _cache[8] || (_cache[8] = _createElementVNode("h3", { id: "pc-logs-heading" }, "运行日志", -1)),
                    _cache[9] || (_cache[9] = _createElementVNode("p", { class: "pc-message" }, "最多显示 200 条；运行时自动刷新。", -1)),
                    (!logs.value.length)
                      ? (_openBlock(), _createBlock(_unref(EmptyState), {
                          key: 0,
                          title: "暂无日志",
                          description: "开始任务后可在这里查看执行过程。"
                        }))
                      : (_openBlock(), _createElementBlock("ol", _hoisted_18, [
                          (_openBlock(true), _createElementBlock(_Fragment, null, _renderList(logs.value, (line, index) => {
                            return (_openBlock(), _createElementBlock("li", {
                              key: `${line.time}-${index}`,
                              class: _normalizeClass(line.level)
                            }, [
                              _createElementVNode("time", null, _toDisplayString(line.time), 1),
                              _createElementVNode("b", null, _toDisplayString(line.site || '系统'), 1),
                              _createElementVNode("span", null, _toDisplayString(line.message), 1)
                            ], 2))
                          }), 128))
                        ]))
                  ]))
      ])
    ]),
    _: 1
  }))
}
}

};
const Center = /*#__PURE__*/_export_sfc(_sfc_main, [['__scopeId',"data-v-a6e40f30"]]);

export { Center as default };
