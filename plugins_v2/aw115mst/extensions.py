"""Local task snapshot only; no file scanning or 115 API calls."""
def register(plugin):
    ctx, engine = plugin.ctx, plugin.engine
    pages = getattr(ctx, 'pages', None)
    if callable(getattr(pages, 'register', None)):
        pages.register('workspace', title='秒传工作台', component='./Workspace', icon='files', description='任务进度与文件记录')
    dashboard = getattr(ctx, 'dashboard', None)
    if not callable(getattr(dashboard, 'register', None)):
        return
    async def overview():
        counts = engine.store.counts
        def n(states):
            return sum(max(0, counts.get(key, 0)) for key in states if type(counts.get(key, 0)) is int)
        progress = engine.progress
        progress = max(0, min(100, progress)) if type(progress) in (int, float) and 0 <= progress <= 100 else 0
        return {'metrics': [
                    {'label': '已完成记录', 'value': n(('rapid', 'uploaded', 'processed', 'done')), 'unit': '项', 'tone': 'success'},
                    {'label': '待重检 / 整理', 'value': n(('non_rapid', 'pending', 'local_pending', 'dispatch_pending')), 'unit': '项'},
                    {'label': '失败 / 待核对', 'value': n(('failed', 'upload_failed', 'cloud_unknown', 'missing')), 'unit': '项', 'tone': 'warning'},
                ] if engine.store.counts_ready else [],
                'rows': [{'label': '任务状态', 'value': '正在处理' if engine.running else '空闲'}],
                'progress': [{'label': '本次任务进度', 'value': progress, 'total': 100, 'unit': '%'}] if engine.running else [],
                'message': '文件状态统计来自当前实例本地记录缓存；卡片不扫描文件或读取数据库。' if engine.store.counts_ready else '正在准备本地记录统计；尚未读取时不显示为零。'}
    dashboard.register('overview', overview, title='115 秒传任务', refresh_interval=60)
