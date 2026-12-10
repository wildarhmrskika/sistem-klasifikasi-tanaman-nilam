import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from controllers import riwayat_controller


class RiwayatControllerTestCase(unittest.TestCase):
    def test_simpan_riwayat_rolls_back_when_commit_fails(self):
        session = Mock()
        session.commit.side_effect = RuntimeError("database failed")
        fake_db = SimpleNamespace(session=session)

        with (
            patch.object(riwayat_controller, "db", fake_db),
            self.assertRaisesRegex(RuntimeError, "database failed"),
        ):
            riwayat_controller.simpan_riwayat(
                nama_file="daun.jpg",
                label="daun_sehat",
                confidence=0.95,
                is_leaf=True,
            )

        session.rollback.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
