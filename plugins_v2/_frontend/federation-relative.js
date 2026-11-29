// Build-only compatibility shim for vite-plugin-federation 1.4.x.
// The emitted entry lives in assets/, but the plugin prefixes expose imports
// with ./assets/ again. Its CSS loader also mishandles the relative './' base.
// Rewrite only string literals in that entry after federation has generated it;
// this supports both minified and readable builds, main installs and clones.
export default function relativeFederationEntry() {
  return {
    name: 'awhub-instance-relative-federation',
    apply: 'build',
    enforce: 'post',
    generateBundle: {
      order: 'post',
      handler(_options, bundle) {
        const entry = bundle['assets/remoteEntry.js']
        if (!entry || entry.type !== 'chunk') this.error('Missing federation entry')
        const edits = []
        const visit = node => {
          if (!node || typeof node !== 'object') return
          if (node.type === 'Literal' && typeof node.value === 'string') {
            if (node.value.startsWith('./assets/') && node.value.endsWith('.js')) {
              edits.push({ start: node.start, end: node.end, value: './' + node.value.slice('./assets/'.length) })
            } else if (node.value === './') {
              // Empty base makes federation resolve CSS against import.meta.url.
              edits.push({ start: node.start, end: node.end, value: '' })
            } else if (node.value.startsWith('/api/plugins/')) {
              this.error('Federation resources must not bind to a fixed plugin instance')
            }
          }
          for (const value of Object.values(node)) {
            if (Array.isArray(value)) value.forEach(visit)
            else if (value && typeof value === 'object') visit(value)
          }
        }
        visit(this.parse(entry.code))
        for (const edit of edits.sort((a, b) => b.start - a.start)) {
          entry.code = entry.code.slice(0, edit.start) + JSON.stringify(edit.value) + entry.code.slice(edit.end)
        }
      },
    },
  }
}
