# -*- coding: utf-8 -*-
"""认证相关 Mixin: 登录、入口确认、状态检查"""

import logging as _logging
logging = _logging.getLogger(__name__)
import re
import time

from playwright.sync_api import TimeoutError as PlaywrightTimeout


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

    
    def _login_controls(self):
        """Discuz 顶栏/主登录表单可并存，账号、密码和按钮必须属于同一表单。"""
        candidates = []
        forms = self.page.locator("form")
        for index in range(forms.count()):
            form = forms.nth(index)
            usernames = form.locator('input[name="username"]:visible')
            passwords = form.locator('input[name="password"][type="password"]:visible')
            if usernames.count() != 1 or passwords.count() != 1:
                continue
            buttons = form.locator('button[name="loginsubmit"]:visible, input[name="loginsubmit"]:visible')
            if not buttons.count():
                buttons = form.get_by_role("button", name=re.compile(r"^\s*(?:登\s*录|Log\s*in|Sign\s*in)\s*$", re.I))
            visible = [buttons.nth(i) for i in range(buttons.count()) if buttons.nth(i).is_visible()]
            if len(visible) != 1 or not visible[0].is_enabled():
                continue
            form_id = str(form.get_attribute("id") or "").lower()
            priority = 1 if form_id.startswith("loginform") else 0
            candidates.append((priority, form, usernames.first, passwords.first, visible[0]))
        if not candidates:
            return None
        priority = max(row[0] for row in candidates)
        matches = [row[1:] for row in candidates if row[0] == priority]
        return matches[0] if len(matches) == 1 else None

    def _login_authenticated(self):
        """只认真实可见的退出链接，不把脚本、通用资料页或 URL 当作登录成功。"""
        links = self.page.locator('a[href*="mod=logging"][href*="action=logout"]:visible')
        return any(links.nth(i).is_visible() for i in range(links.count()))

    _slider_message = "官网滑块拼图尚未通过，账号密码登录未完成"

    def _login_error(self):
        """仅返回受控错误分类，不记录服务器回显的账号、Token 或页面内容。"""
        controls = self.page.locator('#messagetext, [id^="returnmessage"], .alert_error, [role="alert"]')
        messages = []
        for index in range(controls.count()):
            control = controls.nth(index)
            if control.is_visible():
                messages.append(control.inner_text(timeout=2000))
        text = "\n".join(messages)
        captcha_controls = self.page.locator(".site-captcha:visible, div.gc-wrapper:visible")
        captcha_messages = [captcha_controls.nth(i).inner_text(timeout=2000)
                            for i in range(captcha_controls.count())]
        # 弹窗的加载/操作提示不是登录错误，只纳入限频、封禁等致命回执检测。
        fatal_text = "\n".join([text, *captcha_messages])
        for pattern, message, fatal in (
            (r"双重验证|动态口令|两步验证|2FA", "官网要求双重验证，账号密码登录未完成", False),
            (r"(?:验证(?:码)?|登录).{0,12}(?:次数|额度).{0,12}(?:用完|用尽|耗尽|超[过出]|上限|受限)|(?:验证(?:码)?|登录).{0,12}过于频繁", "登录或验证码次数受限，请稍后重试", True),
            (r"登录失败超过限制|密码错误次数|尝试次数|请.*(?:分钟|秒).*再", "登录次数受限，请稍后重试", True),
            (r"密码错误|密码不正确|用户名或密码|登录失败，您还可以尝试", "账号或密码错误", True),
            (r"用户名错误|用户不存在", "账号不存在", True),
            (r"安全提问|安全问题|答案不正确", "安全提问未通过，请核对配置", True),
            (r"账号已被禁止|账户已被禁止|账号被封", "账号已被禁止登录", True),
            (r"验证失败|验证未通过|验证码错误|验证已过期", "官网验证未通过，本轮未再次提交登录", False),
            (r"拖动滑块|完成拼图", self._slider_message, False),
            (r"验证码|安全验证|人机验证", "官网要求额外验证，尚未完成登录", False),
            (r"表单.*(?:过期|无效)|请求.*(?:过期|无效)|非法请求|来路不正确", "登录表单已失效，请稍后重试", False),
        ):
            if re.search(pattern, fatal_text if fatal else text):
                if fatal:
                    self.fatal_error = message
                return message
        if captcha_controls.count():
            return self._slider_message
        return None

    def _login_failed(self, reason):
        self.login_failure = reason
        logging.error("登录未完成：%s", reason)
        return False

    def _prepare_login_captcha(self):
        """题目出现前初始化现有签到识别器，避免冷启动消耗题目有效期。"""
        self._login_captcha_attempts = 0
        self._login_captcha_solver = None
        self._login_captcha_ready = False
        try:
            from .captcha_solver import CaptchaSolver
            solver = getattr(self, "captcha_solver", None) or CaptchaSolver(self.config)
            self._login_captcha_solver = solver
            self._login_captcha_ready = solver.is_available()
        except Exception as exc:
            logging.warning("登录验证码识别器未就绪（%s）", type(exc).__name__)

    def _login_captcha_fingerprint(self):
        """仅在内存比较当前题图地址；不保存或输出可能携带凭据的 src。"""
        try:
            import hashlib
            sources = self.page.locator('div.gc-wrapper:visible img').evaluate_all(
                "images => images.map(image => image.getAttribute('src') || '')",
            )
            if not isinstance(sources, (list, tuple)) or not sources:
                return None
            if not all(isinstance(source, str) and source.strip() for source in sources):
                return None
            return hashlib.sha256(repr(tuple(sources)).encode('utf-8', errors='surrogatepass')).digest()
        except Exception:
            # DOM 正在刷新、没有图片或测试替身不提供 src 时，保留原有编排。
            return None

    def _complete_login_captcha(self, deadline):
        """复用签到识别器处理当前官方验证码，不重新点击账号密码登录。"""
        solver = getattr(self, "_login_captcha_solver", None)
        if not solver or not self._login_captcha_ready:
            return self._login_failed("登录验证码识别依赖不可用")
        methods = {
            "slider": "solve_slider_captcha",
            "drag_tile": "solve_slider_captcha",
            "click": "solve_click_captcha",
            "icon_click": "solve_icon_click_captcha",
            "rotate": "solve_rotate_captcha",
        }
        loading_deadline = min(deadline, time.monotonic() + 15)
        last_fingerprint = None
        next_question_deadline = None
        last_rejected = False
        while time.monotonic() < deadline:
            if getattr(self, "stop_flag", lambda: False)():
                return False
            if self._login_authenticated():
                return True
            self._login_error()
            if getattr(self, "fatal_error", None):
                return self._login_failed(self.fatal_error)
            if not self.page.locator(".site-captcha:visible, div.gc-wrapper:visible").count():
                if not last_rejected:
                    return True
                # 答错会短暂卸载旧题；不能把这段不可见窗口当作验证通过。
                remaining = next_question_deadline - time.monotonic()
                if remaining <= 0:
                    return self._login_failed("登录验证码失败后题目未更新，本轮停止")
                time.sleep(min(0.25, remaining))
                continue
            if self._login_captcha_attempts >= 3:
                return self._login_failed("登录验证码连续 3 次未通过，本轮停止")
            fingerprint = self._login_captcha_fingerprint()
            if fingerprint is not None and fingerprint == last_fingerprint:
                # 未提交的本地识别失败，或明确答错但尚未换题，都不能反复处理同一张图。
                remaining = next_question_deadline - time.monotonic()
                if remaining <= 0:
                    return self._login_failed("登录验证码当前题目未更新，本轮未重复处理")
                time.sleep(min(0.25, remaining))
                continue
            captcha_type = solver.detect_captcha_type(self.page)
            if captcha_type == "none":
                if time.monotonic() >= loading_deadline:
                    return self._login_failed("官网登录验证码未加载完成或类型无法识别")
                time.sleep(0.25)
                continue
            method = methods.get(captcha_type)
            if method is None:
                return self._login_failed("官网显示未支持的登录验证码")
            if getattr(self, "stop_flag", lambda: False)():
                return False
            self._login_captcha_attempts += 1
            if fingerprint is None:
                fingerprint = self._login_captcha_fingerprint()
            last_fingerprint = fingerprint
            logging.info("自动处理登录验证码（第 %s/3 次，类型 %s）",
                         self._login_captcha_attempts, captcha_type)
            try:
                # is_available 失败等路径可能没建立本轮 watch，不能消费上一次的回执。
                solver._last_verification_watch = None
                getattr(solver, method)(self.page)
            except Exception as exc:
                logging.warning("登录验证码处理异常（%s）", type(exc).__name__)
            finally:
                # solver 中途异常或插件停止后仍释放鼠标，避免残留按下状态。
                try:
                    self.page.mouse.up()
                except Exception:
                    pass
            if getattr(self, "stop_flag", lambda: False)():
                return False
            watch = getattr(solver, "_last_verification_watch", None)
            results = watch.get('results') if isinstance(watch, dict) else None
            if isinstance(watch, dict) and watch.get('limited') is True:
                self.fatal_error = "登录或验证码次数受限，请稍后重试"
                return self._login_failed(self.fatal_error)
            if self._login_authenticated():
                return True
            if (isinstance(watch, dict) and watch.get('submitted') is True
                    and not (isinstance(results, list) and any(result is True or result is False for result in results))):
                return self._login_failed("登录验证码已提交但回执未确认，本轮不再重提")
            last_rejected = isinstance(results, list) and any(result is False for result in results)
            # 明确答错后官网会请求下一题，沿用原有 15 秒加载预算覆盖其 10 秒请求超时；
            # 未提交的本地识别失败则只短等 5 秒，不反复处理同一张图。
            next_question_deadline = min(deadline, time.monotonic() + (15 if last_rejected else 5))
            if (not last_rejected
                    and not self.page.locator(".site-captcha:visible, div.gc-wrapper:visible").count()):
                return True
            loading_deadline = min(deadline, time.monotonic() + 15)
            remaining = deadline - time.monotonic()
            if remaining > 0:
                time.sleep(min(1, remaining))
        return self._login_failed("官网登录验证码处理超时")

    def _wait_login_result(self):
        deadline = time.monotonic() + 20
        slider_deadline = None
        closed_at = None
        on_slider = getattr(self, "on_login_slider", None)
        while time.monotonic() < deadline:
            if getattr(self, "stop_flag", lambda: False)():
                return False
            try:
                if self._login_authenticated():
                    logging.info("登录成功")
                    self.save_cookies()
                    return True
                error = self._login_error()
                if error == self._slider_message:
                    if slider_deadline is None:
                        slider_deadline = time.monotonic() + 90
                        if on_slider:
                            on_slider(True)
                    if not self._complete_login_captcha(slider_deadline):
                        return False
                    closed_at = time.monotonic()
                    deadline = closed_at + 20
                    logging.info("登录验证码处理结束，等待官网确认登录结果")
                elif error:
                    return self._login_failed(error)
                elif slider_deadline is not None and closed_at is None:
                    # 与签到一致，弹窗消失不代表服务器已接受登录。
                    closed_at = time.monotonic()
                    deadline = closed_at + 20
                    logging.info("验证窗口已关闭，等待官网登录结果，不再次提交")
            except Exception as exc:
                if not isinstance(exc, PlaywrightTimeout) and "execution context was destroyed" not in str(exc).lower():
                    raise
            time.sleep(0.5)

        if getattr(self, "stop_flag", lambda: False)():
            return False
        if slider_deadline is not None and closed_at is None:
            return self._login_failed(self._slider_message)
        error = self._login_error()
        if error:
            return self._login_failed(error)
        logging.info("等待 20 秒仍未确认登录，访问个人中心核对一次")
        if closed_at is None:
            self._goto_with_retry(self.base_url + "home.php?mod=space", purpose="个人中心", timeout_ms=60000, retries=2)
        else:
            self.page.goto(self.base_url + "home.php?mod=space&do=profile",
                           wait_until="domcontentloaded", timeout=15000)
        if getattr(self, "stop_flag", lambda: False)():
            return False
        if self._login_authenticated():
            logging.info("登录成功")
            self.save_cookies()
            return True
        reason = "验证窗口已关闭，但官网未确认登录" if closed_at is not None else "未发现已登录标记，请检查官网验证状态"
        return self._login_failed(self._login_error() or reason)

    def login(self):
        """自动登录"""
        self.login_failure = ""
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
            start_time = time.monotonic()
            controls = None
            
            while time.monotonic() - start_time < max_wait:
                if getattr(self, "stop_flag", lambda: False)():
                    return False
                # CF 自行放行后也可能才出现访问确认页。
                if not self.handle_visit_confirmation(destination=login_url):
                    return False
                content = self.page.content()
                
                if "Checking your browser" in content or "Just a moment" in content:
                    elapsed = int(time.monotonic() - start_time)
                    logging.info(f"等待Cloudflare验证... ({elapsed}秒)")
                    time.sleep(3)
                    continue
                
                # 检查是否已登录
                if self._login_authenticated():
                    logging.info("检测到已登录状态")
                    return True

                controls = self._login_controls()
                if controls:
                    elapsed = int(time.monotonic() - start_time)
                    logging.info(f"登录表单已就绪 (耗时 {elapsed}秒)")
                    break
                
                time.sleep(3)
            
            if not controls:
                return self._login_failed("未找到唯一可用的完整登录表单，未提交账号密码")
            form, username_input, password_input, login_button = controls
            # 填写同一表单，避免填入顶栏后却点击主登录按钮。
            logging.debug("填写登录表单...")
            
            try:
                # 用户名
                username_input.fill(self.username, timeout=30000)
                logging.debug("已填写登录用户名")
                
                # 密码
                password_input.fill(self.password, timeout=30000)
                logging.debug("填写密码")
            except Exception as e:
                # 页面/Playwright 错误可能含已填账号、密码或隐藏表单凭据。
                return self._login_failed("填写登录表单失败（%s），未提交登录" % type(e).__name__)
            
            # 安全提问
            if self.security_question_id and str(self.security_question_id) != "0":
                if not self.security_answer:
                    return self._login_failed("已设置安全提问但缺少答案，未提交登录")
                try:
                    question_select = form.locator('select[name="questionid"]').first
                    if not question_select.is_visible(timeout=2000):
                        return self._login_failed("当前表单缺少安全提问，未提交登录")
                    question_select.select_option(str(self.security_question_id))
                    answer_input = form.locator('input[name="answer"]').first
                    answer_input.fill(self.security_answer)
                except Exception:
                    return self._login_failed("无法在当前登录表单填写安全提问，未提交登录")

            if getattr(self, "stop_flag", lambda: False)():
                return False
            self._prepare_login_captcha()
            if getattr(self, "stop_flag", lambda: False)():
                return False
            # 只提交一次；等待可见结果，不用 HTTP 200 或跳转 URL 冒充成功。
            try:
                login_button.click()
            except PlaywrightTimeout:
                logging.warning("登录点击等待超时，仅核对官网结果，不再次点击")
            logging.info("等待官网登录结果，不重复点击")
            try:
                return self._wait_login_result()
            finally:
                if getattr(self, "on_login_slider", None):
                    self.on_login_slider(False)
                    
        except Exception as e:
            return self._login_failed("登录页面或网络异常（%s），未再次提交" % type(e).__name__)
    
    def check_login_status(self):
        """检查登录状态"""
        try:
            if not self.handle_visit_confirmation(destination=self.base_url + "home.php?mod=space&do=profile"):
                return False
            if self._login_authenticated():
                logging.info("已登录")
                return True
            
            # 访问个人中心确认
            logging.debug("访问个人中心确认登录状态...")
            self._goto_with_retry(self.base_url + "home.php?mod=space&do=profile", purpose="登录状态检查", timeout_ms=60000, retries=2)
            time.sleep(2)
            
            current_url = self.page.url
            
            if self._login_authenticated():
                logging.info("登录状态有效")
                return True
            
            if "member.php?mod=logging" in current_url and "action=login" in current_url:
                logging.debug("ℹ已跳转到登录页面，登录状态已过期")
                return False
            
            logging.warning("登录状态不明确")
            return False
            
        except Exception as e:
            return self._login_failed("会话核验异常（%s），已保留原登录状态" % type(e).__name__)

    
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
    
