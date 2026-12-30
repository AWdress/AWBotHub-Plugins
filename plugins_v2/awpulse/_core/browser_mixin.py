# -*- coding: utf-8 -*-
"""浏览器生命周期管理 Mixin"""

import logging as _logging
logging = _logging.getLogger(__name__)
import os

import cloakbrowser
from .session_state import session_status, write_state


class BrowserMixin:
    """浏览器启动、Cookie 管理、资源清理"""

    def setup_browser(self, headless=False):
        """设置Playwright浏览器"""
        try:
            # 从配置文件读取 headless 设置
            config_headless = self.config.get('headless', None)
            
            # 检测 Docker 环境
            is_docker = os.path.exists('/.dockerenv')
            
            if config_headless is not None:
                # 配置文件优先
                headless = config_headless
                logging.info(f"使用配置文件的 headless 设置: {headless}")
            else:
                # 自动检测：本地默认非 headless，Docker 视虚拟显示器情况决定
                headless = False if not is_docker else (os.environ.get('DISPLAY') is None)

            # 安全回退：若最终为非 headless 但当前无可用 DISPLAY，强制切回 headless，避免崩溃
            if not headless and is_docker and not os.environ.get('DISPLAY'):
                logging.warning("Docker 环境未检测到可用 DISPLAY，自动回退 headless 模式")
                headless = True

            logging.info(f"浏览器模式: {'headless' if headless else '有头(虚拟显示器)'}")
            
            browser_args = [
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
                '--disable-setuid-sandbox',
            ]
            
            # 启动 CloakBrowser（唯一浏览器内核）
            self.browser = cloakbrowser.launch(
                headless=headless,
                args=browser_args,
                # 代理、License Key 与内核由 AWBotHub 平台统一注入和管理；
                # GeoIP 让浏览器时区等指纹与实际出口保持一致。
                geoip=True,
            )
            
            self._open_browser_context()
            logging.info("CloakBrowser 浏览器启动成功")
            return True
            
        except Exception as e:
            logging.error("浏览器启动失败（%s）", type(e).__name__)
            # launch() 成功而创建 Context/Page 失败时也必须释放 Browser，
            # 否则会占住平台治理的 CloakBrowser 免费会话席位。
            self.cleanup()
            return False
    
    def _open_browser_context(self):
        """配置账号密码后，每轮创建独立的空白上下文。"""
        options = {
            'user_agent': self.browser_headers.get('user_agent'),
            'viewport': {'width': 1920, 'height': 1080},
            'locale': 'zh-CN',
            'extra_http_headers': {
                'Accept-Language': self.browser_headers.get('accept_language', 'zh-CN,zh;q=0.9'),
            },
        }
        if self.is_cookie_valid():
            options['storage_state'] = self.storage_state_file
            logging.info("使用已保存的登录状态创建浏览器上下文")
        self.context = self.browser.new_context(**options)
        self.page = self.context.new_page()
        self.page.set_default_timeout(30000)
        self.init_message_service()

    def is_cookie_valid(self):
        """配置账号密码时不读取本地会话，消息刷新与整轮任务遵循同一规则。"""
        if getattr(self, "username", "") and getattr(self, "password", ""):
            return False
        return session_status(self.storage_state_file, self.base_url)["valid"]
    
    def save_cookies(self):
        """保存登录状态"""
        if getattr(self, "username", "") and getattr(self, "password", ""):
            return False
        try:
            storage_state = self.context.storage_state()
            
            write_state(self.storage_state_file, storage_state)
            
            cookies = storage_state.get('cookies', [])
            logging.info(f"登录状态已保存 ({len(cookies)} 个cookies)")
            
            return True
        except Exception as e:
            logging.error("保存登录状态失败（%s）", type(e).__name__)
            return False
    
    def cleanup(self):
        """清理资源"""
        # 每项独立清理，确保 Page/Context 的异常不会阻止 Browser.close()。
        # 平台以 Browser/Context 的正常关闭作为免费会话队列放行条件。
        for attr, method in (
            ('page', 'close'),
            ('context', 'close'),
            ('browser', 'close'),
            ('playwright', 'stop'),
        ):
            resource = getattr(self, attr, None)
            if resource is None:
                continue
            try:
                getattr(resource, method)()
            except Exception as e:
                logging.debug(f"清理 {attr} 时出错: {e}")
            finally:
                setattr(self, attr, None)
        logging.info("浏览器已关闭")
    
