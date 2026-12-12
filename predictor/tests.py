import json
from unittest.mock import patch

from django.test import TestCase

from .models import ChatMessage, RiskCheck

FORM = {"age": 50, "gender": 1, "height_cm": 170, "weight_kg": 90, "smoke": 0, "alco": 0, "active": 1}


class PulseWiseTests(TestCase):
    def fill_form(self, client=None):
        return (client or self.client).post("/check/", FORM)

    def test_pages_open(self):
        for url in ["/", "/check/", "/history/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_form_saves_check(self):
        response = self.fill_form()
        self.assertContains(response, "63.5%")
        saved = RiskCheck.objects.get()
        self.assertEqual(saved.risk_percent, 63.5)
        self.assertEqual(saved.body_age, None)
        self.assertEqual(len(saved.reasons), 3)

    def test_history_shows_only_my_checks(self):
        self.fill_form()
        self.assertContains(self.client.get("/history/"), "63.5%")
        saved = RiskCheck.objects.get()
        self.assertEqual(self.client.get(f"/history/{saved.id}/").status_code, 200)

        # Another browser (new client) must not see it.
        other = self.client_class()
        self.assertNotContains(other.get("/history/"), "63.5%")
        self.assertEqual(other.get(f"/history/{saved.id}/").status_code, 404)

    @patch("predictor.views.ask_buddy", return_value="Because of your BMI.")
    def test_chat_is_saved(self, fake_buddy):
        self.fill_form()
        saved = RiskCheck.objects.get()

        for text in ["Why is my risk high?", "What can I do?"]:
            r = self.client.post("/api/chat/", json.dumps({"message": text, "check_id": saved.id}),
                                 content_type="application/json")
            self.assertEqual(r.json(), {"reply": "Because of your BMI."})

        self.assertEqual(ChatMessage.objects.count(), 4)
        # The second question was sent with the first question and answer as history.
        history = fake_buddy.call_args.args[1]
        self.assertEqual([m["role"] for m in history], ["user", "bot"])
        self.assertContains(self.client.get(f"/history/{saved.id}/"), "What can I do?")

    def test_chat_other_browser_blocked(self):
        self.fill_form()
        saved = RiskCheck.objects.get()
        other = self.client_class()
        r = other.post("/api/chat/", json.dumps({"message": "hi", "check_id": saved.id}),
                       content_type="application/json")
        self.assertEqual(r.status_code, 404)

    def test_emergency_reply_without_ai(self):
        self.fill_form()
        saved = RiskCheck.objects.get()
        r = self.client.post("/api/chat/", json.dumps({"message": "I have chest pain", "check_id": saved.id}),
                             content_type="application/json")
        self.assertIn("emergency", r.json()["reply"])
