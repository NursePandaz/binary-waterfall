import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from binary_waterfall.generators import BinaryWaterfall
from binary_waterfall.outputs import Renderer


class FileSafetyTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.source = self.folder / "raw.bin"
        self.source.write_bytes(bytes(range(256)) * 2048)
        self.player = BinaryWaterfall()
        self.addCleanup(self.player.cleanup)

    def test_insufficient_disk_space(self):
        with patch("binary_waterfall.generators.shutil.disk_usage") as usage:
            usage.return_value.free = self.source.stat().st_size
            with self.assertRaisesRegex(OSError, "temporary storage"):
                self.player.change_filename(str(self.source))
        self.assertEqual(list(Path(self.player.temp_dir).iterdir()), [])
        self.assertIsNone(self.player.file)

    def test_oversized_sparse_file(self):
        with self.source.open("r+b") as file:
            file.truncate(2**32)
        with self.assertRaisesRegex(ValueError, "4 GiB"):
            self.player.change_filename(str(self.source))
        self.assertEqual(list(Path(self.player.temp_dir).iterdir()), [])

    def test_cancel_removes_staged_audio_and_allows_retry(self):
        def cancel(done, total):
            self.assertLess(done, total)
            raise InterruptedError()
        with self.assertRaises(InterruptedError):
            self.player.change_filename(str(self.source), cancel)
        self.assertEqual(list(Path(self.player.temp_dir).iterdir()), [])
        self.player.change_filename(str(self.source))
        self.assertGreater(self.player.get_audio_length(), 0)

    def test_volume_streams_unsigned_and_multibyte_pcm(self):
        self.player.change_filename(str(self.source))
        for width in (1, 2, 3, 4):
            for channels in (1, 2):
                with self.subTest(width=width, channels=channels):
                    self.player.set_audio_settings(channels, width, 8192, 0)
                    with wave.open(self.player.audio_filename, "rb") as audio:
                        self.assertEqual(audio.getnchannels(), channels)
                        self.assertEqual(audio.getsampwidth(), 4 if width == 3 else width)
                        self.assertEqual(audio.getnframes(), self.source.stat().st_size // (width * channels))
                        sample = audio.readframes(1)
                        self.assertEqual(sample, bytes([128 if width == 1 else 0]) * len(sample))

    def test_sequence_preserves_collisions_and_symlink_targets(self):
        self.player.change_filename(str(self.source))
        renderer = Renderer(self.player)
        frame = self.folder / "0.png"
        target = self.folder / "original"
        # Limit this regression to one generated frame.
        with patch.object(renderer, "get_frame_count", return_value=1):
            renderer.export_sequence(str(self.folder), 1)
            with Image.open(frame) as check:
                self.assertEqual(check.format, "PNG")
            frame.write_bytes(b"preserve")
            with self.assertRaises(FileExistsError):
                renderer.export_sequence(str(self.folder), 1)
            self.assertEqual(frame.read_bytes(), b"preserve")
            frame.unlink()
            try:
                frame.symlink_to(target)
            except OSError as error:
                self.skipTest(f"Symlinks unavailable: {error}")
            with self.assertRaises(FileExistsError):
                renderer.export_sequence(str(self.folder), 1)
            self.assertFalse(target.exists())
            target.write_bytes(b"preserve")
            with self.assertRaises(FileExistsError):
                renderer.export_sequence(str(self.folder), 1)
            self.assertEqual(target.read_bytes(), b"preserve")
