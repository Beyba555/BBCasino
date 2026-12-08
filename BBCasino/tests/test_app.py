import os
import tempfile
import unittest

from app import app, get_db, initialize_database


class CasinoTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        app.config.update(
            TESTING=True,
            SECRET_KEY="test",
            DATABASE=os.path.join(self.folder.name, "test.db"),
            WTF_CSRF_ENABLED=False,
        )
        initialize_database()
        self.client = app.test_client()

    def tearDown(self):
        self.folder.cleanup()

    def register(self):
        return self.client.post("/register", data={
            "username": "student",
            "password": "test-password",
            "repeat_password": "test-password",
        }, follow_redirects=True)

    def query(self, sql, values=()):
        with app.app_context():
            return get_db().execute(sql, values).fetchone()

    def test_registration_gives_starting_balance(self):
        response = self.register()
        user = self.query("SELECT balance FROM users WHERE username = 'student'")
        self.assertEqual(user["balance"], 10_000)
        self.assertIn(b"10 000", response.data)

    def test_login_and_free_refill(self):
        self.register()
        self.client.post("/logout")
        self.client.post("/login", data={
            "username": "student",
            "password": "test-password",
        })
        self.client.post("/refill")
        user = self.query("SELECT balance FROM users WHERE username = 'student'")
        self.assertEqual(user["balance"], 15_000)

    def test_playing_saves_balance_and_history(self):
        self.register()
        response = self.client.post("/game/dice", data={"stake": "100", "choice": "low"})
        user = self.query("SELECT balance FROM users WHERE username = 'student'")
        game = self.query("SELECT * FROM transactions WHERE kind = 'game'")
        self.assertEqual(response.status_code, 302)
        self.assertIn(user["balance"], (9_900, 10_100))
        self.assertEqual(game["stake"], 100)

    def test_cannot_bet_more_than_balance(self):
        self.register()
        self.client.post("/game/slots", data={"stake": "10001"})
        user = self.query("SELECT balance FROM users WHERE username = 'student'")
        game = self.query("SELECT COUNT(*) AS count FROM transactions WHERE kind = 'game'")
        self.assertEqual(user["balance"], 10_000)
        self.assertEqual(game["count"], 0)

    def test_history_and_profile_open(self):
        self.register()
        games = self.client.get("/games")
        self.assertEqual(self.client.get("/history").status_code, 200)
        self.assertEqual(self.client.get("/profile").status_code, 200)
        self.assertIn("Золотые слоты".encode(), games.data)

    def test_language_can_be_changed(self):
        self.client.post("/language", data={"language": "kk"})
        response = self.client.get("/")
        self.assertIn("BBCasino-ға қош келдіңіз".encode(), response.data)

        self.register()
        self.client.post("/language", data={"language": "kk"})
        games = self.client.get("/games")
        self.assertIn("Алтын слоттар".encode(), games.data)

    def test_forms_require_csrf_token(self):
        app.config["WTF_CSRF_ENABLED"] = True
        response = self.client.post("/language", data={"language": "en"})
        app.config["WTF_CSRF_ENABLED"] = False
        self.assertEqual(response.status_code, 400)

    def test_page_uses_bbcasino_brand_without_javascript(self):
        response = self.client.get("/")
        self.assertIn(b"BBCasino", response.data)
        self.assertNotIn(b"<script", response.data)


if __name__ == "__main__":
    unittest.main()
