"""九鼎算子行为测试。"""

import unittest
from jiuding.core import Jiuding, JiudingError, NINE_DINGS


class TestJiuding(unittest.TestCase):
    def setUp(self):
        self.jd = Jiuding(clock=lambda: 1.0)

    def test_register_and_query(self):
        self.jd.register_claim("冀", "宗伯", "坤舆基底", "ev-001")
        self.assertEqual(self.jd.get_owner("冀", "坤舆基底"), "宗伯")
        self.assertIsNone(self.jd.get_owner("扬", "坤舆基底"))

    def test_invalid_ding_rejected(self):
        with self.assertRaises(JiudingError):
            self.jd.register_claim("并州", "宗伯", "某资产", "ev")

    def test_duplicate_claim_rejected(self):
        self.jd.register_claim("冀", "宗伯", "母机", "ev-1")
        with self.assertRaises(JiudingError):
            self.jd.register_claim("冀", "他人", "母机", "ev-2")

    def test_transfer_chain(self):
        self.jd.register_claim("荆", "旧主", "洞烛", "ev-1")
        self.jd.transfer_claim("荆", "洞烛", "新主", "ev-2")
        self.assertEqual(self.jd.get_owner("荆", "洞烛"), "新主")
        chain = self.jd.ledger("荆")
        self.assertEqual(len(chain), 2)
        self.assertEqual(chain[1]["prev_hash"], chain[0]["hash"])

    def test_transfer_without_claim_rejected(self):
        with self.assertRaises(JiudingError):
            self.jd.transfer_claim("豫", "无主之物", "某人", "ev")

    def test_verify_chain_ok(self):
        self.jd.register_claim("雍", "甲", "玉牒", "e1")
        self.jd.transfer_claim("雍", "玉牒", "乙", "e2")
        self.jd.transfer_claim("雍", "玉牒", "丙", "e3")
        result = self.jd.verify_chain("雍")
        self.assertTrue(result["ok"])

    def test_tamper_detected(self):
        self.jd.register_claim("青", "甲", "丹书", "e1")
        self.jd.dings["青"][0]["owner"] = "篡改者"
        result = self.jd.verify_chain("青")
        self.assertFalse(result["ok"])
        self.assertEqual(result["broken_at"], 1)

    def test_nine_dings_constant(self):
        self.assertEqual(len(NINE_DINGS), 9)


if __name__ == "__main__":
    unittest.main()
