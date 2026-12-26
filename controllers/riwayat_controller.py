from database.db import db
from database.table.riwayat import RiwayatGambar, RiwayatPrediksi

PER_PAGE = 10

LABEL_DISPLAY = {
    "daun_sehat": {"title": "Daun Sehat", "style": "success"},
    "bercak_daun": {"title": "Bercak Daun", "style": "danger"},
    "budok_daun": {"title": "Budok Daun", "style": "warning"},
    "kuning_merah_daun": {"title": "Daun Menguning/Memerah", "style": "warning"},
    "mosaik_daun": {"title": "Mosaik Daun", "style": "danger"},
    "bukan_daun_nilam": {"title": "Bukan Daun Nilam", "style": "neutral"},
}


def simpan_riwayat(
    nama_file: str, label: str, confidence: float, is_leaf: bool, gambar: bytes | None = None
) -> RiwayatPrediksi:
    entry = RiwayatPrediksi(
        nama_file=nama_file,
        label=label,
        confidence=confidence,
        is_leaf=is_leaf,
    )
    db.session.add(entry)
    if gambar is not None:
        db.session.add(RiwayatGambar(riwayat=entry, data=gambar))
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return entry


def get_riwayat_gambar(riwayat_id: int) -> RiwayatGambar | None:
    return db.session.get(RiwayatGambar, riwayat_id)


def get_riwayat_page(page: int = 1):
    pagination = RiwayatPrediksi.query.order_by(RiwayatPrediksi.created_at.desc()).paginate(
        page=page, per_page=PER_PAGE, error_out=False
    )
    page_ids = [item.id for item in pagination.items]
    images = db.select(RiwayatGambar.riwayat_id).where(RiwayatGambar.riwayat_id.in_(page_ids))
    image_ids = set(db.session.scalars(images))

    rows = [
        {
            "created_at": item.created_at,
            "nama_file": item.nama_file,
            "gambar_id": item.id if item.id in image_ids else None,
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
            "confidence": f"{item.confidence * 100:.2f}%".replace(".", ",") if item.is_leaf else "-",
            "is_leaf": "Ya" if item.is_leaf else "Tidak",
        }
        for item in entries
    ]
