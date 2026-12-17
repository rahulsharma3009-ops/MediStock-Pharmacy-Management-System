import unittest
from pharmacy import create_app
from pharmacy.extensions import db
from pharmacy.models import User, Medicine, Batch, Sale
class SmokeTests(unittest.TestCase):
    def setUp(self):
        self.app=create_app()
        self.client=self.app.test_client()
    def test_demo_seeded(self):
        with self.app.app_context():
            self.assertGreaterEqual(User.query.count(),5)
            self.assertGreaterEqual(Medicine.query.count(),30)
            self.assertGreaterEqual(Batch.query.count(),45)
            self.assertGreaterEqual(Sale.query.count(),30)
    def test_login_page(self):
        r=self.client.get('/login')
        self.assertEqual(r.status_code,200)
if __name__=='__main__': unittest.main()
