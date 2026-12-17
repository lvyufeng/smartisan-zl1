import unittest
from repair.audio.framework_click import patch, SIGNATURE

SOURCE = """.class public Landroid/media/AudioManager;
.method private getContext()Landroid/content/Context;
.end method
""" + SIGNATURE + """
    .registers 3
    .prologue
    .line 1
    const/4 v0, 0x0
    return v0
.end method
"""


class ClickPolicy(unittest.TestCase):
    def test_restrict(self):
        result = patch(SOURCE)
        self.assertIn('const-string v1, "sound_effects_enabled"', result)
        self.assertIn("invoke-static {v0, v1, v2, p1}", result)
        self.assertIn("->getIntForUser(", result)
        self.assertIn("if-ne v0, v1, :off_zl1", result)
        self.assertIn(".catch Ljava/lang/RuntimeException;", result)
        self.assertEqual(result.split(SIGNATURE)[0], SOURCE.split(SIGNATURE)[0])
        with self.assertRaises(ValueError):
            patch(result)

    def test_incompatible(self):
        for source in (SOURCE + SOURCE, SOURCE.replace("0x0", "0x1"),
                       SOURCE.replace("AudioManager", "Other"), SOURCE.replace("getContext", "other")):
            with self.assertRaises(ValueError):
                patch(source)
