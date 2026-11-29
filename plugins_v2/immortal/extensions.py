"""Summarize bounded in-memory jobs without SQL or network calls."""
def register(service):
    ctx = service.ctx
    pages = getattr(ctx, 'pages', None)
    if callable(getattr(pages, 'register', None)):
        pages.register('workspace', title='资源工作台', component='./Workspace', icon='library', description='资源、订阅与下载管理')
    dashboard = getattr(ctx, 'dashboard', None)
    if not callable(getattr(dashboard, 'register', None)):
        return
    async def overview():
        states = [job.get('state') for job in service.runtime.snapshot()]
        return {'metrics': [
            {'label': '排队', 'value': states.count('queued'), 'unit': '项'},
            {'label': '运行 / 停止中', 'value': sum(states.count(k) for k in ('running', 'stopping')), 'unit': '项'},
            {'label': '失败记录', 'value': states.count('failed'), 'unit': '项', 'tone': 'warning'},
        ], 'rows': [{'label': '自动任务', 'value': '开启' if ctx.config.get('auto_tasks') is True else '关闭'},
                    {'label': '提交下载', 'value': '允许' if ctx.config.get('allow_downloads') is True else '禁止'}],
            'message': '本次启动后保留的最多 100 条任务记录，不是资源总量；不查询数据库。'}
    dashboard.register('overview', overview, title='Immortal 任务', refresh_interval=120)
