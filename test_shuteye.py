# -*- coding: utf-8 -*-
"""Shuteye testleri: dil sözlükleri, arayüz çevirisi, gün sınırı, eylem modları.

Çalıştırma: python test_shuteye.py  (görüntü gerektirir, kısa bir pencere açıp kapatır)
"""

import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shuteye


def test_dil_sozlukleri():
    referans = set(shuteye.DILLER["tr"].keys())
    for kod, sozluk in shuteye.DILLER.items():
        eksik = referans - set(sozluk.keys())
        fazla = set(sozluk.keys()) - referans
        assert not eksik and not fazla, f"{kod}: eksik={eksik} fazla={fazla}"
        assert len(sozluk["hizli_butonlar"]) == 4, kod
        for anahtar in ("durum_kapat", "durum_yeniden", "durum_uyku", "durum_oturum"):
            assert "{zaman}" in sozluk[anahtar], f"{kod}/{anahtar}"
        assert "{hata}" in sozluk["basarisiz"], kod
    print(f"dil sözlükleri: {len(shuteye.DILLER)} dil tutarlı")


def test_arayuz(app):
    for kod in shuteye.DILLER:
        app.dil = kod
        app._cevir()
    app.dil = "tr"
    app._cevir()
    print("arayüz: tüm dillerde çevrildi")


def test_gun_siniri(app):
    app.gun.set("31"); app.ay.set("02"); app.yil.set("2027")
    app._gun_sinirini_guncelle()
    assert app.gun.cget("to") == 28 and app.gun.get() == "28"
    app.ay.set("02"); app.yil.set("2028"); app.gun.set("31")
    app._gun_sinirini_guncelle()
    assert app.gun.cget("to") == 29 and app.gun.get() == "29"
    print("gün sınırı: Şubat 28/29 doğru")


def test_eylem_modlari(app):
    for eylem in ("kapat", "yenidenbaslat", "uyku", "oturum"):
        app.aktif_eylem = eylem
        app.hedef_zaman = datetime.now() + timedelta(hours=1)
        app._butonlari_guncelle()
        assert app.durum_lbl.cget("text"), eylem
    app.aktif_eylem = None
    app.hedef_zaman = None
    app._butonlari_guncelle()
    print("eylem modları: 4 mod için durum metni var")


if __name__ == "__main__":
    test_dil_sozlukleri()
    app = shuteye.Shuteye()
    test_arayuz(app)
    test_gun_siniri(app)
    test_eylem_modlari(app)
    app.after(300, app.destroy)
    app.mainloop()
    print("TÜM TESTLER GEÇTİ")
