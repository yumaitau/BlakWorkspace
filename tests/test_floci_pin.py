"""Floci must stay pinned at or above 2.7.0 (CVE-2026-156317, GHSA-jvv3-hmpf-c8qj).

Before 2.7.0, Lambda hot-reload let an unauthenticated caller bind-mount host
paths through the Docker socket. The pin, no docker.sock mount and no
hot-reload setting together keep that path closed.
"""

import re
import unittest

from repo import read

FILES = ("deploy/docker/micro.compose.yaml", "deploy/k3s/micro/20-storage-search.yaml")
DIGEST = "sha256:a1e100040c3930a17ac3cf475a26688bd9c11b87ddfed37a3064259312338687"
IMAGE = re.compile(r"image:\s*floci/floci:([^\s@]+)(?:@(sha256:[0-9a-f]{64}))?")


class TestFlociPin(unittest.TestCase):
    def test_floci_pinned_by_digest_at_patched_release(self):
        for rel in FILES:
            with self.subTest(rel=rel):
                found = IMAGE.findall(read(rel))
                self.assertTrue(found, "no floci/floci image")
                for tag, digest in found:
                    self.assertNotEqual(tag, "latest")
                    major, minor = (int(x) for x in tag.split(".")[:2])
                    self.assertGreaterEqual((major, minor), (2, 7))
                    self.assertTrue(digest, "floci image must be digest-pinned")
                    if tag == "2.7.0":
                        self.assertEqual(digest, DIGEST)

    def test_no_docker_socket_or_lambda_hot_reload(self):
        for rel in FILES:
            with self.subTest(rel=rel):
                text = read(rel)
                self.assertNotRegex(text, r"(?m)^\s*[^#\s].*docker\.sock")
                self.assertNotRegex(text, r"(?i)HOT_?RELOAD")


if __name__ == "__main__":
    unittest.main()
