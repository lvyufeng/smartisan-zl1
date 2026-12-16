import unittest

from qa.wake_delta import compare


def snap(realtime, *rows):
    body = "\n".join(
        f"source={n} events={e} wakeups={w} active_ms={a} total_ms={t}"
        for n, e, w, a, t in rows
    )
    return f"Uptime: 1 Realtime: {realtime}\n{body}\n"


class TestWakeDelta(unittest.TestCase):
    def test_common_deltas_ignore_active(self):
        b = snap(100, ("qcom_rx_wakelock", 10, 2, 999, 100), ("6a00000.ssusb", 1, 1, 5, 5))
        a = snap(200, ("qcom_rx_wakelock", 15, 5, 0, 160), ("PowerManagerService.WakeLocks", 1, 1, 5, 5))
        self.assertEqual(compare(b, a), {"qcom_rx_wakelock": (5, 3, 60)})

    def test_adb_crlf(self):
        a = snap(100, ("usb", 0, 0, 10, 10)).replace("\n", "\r\n")
        b = snap(200, ("usb", 1, 0, 0, 60)).replace("\n", "\r\n")
        self.assertEqual(compare(a, b), {"usb": (1, 0, 50)})

    def test_no_common_and_regressions(self):
        b = snap(200, ("usb", 5, 5, 5, 50))
        for a in (snap(200, ("usb", 6, 6, 5, 50)),
                  snap(300, ("usb", 4, 5, 5, 50)),
                  snap(300, ("wifi", 1, 1, 5, 50))):
            with self.assertRaises(ValueError):
                compare(b, a)

    def test_malformed_realtime_and_sources(self):
        ok = snap(100, ("usb", 5, 5, 5, 50))
        for a in (snap("1619831ms", ("usb", 6, 6, 5, 50)),
                  snap(200, ("usb", 6, 6, -1, 50)),
                  snap(200, ("usb", 6, 5, 5, "50x")),
                  snap(200, ("usb", 6, 6, 5, 60), ("usb", 7, 7, 5, 70))):
            with self.assertRaises(ValueError):
                compare(ok, a)
