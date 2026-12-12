import unittest
from fastapi.testclient import TestClient
from backend.app import app


class CommandsTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_speech_and_buttons_select_same_models(self):
        for spoken, button, expected in [("Explore!", "objects", "objects"),
                                         ("Read text", "ocr", "ocr"),
                                         ("Check note", "currency", "currency")]:
            for source, text in [("speech", spoken), ("button", button)]:
                response = self.client.post('/api/command', json={'command': text, 'source': source})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()['mode'], expected)

    def test_stop_and_invalid_commands(self):
        self.assertIsNone(self.client.post('/api/command', json={'command': 'stop'}).json()['mode'])
        for text in ('', 'do not read text', 'explore and read text', 'x' * 201):
            self.assertEqual(self.client.post('/api/command', json={'command': text}).status_code, 422)

    def test_no_global_mode_leaks_between_clients(self):
        other = TestClient(app)
        self.client.post('/api/command', json={'command': 'objects'})
        self.assertEqual(other.post('/api/command', json={'command': 'ocr'}).json()['mode'], 'ocr')
        self.assertEqual(self.client.post('/api/command', json={'command': 'currency'}).json()['mode'], 'currency')

    def test_phone_assets(self):
        for path in ('/', '/static/app.js', '/static/style.css'):
            self.assertEqual(self.client.get(path).status_code, 200)


if __name__ == '__main__':
    unittest.main()
