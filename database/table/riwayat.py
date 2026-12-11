from datetime import datetime

from sqlalchemy.dialects.mysql import MEDIUMBLOB

from database.db import db


class RiwayatPrediksi(db.Model):
    __tablename__ = "riwayat_prediksi"

    id = db.Column(db.Integer, primary_key=True)
    nama_file = db.Column(db.String(255), nullable=False)
    label = db.Column(db.String(50), nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    is_leaf = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def __init__(
        self,
        nama_file: str,
        label: str,
        confidence: float,
        is_leaf: bool,
    ):
        self.nama_file = nama_file
        self.label = label
        self.confidence = confidence
        self.is_leaf = is_leaf

    def __repr__(self):
        return f"<RiwayatPrediksi {self.nama_file} -> {self.label}>"


class RiwayatGambar(db.Model):
    __tablename__ = "riwayat_gambar"

    riwayat_id = db.Column(db.ForeignKey("riwayat_prediksi.id", ondelete="CASCADE"), primary_key=True)
    data = db.Column(db.LargeBinary().with_variant(MEDIUMBLOB(), "mysql", "mariadb"), nullable=False)
    riwayat = db.relationship(RiwayatPrediksi)
