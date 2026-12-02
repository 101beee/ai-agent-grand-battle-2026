"""Check the public testing UI without student source or model calls."""
from pathlib import Path
import sys
import unittest

APP = Path(__file__).resolve().parents[1] / 'test_environment'
sys.path.insert(0, str(APP))
import app
from fastapi.testclient import TestClient


class TestingUITests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app.app)
        self.client.cookies.set('agentlab_session', app.TOKEN)

    def test_catalog_works_without_private_files(self):
        response = self.client.get('/api/catalog')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data['teams']), 7)
        self.assertEqual(len(data['tasks']), 14)
        task = next(t for t in data['tasks'] if t['id'] == 'hidden-03')
        self.assertTrue(all(f['missing'] for f in task['files']))

    def test_unconfigured_submission_returns_a_clear_error(self):
        team = app.engine.CATALOG['teams'][0]
        fields = {'team_id': team['id'], 'submission': team['default_submission']}
        for endpoint, more in [('/api/runs', {'prompt': 'fixture'}), ('/api/batches', {'task_ids': ['hidden-03']})]:
            response = self.client.post(endpoint, data={**fields, **more})
            self.assertEqual(response.status_code, 409)
            self.assertIn('실행 환경', response.json()['detail'])
        self.assertIsNone(app.engine.ACTIVE)

    def test_authentication_and_absent_reference(self):
        self.assertEqual(TestClient(app.app).get('/api/catalog').status_code, 401)
        self.assertEqual(self.client.get('/api/reference/hidden-03').status_code, 200)

    def test_no_task_deadline_and_no_time_label(self):
        self.assertNotIn('threading.Timer(run[', (APP / 'engine.py').read_text())
        self.assertNotIn('시간 제한 없음', self.client.get('/').text)


if __name__ == '__main__':
    unittest.main()
