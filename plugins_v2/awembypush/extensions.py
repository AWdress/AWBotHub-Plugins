"""Recent delivery counts, with no media names or test notifications."""
def register(ctx, pusher):
    dashboard = getattr(ctx, 'dashboard', None)
    if not callable(getattr(dashboard, 'register', None)):
        return
    async def overview():
        cards = pusher._load_cards()[-10:]
        return {'metrics': [{'label': '最近成功推送', 'value': len(cards), 'unit': '条', 'tone': 'success'}],
                'message': '最近保留的最多 10 条非测试推送，不是累计数量；刷新不会发送通知。'}
    dashboard.register('overview', overview, title='Emby 入库推送', refresh_interval=300)
