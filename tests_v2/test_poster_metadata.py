"""Release contract checks, without importing setup or logging into accounts."""
import ast
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = {
    'red_packet_send': '2.0.9', 'human_lottery': '2.0.9', 'hhan_lottery': '2.1.1',
    'u2_dmhy': '2.0.5', 'pterclub_bonus': '2.0.7', 'bomb_game': '2.0.4',
    'quiz_game': '2.0.8', 'keyword_auto_reply': '2.0.6', 'platform_release': '0.1.3',
    'transfer': '2.1.4', 'digital_pet': '2.1.5', 'zhuque_lottery': '2.1.2',
}


def metadata(path):
    for node in ast.parse(path.read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '__plugin__' for t in node.targets):
            return {ast.literal_eval(key): ast.literal_eval(value)
                    for key, value in zip(node.value.keys, node.value.values)
                    if isinstance(key, ast.Constant) and key.value in {
                        'id', 'version', 'requirements', 'config_schema', 'render_mode'}}
    return None


class MetadataTests(unittest.TestCase):
    def test_release_contract(self):
        manifest = json.loads((ROOT / 'manifest_v2.json').read_text(encoding='utf-8'))['plugins']
        for plugin_id, version in VERSIONS.items():
            with self.subTest(plugin_id=plugin_id):
                self.assertRegex(version, r'^\d\.\d\.\d$')
                base = ROOT / 'plugins_v2' / plugin_id
                entry = metadata(base / '__init__.py')
                self.assertEqual(entry['version'], version)
                self.assertIn('Pillow>=10.0', entry['requirements'])
                self.assertEqual(manifest[plugin_id]['version'], version)
                self.assertEqual(sorted(manifest[plugin_id]['requirements']), sorted(entry['requirements']))
                heading = (' 恢复原排行榜样式' if plugin_id == 'transfer' else
                           ' 更新内置 Wiki 与问答' if plugin_id == 'platform_release' else ' 单条海报图文')
                self.assertTrue(manifest[plugin_id]['changelog'].startswith('v' + version + heading))
                for source in [base / 'core.py']:
                    if source.exists() and (core := metadata(source)):
                        self.assertEqual(core['version'], version)
                        self.assertEqual(sorted(core['requirements']), sorted(entry['requirements']))
                self.assertIn('当前版本：' + version, (base / 'README.md').read_text(encoding='utf-8'))
                for name in ('package.json', 'package-lock.json'):
                    file = base / 'frontend' / name
                    if file.exists():
                        data = json.loads(file.read_text(encoding='utf-8'))
                        self.assertEqual(data['version'], version)
                        if name == 'package-lock.json':
                            self.assertEqual(data['packages']['']['version'], version)
                for file in base.glob('*.py'):
                    compile(file.read_text(encoding='utf-8'), str(file), 'exec')

    def assert_style_schema(self, source, schema):
        self.assertIn('message_style', schema, str(source))
        field = schema['message_style']
        self.assertEqual(field['default'], 'poster', str(source))
        options = field.get('options', field.get('enum', []))
        values = {item.get('value') if isinstance(item, dict) else item for item in options}
        self.assertEqual(values, {'poster', 'receipt'}, str(source))

    def test_release_reformat_action_is_visible_in_entry_and_manifest(self):
        entry = metadata(ROOT / 'plugins_v2' / 'platform_release' / '__init__.py')
        manifest = json.loads((ROOT / 'manifest_v2.json').read_text(encoding='utf-8'))['plugins']['platform_release']
        action = entry['config_schema']['reformat_existing']
        self.assertEqual(action['type'], 'action')
        self.assertEqual(action['action'], 'reformat_existing')
        self.assertEqual(action['label'], '更新已发布公告格式')
        self.assertEqual(action['section'], '发布设置')
        self.assertEqual(action['order'], 13)
        self.assertEqual(manifest['config_schema']['reformat_existing'], action)

    def test_message_style_is_visible_and_defaults_to_poster_without_expanding_vue_schema(self):
        for plugin_id in VERSIONS:
            with self.subTest(plugin_id=plugin_id):
                base = ROOT / 'plugins_v2' / plugin_id
                if plugin_id == 'transfer':
                    source = (base / 'frontend' / 'src' / 'Config.vue').read_text(encoding='utf-8')
                    self.assertIn('rank_output', source)
                    self.assertNotIn('message_style', source)
                    for value in ('image', 'rich_table', 'text'):
                        self.assertIn("v: '" + value + "'", source)
                    continue
                entry = metadata(base / '__init__.py')
                if entry.get('render_mode') != 'vue':
                    self.assert_style_schema(base / '__init__.py', entry['config_schema'])
                    core_path = base / 'core.py'
                    core = metadata(core_path) if core_path.exists() else None
                    if core and core.get('config_schema'):
                        self.assert_style_schema(core_path, core['config_schema'])
                    continue
                # Vue configuration remains responsible for ordinary fields;
                # do not demand that an empty/password-only schema become a
                # field allowlist and reject its existing arrays or objects.
                candidates = list((base / 'frontend' / 'src').rglob('*.vue'))
                source = '\n'.join(path.read_text(encoding='utf-8') for path in candidates)
                if 'message_style' not in source:
                    candidates = list((base / 'frontend' / 'dist' / 'assets').glob('*Config*.js'))
                    source = '\n'.join(path.read_text(encoding='utf-8') for path in candidates)
                self.assertTrue(candidates, str(base))
                self.assertTrue(re.search(r'''message_style\s*:\s*["']poster["']''', source),
                                f'{plugin_id}: missing poster default in visible configuration')
                self.assertTrue('receipt' in source, f'{plugin_id}: missing alternate style option')
                self.assertGreaterEqual(source.count('message_style'), 3, str(base))
                self.assertTrue('saveConfig' in source and 'getConfig' in source, str(base))

    def test_eleven_poster_plugins_ship_identical_helpers_transfer_keeps_original_renderer(self):
        helpers = []
        for plugin_id in VERSIONS:
            with self.subTest(plugin_id=plugin_id):
                base = ROOT / 'plugins_v2' / plugin_id
                if plugin_id == 'transfer':
                    self.assertFalse((base / '_poster.py').exists())
                    self.assertFalse((base / '_poster_assets').exists())
                    source = (base / 'core.py').read_text(encoding='utf-8')
                    self.assertNotIn('send_poster', source)
                    self.assertIn('lb.render_image(', source)
                    self.assertIn('lb.render_rich_table(', source)
                    continue
                helpers.append((base / '_poster.py').read_bytes())
                self.assertTrue((base / '_poster_assets' / 'NotoSerifSC-Regular.otf').is_file())
                module = ast.parse(helpers[-1])
                for name in ('send_poster', 'edit_poster', 'render_poster'):
                    function = next(node for node in module.body
                                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name)
                    defaults = {argument.arg: ast.literal_eval(value)
                                for argument, value in zip(function.args.kwonlyargs, function.args.kw_defaults)
                                if value is not None}
                    self.assertEqual(defaults['style'], 'poster')
        self.assertTrue(all(source == helpers[0] for source in helpers))


if __name__ == '__main__':
    unittest.main()
