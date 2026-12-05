// Name lookup responses may also contain other fields or historical chats.
// They are a title dictionary, never the selected/effective scope themselves.
function chatId(value) {
  const text = String(value ?? '').trim()
  if (!/^[+-]?\d+$/.test(text)) return null
  try { return BigInt(text).toString() } catch { return null }
}

export function filterChatNames(items, raw, separators = /[,，\s]+/) {
  const names = new Map()
  for (const item of Array.isArray(items) ? items : []) {
    const id = chatId(item?.id)
    if (id !== null && !names.has(id)) names.set(id, item)
  }
  const tokens = Array.isArray(raw) ? raw : String(raw ?? '').split(separators)
  const selected = new Set(tokens.map(chatId).filter(id => id !== null))
  return [...selected].filter(id => names.has(id)).map(id => names.get(id))
}
