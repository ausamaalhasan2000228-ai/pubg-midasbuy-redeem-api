"""Offline verification checks using a fresh random test key."""
import hmac
import secrets
import unittest

from webhook import verify_event


class WebhookTests(unittest.TestCase):
    def setUp(self):
        self.token = secrets.token_hex(16)
        self.body = b'{"orderId":"demo-1", "eventId":"example", "status":"success"}'
        key = hmac.digest(self.token.encode(), b"worldapi-v2-webhook", "sha256")
        digest = hmac.digest(key, b"1700000000." + self.body, "sha256")
        self.headers = {"X-Worldapi-Timestamp": "1700000000",
                        "X-Worldapi-Signature": "sha256=" + digest.hex(),
                        "X-Worldapi-Event": "example"}

    def verify(self, now=1700000000):
        return verify_event(self.body, self.headers, self.token, now=now)

    def test_valid(self):
        self.assertEqual(self.verify()["orderId"], "demo-1")

    def test_reserialized_body(self):
        self.body = self.body.replace(b" ", b"")
        self.assertRaises(ValueError, self.verify)

    def test_expired_or_future(self):
        for now in (1700000301, 1699999699):
            self.assertRaises(ValueError, self.verify, now)

    def test_wrong_event(self):
        self.headers["X-Worldapi-Event"] = "different"
        self.assertRaises(ValueError, self.verify)

    def test_missing_signature(self):
        del self.headers["X-Worldapi-Signature"]
        self.assertRaises(ValueError, self.verify)

    def test_wrong_key(self):
        self.token = secrets.token_hex(16)
        self.assertRaises(ValueError, self.verify)


if __name__ == "__main__":
    unittest.main()
