"""Uji capture dengan kamera tiruan; tidak membuka perangkat fisik."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

HAS_CV2 = importlib.util.find_spec("cv2") is not None
if HAS_CV2:
    spec = importlib.util.spec_from_file_location("local_capture", Path(__file__).parents[2] / "machine-learning/capture.py")
    capture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(capture)


@unittest.skipUnless(HAS_CV2, "OpenCV lokal belum tersedia")
class CaptureTests(unittest.TestCase):
    def test_pilot_folder_isolated_and_split_guard(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            old = root / "p001" / "latih1"
            old.mkdir(parents=True)
            (old / "old.jpg").write_bytes(b"old synthetic placeholder")
            pilot = capture.collection_root(root, "pilot-r1")
            self.assertEqual(capture.destination(pilot,"p001","latih1"), root/"pilot-r1"/"p001"/"latih1")
            self.assertFalse(pilot.exists())
            self.assertEqual((old/"old.jpg").read_bytes(),b"old synthetic placeholder")
            for invalid in ("../other", "p001", "pilot-../other"):
                with self.assertRaises(ValueError):
                    capture.collection_root(root,invalid)
            capture.destination(pilot,"u001","validasi").mkdir(parents=True)
            with self.assertRaises(ValueError):
                capture.destination(pilot,"u001","uji")

    def test_preview_does_not_encode_even_on_space(self):
        with patch.object(capture,"cv2") as cv:
            camera=cv.VideoCapture.return_value
            camera.isOpened.return_value=True
            camera.read.return_value=(True,MagicMock())
            cv.waitKey.side_effect=[32,27]
            cv.getWindowProperty.return_value=1
            capture.capture(None,None,2)
            cv.VideoCapture.assert_called_once_with(2)
            cv.imencode.assert_not_called()
            camera.release.assert_called_once()
            cv.destroyAllWindows.assert_called_once()

    def test_manual_capture_and_camera_release(self):
        with TemporaryDirectory() as temp, patch.object(capture,"cv2") as cv:
            folder=Path(temp)/"new"
            camera=cv.VideoCapture.return_value
            camera.isOpened.return_value=True
            camera.read.return_value=(True,MagicMock())
            cv.waitKey.side_effect=[-1,32]
            cv.getWindowProperty.return_value=1
            encoded=MagicMock()
            encoded.tobytes.return_value=b"synthetic jpeg placeholder"
            cv.imencode.return_value=(True,encoded)
            capture.capture(folder,1,1)
            cv.VideoCapture.assert_called_once_with(1)
            cv.imencode.assert_called_once()
            self.assertEqual(len(list(folder.glob("*.jpg"))),1)
            camera.release.assert_called_once()

    def test_camera_unavailable_stops(self):
        with patch.object(capture,"cv2") as cv:
            camera=cv.VideoCapture.return_value
            camera.isOpened.return_value=False
            with self.assertRaisesRegex(SystemExit,"indeks 4"):
                capture.capture(None,None,4)
            camera.release.assert_called_once()
            cv.imencode.assert_not_called()

    def test_consent_required_for_capture(self):
        with patch("sys.argv",["capture.py","p001","latih1","--collection","pilot-r1","--camera","2"]), patch("builtins.input",return_value="TIDAK"), patch.object(capture,"capture") as run:
            capture.main()
            run.assert_not_called()
