import unittest
from unittest.mock import patch

from qa import regression as runner


class RegressionTests(unittest.TestCase):
    def test_missing_evidence(self):
        for value in ("", "Permission denied", "Unknown command", "error: device offline"):
            for name in runner.PROBES:
                self.assertEqual(runner.evaluate(name, value), "SKIP")

    def test_camera_service_diagnostics(self):
        for output, expected in [("Service media.camera: not found", "FAIL"),
                                 ("Service media.camera: found", "PASS"),
                                 ("sh: service: not found", "SKIP"),
                                 ("Permission denied", "SKIP")]:
            self.assertEqual(runner.evaluate("camera_service", output), expected)

    def test_inactive(self):
        self.assertEqual(runner.evaluate("thermal", "stopped"), "FAIL")
        self.assertEqual(runner.evaluate("setup", "0"), "FAIL")
        self.assertEqual(runner.evaluate("boot", "1\r\n"), "PASS")

    def test_swaps(self):
        header = "Filename Type Size Used Priority\r\n"
        self.assertEqual(runner.evaluate("zram", header), "FAIL")
        for size, expected in [(524284, "PASS"), (262144, "FAIL"), ("?", "SKIP")]:
            self.assertEqual(runner.evaluate("zram", header +
                             f"/dev/block/zram0 partition {size} 0 -1"), expected)

    @patch("qa.regression.adb")
    def test_guard(self, adb):
        for answers, reason in [([""], "adb_unavailable"),
                                (["device", "usb:2"], "port_mismatch"),
                                (["device", "usb:1", "other"], "device_mismatch"),
                                (["device", "usb:1", "le_zl1", "7"], "version_mismatch")]:
            adb.side_effect = answers
            state, results = runner.check("test", "usb:1")
            self.assertEqual(state, reason)
            self.assertEqual(set(results.values()), {"SKIP"})

    @patch("qa.regression.adb")
    def test_complete(self, adb):
        values = [expected or "Filename Type Size Used Priority\n/dev/block/zram0 partition 524284 0 -1"
                  for _, expected in runner.PROBES.values()]
        adb.side_effect = ["device", "usb:1", "le_zl1", "6.1.3-user", *values, "device"]
        state, results = runner.check("test", "usb:1")
        self.assertEqual(state, "sampled")
        self.assertEqual(set(results.values()), {"PASS"})
