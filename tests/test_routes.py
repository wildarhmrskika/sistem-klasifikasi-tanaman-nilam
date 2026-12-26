import io
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from flask import Flask, request
from flask.testing import FlaskClient
from PIL import Image, UnidentifiedImageError
from sqlalchemy.exc import IntegrityError
from werkzeug.datastructures import FileStorage, MultiDict

import routes.main_routes as routes_module
from database.db import db
from database.table.riwayat import RiwayatPrediksi


def jpeg_upload(color="green"):
    image = io.BytesIO()
    Image.new("RGB", (640, 480), color).save(image, format="JPEG")
    image.seek(0)
    return {"image": (image, "daun.jpg", "image/jpeg")}


class RouteTestCase(unittest.TestCase):
    def __init__(self, methodName: str = "runTest"):
        super().__init__(methodName)
        self.app = Flask(__name__)
        self.client: FlaskClient = self.app.test_client()

    def setUp(self):
        self.app = Flask(__name__)
        self.app.config.update(TESTING=True, PROPAGATE_EXCEPTIONS=False)
        self.app.register_blueprint(routes_module.main_routes)
        self.client = self.app.test_client()

    def test_routes_use_the_imported_user_controller_name(self):
        self.assertTrue(hasattr(routes_module, "user_controller"))

    def test_get_users_returns_serializable_users(self):
        controller = Mock()
        controller.get_all_users.return_value = [
            SimpleNamespace(id=1, username="petani")
        ]

        with patch.object(routes_module, "user_controller", controller, create=True):
            response = self.client.get("/users")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [{"id": 1, "username": "petani"}])

    def test_create_user_rejects_missing_or_invalid_json(self):
        controller = Mock()

        with patch.object(routes_module, "user_controller", controller, create=True):
            invalid_json = self.client.post(
                "/users", data="not-json", content_type="text/plain"
            )
            missing_password = self.client.post(
                "/users", json={"username": "petani"}
            )

        self.assertEqual(invalid_json.status_code, 400)
        self.assertEqual(missing_password.status_code, 400)
        controller.create_user.assert_not_called()

    def test_create_user_accepts_valid_json(self):
        controller = Mock()
        controller.create_user.return_value = SimpleNamespace(id=1, username="petani")

        with patch.object(routes_module, "user_controller", controller, create=True):
            response = self.client.post(
                "/users", json={"username": "petani", "password": "rahasia-kuat"}
            )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json(), {"id": 1, "username": "petani"})
        controller.create_user.assert_called_once_with("petani", "rahasia-kuat")

    def test_create_user_returns_conflict_for_duplicate_username(self):
        controller = Mock()
        controller.create_user.side_effect = IntegrityError(
            "INSERT INTO users", {}, Exception("duplicate username")
        )

        with patch.object(routes_module, "user_controller", controller, create=True):
            response = self.client.post(
                "/users", json={"username": "petani", "password": "rahasia-kuat"}
            )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json(), {"error": "Username sudah digunakan."})

    def test_predict_rejects_a_file_without_filename(self):
        file_without_name = FileStorage(
            stream=io.BytesIO(b"not-an-image"),
            filename=None,
            content_type="image/jpeg",
        )

        with self.app.test_request_context("/predict", method="POST"):
            request.__dict__["files"] = MultiDict([("image", file_without_name)])
            with (
                patch.object(
                    routes_module.prediction_controller,
                    "predict_image",
                    return_value={
                        "label": "daun_sehat",
                        "confidence": 0.95,
                        "is_leaf": True,
                        "probabilities": {},
                    },
                ),
                patch.object(routes_module.riwayat_controller, "simpan_riwayat") as save,
            ):
                response = self.app.make_response(routes_module.predict())

        self.assertEqual(response.status_code, 400)
        save.assert_not_called()

    def test_predict_saves_a_non_optional_filename(self):
        prediction = {
            "label": "daun_sehat",
            "confidence": 0.95,
            "is_leaf": True,
            "probabilities": {"daun_sehat": 0.95},
        }

        with (
            patch.object(
                routes_module.prediction_controller,
                "predict_image",
                return_value=prediction,
            ),
            patch.object(routes_module.riwayat_controller, "simpan_riwayat") as save,
        ):
            response = self.client.post(
                "/predict",
                data=jpeg_upload(),
                content_type="multipart/form-data",
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(save.call_args.kwargs["nama_file"], "daun.jpg")
        self.assertIsInstance(save.call_args.kwargs["nama_file"], str)

    def test_home_links_to_detection_and_history(self):
        self.app.template_folder = str(Path(__file__).resolve().parents[1] / "templates")
        home = self.client.get("/").get_data(as_text=True)
        self.assertIn("Sistem Skrining Awal", home)
        self.assertIn('href="/deteksi">Mulai Deteksi', home)
        page = self.client.get("/deteksi").get_data(as_text=True)
        self.assertIn("Mulai Deteksi</button>", page)
        self.assertIn("Deteksi Ulang</button>", page)
        self.assertIn('href="/riwayat"', page)
        self.assertNotIn("user-profile", page)

    def test_saved_thumbnails_and_legacy_rows(self):
        app = Flask(__name__, template_folder=str(Path(__file__).resolve().parents[1] / "templates"))
        app.config.update(TESTING=True, SQLALCHEMY_DATABASE_URI="sqlite://")
        db.init_app(app)
        app.register_blueprint(routes_module.main_routes)
        with app.app_context():
            RiwayatPrediksi.__table__.create(db.engine)
            legacy_id = routes_module.riwayat_controller.simpan_riwayat(
                "foto-lama.jpg", "daun_sehat", 0.95, True
            ).id
            db.create_all()

        client = app.test_client()
        prediction = {"label": "daun_sehat", "confidence": 0.95, "is_leaf": True, "probabilities": {}}
        with patch.object(routes_module.prediction_controller, "predict_image", return_value=prediction):
            self.assertEqual(client.post("/predict", data=jpeg_upload()).status_code, 200)
            self.assertEqual(client.post("/predict", data=jpeg_upload("red")).status_code, 200)

        with app.app_context():
            rows, _ = routes_module.riwayat_controller.get_riwayat_page()
        image_ids = [row["gambar_id"] for row in rows if row["gambar_id"] is not None]
        self.assertEqual(len(set(image_ids)), 2)

        history = client.get("/riwayat").get_data(as_text=True)
        self.assertIn("foto-lama.jpg", history)
        self.assertIn("95,00%", history)
        self.assertIn('"95,00%"', client.get("/riwayat/export").get_data(as_text=True))
        self.assertIn("Foto tidak tersimpan", history)
        self.assertIn('href="/riwayat/export"', history)
        self.assertEqual(client.get(f"/riwayat/{legacy_id}/gambar").status_code, 404)
        thumbnails = []
        for image_id in image_ids:
            url = f"/riwayat/{image_id}/gambar"
            self.assertIn(f'src="{url}"', history)
            thumbnail = client.get(url)
            self.assertEqual(thumbnail.status_code, 200)
            self.assertEqual(thumbnail.mimetype, "image/jpeg")
            with Image.open(io.BytesIO(thumbnail.data)) as image:
                self.assertEqual(image.size, (320, 240))
            thumbnails.append(thumbnail.data)
        self.assertNotEqual(*thumbnails)

    def test_predict_returns_json_for_an_invalid_image(self):
        with patch.object(
            routes_module.prediction_controller,
            "predict_image",
            side_effect=UnidentifiedImageError("invalid image"),
        ):
            response = self.client.post(
                "/predict",
                data={"image": (io.BytesIO(b"invalid"), "daun.jpg", "image/jpeg")},
                content_type="multipart/form-data",
            )

        self.assertEqual(response.status_code, 400)
        self.assertTrue(response.is_json)

    def test_predict_returns_json_for_an_internal_model_error(self):
        with patch.object(
            routes_module.prediction_controller,
            "predict_image",
            side_effect=RuntimeError("model failed"),
        ):
            response = self.client.post(
                "/predict",
                data={"image": (io.BytesIO(b"image"), "daun.jpg", "image/jpeg")},
                content_type="multipart/form-data",
            )

        self.assertEqual(response.status_code, 500)
        self.assertTrue(response.is_json)

    def test_predict_returns_json_when_saving_history_fails(self):
        prediction = {
            "label": "daun_sehat",
            "confidence": 0.95,
            "is_leaf": True,
            "probabilities": {"daun_sehat": 0.95},
        }

        with (
            patch.object(
                routes_module.prediction_controller,
                "predict_image",
                return_value=prediction,
            ),
            patch.object(
                routes_module.riwayat_controller,
                "simpan_riwayat",
                side_effect=RuntimeError("database failed"),
            ),
        ):
            response = self.client.post(
                "/predict",
                data=jpeg_upload(),
                content_type="multipart/form-data",
            )

        self.assertEqual(response.status_code, 500)
        self.assertTrue(response.is_json)

    def test_predict_returns_json_when_upload_is_too_large(self):
        self.app.config["MAX_CONTENT_LENGTH"] = 128

        response = self.client.post(
            "/predict",
            data={"image": (io.BytesIO(b"x" * 1024), "besar.jpg", "image/jpeg")},
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 413)
        self.assertTrue(response.is_json)

    def test_export_history_returns_csv_download(self):
        rows = [
            {
                "created_at": "2026-12-02 10:30:00",
                "nama_file": "daun.jpg",
                "label": "daun_sehat",
                "confidence": 0.95,
                "is_leaf": True,
            }
        ]

        with patch.object(
            routes_module.riwayat_controller,
            "get_riwayat_export_rows",
            return_value=rows,
            create=True,
        ):
            response = self.client.get("/riwayat/export")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "text/csv")
        self.assertIn("attachment", response.headers["Content-Disposition"])
        self.assertIn("daun.jpg", response.get_data(as_text=True))

    def test_export_history_neutralizes_spreadsheet_formulas(self):
        dangerous_names = ["=cmd.jpg", "+cmd.jpg", "-cmd.jpg", "@cmd.jpg"]
        rows = [
            {
                "created_at": "2026-12-02 10:30:00",
                "nama_file": name,
                "label": "Daun Sehat",
                "confidence": "95.00%",
                "is_leaf": "Ya",
            }
            for name in dangerous_names
        ]

        with patch.object(
            routes_module.riwayat_controller,
            "get_riwayat_export_rows",
            return_value=rows,
        ):
            response = self.client.get("/riwayat/export")

        csv_text = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        for name in dangerous_names:
            self.assertIn(f"'{name}", csv_text)


if __name__ == "__main__":
    unittest.main()

