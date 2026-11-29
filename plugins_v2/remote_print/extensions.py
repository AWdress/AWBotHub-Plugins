"""Read-only local queue summary. Never probes or submits to a printer."""
def register(service):
    ctx = service.ctx
    pages = getattr(ctx, 'pages', None)
    if callable(getattr(pages, 'register', None)):
        pages.register('workspace', title='打印任务', component='./Workspace', icon='printer', description='打印队列与任务维护')
    dashboard = getattr(ctx, 'dashboard', None)
    if not callable(getattr(dashboard, 'register', None)):
        return
    async def overview():
        counts = {}
        for job in service.queue.state.get('jobs', {}).values():
            status = job.get('status')
            counts[status] = counts.get(status, 0) + 1
        return {'metrics': [
            {'label': '等待确认', 'value': counts.get('pending', 0), 'unit': '项'},
            {'label': '等待打印', 'value': counts.get('queued', 0), 'unit': '项'},
            {'label': '处理中', 'value': sum(counts.get(k, 0) for k in ('receiving', 'leased', 'started')), 'unit': '项'},
            {'label': '失败 / 待核查', 'value': sum(counts.get(k, 0) for k in ('failed', 'unknown')), 'unit': '项', 'tone': 'warning'},
        ], 'rows': [{'label': '接收状态', 'value': '开启' if service.config()['enabled'] else '关闭'}],
            'message': '当前保留的队列记录，包含合并打印的源文件；已提交队列不等于实际出纸。'}
    dashboard.register('overview', overview, title='远程打印', refresh_interval=60)
