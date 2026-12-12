import importlib.util
from pathlib import Path
from threading import Event, Thread
from types import SimpleNamespace
import unittest

import numpy as np
from backend.service import ModelBusy, VisionService

spec = importlib.util.spec_from_file_location('background', Path(__file__).resolve().parents[1] / 'EchoNav_Currency_Detection/utils/background.py')
background = importlib.util.module_from_spec(spec)
spec.loader.exec_module(background)


class PerformanceTests(unittest.TestCase):
    def test_slow_inference_has_no_queue_and_poll_does_not_wait(self):
        job = background.BackgroundJob()
        started, release = Event(), Event()
        def slow():
            started.set()
            release.wait(3)
            return 'result'
        self.assertTrue(job.submit(slow))
        self.assertTrue(started.wait(1))
        try:
            self.assertFalse(job.submit(lambda: 'stale frame'))
            self.assertEqual(job.poll(), (False, None, None))
        finally:
            release.set()
            job._thread.join(1)
        self.assertEqual(job.poll(), (True, 'result', None))
        self.assertEqual(job.poll(), (False, None, None))

    def test_currency_does_not_block_other_models_and_rejects_backlog(self):
        service = VisionService()
        started, release = Event(), Event()
        def slow(frame):
            started.set()
            release.wait(3)
            return [SimpleNamespace(predictions=[])]
        service.models['currency'] = SimpleNamespace(infer=slow)
        service.models['ocr'] = SimpleNamespace(readtext=lambda frame: [])
        frame = np.zeros((64, 64, 3), dtype=np.uint8)
        thread = Thread(target=service.analyze, args=(frame, 'currency'))
        thread.start()
        self.assertTrue(started.wait(1))
        try:
            with self.assertRaises(ModelBusy):
                service.analyze(frame, 'currency')
            self.assertEqual(service.analyze(frame, 'ocr')['text'], '')
        finally:
            release.set()
            thread.join(1)
        self.assertEqual(service.analyze(frame, 'currency')['notes'], [])


if __name__ == '__main__':
    unittest.main()
