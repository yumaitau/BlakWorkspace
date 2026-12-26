"""Blak ID (Authentik) must stay at or above 2026.8.7.

2026.8.0 through 2026.8.6 are affected by CVE-2026-160086 (GHSA-55mc-jpww-xm3p,
forward-auth path normalisation bypass), CVE-2026-160087 (GHSA-6v2c-352p-ghmw,
federated JWT username matching), GHSA-hp5v-fgcf-jhrh (request smuggling) and
GHSA-jw8g-8f5p-9pwm (flow stages skipped on policy errors).
"""

import importlib.util
import re
import unittest

from repo import ROOT, read

MANIFEST = "deploy/k3s/micro/40-authentik.yaml"
DIGEST = "sha256:1675a017c46ba7f4f15333aeafeeb64538c581673bcbcd36af872cdf7de4e7f7"
IMAGE = re.compile(r"image:\s*ghcr\.io/goauthentik/server:([^\s@]+)(?:@(sha256:[0-9a-f]{64}))?")


def patched(tag):
    year, month, patch = (int(x) for x in tag.split("."))
    if (year, month) == (2026, 8):
        return patch >= 7
    if (year, month) == (2026, 5):
        return patch >= 9
    return (year, month) > (2026, 8)


class TestAuthentikPin(unittest.TestCase):
    def test_server_and_worker_pinned_by_digest_at_patched_release(self):
        found = IMAGE.findall(read(MANIFEST))
        self.assertEqual(len(found), 2, "expected authentik-server and authentik-worker images")
        for tag, digest in found:
            with self.subTest(tag=tag):
                self.assertTrue(patched(tag), tag + " is affected by CVE-2026-160086/160087")
                self.assertTrue(digest, "authentik image must be digest-pinned")
                if tag == "2026.8.7":
                    self.assertEqual(digest, DIGEST)
        self.assertEqual(len({f for f in found}), 1, "server and worker must run the same image")

    def test_upgrade_chain_ends_at_manifest_release(self):
        path = ROOT / "scripts/deploy/rehearse-id-upgrade.py"
        spec = importlib.util.spec_from_file_location("rehearse_id_upgrade", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        tag = IMAGE.findall(read(MANIFEST))[0][0]
        self.assertEqual(module.VERSIONS[-1], tag)
        self.assertTrue(patched(module.VERSIONS[-1]))


if __name__ == "__main__":
    unittest.main()
