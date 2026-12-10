from database.db import db
from database.table.riwayat import RiwayatPrediksi

PER_PAGE = 10

LABEL_DISPLAY = {
    "daun_sehat": {"title": "Daun Sehat", "style": "success"},
    "bercak_daun": {"title": "Bercak Daun", "style": "danger"},
    "budok_daun": {"title": "Budok Daun", "style": "warning"},
    "kuning_merah_daun": {"title": "Daun Menguning/Memerah", "style": "warning"},
    "mosaik_daun": {"title": "Mosaik Daun", "style": "danger"},
    "bukan_daun_nilam": {"title": "Bukan Daun Nilam", "style": "neutral"},
}


def simpan_riwayat(nama_file: str, label: str, confidence: float, is_leaf: bool) -> RiwayatPrediksi:
    entry = RiwayatPrediksi(
        nama_file=nama_file,
        label=label,
        confidence=confidence,
        is_leaf=is_leaf,
    )
    db.session.add(entry)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return entry


def get_riwayat_page(page: int = 1):
    pagination = RiwayatPrediksi.query.order_by(RiwayatPrediksi.created_at.desc()).paginate(
        page=page, per_page=PER_PAGE, error_out=False
    )

    rows = [
        {
            "created_at": item.created_at,
            "nama_file": item.nama_file,
            "confidence": item.confidence,
            "is_leaf": item.is_leaf,
            **LABEL_DISPLAY.get(item.label, {"title": item.label, "style": "neutral"}),
        }
        for item in pagination.items
    ]

    return rows, pagination


def get_riwayat_export_rows() -> list[dict[str, str]]:
    entries = RiwayatPrediksi.query.order_by(RiwayatPrediksi.created_at.desc()).all()
    return [
        {
            "created_at": item.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "nama_file": item.nama_file,
            "label": LABEL_DISPLAY.get(item.label, {"title": item.label})["title"],
            "confidence": f"{item.confidence * 100:.2f}%" if item.is_leaf else "-",
            "is_leaf": "Ya" if item.is_leaf else "Tidak",
        }
        for item in entries
    ]
