"""Offline, single-delivery poster safety tests; no account or network access."""
from __future__ import annotations

import asyncio
from hashlib import sha256
from html import escape
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, Mock, patch

from plugins_v2.red_packet_send import _poster as poster


CHAT = -1000000000987
ROOT = Path(__file__).resolve().parents[1]
PACKAGES = (
    "bomb_game", "digital_pet", "hhan_lottery", "human_lottery",
    "keyword_auto_reply", "platform_release", "pterclub_bonus", "quiz_game",
    "red_packet_send", "transfer", "u2_dmhy", "zhuque_lottery",
)


class CaptionTests(unittest.TestCase):
    def test_html_is_balanced_sanitized_and_readable(self):
        content = (
            '<h2 onclick="bad()">Safe &amp; sound</h2>'
            '<p><strong>bold <em>italic</strong> rest</p>'
            '<table><tr><th>Name</th><th>Amount</th></tr>'
            '<tr><td>A &lt;B&gt;</td><td>5</td></tr></table>'
            '<a href="javascript:bad()">visible label</a>'
            '<img src="https://invalid.example/tracker.png" onerror="bad()">'
            '<script>secret script</script><style>secret style</style>'
        )
        caption, plain, overflow = poster.caption_content(content)
        self.assertFalse(overflow)
        self.assertIn('<b>Safe &amp; sound</b>', caption)
        self.assertIn('<b>bold <i>italic</i></b>', caption)
        self.assertIn('Name', plain)
        self.assertIn('A <B> \u00b7 5', plain)
        self.assertIn('visible label', plain)
        for forbidden in ('onclick', 'onerror', 'javascript:', '<img', 'tracker', 'secret', '<table'):
            self.assertNotIn(forbidden, caption)
            self.assertNotIn(forbidden, plain)

    def test_unclosed_hidden_tag_finishes_without_hanging(self):
        code = (
            'from unittest.mock import patch; '
            'from plugins_v2.red_packet_send._poster import caption_content; '
            'guard=patch("socket.socket.connect", side_effect=AssertionError("offline")); '
            'guard.start(); '
            'print(caption_content("<b>body<script>unclosed")[0])'
        )
        try:
            result = subprocess.run(
                [sys.executable, '-c', code], cwd=ROOT, capture_output=True,
                text=True, timeout=5, check=False,
            )
        except subprocess.TimeoutExpired:
            self.fail('Unclosed hidden HTML must not leave caption parsing in an infinite loop')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('<b>body</b>', result.stdout)

    def test_overflow_previews_first_entries_and_total_with_copyable_actions(self):
        content = (
            '<b>Result</b>\n<code>&lt;JOIN&amp;KEY&gt;</code>\n'
            '<a href="https://example.com/releases/1">Full release</a>\n'
            + '\n'.join(f'{i}. Participant name and result' for i in range(120))
        )
        caption, plain, overflow = poster.caption_content(content, 'Result')
        self.assertTrue(overflow)
        self.assertLessEqual(len(caption.encode('utf-8')), 1024)
        self.assertLessEqual(len(caption.encode('utf-16-le')) // 2, 1024)
        self.assertIn('<code>&lt;JOIN&amp;KEY&gt;</code>', caption)
        self.assertIn('href="https://example.com/releases/1"', caption)
        self.assertIn('119. Participant name and result', plain)
        self.assertIn('https://example.com/releases/1', plain)
        self.assertIn('共 120 项', caption)
        self.assertIn('0. Participant name and result', caption)
        self.assertNotIn('119. Participant name and result', caption)
        self.assertNotIn('见海报', caption)

    def test_table_preview_counts_data_rows_not_headers(self):
        content = '<b>Gift results</b><table><tr><th>User</th><th>Result</th></tr>'
        content += ''.join(f'<tr><td>User {i}</td><td>success</td></tr>' for i in range(100))
        content += '</table>'
        caption, _, overflow = poster.caption_content(content)
        self.assertTrue(overflow)
        self.assertIn('共 100 项', caption)
        self.assertIn('User 0', caption)
        self.assertNotIn('User 99', caption)

    def test_identity_links_do_not_crowd_out_copyable_actions(self):
        identities = '\n'.join(
            f'{i}. <a href="tg://openmessage?user_id={i}">Participant {i}</a>'
            for i in range(1, 151)
        )
        content = (
            '<b>Result</b>\n<pre><code>JOIN-KEY</code></pre>\n'
            '<a href="https://t.me/group/123">Original announcement</a>\n' + identities
        )
        caption, plain, overflow = poster.caption_content(content)
        self.assertTrue(overflow)
        self.assertEqual(caption.count('<code>JOIN-KEY</code>'), 1)
        self.assertIn('https://t.me/group/123', caption)
        self.assertIn('150. Participant 150', plain)
        self.assertNotIn('tg://', caption)
        self.assertNotIn('tg://', plain)

    def test_oversized_copyable_code_or_action_url_is_rejected(self):
        contents = (
            '<b>Result</b>\n<code>' + 'K' * 1100 + '</code>',
            '<b>Result</b>\n<a href="https://example.com/' + 'a' * 1100 + '">Action</a>',
        )
        for content in contents:
            with self.subTest(kind=content[16:30]), self.assertRaises(ValueError):
                poster.caption_content(content, 'Result')

    def test_multiple_actions_that_cannot_fit_fail_instead_of_truncating(self):
        content = '<b>Result</b>\n' + '\n'.join('<code>' + str(i) + 'K' * 300 + '</code>' for i in range(4))
        with self.assertRaises(ValueError):
            poster.caption_content(content)

    def test_empty_hidden_only_and_unbounded_input_are_rejected(self):
        for content in ('', ' \n ', '<script>hidden</script>', 'a' * (poster._MAX_INPUT + 1)):
            with self.subTest(length=len(content)), self.assertRaises(ValueError):
                poster.caption_content(content)

    def test_common_markers_have_readable_image_equivalents(self):
        value = '\u2705 done \u274c failed \u26a0\ufe0f warning \U0001f389'
        caption, _, _ = poster.caption_content(value)
        self.assertIn('\u2705', caption)
        display = poster._display(value)
        self.assertNotIn('\u2705', display)
        self.assertNotIn('\U0001f389', display)
        self.assertIn('done', display)

    def test_all_independent_packages_bundle_identical_helper_font_and_license(self):
        expected_helper = sha256((ROOT / 'plugins_v2/red_packet_send/_poster.py').read_bytes()).digest()
        expected_font = sha256((ROOT / 'plugins_v2/red_packet_send/_poster_assets/NotoSerifSC-Regular.otf').read_bytes()).digest()
        expected_logo = sha256((ROOT / 'plugins_v2/red_packet_send/_poster_assets/logo.png').read_bytes()).digest()
        for package in PACKAGES:
            folder = ROOT / 'plugins_v2' / package
            with self.subTest(package=package):
                self.assertEqual(sha256((folder / '_poster.py').read_bytes()).digest(), expected_helper)
                self.assertEqual(sha256((folder / '_poster_assets/NotoSerifSC-Regular.otf').read_bytes()).digest(), expected_font)
                self.assertEqual(sha256((folder / '_poster_assets/logo.png').read_bytes()).digest(), expected_logo)
                self.assertIn('SIL OPEN FONT LICENSE Version 1.1', (folder / '_poster_assets/OFL.txt').read_text(encoding='utf-8'))

    def test_missing_chinese_fonts_do_not_substitute_ascii_only_font(self):
        with patch.object(poster.Path, 'is_file', return_value=False):
            with self.assertRaises(OSError):
                poster._font(30)


class DeliveryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        guard = patch('socket.socket.connect', side_effect=AssertionError('No network in poster tests'))
        guard.start()
        self.addCleanup(guard.stop)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.client = NS(
            send_file=AsyncMock(return_value=NS(id=701, chat_id=CHAT, out=True)),
            send_message=AsyncMock(return_value=NS(id=702, chat_id=CHAT, out=True)),
            edit_message=AsyncMock(return_value=NS(id=701, chat_id=CHAT, out=True)),
            delete_messages=AsyncMock(),
        )

    def captcha(self):
        from PIL import Image
        path = Path(self.temp.name) / 'captcha.png'
        Image.new('RGB', (600, 260), '#eee6d2').save(path, 'PNG')
        return path

    async def test_actual_png_is_local_single_message_and_keeps_reply_and_ids(self):
        callback = Mock()
        delivery = await poster.send_poster(
            self.client, CHAT, '<b>Safe title</b>\n<code>JOIN</code>',
            reply_to=88, on_sent=callback, title='Safe title', value=100, unit='points',
        )
        self.client.send_file.assert_awaited_once()
        self.client.send_message.assert_not_awaited()
        self.assertEqual(self.client.send_file.await_args.kwargs['reply_to'], 88)
        self.assertEqual(self.client.send_file.await_args.kwargs['parse_mode'], 'html')
        self.assertTrue(self.client.send_file.await_args.args[1].getvalue().startswith(b'\x89PNG\r\n\x1a\n'))
        self.assertTrue(delivery.confirmed)
        self.assertEqual(delivery.ids, [701])
        self.assertEqual(delivery.id, 701)
        callback.assert_called_once_with(delivery)
        await delivery.delete()
        self.client.delete_messages.assert_awaited_once_with(CHAT, [701])

    async def test_rendering_happens_off_event_loop(self):
        image = BytesIO(b'local image')
        with patch.object(poster.asyncio, 'to_thread', AsyncMock(return_value=image)) as worker:
            actual, caption = await poster.prepare_poster('<b>Result</b>', title='Result')
        self.assertIs(actual, image)
        self.assertEqual(caption, '<b>Result</b>')
        worker.assert_awaited_once()
        self.assertIs(worker.await_args.args[0], poster.render_poster)

    async def test_long_body_never_extends_summary_panel_with_captcha(self):
        from PIL import Image
        path = self.captcha()
        source = '\n'.join(f'{i}. Person result' for i in range(220))
        image = await asyncio.to_thread(
            poster.render_poster, source, title='Result', full_details=True, image_path=path,
        )
        with Image.open(image) as png:
            self.assertEqual(png.width, 1000)
            self.assertEqual(png.height, 800)
            self.assertLessEqual(png.width + png.height, 10000)
            self.assertLessEqual(max(png.size) / min(png.size), 20)
            self.assertLess(len(image.getvalue()), 10 * 1024 * 1024)

    async def test_long_body_keeps_png_compact_and_caption_has_preview(self):
        from PIL import Image
        content = '<b>Result</b>\n' + '\n'.join(f'{i}. Person result' for i in range(221))
        image, caption = await poster.prepare_poster(content, title='Result')
        with Image.open(image) as png:
            self.assertEqual(png.size, (1000, 500))
        self.assertIn('共 221 项', caption)
        self.assertIn('0. Person result', caption)
        self.assertNotIn('220. Person result', caption)
        self.client.send_file.assert_not_awaited()
        self.client.send_message.assert_not_awaited()

    async def test_overflow_is_one_compact_png_with_safe_preview_not_attachment(self):
        from PIL import Image
        names = [f'Person {i} <img src="https://remote.invalid/{i}" onerror="bad()"> &' for i in range(1000)]
        content = (
            '<b>Result</b>\n<code>JOIN-KEY</code>\n'
            '<a href="https://example.com/original">Original announcement</a>\n'
            '<script>hidden script</script><img src="https://remote.invalid/tracker">\n'
            + '\n'.join(f'{i}. <a href="tg://user?id={i + 1}">{escape(name)}</a>' for i, name in enumerate(names, 1))
        )
        title = 'Result <script>alert(1)</script>'
        callback = Mock()
        delivery = await poster.send_poster(
            self.client, CHAT, content, reply_to=88, on_sent=callback, title=title,
            value='<img src="https://remote.invalid/value" onerror="bad()">',
            unit='</p><iframe src="https://remote.invalid/frame">',
        )
        self.client.send_file.assert_awaited_once()
        self.client.send_message.assert_not_awaited()
        options = self.client.send_file.await_args.kwargs
        attachment = self.client.send_file.await_args.args[1]
        self.assertEqual(attachment.name, 'awbothub-poster.png')
        self.assertEqual(options['reply_to'], 88)
        self.assertIn('<code>JOIN-KEY</code>', options['caption'])
        self.assertIn('https://example.com/original', options['caption'])
        self.assertLessEqual(len(options['caption'].encode('utf-8')), 1024)
        self.assertLessEqual(len(options['caption'].encode('utf-16-le')) // 2, 1024)
        with Image.open(attachment) as png:
            self.assertEqual(png.size, (1000, 500))
        self.assertIn('共 1000 项', options['caption'])
        self.assertIn('Person 0', options['caption'])
        self.assertNotIn('Person 999', options['caption'])
        self.assertNotIn('<img', options['caption'])
        self.assertNotIn('hidden script', options['caption'])
        self.assertEqual(delivery.ids, [701])
        callback.assert_called_once_with(delivery)

    async def test_captcha_long_body_preserves_challenge_with_short_caption(self):
        from PIL import Image
        content = '<b>Challenge</b>\n' + '\n'.join(f'{i}. Person result' for i in range(221))
        await poster.send_poster(self.client, CHAT, content, image_path=self.captcha())
        self.client.send_file.assert_awaited_once()
        with Image.open(self.client.send_file.await_args.args[1]) as png:
            self.assertEqual(png.size, (1000, 800))
        self.assertIn('共 221 项', self.client.send_file.await_args.kwargs['caption'])
        self.client.send_message.assert_not_awaited()

    async def test_compact_preview_upload_uncertainty_is_not_retried(self):
        self.client.send_file.side_effect = TimeoutError('Unknown acceptance')
        content = '<b>Result</b>\n' + '\n'.join(f'{i}. Person result' for i in range(500))
        with self.assertRaises(TimeoutError):
            await poster.send_poster(self.client, CHAT, content)
        self.client.send_file.assert_awaited_once()
        self.assertEqual(self.client.send_file.await_args.args[1].name, 'awbothub-poster.png')
        self.client.send_message.assert_not_awaited()

    async def test_missing_font_degrades_to_one_safe_text_preview(self):
        content = '<b>Result</b>\n<code>JOIN</code>\n' + '\n'.join(f'{i}. Person' for i in range(120))
        expected, _, _ = poster.caption_content(content)
        self.assertNotEqual(expected, content)
        with patch.object(poster, '_font', side_effect=OSError('No local CJK font')):
            delivery = await poster.send_poster(self.client, CHAT, content, reply_to=88)
        self.client.send_message.assert_awaited_once_with(CHAT, expected, parse_mode='html', reply_to=88)
        self.client.send_file.assert_not_awaited()
        self.assertEqual(delivery.id, 702)

    async def test_missing_font_preserves_one_short_text_not_long_attachment(self):
        body = 'x' * 5000
        with patch.object(poster, '_font', side_effect=OSError('No local CJK font')):
            await poster.send_poster(self.client, CHAT, '<b>Result</b>\n' + body)
        self.client.send_message.assert_awaited_once()
        self.client.send_file.assert_not_awaited()
        self.assertLessEqual(len(self.client.send_message.await_args.args[1].encode('utf-8')), 1024)
        self.assertIn('内容较长', self.client.send_message.await_args.args[1])

    async def test_styles_are_compact_distinct_and_do_not_draw_body_text(self):
        from PIL import Image
        content = '<b>Gift result</b>\nUser 10001\n<blockquote>Done</blockquote>'
        options = dict(title='憨憨赠豆完成', value='1,000', unit='憨豆',
                       details=[('预计到账', '795 憨豆')], theme='green')
        default, default_caption = await poster.prepare_poster(content, **options)
        classic, classic_caption = await poster.prepare_poster(content, style='poster', **options)
        receipt, receipt_caption = await poster.prepare_poster(content, style='receipt', **options)
        long = '<b>Gift result</b>\n' + '\n'.join(f'{i}. Person result' for i in range(1000))
        classic_long, long_caption = await poster.prepare_poster(long, style='poster', **options)
        receipt_long, _ = await poster.prepare_poster(long, style='receipt', **options)
        self.assertEqual(default.getvalue(), classic.getvalue())
        self.assertEqual(classic.getvalue(), classic_long.getvalue())
        self.assertEqual(receipt.getvalue(), receipt_long.getvalue())
        self.assertNotEqual(classic.getvalue(), receipt.getvalue())
        self.assertEqual(default_caption, classic_caption)
        self.assertEqual(classic_caption, receipt_caption)
        self.assertIn('<blockquote>Done</blockquote>', receipt_caption)
        self.assertIn('共 1000 项', long_caption)
        for rendered in (default, classic, receipt, classic_long, receipt_long):
            with Image.open(rendered) as png:
                self.assertEqual(png.size, (1000, 500))

    async def test_brand_is_faint_white_on_original_surface_without_a_backplate(self):
        from PIL import Image, ImageDraw
        original_text = ImageDraw.ImageDraw.text
        for style in ('poster', 'receipt'):
            with self.subTest(style=style):
                calls = []

                def track_text(draw, xy, text, *args, **kwargs):
                    if text == 'AWBotHub':
                        calls.append((draw._image.mode, kwargs.get('fill')))
                    return original_text(draw, xy, text, *args, **kwargs)

                with patch.object(ImageDraw.ImageDraw, 'text', track_text):
                    rendered = poster.render_poster('Result', title='Result', value=100,
                                                    theme='green', style=style)
                self.assertEqual(calls, [('RGBA', (255, 255, 255, 102))])
                with Image.open(rendered) as png:
                    # No dark tab or other contrast backing on the paper.
                    if style == 'receipt':
                        paper = (239, 243, 217)
                        self.assertEqual(png.getpixel((710, 40)), paper)
                        self.assertEqual(png.getpixel((950, 110)), paper)
                    # Full-alpha parts of the original logo blend only 40%
                    # white into the underlying surface, not opaque white.
                    logo_region = png.crop((724, 48, 784, 108))
                    pixels = logo_region.load()
                    region = [pixels[x, y] for x in range(logo_region.width)
                              for y in range(logo_region.height)]
                    if style == 'poster':
                        self.assertGreater(sum(1 for pixel in region if 110 <= min(pixel) <= 150), 100)
                        self.assertLess(max(max(pixel) for pixel in region), 180)
                    else:
                        self.assertGreater(sum(1 for pixel in region if pixel != paper), 100)
                        self.assertLess(max(max(pixel) for pixel in region), 250)

    async def test_unknown_legacy_style_defaults_to_poster(self):
        common = dict(title='Result', value=100)
        expected, _ = await poster.prepare_poster('<b>Result</b>', **common)
        actual, _ = await poster.prepare_poster('<b>Result</b>', style='old-invalid-mode', **common)
        self.assertEqual(expected.getvalue(), actual.getvalue())

    async def test_receipt_send_and_edit_keep_one_message_caption_and_id(self):
        from PIL import Image
        content = '<b>Result</b>\n<code>COPY</code>'
        delivery = await poster.send_poster(self.client, CHAT, content, style='receipt', reply_to=88)
        self.assertTrue(delivery.confirmed)
        self.client.send_file.assert_awaited_once()
        self.assertEqual(self.client.send_file.await_args.kwargs['caption'], content)
        self.assertEqual(self.client.send_file.await_args.kwargs['reply_to'], 88)
        self.client.send_message.assert_not_awaited()
        edited = await poster.edit_poster(self.client, CHAT, 701, content, style='receipt')
        self.assertTrue(edited.confirmed)
        self.client.edit_message.assert_awaited_once()
        with Image.open(self.client.edit_message.await_args.kwargs['file']) as png:
            self.assertEqual(png.size, (1000, 500))

    async def test_captcha_local_render_failure_keeps_original_image_and_safe_caption(self):
        path = self.captcha()
        content = '<b>Challenge</b>\nRead the characters in the image.'
        with patch.object(poster, '_font', side_effect=OSError('No local CJK font')):
            delivery = await poster.send_poster(self.client, CHAT, content, image_path=path)
        self.client.send_file.assert_awaited_once()
        self.client.send_message.assert_not_awaited()
        self.assertEqual(self.client.send_file.await_args.args[1].getvalue(), path.read_bytes())
        self.assertEqual(self.client.send_file.await_args.kwargs['caption'], content)
        self.assertEqual(delivery.id, 701)

    async def test_missing_or_empty_captcha_never_becomes_text_only_message(self):
        missing = Path(self.temp.name) / 'missing.png'
        empty = Path(self.temp.name) / 'empty.png'
        empty.touch()
        for path in (missing, empty):
            with self.subTest(path=path.name), self.assertRaises(OSError):
                await poster.send_poster(self.client, CHAT, '<b>Challenge</b>', image_path=path)
        self.client.send_file.assert_not_awaited()
        self.client.send_message.assert_not_awaited()

    async def test_unknown_receipt_returns_unconfirmed_without_resending(self):
        for result in (None, True, {'message_id': True}, NS(id=10), NS(id=10, out=False)):
            with self.subTest(result=repr(result)):
                self.client.send_file.reset_mock()
                self.client.send_file.return_value = result
                with patch.object(poster, '_prepare', AsyncMock(return_value=(BytesIO(b'image'), '<b>Result</b>'))):
                    delivery = await poster.send_poster(self.client, CHAT, '<b>Result</b>')
                self.assertFalse(delivery.confirmed)
                self.assertIsNone(delivery.id)
                self.client.send_file.assert_awaited_once()
        self.client.send_message.assert_not_awaited()

    async def test_cross_chat_receipts_are_rejected(self):
        for result in (
            NS(id=701, out=True, chat_id=CHAT - 1),
            NS(id=701, delete=AsyncMock(), chat_id=CHAT - 1),
            {'message_id': 701, 'chat': {'id': CHAT - 1}},
        ):
            with self.subTest(result=repr(result)):
                self.client.send_file.return_value = result
                with patch.object(poster, '_prepare', AsyncMock(return_value=(BytesIO(b'image'), 'Result'))):
                    delivery = await poster.send_poster(self.client, CHAT, 'Result')
                self.assertFalse(delivery.confirmed)
                self.assertEqual(delivery.ids, [])
        self.client.send_message.assert_not_awaited()

    async def test_network_error_or_cancellation_is_never_retried_as_text(self):
        callback = Mock()
        for error in (TimeoutError('Unknown acceptance'), OSError('Transport'), RuntimeError('RPC'), asyncio.CancelledError()):
            with self.subTest(error=type(error).__name__):
                self.client.send_file.reset_mock()
                self.client.send_file.side_effect = error
                with patch.object(poster, '_prepare', AsyncMock(return_value=(BytesIO(b'image'), 'Result'))):
                    with self.assertRaises(type(error)):
                        await poster.send_poster(self.client, CHAT, 'Result', on_sent=callback)
                self.client.send_file.assert_awaited_once()
        callback.assert_not_called()
        self.client.send_message.assert_not_awaited()

    async def test_local_preparation_cancellation_propagates_without_network(self):
        with patch.object(poster, 'prepare_poster', AsyncMock(side_effect=asyncio.CancelledError())):
            with self.assertRaises(asyncio.CancelledError):
                await poster.send_poster(self.client, CHAT, 'Result')
        self.client.send_file.assert_not_awaited()
        self.client.send_message.assert_not_awaited()

    async def test_in_place_edit_keeps_original_message_id(self):
        callback = Mock()
        delivery = await poster.edit_poster(
            self.client, CHAT, 701, '<b>Updated</b>', title='Updated', on_sent=callback,
        )
        self.client.edit_message.assert_awaited_once()
        self.assertEqual(self.client.edit_message.await_args.args[:2], (CHAT, 701))
        self.assertIn('file', self.client.edit_message.await_args.kwargs)
        self.assertEqual(self.client.edit_message.await_args.kwargs['parse_mode'], 'html')
        self.assertTrue(delivery.confirmed)
        self.assertEqual(delivery.ids, [701])
        callback.assert_called_once_with(delivery)
        self.client.send_file.assert_not_awaited()
        self.client.send_message.assert_not_awaited()

    async def test_unknown_edit_never_creates_replacement_message(self):
        for result in (None, NS(id=999, out=True, chat_id=CHAT)):
            with self.subTest(result=repr(result)):
                self.client.edit_message.reset_mock()
                self.client.edit_message.return_value = result
                with patch.object(poster, '_prepare', AsyncMock(return_value=(BytesIO(b'image'), 'Updated'))):
                    delivery = await poster.edit_poster(self.client, CHAT, 701, 'Updated')
                self.assertFalse(delivery.confirmed)
                self.client.edit_message.assert_awaited_once()
        self.client.send_file.assert_not_awaited()
        self.client.send_message.assert_not_awaited()

    async def test_edit_error_and_cancellation_propagate_without_replacement(self):
        for error in (TimeoutError('Unknown acceptance'), asyncio.CancelledError()):
            with self.subTest(error=type(error).__name__):
                self.client.edit_message.reset_mock()
                self.client.edit_message.side_effect = error
                with patch.object(poster, '_prepare', AsyncMock(return_value=(BytesIO(b'image'), 'Updated'))):
                    with self.assertRaises(type(error)):
                        await poster.edit_poster(self.client, CHAT, 701, 'Updated')
                self.client.edit_message.assert_awaited_once()
        self.client.send_file.assert_not_awaited()
        self.client.send_message.assert_not_awaited()


if __name__ == '__main__':
    unittest.main()
