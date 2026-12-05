import unittest
from nbrain_emvco_qr import (
    crc16_ccitt_false,
    generate_mena_payment_qr,
    parse_emvco_qr,
    validate_mena_payment_qr,
)


class TestMenaEmvcoQr(unittest.TestCase):
    def test_standard_crc16_vector(self):
        # Standard check vector "123456789" -> 0x29B1 in CRC-16/CCITT-FALSE
        self.assertEqual(crc16_ccitt_false("123456789"), "29B1")

    def test_egypt_instapay_meeza_qr_roundtrip(self):
        qr = generate_mena_payment_qr(
            country="EG",
            merchant_id="EG-MEEZA-998877",
            merchant_name="NBrain AI Solutions",
            merchant_city="Cairo",
            mcc="7372",
            amount="1250.50",
            reference_id="INV-2026-009",
            arabic_merchant_name="ان برين للذكاء",
            arabic_city="القاهرة",
        )
        res = validate_mena_payment_qr(qr)
        self.assertTrue(res["valid"], res["errors"])
        self.assertTrue(res["parsed"]["crc_valid"])
        self.assertEqual(res["parsed"]["currency_numeric"], "818")
        self.assertEqual(res["parsed"]["amount"], "1250.50")

        # Corrupt CRC digit and structural length digit and verify both fail cleanly
        corrupted_crc = qr[:-1] + ("F" if qr[-1] != "F" else "0")
        self.assertFalse(validate_mena_payment_qr(corrupted_crc)["valid"])
        corrupted_len = qr[:-6] + "9" + qr[-5:]
        self.assertFalse(validate_mena_payment_qr(corrupted_len)["valid"])

    def test_bahrain_3_decimal_dinars(self):
        qr = generate_mena_payment_qr(
            country="BH",
            merchant_id="BH-BEN-1122",
            merchant_name="Gulf Clinic",
            merchant_city="Manama",
            amount="15.75",
        )
        parsed = parse_emvco_qr(qr)
        self.assertEqual(parsed["amount"], "15.750")
        self.assertTrue(parsed["crc_valid"])


if __name__ == "__main__":
    unittest.main()
