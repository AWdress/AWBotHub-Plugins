"""Read bounded message processing logs; do not reuse the network status API."""
def register(ctx, logs):
    dashboard = getattr(ctx, 'dashboard', None)
    if not callable(getattr(dashboard, 'register', None)):
        return
    async def overview():
        rows = list(logs)
        return {'metrics': [
            {'label': '已转发', 'value': sum(row.get('action') == '转发' for row in rows), 'unit': '条', 'tone': 'success'},
            {'label': '已跳过', 'value': sum(row.get('action') == '跳过' for row in rows), 'unit': '条'},
        ], 'message': '本次启动内最近 100 条处理记录，不是累计数量；不查询 TMDB 或 Emby。'}
    dashboard.register('overview', overview, title='115 频道监控', refresh_interval=120)
