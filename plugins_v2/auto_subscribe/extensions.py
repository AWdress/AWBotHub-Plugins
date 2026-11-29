"""Administrator surfaces; callbacks read local statistics only."""
def register(ctx, state, running):
    pages = getattr(ctx, 'pages', None)
    if callable(getattr(pages, 'register', None)):
        pages.register('workspace', title='订阅工作台', component='./Workspace', icon='list-checks', description='订阅历史与管理')
    dashboard = getattr(ctx, 'dashboard', None)
    if not callable(getattr(dashboard, 'register', None)):
        return

    async def overview():
        stats = state.get('last_stats') or {}
        stats = stats if isinstance(stats, dict) else {}
        def n(key):
            value = stats.get(key, 0)
            return max(0, value) if type(value) is int else 0
        return {'metrics': [
            {'label': '新增订阅', 'value': n('subscribed'), 'unit': '部', 'tone': 'success'},
            {'label': '已订阅跳过', 'value': n('exists'), 'unit': '部'},
            {'label': '失败', 'value': n('error'), 'unit': '项', 'tone': 'danger' if n('error') else 'muted'},
            {'label': '补缺触发', 'value': n('fill_triggered'), 'unit': '部'},
        ], 'rows': [{'label': '运行状态', 'value': '正在运行' if running() else '空闲'}],
            'message': '最近一轮的本地统计；不代表全库总量。' if stats else '尚无运行统计；请先配置并运行订阅。'}
    dashboard.register('overview', overview, title='NextFind 订阅', refresh_interval=120)
