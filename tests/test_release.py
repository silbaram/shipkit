"""Check distribution mistakes without a checkout or a Blender installation."""
from contextlib import redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
import stat
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile, ZipInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import package_release as release
from check_docs import counterpart


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.files = {}
        for name in release.REQUIRED:
            content = b'notice\r\n'
            if name.endswith('.md'):
                other = Path(counterpart(name)).name
                content = f'[other]({other}) {release.NAME}.zip {release.NAME}.zip.sha256'.encode()
            self.files[name] = content

    def verify(self):
        stream = BytesIO()
        with ZipFile(stream, 'w') as archive:
            for name, data in self.files.items():
                member = ZipInfo(f'{release.NAME}/{name}')
                if data is None:
                    member.create_system = 3
                    member.external_attr = stat.S_IFLNK << 16
                archive.writestr(member, b'link' if data is None else data)
        with ZipFile(stream) as archive, redirect_stdout(StringIO()):
            release.verify(archive)

    def test_valid_package_and_link_to_an_excluded_file(self):
        self.verify()
        self.files['README.md'] += b' [local](CLAUDE.md)'
        with self.assertRaisesRegex(ValueError, 'missing target'):
            self.verify()

    def test_missing_notice_or_invalid_launcher(self):
        self.files['setup.cmd'] = b'@echo off\n'
        with self.assertRaisesRegex(ValueError, 'Windows line endings'):
            self.verify()
        del self.files['pixelplanets/addons/gdgifexporter/gif-lzw/LICENSE']
        with self.assertRaisesRegex(ValueError, 'gif-lzw/LICENSE'):
            self.verify()

    def test_empty_notice_and_mixed_line_endings(self):
        self.files['LICENSE'] = b''
        with self.assertRaisesRegex(ValueError, 'Empty release file'):
            self.verify()
        self.files['LICENSE'] = b'notice'
        self.files['studio.cmd'] = b'@echo off\r\nsetlocal\rexit /b 1\r\n'
        with self.assertRaisesRegex(ValueError, 'Windows line endings'):
            self.verify()

    def test_both_guides_must_name_the_zip_and_its_matching_checksum(self):
        for guide in ('docs/14_release.md', 'docs/14_release.en.md'):
            original = self.files[guide]
            for content in (original.replace(b'.zip.sha256', b'.zip.sha1'),
                            original.replace(b'.zip ', b'.old.zip '),
                            original + b"\n$zip = 'shipkit-0.0.1.zip'"):
                with self.subTest(guide=guide, content=content), self.assertRaisesRegex(ValueError, guide):
                    self.files[guide] = content
                    self.verify()
            self.files[guide] = original

    def test_rejects_private_generated_and_ambiguous_paths(self):
        for name in ('plans/private.md', 'plans/samples/review.png',
                     'out/ship.png', 'bpyenv/pyvenv.cfg', 'tests/.env', 'pixelplanets/.godot/state',
                     'tests/../private', 'docs/14_RELEASE.md', 'shipkit/node_modules/package.json',
                     'shipkit/local.exe', 'shipkit/link', 'tests/.env.local', 'docs/.ENV',
                     'tests/Node_Modules/local.js', 'docs/AUX.txt', 'docs/name. /file',
                     'docs/name?.md.txt', 'README.md/extra.txt'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.files[name] = None if name.endswith('/link') else b'local'
                self.verify()
            del self.files[name]

    def test_existing_release_is_preserved(self):
        with TemporaryDirectory() as tmp:
            destination = Path(tmp)
            keep = destination / f'{release.NAME}.zip'
            keep.write_bytes(b'previous build')
            with self.assertRaises(FileExistsError):
                release.build(destination)
            self.assertEqual(keep.read_bytes(), b'previous build')
