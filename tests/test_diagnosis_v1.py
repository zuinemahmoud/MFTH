import hashlib
import inspect
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import MFTH_AUDIO_ENGINE as engine


class DiagnosisUnitTests(unittest.TestCase):

    def test_clipping_generates_warning(self):
        result = engine.diagnose_signal({
            "clipped_samples": 125,
            "crest_factor_db": 8,
            "stereo_correlation": 0.8,
            "spectral_bands_rms_dbfs": {}
        })
        codes = [x["code"] for x in result["warnings"]]
        self.assertIn("CLIPPED_SAMPLES_DETECTED", codes)

    def test_negative_stereo_correlation_generates_warning(self):
        result = engine.diagnose_signal({
            "clipped_samples": 0,
            "crest_factor_db": 10,
            "stereo_correlation": -0.75,
            "spectral_bands_rms_dbfs": {}
        })
        codes = [x["code"] for x in result["warnings"]]
        self.assertIn("NEGATIVE_STEREO_CORRELATION", codes)

    def test_low_crest_and_low_lra_are_informational(self):
        result = engine.diagnose_signal({
            "clipped_samples": 0,
            "crest_factor_db": 3,
            "stereo_correlation": 0.8,
            "spectral_bands_rms_dbfs": {
                "low_20_250_hz": -20,
                "mid_250_4000_hz": -15,
                "high_4000_20000_hz": -25
            }
        }, {"lra": 3, "true_peak_dbtp": -2})
        codes = [x["code"] for x in result["observations"]]
        self.assertIn("LOW_CREST_FACTOR", codes)
        self.assertIn("LOW_LRA_INFORMATIONAL", codes)
        self.assertEqual(result["warnings"], [])

    def test_true_peak_warning(self):
        result = engine.diagnose_signal(
            {"clipped_samples": 0},
            {"lra": 8, "true_peak_dbtp": -0.5}
        )
        codes = [x["code"] for x in result["warnings"]]
        self.assertIn("SOURCE_TRUE_PEAK_ABOVE_MINUS_1", codes)

    def test_missing_measurements_are_not_invented(self):
        result = engine.diagnose_signal({})
        self.assertEqual(result["observations"][0]["code"],
                         "CLIPPING_NOT_MEASURED")
        self.assertEqual(result["processing_decision"],
                         "NO_AUTOMATIC_PROCESSING")

    def test_non_finite_numbers_are_rejected(self):
        self.assertIsNone(engine._metric_number("NaN"))
        self.assertIsNone(engine._metric_number("inf"))
        self.assertIsNone(engine._metric_number(None))
        self.assertEqual(engine._metric_number("-12.5"), -12.5)

    def test_diagnostic_never_authorizes_automatic_processing(self):
        result = engine.diagnose_signal({
            "clipped_samples": 100,
            "stereo_correlation": -0.8
        })
        self.assertEqual(result["processing_decision"],
                         "NO_AUTOMATIC_PROCESSING")

    def test_source_diagnostic_precedes_id_assignment(self):
        source = inspect.getsource(engine.process)
        self.assertLess(
            source.index("source_diagnosis = diagnose_signal"),
            source.index("mid = next_id()")
        )

    def test_reference_dsp_chain_is_unchanged(self):
        expected = (
            "highpass=f=24,acompressor=threshold=0.85:ratio=1.15:"
            "attack=25:release=180,loudnorm=I=-13:TP=-1.15:"
            "LRA=11:linear=true"
        )
        self.assertIn(expected, inspect.getsource(engine.process))


@unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg absent")
class SyntheticAudioTests(unittest.TestCase):

    def render(self, expression, path):
        subprocess.run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", expression,
            "-t", "2", "-c:a", "pcm_s24le", str(path)
        ], check=True, capture_output=True)

    def test_synthetic_stereo_signal_and_spectral_bands(self):
        expression = (
            "aevalsrc="
            "0.25*sin(2*PI*60*t)+0.12*sin(2*PI*1000*t)+"
            "0.05*sin(2*PI*9000*t)|"
            "0.20*sin(2*PI*60*t)+0.10*sin(2*PI*1000*t)+"
            "0.04*sin(2*PI*9000*t):s=48000:d=2"
        )
        with tempfile.TemporaryDirectory(prefix="mfth_test_") as folder:
            path = Path(folder) / "synthetic_stereo.wav"
            self.render(expression, path)
            before = hashlib.sha256(path.read_bytes()).hexdigest()

            result = engine.signal_analysis(path, 2)

            after = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(before, after)
            self.assertIsNotNone(result["rms_dbfs"])
            self.assertIsNotNone(result["peak_dbfs"])
            self.assertIsNotNone(result["crest_factor_db"])
            self.assertIsNotNone(result["spectral_bands_rms_dbfs"]
                                 ["low_20_250_hz"])
            self.assertIsNotNone(result["spectral_bands_rms_dbfs"]
                                 ["mid_250_4000_hz"])
            self.assertIsNotNone(result["spectral_bands_rms_dbfs"]
                                 ["high_4000_20000_hz"])

    def test_anti_phase_signal_detects_negative_correlation(self):
        expression = (
            "aevalsrc="
            "0.3*sin(2*PI*440*t)|-0.3*sin(2*PI*440*t):s=48000:d=2"
        )
        with tempfile.TemporaryDirectory(prefix="mfth_test_") as folder:
            path = Path(folder) / "anti_phase.wav"
            self.render(expression, path)
            result = engine.signal_analysis(path, 2)
            self.assertIsNotNone(result["stereo_correlation"])
            self.assertLess(result["stereo_correlation"], -0.90)


if __name__ == "__main__":
    unittest.main(verbosity=2)


@unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg absent")
class MetadataPolicyTests(unittest.TestCase):

    def test_custom_mfth_tags_survive_and_foreign_tags_are_removed(self):
        try:
            from mutagen.flac import FLAC
        except ImportError:
            self.skipTest("Mutagen absent")

        with tempfile.TemporaryDirectory(prefix="mfth_metadata_test_") as folder:
            root = Path(folder)
            source = root / "original.wav"
            master = root / "temporary_master.flac"

            subprocess.run([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                "-c:a", "pcm_s24le", str(source)
            ], check=True, capture_output=True)

            subprocess.run([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(source), "-c:a", "flac", str(master)
            ], check=True, capture_output=True)

            original_hash = engine.sha256_file(source)

            audio = FLAC(master)
            audio["AI_PROMPT"] = ["foreign metadata"]
            audio["COMMENT_AI"] = ["foreign comment"]
            audio["MFTH_CUSTOM_NOTE"] = ["keep-this-value"]
            audio.save()

            engine.tag_master(
                master, "Test Track", "Test Album", 1,
                "MFTH-TEST-0001", None
            )

            result = FLAC(master)
            self.assertEqual(result.get("MFTH_CUSTOM_NOTE"),
                             ["keep-this-value"])
            self.assertIsNone(result.get("AI_PROMPT"))
            self.assertIsNone(result.get("COMMENT_AI"))
            self.assertEqual(result.get("MFTH_ID"), ["MFTH-TEST-0001"])
            self.assertEqual(engine.sha256_file(source), original_hash)


class ErrorSanitizationTests(unittest.TestCase):

    def test_masks_bearer_and_github_tokens(self):
        message = engine.sanitize_error(
            "Bearer abcdef123456 ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ123456"
        )
        self.assertNotIn("abcdef123456", message)
        self.assertNotIn("ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ123456", message)
        self.assertIn("<masqué>", message)
        self.assertIn("<secret_masque>", message)

    def test_masks_password_and_api_key_assignments(self):
        message = engine.sanitize_error(
            "password=supersecret api_key:verysecret"
        )
        self.assertNotIn("supersecret", message)
        self.assertNotIn("verysecret", message)

    def test_masks_private_paths(self):
        message = engine.sanitize_error(
            f"Erreur dans {engine.ROOT}/SORTIE/TEMP et {engine.KEY}"
        )
        self.assertNotIn(str(engine.ROOT), message)
        self.assertNotIn(str(engine.KEY), message)
        self.assertIn("<chemin_prive>", message)

    def test_preserves_useful_error_context(self):
        message = engine.sanitize_error("FFmpeg: invalid audio stream")
        self.assertIn("FFmpeg", message)
        self.assertIn("invalid audio stream", message)
