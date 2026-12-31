export const guardDefaults = {
  "guard_enabled": false,
  "guard_mode": "smart",
  "guard_action": "archive",
  "guard_risk_action": "block",
  "guard_trust": [
    "contacts",
    "initiated",
    "mutual",
    "bots",
    "verified",
    "passed"
  ],
  "guard_rules": [
    "words",
    "links",
    "hidden",
    "unicode",
    "forward",
    "mentions",
    "name",
    "repeat",
    "burst",
    "file",
    "risk"
  ],
  "guard_words": "",
  "guard_suspect": 30,
  "guard_ad": 60,
  "guard_risk": 100,
  "guard_verify": false,
  "guard_timeout": 300,
  "guard_attempts": 3,
  "guard_days": 0,
  "guard_template": "私聊安全验证\n\n请计算 {question}，在 {seconds} 秒内回复结果。",
  "guard_clean": true,
  "guard_fail_action": "archive",
  "guard_timeout_action": "archive",
  "guard_prefix": ".",
  "guard_notify": false,
  "guard_daily": false,
  "guard_retention": 30
}
export const modes = {
  "observe": "观察",
  "smart": "智能",
  "verify": "验证",
  "strict": "严格"
}
export const trust = {
  "contacts": "联系人",
  "initiated": "我主动私聊过的人",
  "mutual": "已有双向聊天记录",
  "bots": "普通机器人",
  "verified": "蓝标认证账号",
  "premium": "Premium 会员",
  "common": "有共同群组",
  "passed": "验证通过后自动放行"
}
export const rules = {
  "words": "广告关键词",
  "links": "网址与邀请链接",
  "hidden": "隐藏链接",
  "unicode": "字符混淆",
  "forward": "转发推广",
  "mentions": "大量用户名",
  "name": "昵称广告",
  "repeat": "重复消息",
  "burst": "连续刷屏",
  "media": "首次发送纯图片或视频",
  "file": "高风险文件",
  "risk": "诈骗或仿冒标记"
}
export const actions = {
  "record": "仅记录",
  "read": "标为已读",
  "mute": "静音",
  "archive": "静音并归档",
  "delete": "仅为自己删除该消息",
  "clear": "仅为自己删除会话",
  "block": "拉黑",
  "block_clear": "拉黑并仅为自己删除会话"
}

export function validateGuard(form) {
  if (!form.guard_enabled) return ''
  if (!/^[^\s\p{L}\p{N}_]{1,3}$/u.test(form.guard_prefix)) return '请输入 1 至 3 个命令前缀符号'
  if (!(form.guard_suspect < form.guard_ad && form.guard_ad < form.guard_risk)) return '分数应按可疑、广告、高风险依次递增'
  for (const [key, low, high] of [["guard_suspect",1,999],["guard_ad",2,1000],["guard_risk",3,1001],["guard_timeout",30,3600],["guard_attempts",1,10],["guard_days",0,3650],["guard_retention",1,180]]) {
    if (!Number.isInteger(form[key]) || form[key] < low || form[key] > high) return '请检查防护分数和时长范围'
  }
  if (!form.guard_template.includes('{question}') || form.guard_template.length > 512) return '验证文案须保留 {question}，最多 512 字'
  if (form.guard_words.length > 4000) return '自定义广告词最多 4000 字'
  return ''
}
