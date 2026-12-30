# -*- coding: utf-8 -*-
"""
验证码识别模块 —— 本地多算法融合方案
滑块/拼图: ddddocr.slide_match + OpenCV Canny 边缘模板匹配
点选文字: ddddocr 目标检测 + OCR 分类
旋转验证码: 径向能量 + 环带方差对齐
滑动轨迹: 贝塞尔三阶段 + 高斯抖动 + 微回拉
"""

import math
import json
import logging as _logging
logging = _logging.getLogger(__name__)
import random
import re
import time
from io import BytesIO
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import cv2
import numpy as np
from PIL import Image

try:
    import ddddocr
except Exception:
    ddddocr = None


def cleanup_debug_files(debug_dir, patterns, keep=3):
    if not debug_dir:
        return
    try:
        for pattern in patterns:
            files = sorted(
                Path(debug_dir).glob(pattern),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            for f in files[keep:]:
                try:
                    f.unlink()
                except OSError:
                    pass
    except Exception:
        pass


def _bezier_curve(p0, p1, p2, p3, steps):
    points = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        x = u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1]
        points.append((x, y))
    return points


def generate_slide_track(distance):
    """贝塞尔三阶段轨迹: 加速 匀速 减速 + 高斯抖动 + 微回拉"""
    distance = int(round(distance))
    direction = -1 if distance < 0 else 1
    distance = abs(distance)
    if distance == 0:
        return [{'x': 0, 'y': 0, 't': 20}]

    mid1 = distance * random.uniform(0.55, 0.7)
    mid2 = distance * random.uniform(0.85, 0.95)
    overshoot = distance + random.uniform(2, 5)

    p0 = (0, 0)
    p1 = (mid1 * 0.4, random.uniform(-3, 3))
    p2 = (mid2, random.uniform(-2, 2))
    p3 = (overshoot, random.uniform(-1, 1))

    num_steps = max(20, int(distance / 6))
    raw_points = _bezier_curve(p0, p1, p2, p3, num_steps)

    track = []
    for i, (bx, by) in enumerate(raw_points[1:], 1):
        progress = i / num_steps
        jitter_y = random.gauss(0, 1.2)
        if progress < 0.3:
            dt = random.randint(12, 20)
        elif progress < 0.7:
            dt = random.randint(8, 14)
        else:
            dt = random.randint(18, 32)
        track.append({'x': bx, 'y': by + jitter_y, 't': dt})

    pullback = distance - random.uniform(1, 4)
    track.append({'x': pullback, 'y': random.gauss(0, 0.5), 't': random.randint(30, 50)})
    track.append({'x': float(distance), 'y': random.gauss(0, 0.3), 't': random.randint(20, 35)})
    if direction < 0:
        for point in track:
            point['x'] *= -1
    return track


# ---------------------------------------------------------------------------
# CaptchaSolver
# ---------------------------------------------------------------------------

class CaptchaSolver:
    """本地验证码识别器: ddddocr + OpenCV 多算法融合"""

    def __init__(self, config=None):
        self.config = config or {}
        self._ocr = None
        self._classifier = None
        self._verification_watch = None

    @staticmethod
    def _classify_verification_response(response):
        """Return True/False for decisive captcha responses, otherwise None."""
        try:
            url = str(getattr(response, 'url', '') or '').lower()
            resource_type = str(getattr(response.request, 'resource_type', '') or '').lower()
            if resource_type not in {'xhr', 'fetch'}:
                return None
            endpoint = urlsplit(url)
            query = parse_qs(endpoint.query)
            official = endpoint.path == '/misc.php' and query.get('mod') == ['captcha']
            if official and query.get('action') != ['check']:
                # 获取题图同样返回 code=200，不能误当成验证通过。
                return None
            text = str(response.text() or '')[:8000]
        except Exception:
            return None
        if official:
            # 官网 dialog.js：check 的成功条件是 data=ok 且有 ticket，
            # 422/410 为答错/过期并自动换题。HTTP 200 本身不是验证成功。
            if str(getattr(response.request, 'method', '')).upper() != 'POST':
                return None
            try:
                payload = json.loads(text)
            except (TypeError, ValueError):
                return None
            if not isinstance(payload, dict):
                return None
            if payload.get('code') in (410, 422, 429):
                return False
            if (getattr(response, 'status', None) == 200
                    and payload.get('code') == 200 and payload.get('data') == 'ok'
                    and isinstance(payload.get('ticket'), str) and payload['ticket'].strip()):
                return True
            return None
        lowered = text.casefold()
        relevant = any(token in url for token in ('captcha', 'verify', 'validate', 'dd_sign', 'go-captcha'))
        relevant = relevant or any(token in lowered for token in (
            'captcha', '验证码', '验证成功', '验证失败', '校验成功', '校验失败', '签到成功',
        ))
        if not relevant:
            return None
        failure_markers = (
            '验证失败', '校验失败', '验证码错误', '验证码失败', '请重试', '再试一次',
            '"success":false', '"success": false', '"code":-1', '"code": -1',
        )
        if any(marker in lowered for marker in failure_markers):
            return False
        success_markers = (
            '验证成功', '校验成功', '签到成功', '"success":true', '"success": true',
            '"code":0', '"code": 0', '"status":"success"', '"status": "success"',
        )
        if any(marker in lowered for marker in success_markers):
            return True
        return None

    def _start_verification_watch(self, page):
        watch = {'results': [], 'submitted': False, 'limited': False,
                 'active': True, 'observed_requests': []}
        self._last_verification_watch = None

        def _official_check_url(value):
            try:
                endpoint = urlsplit(str(value or '').lower())
                query = parse_qs(endpoint.query)
                return (endpoint.path == '/misc.php' and query.get('mod') == ['captcha']
                        and query.get('action') == ['check'])
            except Exception:
                return False

        def _on_request(request):
            if not watch['active']:
                return
            if str(getattr(request, 'resource_type', '')).lower() not in {'xhr', 'fetch'}:
                return
            # 兼容接口可能要读取回执才知道用途；仅保存本轮请求对象，不读请求正文。
            if not any(request is known for known in watch['observed_requests']):
                watch['observed_requests'].append(request)
            if (_official_check_url(getattr(request, 'url', ''))
                    and str(getattr(request, 'method', '')).upper() == 'POST'):
                watch['submitted'] = True

        def _on_response(response):
            if not watch['active']:
                return
            request = getattr(response, 'request', None)
            # 官方及兼容回执均须属于本轮，拒绝启动监听前已发出的迟到请求。
            if not any(request is known for known in watch['observed_requests']):
                return
            official = _official_check_url(getattr(response, 'url', ''))
            if official:
                watch['limited'] = watch['limited'] or getattr(response, 'status', None) == 429
                try:
                    payload = json.loads(str(response.text() or '')[:8000])
                    if isinstance(payload, dict) and payload.get('code') == 429:
                        watch['limited'] = True
                except Exception:
                    pass
            result = self._classify_verification_response(response)
            if result is not None:
                watch['results'].append(result)
                logging.info("验证码服务端结果：%s", "通过" if result else "未通过")

        try:
            page.on('request', _on_request)
            watch['request_callback'] = _on_request
        except Exception:
            watch['request_callback'] = None
        try:
            page.on('response', _on_response)
            watch['callback'] = _on_response
        except Exception:
            watch['callback'] = None
        self._verification_watch = watch
        return watch

    def _stop_verification_watch(self, page, watch):
        if watch is not None:
            watch['active'] = False
            for event, key in (('request', 'request_callback'), ('response', 'callback')):
                callback = watch.get(key)
                if callback:
                    try:
                        page.remove_listener(event, callback)
                    except Exception:
                        pass
                watch[key] = None
            # 调用方只需内存中的提交/限频/结果状态，不保留请求正文或页面引用。
            watch.get('observed_requests', []).clear()
            self._last_verification_watch = watch
        if self._verification_watch is watch:
            self._verification_watch = None

    def _init_ddddocr(self):
        if self._ocr is not None and self._classifier is not None:
            return
        if ddddocr is None:
            raise RuntimeError('ddddocr not installed')
        if self._ocr is None:
            self._ocr = ddddocr.DdddOcr(det=True, ocr=False, show_ad=False)
        if self._classifier is None:
            # ddddocr 的检测模式不能调用 classification，点选文字须使用独立识别实例。
            self._classifier = ddddocr.DdddOcr(det=False, ocr=True, show_ad=False)

    def is_available(self):
        try:
            self._init_ddddocr()
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
    # 验证码类型检测
    # ------------------------------------------------------------------

    def detect_captcha_type(self, page):
        try:
            if not self._is_captcha_visible(page):
                return 'none'
            time.sleep(0.5)

            has_tile = page.locator('div.gc-tile').count() > 0
            has_rotate_pic = page.locator('div.gc-rotate-picture').count() > 0
            has_rotate_thumb = page.locator('div.gc-rotate-thumb').count() > 0
            has_dots = page.locator('div.gc-dots').count() > 0
            has_word = page.locator('div.gc-word').count() > 0
            has_slidebar = page.locator('div.gc-drag-slide-bar').count() > 0
            has_button = page.locator('div.gc-button-block button').count() > 0

            # tile 优先: 有拼图块就是拼图类型, 不管有没有 gc-thumb
            if has_tile:
                if has_slidebar:
                    return 'slider'
                return 'drag_tile'
            # 旋转: 只有 div.gc-rotate-picture/thumb 才算
            if has_rotate_pic or has_rotate_thumb:
                return 'rotate'
            if has_word:
                return 'click'
            if has_dots or has_button:
                return 'icon_click'
            return 'none'
        except Exception:
            return 'none'

    def _is_captcha_visible(self, page):
        try:
            wrapper = page.locator('div.gc-wrapper')
            return wrapper.count() > 0 and wrapper.first.is_visible()
        except Exception:
            return False

    def _get_visible_text(self, page, selectors):
        for sel in selectors:
            try:
                loc = page.locator(sel)
                if loc.count() > 0:
                    text = loc.first.inner_text().strip()
                    if text:
                        return text
            except Exception:
                continue
        return ''

    # ------------------------------------------------------------------
    # 滑块 / 拼图块验证码
    # ------------------------------------------------------------------

    def solve_slider_captcha(self, page):
        if not self.is_available():
            return False
        watch = self._start_verification_watch(page)
        try:
            if page.locator('div.gc-tile').count() > 0:
                return self._solve_drag_tile(page)
            return self._solve_slider_handle(page)
        except Exception:
            return False
        finally:
            self._stop_verification_watch(page, watch)

    def _solve_drag_tile(self, page):
        cap = self._capture_slider_images(page)
        if not cap or not cap[0] or not cap[1]:
            return False
        bg_bytes, tgt_bytes, tile_rect = cap
        gap_pos = self._detect_gap_2d(tgt_bytes, bg_bytes, tile_rect)
        if gap_pos is None:
            return False
        gap_x, gap_y = gap_pos
        has_slidebar = page.locator('div.gc-drag-slide-bar').count() > 0
        if has_slidebar:
            if not self._drag_by_displacement(page, gap_x):
                return False
        else:
            if not self._drag_tile_directly(page, gap_x, gap_y):
                return False
        return self._wait_captcha_closed(page)

    def _solve_slider_handle(self, page):
        cap = self._capture_slider_images(page)
        if not cap or not cap[0] or not cap[1]:
            return False
        bg_bytes, tgt_bytes, tile_rect = cap
        gap_pos = self._detect_gap_2d(tgt_bytes, bg_bytes, tile_rect)
        if gap_pos is None:
            return False
        gap_x, _ = gap_pos
        if not self._drag_by_displacement(page, gap_x):
            return False
        return self._wait_captcha_closed(page)

    def _wait_captcha_closed(self, page, timeout=12.0):
        """验证码真正通过的标志: wrapper 持续消失, 而不是失败后被重置成新一题
        失败时 go-captcha 会关闭旧 wrapper 短暂不可见, 然后重新显示新题
        所以需要等更久, 并要求连续多次检测都不可见才判定成功
        """
        # 官网 check 请求允许等待 10 秒；预算还要覆盖回执后的消失确认。
        # 正常成功/失败会提前返回，不固定等待整个预算。
        deadline = time.monotonic() + timeout
        consecutive_gone = 0
        required = 5  # 连续 5 次 (>= 1.5s) 都不可见才算真消失

        while time.monotonic() < deadline:
            results = (self._verification_watch or {}).get('results', [])
            if False in results:
                return False
            try:
                wrapper = page.locator('div.gc-wrapper')
                if wrapper.count() == 0:
                    consecutive_gone += 1
                else:
                    visible = False
                    try:
                        visible = wrapper.first.is_visible(timeout=200)
                    except Exception:
                        visible = False
                    if visible:
                        # 提交结果尚未返回时仍会显示原题，不能立即重试。
                        # 重新出现也须清零，不能把短暂卸载当成通过。
                        consecutive_gone = 0
                    else:
                        consecutive_gone += 1
                if consecutive_gone >= required and True in results:
                    return True
            except Exception:
                consecutive_gone += 1
                if consecutive_gone >= required and True in results:
                    return True
            remaining = deadline - time.monotonic()
            if remaining > 0:
                time.sleep(min(0.3, remaining))
        # 没拿到明确的服务端成功响应时返回 False。调用方会重新检测验证码是否仍可见，
        # 并最终以签到页状态为准，避免把弹窗短暂消失误报成通过。
        return False

    def _capture_slider_images(self, page):
        """返回 (bg_bytes_with_tile_masked, tgt_bytes, tile_rect_in_bg_image_coords)
        bg_bytes: 原始 gc-picture 截图, mask 掉 tile 区域避免 ddddocr 把拼图块本身识别成缺口
        tgt_bytes: 拼图块独立截图
        tile_rect: tile 在 bg 图像像素坐标系下的 (x, y, w, h), 用于 mask 和位移计算
        """
        try:
            bg_loc = None
            tgt_loc = None
            for _ in range(10):
                if page.locator('img.gc-picture').count() > 0:
                    bg_loc = page.locator('img.gc-picture').first
                elif page.locator('div.gc-body img').count() > 0:
                    bg_loc = page.locator('div.gc-body img').first

                for sel in ('div.gc-tile img', '.gc-tile img', 'div.gc-tile'):
                    if page.locator(sel).count() > 0:
                        tgt_loc = page.locator(sel).first
                        break

                if bg_loc and tgt_loc:
                    break
                time.sleep(0.3)

            if not bg_loc:
                return None
            bg_bytes = bg_loc.screenshot()
            tgt_bytes = tgt_loc.screenshot() if tgt_loc else None

            tile_rect = None
            if tgt_loc:
                try:
                    bg_box = bg_loc.bounding_box()
                    tile_box = tgt_loc.bounding_box()
                    if bg_box and tile_box:
                        bg_img = Image.open(BytesIO(bg_bytes))
                        scale_x = bg_img.width / bg_box['width']
                        scale_y = bg_img.height / bg_box['height']
                        tx = (tile_box['x'] - bg_box['x']) * scale_x
                        ty = (tile_box['y'] - bg_box['y']) * scale_y
                        tw = tile_box['width'] * scale_x
                        th = tile_box['height'] * scale_y
                        tile_rect = (int(tx), int(ty), int(tw), int(th))
                except Exception:
                    tile_rect = None

            return bg_bytes, tgt_bytes, tile_rect
        except Exception:
            return None

    def _mask_tile_in_bg(self, bg_bytes, tile_rect):
        """把 bg 图像中 tile 占据的矩形用周边平均色填充, 避免被识别为缺口"""
        if not tile_rect:
            return bg_bytes
        try:
            arr = cv2.imdecode(np.frombuffer(bg_bytes, np.uint8), cv2.IMREAD_COLOR)
            if arr is None:
                return bg_bytes
            x, y, w, h = tile_rect
            x = max(0, x); y = max(0, y)
            w = min(arr.shape[1] - x, w); h = min(arr.shape[0] - y, h)
            if w <= 0 or h <= 0:
                return bg_bytes
            pad = 8
            top = max(0, y - pad); bot = min(arr.shape[0], y + h + pad)
            left = max(0, x - pad); right = min(arr.shape[1], x + w + pad)
            ring = arr[top:bot, left:right].copy()
            inner_y0 = y - top; inner_x0 = x - left
            ring[inner_y0:inner_y0 + h, inner_x0:inner_x0 + w] = 0
            mean_color = ring[ring.sum(axis=2) > 0].mean(axis=0) if (ring.sum(axis=2) > 0).any() else np.array([128, 128, 128])
            arr[y:y + h, x:x + w] = mean_color.astype(np.uint8)
            ok, buf = cv2.imencode('.png', arr)
            return buf.tobytes() if ok else bg_bytes
        except Exception:
            return bg_bytes

    def _detect_gap(self, target_bytes, background_bytes, tile_rect=None):
        """返回 gap_x (缺口左上角 x 坐标, 图像像素)"""
        pos = self._detect_gap_2d(target_bytes, background_bytes, tile_rect)
        return pos[0] if pos else None

    def _detect_gap_2d(self, target_bytes, background_bytes, tile_rect=None):
        """返回缺口左上角 (gap_x, gap_y)，单位为背景截图像素。"""
        if not target_bytes:
            return None
        bg_for_match = self._mask_tile_in_bg(background_bytes, tile_rect) if tile_rect else background_bytes

        # 方法1: OpenCV Canny 边缘 + 模板匹配 (返回 x,y)
        try:
            pos = self._cv2_edge_match_2d(target_bytes, bg_for_match, tile_rect)
            if pos is not None:
                return pos
        except Exception:
            pass

        # 方法2: ddddocr 1.6 的 target_x/target_y 是中心，先统一为左上角。
        try:
            self._init_ddddocr()
            res = self._ocr.slide_match(target_bytes, bg_for_match, simple_target=True)
            if isinstance(res, dict):
                target = res.get('target')
                legacy_bbox = isinstance(target, (list, tuple)) and len(target) >= 4
                explicit_center = res.get('target_x') is not None and res.get('target_y') is not None
                if legacy_bbox:
                    # 旧版 target_x/target_y 是裁图偏移，不是目标中心，优先取边界框。
                    x, y = target[:2]
                elif explicit_center:
                    x, y = res['target_x'], res['target_y']
                elif isinstance(target, (list, tuple)) and len(target) >= 2:
                    x, y = target[:2]
                else:
                    return None
                tgt_arr = cv2.imdecode(np.frombuffer(target_bytes, np.uint8), cv2.IMREAD_GRAYSCALE)
                bg_arr = cv2.imdecode(np.frombuffer(background_bytes, np.uint8), cv2.IMREAD_GRAYSCALE)
                if tgt_arr is None or bg_arr is None:
                    return None
                tgt_h, tgt_w = tgt_arr.shape
                # 旧版四值 target 是边界框；新版两值 target 是中心点。
                if not legacy_bbox:
                    x, y = float(x) - tgt_w // 2, float(y) - tgt_h // 2
                else:
                    x, y = float(x), float(y)
                if not (math.isfinite(x) and math.isfinite(y)):
                    return None
                cand_x, cand_y = int(round(x)), int(round(y))
                if not (0 <= cand_x <= bg_arr.shape[1] - tgt_w and
                        0 <= cand_y <= bg_arr.shape[0] - tgt_h):
                    return None
                if tile_rect:
                    tx, ty, tw, th = tile_rect
                    if abs(cand_x - tx) < tw / 2 and abs(cand_y - ty) < th / 2:
                        return None
                return (cand_x, cand_y)
        except Exception:
            pass

        return None

    def _cv2_edge_match_2d(self, target_bytes, background_bytes, tile_rect=None):
        """多尺度轮廓定位，至少两种尺度一致才返回缺口左上角。"""
        bg_arr = cv2.imdecode(np.frombuffer(background_bytes, np.uint8), cv2.IMREAD_GRAYSCALE)
        tgt_arr = cv2.imdecode(np.frombuffer(target_bytes, np.uint8), cv2.IMREAD_GRAYSCALE)
        if bg_arr is None or tgt_arr is None:
            return None
        tgt_h, tgt_w = tgt_arr.shape
        bg_h, bg_w = bg_arr.shape
        if tgt_h > bg_h or tgt_w > bg_w:
            return None

        peaks = []
        for blur_size in (0, 3, 5):
            bg = cv2.GaussianBlur(bg_arr, (blur_size, blur_size), 0) if blur_size else bg_arr
            tgt = cv2.GaussianBlur(tgt_arr, (blur_size, blur_size), 0) if blur_size else tgt_arr
            bg_edge = cv2.Canny(bg, 50, 150)
            tgt_edge = cv2.Canny(tgt, 50, 150)
            if not np.any(tgt_edge):
                continue
            if tile_rect:
                tx, ty, tw, th = tile_rect
                pad = 4
                x1 = max(0, tx - pad); y1 = max(0, ty - pad)
                x2 = min(bg_w, tx + tw + pad); y2 = min(bg_h, ty + th + pad)
                bg_edge[y1:y2, x1:x2] = 0
            result = cv2.matchTemplate(bg_edge, tgt_edge, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, max_loc = cv2.minMaxLoc(result)
            if math.isfinite(max_val) and max_val >= 0.2:
                peaks.append((int(max_loc[0]), int(max_loc[1])))

        def agrees(first, second):
            return abs(first[0] - second[0]) <= 3 and abs(first[1] - second[1]) <= 3

        pairs = [(first, second) for index, first in enumerate(peaks)
                 for second in peaks[index + 1:] if agrees(first, second)]
        if len(peaks) == 3 and all(agrees(peaks[i], peaks[j]) for i in range(3) for j in range(i + 1, 3)):
            consensus = peaks
        elif len(pairs) == 1:
            consensus = pairs[0]
        else:
            # 单尺度低分假峰，或互相矛盾的重叠二元组，均交给备用识别器。
            return None
        # go-captcha tile 的 left/top 是左上角对齐，与拖拽坐标计算保持一致。
        return (int(round(float(np.median([point[0] for point in consensus])))),
                int(round(float(np.median([point[1] for point in consensus])))))

    def _drag_by_displacement(self, page, gap_x):
        try:
            tile_loc = page.locator('div.gc-tile').first
            if tile_loc.count() == 0:
                return False
            tile_box = tile_loc.bounding_box()
            bg_loc = page.locator('img.gc-picture').first
            bg_box = bg_loc.bounding_box()
            body_box = page.locator('div.gc-body').first.bounding_box()
            handle_box = page.locator('div.gc-drag-block').first.bounding_box()
            track_box = page.locator('div.gc-drag-slide-bar').first.bounding_box()
            if not all((tile_box, bg_box, body_box, handle_box, track_box)):
                return False
            bg_img = Image.open(BytesIO(bg_loc.screenshot()))
            scale_x = bg_box['width'] / bg_img.width
            # 官网 SlideComponent: thumbLeft = B + H * (X - N - B) / (X - G)。
            # X=容器宽，N=拼图宽，B=当前拼图left，G=手柄宽，H=手柄目标left。
            # 所有尺寸先统一到屏幕坐标，不能把拼图位移直接当成手柄位移。
            width = body_box['width']
            tile_left = tile_box['x'] - body_box['x']
            remaining = width - tile_box['width'] - tile_left
            travel = width - handle_box['width']
            target_left = bg_box['x'] + gap_x * scale_x - body_box['x']
            handle_left = handle_box['x'] - track_box['x']
            values = (width, tile_left, remaining, travel, target_left, handle_left, scale_x)
            if not all(math.isfinite(value) for value in values):
                return False
            if remaining <= 0 or travel <= 0 or scale_x <= 0:
                return False
            target_handle_left = (target_left - tile_left) * travel / remaining
            if not 0 <= target_handle_left <= travel:
                return False
            # 官网 mousedown 会把当前手柄left计入H，非零起点时须扣除，支持反向调整。
            displacement = target_handle_left - handle_left
            start_x = handle_box['x'] + handle_box['width'] / 2
            start_y = handle_box['y'] + handle_box['height'] / 2
            return self._drag_by_track(page, start_x, start_y, start_x + displacement, start_y)
        except Exception:
            return False

    def _drag_tile_directly(self, page, gap_x, gap_y):
        """直接拖拽 gc-tile 到缺口位置 (无底部滑块的拼图类型)"""
        try:
            tile_loc = page.locator('div.gc-tile').first
            if tile_loc.count() == 0:
                return False
            tile_box = tile_loc.bounding_box()
            bg_loc = page.locator('img.gc-picture').first
            bg_box = bg_loc.bounding_box()
            if not tile_box or not bg_box:
                return False
            bg_img = Image.open(BytesIO(bg_loc.screenshot()))
            scale_x = bg_box['width'] / bg_img.width
            scale_y = bg_box['height'] / bg_img.height

            # gap_x/gap_y 是缺口左上角 (图像像素), 转为屏幕坐标
            target_x = bg_box['x'] + gap_x * scale_x + tile_box['width'] / 2
            target_y = bg_box['y'] + gap_y * scale_y + tile_box['height'] / 2

            # tile 当前中心
            start_x = tile_box['x'] + tile_box['width'] / 2
            start_y = tile_box['y'] + tile_box['height'] / 2

            return self._drag_by_track_2d(page, start_x, start_y, target_x, target_y)
        except Exception:
            return False

    def _drag_by_track_2d(self, page, start_x, start_y, end_x, end_y):
        """2D 拖拽: 同时有 x 和 y 方向位移"""
        page.mouse.move(start_x, start_y)
        time.sleep(random.uniform(0.08, 0.16))
        try:
            page.mouse.down()
            dx = end_x - start_x
            dy = end_y - start_y
            num_steps = max(15, int(abs(dx) / 8))
            for i in range(1, num_steps + 1):
                progress = i / num_steps
                # ease-in-out
                t = progress * progress * (3 - 2 * progress)
                cx = start_x + dx * t + random.gauss(0, 0.8)
                cy = start_y + dy * t + random.gauss(0, 0.8)
                page.mouse.move(cx, cy, steps=2)
                time.sleep(random.uniform(0.01, 0.025))

            page.mouse.move(end_x, end_y, steps=3)
            time.sleep(random.uniform(0.05, 0.1))
        finally:
            page.mouse.up()
        time.sleep(random.uniform(0.3, 0.6))
        return True

    # ------------------------------------------------------------------
    # 图标点选验证码 (gc-dots, 按 header 提示顺序点击大图中的图标)
    # ------------------------------------------------------------------

    def solve_icon_click_captcha(self, page):
        if not self.is_available():
            return False
        watch = self._start_verification_watch(page)
        try:
            bg_loc = page.locator('img.gc-picture').first
            if bg_loc.count() == 0:
                return False
            bg_box = bg_loc.bounding_box()
            bg_bytes = bg_loc.screenshot()
            if not bg_box or not bg_bytes:
                return False

            header_img_loc = page.locator('div.gc-header img').first
            if header_img_loc.count() == 0:
                return False
            header_bytes = header_img_loc.screenshot()
            if not header_bytes:
                return False

            templates = self._split_header_icons(header_bytes)
            if not templates:
                return False

            bg_img = Image.open(BytesIO(bg_bytes))
            boxes = self._distinct_click_boxes(
                self._ocr.detection(bg_bytes), bg_img.width, bg_img.height,
            )
            candidates = []
            for box in boxes:
                x1, y1, x2, y2 = box[0], box[1], box[2], box[3]
                if x2 - x1 < 8 or y2 - y1 < 8:
                    continue
                crop = bg_img.crop((x1, y1, x2, y2)).convert('L')
                crop_arr = cv2.resize(np.asarray(crop), (40, 40))
                candidates.append({
                    'cx': (x1 + x2) // 2,
                    'cy': (y1 + y2) // 2,
                    'feat': crop_arr,
                })
            if len(candidates) < len(templates):
                return False

            scale_x = bg_box['width'] / bg_img.width
            scale_y = bg_box['height'] / bg_img.height
            click_positions = []
            matched_indices = self._match_icon_candidates(templates, candidates)
            if matched_indices is None:
                logging.warning("图片点选验证码匹配可信度不足或存在歧义，本轮不提交")
                return False
            for best_idx in matched_indices:
                cand = candidates[best_idx]
                px = bg_box['x'] + cand['cx'] * scale_x
                py = bg_box['y'] + cand['cy'] * scale_y
                click_positions.append((px, py))
            if len(set(click_positions)) != len(click_positions):
                return False

            for px, py in click_positions:
                page.mouse.click(px, py)
                time.sleep(random.uniform(0.25, 0.45))

            confirm = page.locator('div.gc-button-block button').first
            if confirm.count() > 0:
                time.sleep(random.uniform(0.2, 0.4))
                confirm.click()
            return self._wait_captcha_closed(page)
        except Exception:
            return False
        finally:
            self._stop_verification_watch(page, watch)

    def _match_icon_candidates(self, templates, candidates):
        """拒绝低相关、相近分数或重复目标；阈值是保守提交门槛，不是通过率。"""
        if not templates or len(candidates) < len(templates):
            return None
        selected = []
        for tpl in templates:
            scores = [self._template_similarity(tpl, candidate['feat']) for candidate in candidates]
            if not all(math.isfinite(score) for score in scores):
                return None
            ranked = sorted(range(len(scores)), key=lambda index: scores[index], reverse=True)
            best = ranked[0]
            if scores[best] < 0.35:
                return None
            if len(ranked) > 1:
                margin = scores[best] - scores[ranked[1]]
                if margin < 0.08 and not math.isclose(margin, 0.08, rel_tol=0, abs_tol=1e-12):
                    return None
            if best in selected:
                return None
            selected.append(best)
        return selected

    def _split_header_icons(self, header_bytes):
        """由检测中心间距确认完整提示图的等距槽位，不按干扰线宽度猜数量。"""
        arr = cv2.imdecode(np.frombuffer(header_bytes, np.uint8), cv2.IMREAD_GRAYSCALE)
        if arr is None:
            return []
        h, width = arr.shape[:2]
        if h < 8 or width < 16:
            return []
        try:
            detected = self._ocr.detection(header_bytes)
            detected = [] if detected is None else list(detected)
        except Exception as exc:
            logging.debug("检测验证码提示图失败（%s）", type(exc).__name__)
            return []
        boxes = []
        for box in detected:
            try:
                coordinates = np.asarray(box, dtype=np.float64)
            except (TypeError, ValueError):
                return []
            if coordinates.shape != (4,) or not np.isfinite(coordinates).all():
                return []
            x1, y1, x2, y2 = coordinates
            if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= h):
                return []
            if x2 - x1 >= 6 and y2 - y1 >= 8:
                boxes.append((x1, y1, x2, y2))
        if not 2 <= len(boxes) <= 6:
            return []
        boxes.sort(key=lambda box: (box[0] + box[2]) / 2)
        centers = np.array([(box[0] + box[2]) / 2 for box in boxes])
        gaps = np.diff(centers)
        spacing = float(np.median(gaps))
        if spacing <= 0:
            return []
        count = round(width / spacing)
        if not len(boxes) <= count <= 6:
            return []
        slot_width = width / count
        slots = np.floor(centers / slot_width).astype(int)
        # 漏掉一项时可以补齐对应槽；重复、跨槽或不规则间距不能猜成新目标。
        if len(set(slots)) != len(slots) or np.any(slots < 0) or np.any(slots >= count):
            return []
        if np.any(np.abs(gaps - np.diff(slots) * slot_width) > slot_width * 0.25):
            return []
        offsets = centers - (slots + 0.5) * slot_width
        if abs(float(np.median(offsets))) > slot_width * 0.4:
            return []
        if np.any(np.abs(offsets - np.median(offsets)) > slot_width * 0.25):
            return []
        if any(box[2] - box[0] > slot_width * 1.1 for box in boxes):
            return []
        y_centers = [(box[1] + box[3]) / 2 for box in boxes]
        if max(y_centers) - min(y_centers) > h * 0.5:
            return []
        by_slot = dict(zip(slots, boxes))
        templates = []
        for index in range(count):
            box = by_slot.get(index)
            if box is not None:
                x1, y1, x2, y2 = box
                crop = arr[max(0, int(y1) - 1):min(h, math.ceil(y2) + 1),
                           max(0, int(x1) - 1):min(width, math.ceil(x2) + 1)]
            else:
                left, right = round(index * slot_width), round((index + 1) * slot_width)
                crop = arr[:, left:right]
                rows = np.flatnonzero(crop.std(axis=1) > 5)
                columns = np.flatnonzero(crop.std(axis=0) > 5)
                if len(rows) < 8 or len(columns) < 6:
                    return []
                crop = crop[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1]
            if crop.size == 0 or float(crop.std()) < 5:
                return []
            templates.append(cv2.resize(crop, (40, 40)))
        return templates

    def _template_similarity(self, tpl, feat):
        """归一化互相关相似度"""
        a = tpl.astype(np.float32) - tpl.mean()
        b = feat.astype(np.float32) - feat.mean()
        denom = (a.std() * b.std() * a.size) + 1e-6
        return float((a * b).sum() / denom)

    # ------------------------------------------------------------------
    # 点选文字验证码
    # ------------------------------------------------------------------

    def solve_click_captcha(self, page):
        if not self.is_available():
            return False
        watch = self._start_verification_watch(page)
        try:
            # 只对 gc-picture 区域做检测, 避免 header/footer 干扰
            bg_loc = page.locator('img.gc-picture').first
            if bg_loc.count() == 0:
                bg_loc = page.locator('div.gc-body img').first
            if bg_loc.count() == 0:
                return False
            bg_bytes = bg_loc.screenshot()
            bg_box = bg_loc.bounding_box()
            if not bg_bytes or not bg_box:
                return False

            words = self._extract_click_words(page)
            if not words:
                logging.warning("点选验证码未识别出提示文字，放弃本轮以等待新题")
                return False

            bg_img = Image.open(BytesIO(bg_bytes))
            boxes = self._distinct_click_boxes(
                self._ocr.detection(bg_bytes), bg_img.width, bg_img.height,
            )
            if len(boxes) < len(words):
                logging.warning("点选验证码有效目标框不足，本轮不提交")
                return False
            candidates = []
            for box in boxes:
                x1, y1, x2, y2 = box[0], box[1], box[2], box[3]
                crop = bg_img.crop((x1, y1, x2, y2))
                buf = BytesIO()
                crop.save(buf, format='PNG')
                text = self._classifier.classification(buf.getvalue()).strip()
                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                candidates.append((cx, cy, text))

            # 必须有唯一的完整匹配，不能因贪心占用候选而漏字，
            # 也不能在多个同样可信的顺序之间盲猜并提交。
            selected = self._match_click_words(words, candidates)
            if selected is None:
                logging.warning("点选验证码目标匹配不完整或存在歧义，本轮不提交")
                return False

            # 转换为屏幕坐标并点击
            scale_x = bg_box['width'] / bg_img.width
            scale_y = bg_box['height'] / bg_img.height
            for cx, cy in selected:
                page.mouse.click(bg_box['x'] + cx * scale_x, bg_box['y'] + cy * scale_y)
                time.sleep(random.uniform(0.25, 0.45))

            # 点确认按钮
            confirm = page.locator('div.gc-button-block button').first
            if confirm.count() > 0:
                time.sleep(random.uniform(0.2, 0.4))
                confirm.click()

            return self._wait_captcha_closed(page)
        except Exception:
            return False
        finally:
            self._stop_verification_watch(page, watch)

    @staticmethod
    def _distinct_click_boxes(boxes, width, height):
        """校验检测框，并合并同一字形的重叠检测；不合并真正分离的同字。"""
        valid = []
        if boxes is None:
            return valid
        for box in boxes:
            try:
                values = np.asarray(box, dtype=np.float64)
                if values.shape != (4,) or not np.isfinite(values).all():
                    continue
                x1, y1, x2, y2 = values
                if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
                    continue
                x1, y1, x2, y2 = math.floor(x1), math.floor(y1), math.ceil(x2), math.ceil(y2)
                if x2 - x1 < 8 or y2 - y1 < 8:
                    continue
                valid.append((x1, y1, x2, y2))
            except (TypeError, ValueError, OverflowError):
                continue
        # 保留完整的字形框，避免同一对象的两个近似中心被当成两个目标。
        valid.sort(key=lambda b: -((b[2] - b[0]) * (b[3] - b[1])))
        distinct = []
        for box in valid:
            area = (box[2] - box[0]) * (box[3] - box[1])
            duplicate = False
            for kept in distinct:
                overlap = max(0, min(box[2], kept[2]) - max(box[0], kept[0])) * max(
                    0, min(box[3], kept[3]) - max(box[1], kept[1]),
                )
                smaller = min(area, (kept[2] - kept[0]) * (kept[3] - kept[1]))
                if overlap / smaller >= 0.7:
                    duplicate = True
                    break
            if not duplicate:
                distinct.append(box)
        return distinct

    def _match_click_words(self, words, candidates):
        """求唯一最优完整匹配：优先精确 OCR，相同目标的排列视为等价。"""
        if not words or len(candidates) < len(words):
            return None
        normalized = [self._normalize_candidate_text(item[2]) for item in candidates]
        choices = []
        for word in words:
            matches = [(index, int(text != word)) for index, text in enumerate(normalized)
                       if text and word in text]
            if not matches:
                return None
            choices.append(sorted(matches, key=lambda item: (item[1], item[0])))

        best_cost = len(words) + 1
        best_assignment = None
        best_signatures = set()
        assignment = []
        used = set()
        visited = 0
        exhausted = False
        floor_cost = sum(min(cost for _, cost in options) for options in choices)

        def search(position, cost):
            nonlocal best_cost, best_assignment, visited, exhausted
            visited += 1
            # OCR 噪声可能产生大量模糊候选，穷举必须有界；预算耗尽时不猜答案。
            if visited > 4096:
                exhausted = True
                return
            if cost > best_cost or (len(best_signatures) > 1 and best_cost == floor_cost):
                return
            if position == len(words):
                groups = {}
                for word, index in zip(words, assignment):
                    groups.setdefault(word, []).append(index)
                signature = tuple(sorted((word, tuple(sorted(indices))) for word, indices in groups.items()))
                if cost < best_cost:
                    best_cost = cost
                    best_signatures.clear()
                    best_assignment = list(assignment)
                best_signatures.add(signature)
                return
            previous_same = next((i for i in range(position - 1, -1, -1)
                                  if words[i] == words[position]), None)
            for index, penalty in choices[position]:
                if index in used or (previous_same is not None and index <= assignment[previous_same]):
                    continue
                used.add(index)
                assignment.append(index)
                search(position + 1, cost + penalty)
                assignment.pop()
                used.remove(index)
                if exhausted:
                    return

        search(0, 0)
        if exhausted or best_assignment is None or len(best_signatures) != 1:
            return None
        selected = [(candidates[index][0], candidates[index][1]) for index in best_assignment]
        # 相交或异常检测框可能不满足面积去重阈值，但最终落点仍不能重复。
        return selected if len(set(selected)) == len(selected) else None

    def _extract_click_hint(self, page):
        for selector in (
            'div.gc-word', 'div.gc-header', 'div.gc-tips',
            'div.gc-head', 'div.gc-info',
        ):
            hint = self._get_visible_text(page, [selector])
            hint = re.sub(r'\s+', ' ', hint).strip() if hint else ''
            # 较早的节点可能只有操作说明，不能遮蔽后面的真实目标。
            if self._normalize_words(hint):
                return hint
        return ''

    def _extract_click_words(self, page):
        """读取点选顺序：优先 DOM 文本，取不到时 OCR 提示小图。"""
        words = self._normalize_words(self._extract_click_hint(page))
        if words:
            return words

        for selector in (
            'div.gc-word img', 'div.gc-word',
            'div.gc-header img', 'img.gc-thumb',
        ):
            try:
                locator = page.locator(selector).first
                if locator.count() == 0 or not locator.is_visible(timeout=300):
                    continue
                image_bytes = locator.screenshot()
                if not image_bytes:
                    continue
                recognized = self._classifier.classification(image_bytes).strip()
                # 独立提示图是目标本身；其中的“请”“验证”“click”也可能是目标，
                # 不应再按完整操作说明删除。整块容器截图则仍须解析说明前缀。
                words = self._normalize_words(recognized, raw_targets=selector != 'div.gc-word')
                if words:
                    logging.info("点选验证码提示识别：%s", " ".join(words))
                    return words
            except Exception as exc:
                logging.debug("读取点选验证码提示图失败（%s，%s）", selector, type(exc).__name__)
        return []

    def _normalize_words(self, hint, *, raw_targets=False):
        if not hint:
            return []
        text = re.sub(r'\s+', ' ', str(hint)).strip()
        if not raw_targets:
            # 只移除开头完整的操作短语；绝不全局删除与指令同形的目标字。
            chinese = re.match(
                r'^(?:请(?:您|先)?\s*)?(?:(?:按(?:照)?顺序|依次|顺序)\s*)?'
                r'(?:点击|点选|选出|选择)\s*', text,
            )
            english = re.match(r'(?i)^(?:please\s+)?(?:tap|click|select|choose)(?=\s|[:：]|$)\s*', text)
            if chinese:
                text = text[chinese.end():].strip()
                explicit_targets = text.startswith((':', '：', '「', '『', '“', '‘', '"', '【', '(', '['))
                text = text.lstrip(' :：')
                if not explicit_targets:
                    text = re.sub(r'^(?:下图|图中|图片中|图内|下面|以下)(?:中)?(?:的)?\s*', '', text)
                    # 没有目标的说明必须触发提示图回退，不能把“中的”等残字当目标。
                    if re.fullmatch(
                        r'(?:文字|汉字|字符|字母|数字|目标|图标)?\s*'
                        r'(?:(?:来|以)?(?:完成|进行)?(?:安全)?验证)?\s*[:：。.!！]?', text,
                    ):
                        return []
                    text = re.sub(
                        r'^(?:文字|汉字|字符|字母|数字|目标|图标)'
                        r'(?:\s*[:：]\s*|\s+(?=\S)|\s*(?=[「『“‘\"【(\[]))', '', text,
                    )
            elif english:
                text = text[english.end():].strip()
                explicit_targets = text.startswith((':', '：', '"', "'", '(', '['))
                text = text.lstrip(' :：')
                if not explicit_targets:
                    order_prefix = re.match(r'(?i)^in\s+order\b\s*([:：]?)\s*', text)
                    if order_prefix:
                        explicit_targets = bool(order_prefix.group(1))
                        text = text[order_prefix.end():]
                    if not explicit_targets:
                        text = re.sub(
                            r'(?i)^(?:the\s+)?(?:following\s+)?'
                            r'(?:characters?|letters?|numbers?|words?|targets?)\b\s*'
                            r'(?:in\s+order\b\s*)?[:：]?\s*', '', text,
                        )
            elif re.fullmatch(r'请(?:您|先)?(?:完成|进行)(?:安全)?验证[。.!！]?', text):
                return []
        # 当前点选提示以 1–6 个字形作保守边界。整段说明或异常 OCR 不应被盲点。
        words = re.findall(r'[\u3400-\u9fffA-Za-z0-9]', text.casefold())
        return words if 1 <= len(words) <= 6 else []

    @staticmethod
    def _normalize_candidate_text(text):
        chars = re.findall(r'[\u3400-\u9fffA-Za-z0-9]', str(text or ''))
        return ''.join(chars).casefold()

    # ------------------------------------------------------------------
    # 旋转验证码 —— 内/外圈环带相关性最大化
    # ------------------------------------------------------------------

    def solve_rotate_captcha(self, page):
        if not self.is_available():
            return False
        watch = self._start_verification_watch(page)
        try:
            outer_bytes = self._capture_element_bytes(page, 'div.gc-rotate-picture img, div.gc-rotate-picture, img.gc-picture')
            inner_bytes = self._capture_element_bytes(page, 'div.gc-rotate-thumb img, div.gc-rotate-thumb, img.gc-thumb')
            angle = None
            if outer_bytes and inner_bytes:
                angle = self._estimate_align_angle(outer_bytes, inner_bytes)
            if angle is None:
                text_angle = self._extract_rotation_angle_from_text(page)
                if text_angle is not None:
                    angle = text_angle
            if angle is None:
                return False
            if not self._drag_rotation_slider(page, angle):
                return False
            return self._wait_captcha_closed(page)
        except Exception:
            return False
        finally:
            self._stop_verification_watch(page, watch)

    def _extract_rotation_angle_from_text(self, page):
        raw = self._get_visible_text(page, [
            'div.gc-body', 'div.gc-header', 'div.gc-tips', 'div.gc-wrapper',
        ])
        if not raw:
            return None
        m = re.search(r'(\d{1,3})\s*[°度]', raw)
        return int(m.group(1)) if m else None

    def _estimate_align_angle(self, outer_bytes, inner_bytes):
        """旋转 inner 找与 outer 边缘环带最匹配的角度
        go-captcha rotate: 滑块从左到右 = CSS rotate 0~360° (顺时针)
        OpenCV warpAffine 正角度 = 逆时针, 所以匹配时用负角度模拟顺时针
        """
        outer = cv2.imdecode(np.frombuffer(outer_bytes, np.uint8), cv2.IMREAD_COLOR)
        inner = cv2.imdecode(np.frombuffer(inner_bytes, np.uint8), cv2.IMREAD_COLOR)
        if outer is None or inner is None:
            return None

        # inner 是小圆 (嵌在 outer 中间), 不做 resize 到同尺寸
        # 而是把 inner resize 到 outer 中心区域的大小
        oh, ow = outer.shape[:2]
        ih = inner.shape[0]
        if oh < 30 or ih < 30:
            return None

        # outer 的中心区域 = inner 应该对齐的位置
        # inner 占 outer 的比例大约是 inner_size / outer_size
        # 直接用 inner 原始尺寸, 从 outer 中心裁出同尺寸区域做比较
        cx_o, cy_o = ow // 2, oh // 2
        # outer 的边缘环带 (inner 边界附近)
        outer_gray = cv2.cvtColor(outer, cv2.COLOR_BGR2GRAY)
        inner_gray = cv2.cvtColor(inner, cv2.COLOR_BGR2GRAY)

        # resize inner 到跟 outer 中心区域匹配
        inner_resized = cv2.resize(inner_gray, (ih, ih))
        size = ih
        cx = cy = size // 2
        radius = size // 2 - 2

        # 从 outer 中心裁出同尺寸区域
        ox1 = cx_o - size // 2
        oy1 = cy_o - size // 2
        if ox1 < 0 or oy1 < 0 or ox1 + size > ow or oy1 + size > oh:
            # 如果 inner 比 outer 大, 直接 resize
            outer_crop = cv2.resize(outer_gray, (size, size))
        else:
            outer_crop = outer_gray[oy1:oy1+size, ox1:ox1+size]

        # 多环带采样 (0.7~0.95 半径范围, 更宽更稳定)
        best_angle, best_score = 0, -float('inf')
        for deg in range(0, 360, 3):
            # 用负角度模拟顺时针旋转
            M = cv2.getRotationMatrix2D((cx, cy), -deg, 1.0)
            rot = cv2.warpAffine(inner_resized, M, (size, size), borderMode=cv2.BORDER_REFLECT)
            score = self._multi_ring_score(outer_crop, rot, cx, cy, radius)
            if score > best_score:
                best_score = score
                best_angle = deg

        # 精细搜索 ±3 度
        coarse = best_angle
        for deg_10 in range(max(0, coarse - 3) * 10, min(360, coarse + 4) * 10):
            deg = deg_10 / 10.0
            M = cv2.getRotationMatrix2D((cx, cy), -deg, 1.0)
            rot = cv2.warpAffine(inner_resized, M, (size, size), borderMode=cv2.BORDER_REFLECT)
            score = self._multi_ring_score(outer_crop, rot, cx, cy, radius)
            if score > best_score:
                best_score = score
                best_angle = deg

        return float(best_angle)

    def _multi_ring_score(self, outer, inner, cx, cy, radius):
        """多环带归一化互相关评分"""
        score = 0.0
        for r_ratio in (0.7, 0.8, 0.9, 0.95):
            r = int(radius * r_ratio)
            n = max(36, int(r * 2))
            outer_vals = []
            inner_vals = []
            for i in range(n):
                a = 2 * math.pi * i / n
                x = int(cx + r * math.cos(a))
                y = int(cy + r * math.sin(a))
                if 0 <= x < outer.shape[1] and 0 <= y < outer.shape[0]:
                    outer_vals.append(float(outer[y, x]))
                    inner_vals.append(float(inner[y, x]))
            if len(outer_vals) < 10:
                continue
            a = np.array(outer_vals) - np.mean(outer_vals)
            b = np.array(inner_vals) - np.mean(inner_vals)
            denom = (np.std(a) * np.std(b) * len(a)) + 1e-6
            score += float(np.dot(a, b) / denom)
        return score

    def _sample_ring(self, img, cx, cy, r_inner, r_outer, n_angles=180):
        vals = []
        for r in range(r_inner, r_outer + 1):
            for i in range(n_angles):
                a = 2 * math.pi * i / n_angles
                x = int(cx + r * math.cos(a))
                y = int(cy + r * math.sin(a))
                if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]:
                    vals.append(float(img[y, x]))
                else:
                    vals.append(0.0)
        if not vals:
            return None
        return np.array(vals, dtype=np.float32)

    def _drag_rotation_slider(self, page, degree):
        try:
            track = page.locator('div.gc-drag-slide-bar').first
            handle = page.locator('div.gc-drag-block').first
            track_box = track.bounding_box()
            handle_box = handle.bounding_box()
            if not handle_box or not track_box:
                return False

            degree = float(degree)
            if not math.isfinite(degree):
                return False
            usable_w = track_box['width'] - handle_box['width']
            if usable_w <= 0 or handle_box['width'] <= 0 or handle_box['height'] <= 0:
                return False
            ratio = max(0, min(360, degree)) / 360.0
            target_x = track_box['x'] + handle_box['width'] / 2 + ratio * usable_w
            start_x = handle_box['x'] + handle_box['width'] / 2
            start_y = handle_box['y'] + handle_box['height'] / 2
            return self._drag_by_track(page, start_x, start_y, target_x, start_y)
        except Exception:
            return False

    # ------------------------------------------------------------------
    # 拖拽执行
    # ------------------------------------------------------------------

    def _drag_by_track(self, page, start_x, start_y, end_x, end_y):
        page.mouse.move(start_x, start_y)
        time.sleep(random.uniform(0.08, 0.16))
        try:
            page.mouse.down()
            track = generate_slide_track(end_x - start_x)
            for pt in track:
                page.mouse.move(start_x + pt['x'], end_y + pt['y'], steps=2)
                time.sleep(pt['t'] / 1000.0)
        finally:
            page.mouse.up()
        time.sleep(random.uniform(0.3, 0.6))
        return True

    # ------------------------------------------------------------------
    # 工具方法
    # ------------------------------------------------------------------

    def _capture_element_bytes(self, page, selector):
        try:
            for sel in selector.split(','):
                sel = sel.strip()
                loc = page.locator(sel)
                if loc.count() > 0 and loc.first.is_visible():
                    try:
                        source = loc.first.get_attribute('src')
                    except Exception:
                        source = None
                    if isinstance(source, str) and source[:5].casefold() == 'data:':
                        # 元素截图是合成后的页面像素，旋转内圈会遮住外圈中心。
                        # 官网内联原图可直接读取，不能把遮挡层再当作外圈参与匹配。
                        # 仅解码当前受控元素的常见位图，不请求 src 或扩大图片选择范围。
                        import base64

                        if len(source) > 4 * 1024 * 1024:
                            return None
                        header, separator, payload = source.partition(',')
                        image_format = {
                            'data:image/png;base64': 'PNG',
                            'data:image/jpeg;base64': 'JPEG',
                            'data:image/jpg;base64': 'JPEG',
                            'data:image/webp;base64': 'WEBP',
                        }.get(header.casefold())
                        if not separator or not image_format or not payload:
                            return None
                        try:
                            original = base64.b64decode(payload, validate=True)
                            if not original or len(original) > 3 * 1024 * 1024:
                                return None
                            with Image.open(BytesIO(original)) as image:
                                width, height = image.size
                                if (image.format != image_format or width < 1 or height < 1
                                        or width > 2048 or height > 2048
                                        or width * height > 2048 * 2048
                                        or getattr(image, 'n_frames', 1) != 1):
                                    return None
                                image.verify()
                            return original
                        except Exception:
                            # 坏图/超限数据不回退截图，否则会绕过边界并重新读取遮挡像素。
                            return None
                    return loc.first.screenshot()
        except Exception:
            pass
        return None
