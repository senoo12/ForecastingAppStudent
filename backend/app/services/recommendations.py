"""Menyusun teks rekomendasi dari hasil prediksi dan faktor dominan (SHAP)."""

_TARGET_LABEL = {"lit": "literasi", "num": "numerasi"}

_TEMPLATES = {
    "lit": ("Penguatan Pembelajaran Literasi",
            "Prediksi literasi sekolah ini {trend}. Perkuat kegiatan membaca dan menulis di kelas, "
            "serta tindak lanjuti faktor dominan berikut: {features}."),
    "num": ("Penguatan Pembelajaran Numerasi",
            "Prediksi numerasi sekolah ini {trend}. Perkuat latihan pemecahan masalah dan pemahaman "
            "konsep matematika dasar, serta tindak lanjuti faktor dominan berikut: {features}."),
}

_SUPPORT_TEMPLATE = (
    "Pertahankan Capaian {label}",
    "Capaian {label_lower} sudah relatif baik dan diprediksi {trend}. Pertahankan praktik yang "
    "berkontribusi positif, terutama: {features}.",
)


def build_recommendations(result) -> dict:
    """`result`: ForecastResult ORM/objek dengan atribut lit_predicted, num_predicted, lit_last,
    num_last, focus_target, shap."""
    items = []
    for target in ("lit", "num"):
        predicted = getattr(result, f"{target}_predicted")
        last = getattr(result, f"{target}_last")
        trend_word = "meningkat" if predicted >= last else "menurun"
        shap_items = (result.shap or {}).get(target, {}).get("items", [])
        top_features = ", ".join(it["feature"] for it in shap_items[:3]) or "data historis skor"

        is_focus = target == result.focus_target
        if is_focus:
            title, desc = _TEMPLATES[target]
        else:
            title, desc = _SUPPORT_TEMPLATE
            title = title.format(label=_TARGET_LABEL[target].capitalize())
            desc = desc.format(label_lower=_TARGET_LABEL[target], trend=trend_word, features=top_features)
            items.append({"priority": "sedang", "title": title, "description": desc})
            continue
        desc = desc.format(trend=trend_word, features=top_features)
        items.append({"priority": "tinggi", "title": title, "description": desc})

    items.sort(key=lambda it: it["priority"] != "tinggi")
    return {"focus_target": result.focus_target, "items": items}
