import unittest

from starlette.testclient import TestClient

from main import app


class TrafficTest(unittest.TestCase):
    def test_same_filter_for_pages_and_fragments(self):
        with TestClient(app) as client:
            for path, counts in (
                ("all", (15, 18, 45)),
                ("sample", (15, 15, 15)),
                ("probe", (0, 3, 30)),
            ):
                for partial in (False, True):
                    with self.subTest(path=path, partial=partial):
                        headers = {"HX-Request": "true"} if partial else {}
                        response = client.get("/", params={"path": path}, headers=headers)
                        self.assertEqual(response.status_code, 200)
                        body = response.text
                        self.assertEqual("<h1>" in body, not partial)
                        self.assertEqual(body.count('id="traffic"'), 1)
                        self.assertEqual(body.count('aria-current="page"'), 1)
                        self.assertEqual("No observations" in body, path == "probe")
                        cards = body.split("<article>")[1:]
                        self.assertEqual(len(cards), 3)
                        for card, count in zip(cards, counts):
                            self.assertIn(f"<p>{count} requests", card)

    def test_invalid_filter(self):
        with TestClient(app) as client:
            self.assertEqual(client.get("/?path=other").status_code, 400)
