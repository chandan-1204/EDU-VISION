"""
tests/test_api.py
-----------------
Smoke tests for core API entrypoint, health probes, security headers,
and removal of unauthenticated static /uploads exposure.
"""

from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.main import app


class TestCoreApiSmoke(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app, raise_server_exceptions=False)

    def test_root_endpoint(self) -> None:
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body.get("status"), "running")
        self.assertIn("version", body)

    def test_health_endpoint_and_security_headers(self) -> None:
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json().get("status"), "healthy")
        self.assertEqual(res.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(res.headers.get("X-Frame-Options"), "DENY")
        self.assertIn("default-src", res.headers.get("Content-Security-Policy", ""))
        self.assertIn("Permissions-Policy", res.headers)
        self.assertNotIn("X-XSS-Protection", res.headers)

    def test_unauthenticated_uploads_static_mount_removed(self) -> None:
        res = self.client.get("/uploads/pdfs/secret.pdf")
        self.assertEqual(res.status_code, 404)

    def test_signed_content_rejects_missing_or_invalid_signature(self) -> None:
        res_missing = self.client.get("/api/v1/documents/content")
        self.assertEqual(res_missing.status_code, 422)

        res_bad = self.client.get(
            "/api/v1/documents/content",
            params={
                "key": "institutions/test/documents/doc/file.pdf",
                "expires": 9999999999,
                "sig": "0" * 64,
            },
        )
        self.assertEqual(res_bad.status_code, 403)

    def test_signed_content_rejects_path_traversal(self) -> None:
        res = self.client.get(
            "/api/v1/documents/content",
            params={
                "key": "../../etc/passwd",
                "expires": 9999999999,
                "sig": "0" * 64,
            },
        )
        self.assertEqual(res.status_code, 400)


if __name__ == "__main__":
    unittest.main()
