import unittest

from database.table.riwayat import RiwayatPrediksi
from database.table.user import User


class ModelTestCase(unittest.TestCase):
    def test_user_constructor_hashes_password_and_can_verify_it(self):
        user = User(username="petani", password="rahasia-kuat")

        self.assertEqual(user.username, "petani")
        self.assertNotEqual(user.password, "rahasia-kuat")
        self.assertTrue(user.check_password("rahasia-kuat"))
        self.assertFalse(user.check_password("salah"))

    def test_riwayat_constructor_assigns_required_fields(self):
        entry = RiwayatPrediksi(
            nama_file="daun.jpg",
            label="daun_sehat",
            confidence=0.95,
            is_leaf=True,
        )

        self.assertEqual(entry.nama_file, "daun.jpg")
        self.assertEqual(entry.label, "daun_sehat")
        self.assertEqual(entry.confidence, 0.95)
        self.assertTrue(entry.is_leaf)


if __name__ == "__main__":
    unittest.main()

