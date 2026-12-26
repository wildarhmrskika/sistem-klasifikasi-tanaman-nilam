import csv
import io

from flask import Blueprint, Response, abort, current_app, jsonify, render_template, request
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename

from controllers import prediction_controller, riwayat_controller, user_controller

main_routes = Blueprint('main_routes', __name__)

ALLOWED_IMAGE_TYPES = {'image/jpeg', 'image/png', 'image/jpg'}


def _escape_csv_formula(value: object) -> object:
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@")):
        return f"'{value}"
    return value


@main_routes.app_errorhandler(RequestEntityTooLarge)
def upload_too_large(_error: RequestEntityTooLarge):
    return jsonify({'error': 'Ukuran file terlalu besar. Maksimal 10 MB.'}), 413

@main_routes.route('/')
def index():
    return render_template('beranda.html')


@main_routes.route('/deteksi')
def deteksi():
    return render_template('index.html')


@main_routes.route('/riwayat')
def riwayat():
    page = request.args.get('page', default=1, type=int)
    rows, pagination = riwayat_controller.get_riwayat_page(page)
    return render_template('riwayat.html', rows=rows, pagination=pagination)


@main_routes.route('/riwayat/<int:riwayat_id>/gambar')
def riwayat_gambar(riwayat_id):
    gambar = riwayat_controller.get_riwayat_gambar(riwayat_id)
    if gambar is None:
        abort(404)
    return Response(gambar.data, mimetype='image/jpeg')


@main_routes.route('/riwayat/export')
def export_riwayat():
    fieldnames = ["created_at", "nama_file", "label", "confidence", "is_leaf"]
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    rows = riwayat_controller.get_riwayat_export_rows()
    writer.writerows(
        {
            field: _escape_csv_formula(row.get(field, ""))
            for field in fieldnames
        }
        for row in rows
    )

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=riwayat-prediksi.csv"},
    )

@main_routes.route('/predict', methods=['POST'])
def predict():
    file = request.files.get('image')
    if file is None:
        return jsonify({'error': 'Tidak ada gambar yang diunggah.'}), 400

    filename = secure_filename(file.filename or "")
    if not filename:
        return jsonify({'error': 'Tidak ada gambar yang diunggah.'}), 400

    if file.mimetype not in ALLOWED_IMAGE_TYPES:
        return jsonify({'error': 'Format file harus JPG atau PNG.'}), 400

    try:
        result = prediction_controller.predict_image(file)
        file.stream.seek(0)
        thumbnail = io.BytesIO()
        with Image.open(file.stream) as image:
            preview = ImageOps.exif_transpose(image)
            preview.thumbnail((320, 320))
            preview.convert('RGB').save(thumbnail, format='JPEG')
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        return jsonify({'error': 'Gagal memproses gambar. Pastikan file adalah gambar yang valid.'}), 400
    except Exception:
        current_app.logger.exception("Gagal menjalankan prediksi gambar")
        return jsonify({'error': 'Terjadi kesalahan internal saat memproses gambar.'}), 500

    try:
        riwayat_controller.simpan_riwayat(
            nama_file=filename,
            label=result['label'],
            confidence=result['confidence'],
            is_leaf=result['is_leaf'],
            gambar=thumbnail.getvalue(),
        )
    except Exception:
        current_app.logger.exception("Gagal menyimpan riwayat prediksi")
        return jsonify({'error': 'Terjadi kesalahan internal saat menyimpan hasil.'}), 500

    return jsonify(result)

@main_routes.route('/users', methods=['GET'])
def get_users():
    users = user_controller.get_all_users()
    return jsonify([{'id': u.id, 'username': u.username} for u in users])

@main_routes.route('/users', methods=['POST'])
def create_user():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'Body harus berupa JSON yang valid.'}), 400

    username = data.get('username')
    password = data.get('password')
    if not isinstance(username, str) or not username.strip():
        return jsonify({'error': 'Username wajib diisi.'}), 400
    if not isinstance(password, str) or not password:
        return jsonify({'error': 'Password wajib diisi.'}), 400

    try:
        user = user_controller.create_user(username.strip(), password)
    except IntegrityError:
        return jsonify({'error': 'Username sudah digunakan.'}), 409
    return jsonify({'id': user.id, 'username': user.username}), 201
