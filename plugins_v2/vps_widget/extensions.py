"""Bounded cached source statistics; no collection or TMDB requests."""
def register(service):
    dashboard = getattr(service.ctx, 'dashboard', None)
    if not callable(getattr(dashboard, 'register', None)):
        return
    async def overview():
        states = [service.states.get(key, {}) for key in service.cfg['sources']]
        def count(row):
            value = row.get('count', 0)
            return max(0, value) if type(value) is int else 0
        return {'metrics': [
            {'label': '有缓存来源', 'value': sum(count(row) > 0 for row in states), 'unit': '个'},
            {'label': '缓存条目', 'value': sum(count(row) for row in states), 'unit': '条'},
            {'label': '失败来源', 'value': sum(row.get('state') == 'failed' for row in states), 'unit': '个', 'tone': 'warning'},
        ], 'rows': [{'label': '更新状态', 'value': '正在更新' if service.task and not service.task.done() else '空闲'}],
            'message': '仅统计当前选择的来源缓存；跨来源作品可能重复，失败时保留上次有效数据。'}
    dashboard.register('overview', overview, title='影视榜单缓存', refresh_interval=300)
