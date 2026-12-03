# -*- coding: utf-8 -*-
"""认证相关 Mixin: 登录、入口确认、状态检查"""

import logging as _logging
logging = _logging.getLogger(__name__)
import os
import re
import time

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from .human_simulation import human_like_delay


class AuthMixin:
    """登录、入口确认、登录状态检查、用户信息获取"""

    def _visit_confirmation_pending(self):
        """只读取可见正文，避免把脚本或隐藏模板当成访问确认页。"""
        text = self.page.locator("body").inner_text(timeout=5000)
        return bool(re.search(r"您即将访问|\byou\s+are\s+about\s+to\s+visit\b", text, re.I))

    def handle_visit_confirmation(self, destination=None):
        """处理官方访问确认，不处理年龄验证或人机验证。"""
        self._visit_confirmation_failed = False
        try:
            label = re.compile(r"^\s*(?:确认访问(?:\s*[/／]\s*Continue)?|Continue)\s*$", re.I)
            deadline = time.monotonic() + 20
            clicked = False
            detected = False
            restored = False
            while time.monotonic() < deadline:
                if getattr(self, "stop_flag", lambda: False)():
                    self._visit_confirmation_failed = True
                    return False
                try:
                    pending = self._visit_confirmation_pending()
                except Exception as exc:
                    # 点击后可能恰好正在跳转；在原预算内回查，不重新点击。
                    if isinstance(exc, PlaywrightTimeout) or "execution context was destroyed" in str(exc).lower():
                        time.sleep(0.25)
                        continue
                    raise
                if not pending:
                    if not detected:
                        return True
                    # 确认页可能只返回论坛首页，恢复这次原本要打开的登录/资料页。
                    if destination and self.page.url != destination and not restored:
                        restored = True
                        self.page.goto(destination, wait_until="domcontentloaded", timeout=60000)
                        # 恢复导航沿用原 60 秒超时，不能因网络较慢直接误报确认失败。
                        # 只恢复一次，再给新页面有界的稳定/读取时间。
                        deadline = time.monotonic() + 20
                        continue
                    self._visit_confirmation_failed = False
                    logging.info("官方访问确认已完成，继续原页面流程")
                    return True
                self._visit_confirmation_failed = True
                if restored:
                    logging.error("访问确认后仍返回确认页，停止本轮，不反复点击")
                    return False
                if not detected:
                    detected = True
                    logging.info("检测到官方访问确认页，等待“确认访问 / Continue”按钮")
                if not clicked:
                    candidates = []
                    for role in ("link", "button"):
                        controls = self.page.get_by_role(role, name=label)
                        candidates.extend(controls.nth(i) for i in range(controls.count())
                                          if controls.nth(i).is_visible())
                    if not candidates:
                        # 兼容官方用普通元素绑定点击事件的确认按钮；仍严格匹配完整文案。
                        controls = self.page.get_by_text(label)
                        candidates = [controls.nth(i) for i in range(controls.count())
                                      if controls.nth(i).is_visible()]
                    if len(candidates) == 1 and candidates[0].is_enabled():
                        if getattr(self, "stop_flag", lambda: False)():
                            return False
                        clicked = True  # 点击超时也只回查，不重复提交确认。
                        try:
                            candidates[0].click(timeout=5000)
                        except Exception as exc:
                            logging.warning("访问确认点击未完成（%s），仅等待页面结果", type(exc).__name__)
                time.sleep(0.25)
            logging.error("官方访问确认未完成，停止本轮，不点击其他链接")
            self._visit_confirmation_failed = True
            return False
        except Exception as exc:
            self._visit_confirmation_failed = True
            logging.error("官方访问确认处理失败：%s", type(exc).__name__)
            return False

    def _goto_with_retry(self, url, purpose="页面", timeout_ms=60000, retries=3):
        """更稳健的页面导航：放宽等待条件、增加超时，并在超时后重试。"""
        wait_strategies = ["commit", "domcontentloaded", "load"]
        last_error = None

        for attempt in range(1, retries + 1):
            for wait_until in wait_strategies:
                try:
                    logging.info(
                        f"访问{purpose} (第{attempt}/{retries}次, wait_until={wait_until}, timeout={timeout_ms}ms): {url}"
                    )
                    self.page.goto(url, wait_until=wait_until, timeout=timeout_ms)
                    time.sleep(2)
                except PlaywrightTimeout as e:
                    last_error = e
                    logging.warning(
                        f"访问{purpose}超时 (第{attempt}/{retries}次, wait_until={wait_until}): {e}"
                    )
                except Exception as e:
                    last_error = e
                    logging.warning(
                        f"访问{purpose}失败 (第{attempt}/{retries}次, wait_until={wait_until}): {e}"
                    )
                else:
                    # 导航成功后单独处理入口，失败不进入网络重试而反复点击。
                    if not self.handle_visit_confirmation(destination=url):
                        raise RuntimeError("官方访问确认尚未完成")
                    return True

            if attempt < retries:
                time.sleep(3)

        raise last_error

    def handle_age_verification(self):
        """处理年龄验证"""
        try:
            time.sleep(1)
            content = self.page.content()
            
            if "满18岁" not in content and "If you are over 18" not in content:
                logging.debug("ℹ无需年龄验证")
                return True
            
            logging.debug("检测到年龄验证页面")
            time.sleep(2)
            
            # 尝试点击按钮
            selectors = [
                'a.enter-btn',
                'a:has-text("满18岁")',
                'a:has-text("click here")',
                'a'
            ]
            
            for selector in selectors:
                try:
                    button = self.page.locator(selector).first
                    if button.is_visible(timeout=2000):
                        logging.debug(f"找到年龄验证按钮: {selector}")
                        button.click()
                        time.sleep(3)
                        
                        if "满18岁" not in self.page.content():
                            logging.info("年龄验证通过")
                            return True
                except:
                    continue
            
            # 尝试直接访问绕过
            logging.info("尝试直接访问绕过...")
            self._goto_with_retry(self.base_url + "forum.php", purpose="论坛首页", timeout_ms=60000, retries=2)
            time.sleep(3)
            
            if "满18岁" not in self.page.content():
                logging.info("成功绕过年龄验证")
                return True
            
            logging.error("年龄验证失败")
            return False
            
        except Exception as e:
            logging.error(f"年龄验证处理失败: {e}")
            return False

    
    def login(self):
        """自动登录"""
        try:
            logging.info("开始自动登录...")
            
            login_url = f"{self.base_url}member.php?mod=logging&action=login"
            logging.debug(f"访问登录页面: {login_url}")
            
            self._goto_with_retry(login_url, purpose="登录页面", timeout_ms=60000, retries=3)
            time.sleep(3)
            
            # 处理年龄验证
            if not self.handle_age_verification():
                return False
            
            # 等待CF验证
            logging.debug("等待页面加载...")
            max_wait = 60
            start_time = time.time()
            
            while time.time() - start_time < max_wait:
                # CF 自行放行后也可能才出现访问确认页。
                if not self.handle_visit_confirmation(destination=login_url):
                    return False
                content = self.page.content()
                
                if "Checking your browser" in content or "Just a moment" in content:
                    elapsed = int(time.time() - start_time)
                    logging.info(f"等待Cloudflare验证... ({elapsed}秒)")
                    time.sleep(3)
                    continue
                
                # 检查是否找到登录表单
                try:
                    if self.page.locator('input[name="username"]').count() > 0:
                        elapsed = int(time.time() - start_time)
                        logging.info(f"页面加载完成 (耗时 {elapsed}秒)")
                        break
                except:
                    pass
                
                # 检查是否已登录
                if "logging&action=logout" in content or "退出" in content:
                    logging.info("检测到已登录状态")
                    return True
                
                time.sleep(3)
            
            # 填写表单
            logging.debug("填写登录表单...")
            
            try:
                # 用户名
                username_input = self.page.locator('input[name="username"]').first
                username_input.fill(self.username, timeout=30000)
                logging.debug(f"填写用户名: {self.username}")
                
                # 密码
                password_input = self.page.locator('input[type="password"]').first
                password_input.fill(self.password, timeout=30000)
                logging.debug("填写密码")
            except Exception as e:
                logging.error(f"填写登录表单失败: {e}")
                # 保存调试信息
                try:
                    debug_dir = os.path.join(self.data_dir, 'debug')
                    os.makedirs(debug_dir, exist_ok=True)
                    self.page.screenshot(path=os.path.join(debug_dir, 'login_form_timeout.png'))
                    with open(os.path.join(debug_dir, 'login_form_timeout.html'), 'w', encoding='utf-8') as f:
                        f.write(self.page.content())
                    logging.info("已保存调试信息到 debug/ 目录")
                except Exception as debug_error:
                    logging.error(f"保存调试信息失败: {debug_error}")
                return False
            
            # 安全提问
            if self.security_question_id and self.security_answer:
                try:
                    question_select = self.page.locator('select[name="questionid"]').first
                    if question_select.is_visible(timeout=2000):
                        question_select.select_option(self.security_question_id)
                        logging.debug(f"选择安全提问: {self.security_question_id}")
                        time.sleep(1)
                        
                        answer_input = self.page.locator('input[name="answer"]').first
                        answer_input.fill(self.security_answer)
                        logging.debug("填写安全提问答案")
                        time.sleep(2)
                except:
                    logging.debug("ℹ未发现安全提问")
            
            time.sleep(3)
            
            # 查找并点击登录按钮
            logging.debug("查找登录按钮...")
            
            login_selectors = [
                'button[name="loginsubmit"]',
                'input[name="loginsubmit"]',
                'button.pn.pnc',
                'input[value="登录"]',
                'button:has-text("登录")',
            ]
            
            login_button = None
            for selector in login_selectors:
                try:
                    button = self.page.locator(selector).first
                    if button.is_visible(timeout=2000):
                        login_button = button
                        logging.debug(f"找到登录按钮: {selector}")
                        break
                except:
                    continue
            
            if not login_button:
                logging.error("找不到登录按钮")
                # 保存调试信息
                try:
                    debug_dir = os.path.join(self.data_dir, 'debug')
                    os.makedirs(debug_dir, exist_ok=True)
                    self.page.screenshot(path=os.path.join(debug_dir, 'login_failed.png'))
                    with open(os.path.join(debug_dir, 'login_page_debug.html'), 'w', encoding='utf-8') as f:
                        f.write(self.page.content())
                    logging.info("已保存调试信息")
                except:
                    pass
                return False
            
            # 点击登录
            login_button.click()
            logging.debug("点击登录按钮")
            time.sleep(5)
            
            # 检查登录结果
            content = self.page.content()
            
            # 检查错误提示
            error_indicators = {
                "密码错误": "账号密码错误",
                "用户名错误": "账号不存在",
                "安全提问答案不正确": "安全提问答案错误",
                "登录失败超过限制": "登录失败次数过多",
                "您的账号已被禁止": "账号已被封禁",
            }
            
            for error_keyword, error_msg in error_indicators.items():
                if error_keyword in content:
                    logging.error(f"{error_msg}")
                    self.fatal_error = error_msg
                    return False
            
            # 检查是否登录成功
            if "logging&action=logout" in content or "退出" in content or "home.php" in self.page.url:
                logging.info("=" * 60)
                logging.info("登录成功！")
                logging.info("=" * 60)
                
                # 保存登录状态
                self.save_cookies()
                
                return True
            else:
                logging.warning("登录状态不明确，尝试访问个人中心确认...")
                self._goto_with_retry(self.base_url + "home.php?mod=space", purpose="个人中心", timeout_ms=60000, retries=2)
                time.sleep(3)
                
                content = self.page.content()
                if "退出" in content or "logging&action=logout" in content:
                    logging.info("登录成功")
                    self.save_cookies()
                    return True
                else:
                    logging.error("登录失败")
                    return False
                    
        except Exception as e:
            logging.error(f"登录失败: {e}")
            import traceback
            logging.debug(traceback.format_exc())
            return False
    
    def check_login_status(self):
        """检查登录状态"""
        try:
            if not self.handle_visit_confirmation(destination=self.base_url + "home.php?mod=space&do=profile"):
                return False
            content = self.page.content()
            
            if "member.php?mod=logging&action=logout" in content or "退出" in content:
                logging.info(f"已登录 (用户: {self.username})")
                return True
            
            # 访问个人中心确认
            logging.debug("访问个人中心确认登录状态...")
            self._goto_with_retry(self.base_url + "home.php?mod=space&do=profile", purpose="登录状态检查", timeout_ms=60000, retries=2)
            time.sleep(2)
            
            content = self.page.content()
            current_url = self.page.url
            
            if "退出" in content or "个人资料" in content or "member.php?mod=logging&action=logout" in content:
                logging.info("登录状态有效")
                return True
            
            if "member.php?mod=logging" in current_url and "action=login" in current_url:
                logging.debug("ℹ已跳转到登录页面，登录状态已过期")
                return False
            
            logging.warning("登录状态不明确")
            return False
            
        except Exception as e:
            logging.error(f"检查登录状态失败: {e}")
            return False

    
    def get_user_info(self):
        """获取用户信息（等级、积分、金钱等）"""
        try:
            logging.debug("开始获取用户信息...")
            
            # 访问个人中心页面
            # 不要带空 uid；部分 Discuz 部署会把 uid= 空值当成无效用户，
            # 返回通用页后既取不到资料，也更容易触发额外验证。
            profile_url = f"{self.base_url}home.php?mod=space&do=profile"
            self._goto_with_retry(profile_url, purpose="用户资料页", timeout_ms=60000, retries=2)
            time.sleep(3)
            
            user_info = {
                "user_group": "",
                "credits": 0,
                "money": 0,
                "coins": 0,
                "rating": 0
            }
            
            # 获取页面源码
            page_source = self.page.content()
            
            # 使用正则表达式提取信息
            import re
            
            # 提取用户组
            group_patterns = [
                r'用户组[：:]\s*([^<\n]+)',
                r'用户组[：:]</em>\s*([^<\n]+)',
                r'>用户组[：:]\s*</em>\s*<em[^>]*>([^<]+)</em>',
            ]
            for pattern in group_patterns:
                group_match = re.search(pattern, page_source)
                if group_match:
                    user_info["user_group"] = group_match.group(1).strip()
                    logging.info(f"用户组: {user_info['user_group']}")
                    break
            
            # 提取积分
            credits_patterns = [
                r'<em>积分</em>\s*(\d+)',
                r'>积分</em>\s*(\d+)',
                r'积分[：:]\s*(\d+)',
            ]
            for pattern in credits_patterns:
                credits_match = re.search(pattern, page_source)
                if credits_match:
                    user_info["credits"] = int(credits_match.group(1))
                    logging.info(f"积分: {user_info['credits']}")
                    break
            
            # 提取金钱
            money_patterns = [
                r'<em>金钱</em>\s*(\d+)',
                r'>金钱</em>\s*(\d+)',
                r'金钱[：:]\s*(\d+)',
            ]
            for pattern in money_patterns:
                money_match = re.search(pattern, page_source)
                if money_match:
                    user_info["money"] = int(money_match.group(1))
                    logging.info(f"金钱: {user_info['money']}")
                    break
            
            # 提取色币
            coins_patterns = [
                r'<em>色币</em>\s*(\d+)',
                r'>色币</em>\s*(\d+)',
                r'色币[：:]\s*(\d+)',
            ]
            for pattern in coins_patterns:
                coins_match = re.search(pattern, page_source)
                if coins_match:
                    user_info["coins"] = int(coins_match.group(1))
                    logging.info(f"色币: {user_info['coins']}")
                    break
            
            # 提取评分
            rating_patterns = [
                r'<em>评分</em>\s*(\d+)',
                r'>评分</em>\s*(\d+)',
                r'评分[：:]\s*(\d+)',
            ]
            for pattern in rating_patterns:
                rating_match = re.search(pattern, page_source)
                if rating_match:
                    user_info["rating"] = int(rating_match.group(1))
                    logging.info(f"评分: {user_info['rating']}")
                    break
            
            # 保存到统计数据
            self.stats.update_user_info(
                user_group=user_info["user_group"],
                credits=user_info["credits"],
                money=user_info["money"],
                coins=user_info["coins"],
                rating=user_info["rating"]
            )
            
            logging.info("用户信息获取成功")
            return user_info
            
        except Exception as e:
            logging.error(f"获取用户信息失败: {e}")
            import traceback
            logging.debug(traceback.format_exc())
            return None
    
