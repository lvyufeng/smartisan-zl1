import unittest
from repair.audio import odex_verify, preserve_apps


class Migration(unittest.TestCase):
    def test_full_battery_exit(self):
        source = """.method private adjustStepAnimation(II)V
    if-eqz v0, :cond_20
    invoke-direct {p0}, LTest;->quitBatteryStepAnimation()V
    return-void
    :cond_20
.end method
.method private capturePredictPowerProperty(LTest;)V
    :cond_56
    invoke-direct {p0}, LTest;->calculateStepAnimTime()I
    move-result v0
    .line 655
    const/16 v4, 0x1388
.end method"""
        result = preserve_apps.charge(source)
        finish = result.split("    :cond_20")[0]
        self.assertNotIn("goto", finish)
        self.assertIn("->updateBatteryBaseImage(I)V\n    :zl1_quit\n    invoke-direct", finish)
        self.assertIn("goto :zl1_adjust", result)
        self.assertIn("if-ne v1, v2, :zl1_schedule\n    const v4, 0xea60", result)
        with self.assertRaises(ValueError):
            preserve_apps.charge(result)

    def test_unknown_input_rejected(self):
        for name in (*preserve_apps.SOURCES, "Other.smali"):
            with self.assertRaises(ValueError):
                preserve_apps.transform(name, b"unexpected")

    def test_multidex(self):
        self.assertEqual(odex_verify.dex_name(0), "classes.dex")
        self.assertEqual(odex_verify.dex_name(2), "classes3.dex")
        with self.assertRaises(ValueError):
            odex_verify.dex_name(-1)

    def test_length_prefix(self):
        self.assertEqual(odex_verify._decode_uleb128(b"\x80\x01", "dex", "name"), (128, 2))
        for invalid in (b"\x80", b"\xff" * 5):
            with self.assertRaises(ValueError):
                odex_verify._decode_uleb128(invalid, "dex", "name")
