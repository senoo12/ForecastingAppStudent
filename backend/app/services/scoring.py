"""Aturan kategori & tren skor, dipakai di seluruh fitur forecast dan analytics
(lihat deskripsi schema `Category` di educast-openapi.yaml)."""


def category_for(score: float) -> str:
    if score >= 85:
        return "sangat_baik"
    if score >= 70:
        return "baik"
    if score >= 55:
        return "sedang"
    if score >= 40:
        return "kurang"
    return "perlu_perhatian"


def trend_for(last_lit: float, last_num: float, predicted_lit: float, predicted_num: float) -> str:
    return "naik" if (predicted_lit + predicted_num) >= (last_lit + last_num) else "turun"


def focus_target_for(predicted_lit: float, predicted_num: float) -> str:
    return "lit" if predicted_lit <= predicted_num else "num"
