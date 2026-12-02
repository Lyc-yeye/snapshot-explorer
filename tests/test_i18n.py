import unittest
import i18n


class TranslationTests(unittest.TestCase):
    def tearDown(self):i18n.set_language('zh')
    def test_static_and_dynamic_messages(self):
        i18n.set_language('en')
        self.assertEqual(i18n.translate('画图'),'Plot')
        self.assertEqual(i18n.translate('官方服务返回 HTTP 403。'),'Official service returned HTTP 403.')
        self.assertEqual(i18n.translate('官方 API 返回 66 个可访问模拟。'),'Official API returned 66 accessible simulations.')
        self.assertIn('Authentication failed',i18n.translate('认证失败或无访问权限，请检查自己的账号/API key。'))
        i18n.set_language('zh');self.assertEqual(i18n.translate('画图'),'画图')
