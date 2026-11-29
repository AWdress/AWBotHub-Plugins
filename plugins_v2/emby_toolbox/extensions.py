"""Read-only maintenance summary without contacting Emby."""
def register(ctx, runtime, recent):
    pages = getattr(ctx, 'pages', None)
    if callable(getattr(pages, 'register', None)):
        pages.register('workspace', title='维护工作台', component='./Workspace', icon='wrench', description='媒体维护、修复预览与记录')
    dashboard = getattr(ctx, 'dashboard', None)
    if not callable(getattr(dashboard, 'register', None)):
        return
    async def overview():
        rows = list(recent)
        successes = sum(row.get('ok') is True for row in rows if isinstance(row, dict))
        failures = sum(row.get('ok') is False for row in rows if isinstance(row, dict))
        return {'metrics': [
            {'label': '成功记录', 'value': successes, 'unit': '次', 'tone': 'success'},
            {'label': '失败记录', 'value': failures, 'unit': '次', 'tone': 'danger' if failures else 'muted'},
        ], 'rows': [{'label': '维护状态', 'value': '执行中' if runtime.get('running') else '空闲'}],
            'message': '仅统计最近保留的最多 30 条维护记录；不扫描媒体库。'}
    dashboard.register('overview', overview, title='Emby 维护', refresh_interval=120)
