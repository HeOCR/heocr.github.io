import hashlib
import json
import unittest
from unittest.mock import patch

import build_proofreader as builder


class ReleasePinsTests(unittest.TestCase):
    tag = 'v0.1.0-beta.1'
    windows = 'HeOCR-Proofreader-0.1.0-beta.1-windows-x64.msi'
    macos = 'HeOCR-Proofreader-0.1.0-beta.1-macos.dmg'

    def release(self):
        manifest = f'{"1" * 64} *{self.windows}\n{"2" * 64}  {self.macos}\n'.encode()
        assets = [dict(name=name, size=size, state='uploaded', digest=f'sha256:{digest}')
                  for name, size, digest in ((self.windows, 128000123, '1' * 64),
                                             (self.macos, 172000456, '2' * 64),
                                             ('SHA256SUMS.txt', len(manifest), hashlib.sha256(manifest).hexdigest()))]
        return dict(tag_name=self.tag, draft=False, published_at='2026-12-04T21:00:00Z', assets=assets), manifest

    def test_pin_public_installers_from_both_sources(self):
        release, manifest = self.release()
        with patch.object(builder, 'fetch_release_file', side_effect=[json.dumps(release).encode(), manifest]):
            pins = builder.release_pins(self.tag)
        self.assertEqual(pins['windows'], dict(name=self.windows, size=128000123, sha256='1' * 64))
        self.assertEqual(pins['macos'], dict(name=self.macos, size=172000456, sha256='2' * 64))
        self.assertIn(f'/download/{self.tag}/{self.macos}', builder.downloads('he', pins))

    def test_download_intro_uses_manifest_version_in_both_languages(self):
        release, manifest = self.release()
        with patch.object(builder, 'fetch_release_file', side_effect=[json.dumps(release).encode(), manifest]):
            pins = builder.release_pins(self.tag)
        for lang in ('he', 'en'):
            intro = builder.downloads(lang, pins).split('</p>', 1)[0]
            self.assertIn(self.tag.removeprefix('v'), intro)

    def test_wait_for_the_final_installer_and_public_release(self):
        release, _ = self.release()
        release['assets'][1]['name'] = self.macos.replace('-macos.', '-macos-universal-adhoc.')
        with patch.object(builder, 'fetch_release_file', return_value=json.dumps(release).encode()):
            with self.assertRaisesRegex(SystemExit, 'final Mac installer'):
                builder.release_pins(self.tag)
        release['draft'] = True
        with patch.object(builder, 'fetch_release_file', return_value=json.dumps(release).encode()):
            with self.assertRaisesRegex(SystemExit, 'public Proofreader release'):
                builder.release_pins(self.tag)

    def test_an_asset_digest_must_match_the_checksum_file(self):
        release, manifest = self.release()
        release['assets'][0]['digest'] = f'sha256:{"3" * 64}'
        with patch.object(builder, 'fetch_release_file', side_effect=[json.dumps(release).encode(), manifest]):
            with self.assertRaisesRegex(SystemExit, 'checksums disagree'):
                builder.release_pins(self.tag)


class EngineTaggedReleaseTests(ReleasePinsTests):
    tag = '0.1.0-beta.4+heocr.0.4.7'
    windows = 'HeOCR-Proofreader-0.1.0-beta.4-windows-x64.msi'
    macos = 'HeOCR-Proofreader-0.1.0-beta.4-macos.dmg'

    def test_pin_public_installers_from_both_sources(self):
        release, manifest = self.release()
        with patch.object(builder, 'fetch_release_file', side_effect=[json.dumps(release).encode(), manifest]) as fetch:
            pins = builder.release_pins(self.tag)
        self.assertIn('/tags/0.1.0-beta.4%2Bheocr.0.4.7', fetch.call_args_list[0].args[0])
        self.assertEqual(pins['macos'], dict(name=self.macos, size=172000456, sha256='2' * 64))
        self.assertIn(f'/download/0.1.0-beta.4%2Bheocr.0.4.7/{self.macos}', builder.downloads('he', pins))


if __name__ == '__main__':
    unittest.main()
