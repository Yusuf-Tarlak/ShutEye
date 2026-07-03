# -*- coding: utf-8 -*-
"""
Shuteye — zamanlanmış PC kapatma / scheduled PC shutdown

Belirlenen tarih/saatte bilgisayarı kapatır veya yeniden başlatır.
Zamanlama Windows'un kendi "shutdown" komutuyla yapılır; uygulama
zamanladıktan sonra kapatılsa bile PC yine de belirlenen saatte kapanır.
"""

import calendar
import ctypes
import json
import os
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime, timedelta

CREATE_NO_WINDOW = 0x08000000
MAKS_SANIYE = 315_360_000  # shutdown /t üst sınırı (10 yıl)

# PyInstaller --onefile ile paketlenince __file__ geçici dizini gösterir;
# kalıcı dosyalar exe'nin yanına yazılmalı.
if getattr(sys, "frozen", False):
    TEMEL_DIZIN = os.path.dirname(sys.executable)
else:
    TEMEL_DIZIN = os.path.dirname(os.path.abspath(__file__))

DURUM_DOSYASI = os.path.join(TEMEL_DIZIN, "zamanlama.txt")
AYAR_DOSYASI = os.path.join(TEMEL_DIZIN, "ayarlar.json")

DILLER = {
    "tr": {
        "ad": "Türkçe",
        "baslik": "Shuteye",
        "eylem": "Eylem",
        "kapat": "Bilgisayarı kapat",
        "yeniden": "Yeniden başlat",
        "zaman": "Tarih ve Saat",
        "tarih": "Tarih:",
        "saat": "Saat:",
        "hizli": "Hızlı:",
        "hizli_butonlar": [("+15 dk", 15), ("+30 dk", 30), ("+1 saat", 60), ("+2 saat", 120)],
        "zamanla": "Zamanla",
        "iptal": "İptal Et",
        "yok": "Zamanlanmış bir kapatma yok.",
        "durum_kapat": "PC {zaman} tarihinde kapanacak.",
        "durum_yeniden": "PC {zaman} tarihinde yeniden başlatılacak.",
        "kapaniyor": "Kapanıyor...",
        "gun": "gün",
        "not": "Not: Zamanladıktan sonra bu pencereyi kapatsanız bile\n"
               "PC belirlenen saatte kapanır. Vazgeçmek için İptal Et'e basın.",
        "hata": "Hata",
        "uyari": "Uyarı",
        "gecersiz": "Geçersiz tarih veya saat girdiniz.",
        "gecmis": "Seçilen zaman geçmişte kalıyor.\nİleri bir tarih/saat seçin.",
        "cok_ileri": "Bu kadar ileri bir tarih zamanlanamıyor (en fazla 10 yıl).",
        "basarisiz": "Zamanlama başarısız:\n{hata}",
        "yorum": "Shuteye tarafından zamanlandı.",
        "uyku": "Uyku",
        "oturum": "Oturumu kapat",
        "durum_uyku": "PC {zaman} tarihinde uykuya geçecek.",
        "durum_oturum": "Oturum {zaman} tarihinde kapatılacak.",
        "not_acik_kal": "Not: Uyku ve oturum kapatmayı uygulama kendisi yürütür;\nbu pencerenin açık kalması gerekir.",
        "dis_soru": "Zaten zamanlanmış bir kapatma var (başka bir uygulamadan\nkurulmuş olabilir). İptal edilip sizinki zamanlansın mı?",
        "uygulaniyor": "Uygulanıyor...",
    },
    "en": {
        "ad": "English",
        "baslik": "Shuteye",
        "eylem": "Action",
        "kapat": "Shut down",
        "yeniden": "Restart",
        "zaman": "Date and Time",
        "tarih": "Date:",
        "saat": "Time:",
        "hizli": "Quick:",
        "hizli_butonlar": [("+15 min", 15), ("+30 min", 30), ("+1 hour", 60), ("+2 hours", 120)],
        "zamanla": "Schedule",
        "iptal": "Cancel",
        "yok": "No shutdown is scheduled.",
        "durum_kapat": "PC will shut down at {zaman}.",
        "durum_yeniden": "PC will restart at {zaman}.",
        "kapaniyor": "Shutting down...",
        "gun": "day(s)",
        "not": "Note: The PC will still shut down at the scheduled time\n"
               "even if you close this window. Press Cancel to abort.",
        "hata": "Error",
        "uyari": "Warning",
        "gecersiz": "Invalid date or time.",
        "gecmis": "The selected time is in the past.\nPick a future date/time.",
        "cok_ileri": "Cannot schedule that far ahead (10 years max).",
        "basarisiz": "Scheduling failed:\n{hata}",
        "yorum": "Scheduled by Shuteye.",
        "uyku": "Sleep",
        "oturum": "Log off",
        "durum_uyku": "PC will go to sleep at {zaman}.",
        "durum_oturum": "You will be logged off at {zaman}.",
        "not_acik_kal": "Note: Sleep and log off are handled by this app;\nkeep this window open.",
        "dis_soru": "A shutdown is already scheduled (possibly by another app).\nCancel it and schedule yours instead?",
        "uygulaniyor": "Executing...",
    },
    "de": {
        "ad": "Deutsch",
        "baslik": "Shuteye",
        "eylem": "Aktion",
        "kapat": "Herunterfahren",
        "yeniden": "Neu starten",
        "zaman": "Datum und Uhrzeit",
        "tarih": "Datum:",
        "saat": "Uhrzeit:",
        "hizli": "Schnell:",
        "hizli_butonlar": [("+15 Min", 15), ("+30 Min", 30), ("+1 Std", 60), ("+2 Std", 120)],
        "zamanla": "Planen",
        "iptal": "Abbrechen",
        "yok": "Kein Herunterfahren geplant.",
        "durum_kapat": "Der PC wird am {zaman} heruntergefahren.",
        "durum_yeniden": "Der PC wird am {zaman} neu gestartet.",
        "kapaniyor": "Wird heruntergefahren...",
        "gun": "Tag(e)",
        "not": "Hinweis: Der PC fährt auch dann zur geplanten Zeit herunter,\n"
               "wenn Sie dieses Fenster schließen. Zum Abbrechen auf Abbrechen klicken.",
        "hata": "Fehler",
        "uyari": "Warnung",
        "gecersiz": "Ungültiges Datum oder ungültige Uhrzeit.",
        "gecmis": "Die gewählte Zeit liegt in der Vergangenheit.\nWählen Sie einen zukünftigen Zeitpunkt.",
        "cok_ileri": "So weit im Voraus kann nicht geplant werden (max. 10 Jahre).",
        "basarisiz": "Planung fehlgeschlagen:\n{hata}",
        "yorum": "Geplant von Shuteye.",
        "uyku": "Energie sparen",
        "oturum": "Abmelden",
        "durum_uyku": "Der PC wechselt am {zaman} in den Energiesparmodus.",
        "durum_oturum": "Sie werden am {zaman} abgemeldet.",
        "not_acik_kal": "Hinweis: Energiesparen und Abmelden übernimmt diese App;\ndieses Fenster muss geöffnet bleiben.",
        "dis_soru": "Es ist bereits ein Herunterfahren geplant (evtl. von einer\nanderen App). Abbrechen und Ihres planen?",
        "uygulaniyor": "Wird ausgeführt...",
    },
    "fr": {
        "ad": "Français",
        "baslik": "Shuteye",
        "eylem": "Action",
        "kapat": "Éteindre",
        "yeniden": "Redémarrer",
        "zaman": "Date et heure",
        "tarih": "Date :",
        "saat": "Heure :",
        "hizli": "Rapide :",
        "hizli_butonlar": [("+15 min", 15), ("+30 min", 30), ("+1 h", 60), ("+2 h", 120)],
        "zamanla": "Planifier",
        "iptal": "Annuler",
        "yok": "Aucun arrêt planifié.",
        "durum_kapat": "Le PC s'éteindra le {zaman}.",
        "durum_yeniden": "Le PC redémarrera le {zaman}.",
        "kapaniyor": "Arrêt en cours...",
        "gun": "jour(s)",
        "not": "Remarque : le PC s'éteindra à l'heure prévue même si\n"
               "vous fermez cette fenêtre. Cliquez sur Annuler pour abandonner.",
        "hata": "Erreur",
        "uyari": "Avertissement",
        "gecersiz": "Date ou heure invalide.",
        "gecmis": "L'heure choisie est déjà passée.\nChoisissez une date/heure future.",
        "cok_ileri": "Impossible de planifier aussi loin (10 ans max).",
        "basarisiz": "Échec de la planification :\n{hata}",
        "yorum": "Planifié par Shuteye.",
        "uyku": "Veille",
        "oturum": "Déconnexion",
        "durum_uyku": "Le PC se mettra en veille le {zaman}.",
        "durum_oturum": "Vous serez déconnecté le {zaman}.",
        "not_acik_kal": "Remarque : la veille et la déconnexion sont gérées par cette\napplication ; gardez cette fenêtre ouverte.",
        "dis_soru": "Un arrêt est déjà planifié (peut-être par une autre\napplication). L'annuler et planifier le vôtre ?",
        "uygulaniyor": "Exécution...",
    },
    "es": {
        "ad": "Español",
        "baslik": "Shuteye",
        "eylem": "Acción",
        "kapat": "Apagar",
        "yeniden": "Reiniciar",
        "zaman": "Fecha y hora",
        "tarih": "Fecha:",
        "saat": "Hora:",
        "hizli": "Rápido:",
        "hizli_butonlar": [("+15 min", 15), ("+30 min", 30), ("+1 hora", 60), ("+2 horas", 120)],
        "zamanla": "Programar",
        "iptal": "Cancelar",
        "yok": "No hay ningún apagado programado.",
        "durum_kapat": "El PC se apagará el {zaman}.",
        "durum_yeniden": "El PC se reiniciará el {zaman}.",
        "kapaniyor": "Apagando...",
        "gun": "día(s)",
        "not": "Nota: el PC se apagará a la hora programada aunque\n"
               "cierres esta ventana. Pulsa Cancelar para abortar.",
        "hata": "Error",
        "uyari": "Aviso",
        "gecersiz": "Fecha u hora no válida.",
        "gecmis": "La hora seleccionada ya pasó.\nElige una fecha/hora futura.",
        "cok_ileri": "No se puede programar tan lejos (máx. 10 años).",
        "basarisiz": "Error al programar:\n{hata}",
        "yorum": "Programado por Shuteye.",
        "uyku": "Suspender",
        "oturum": "Cerrar sesión",
        "durum_uyku": "El PC se suspenderá el {zaman}.",
        "durum_oturum": "Se cerrará la sesión el {zaman}.",
        "not_acik_kal": "Nota: la suspensión y el cierre de sesión los gestiona esta\naplicación; mantén esta ventana abierta.",
        "dis_soru": "Ya hay un apagado programado (quizá por otra aplicación).\n¿Cancelarlo y programar el tuyo?",
        "uygulaniyor": "Ejecutando...",
    },
    "it": {
        "ad": "Italiano",
        "baslik": "Shuteye",
        "eylem": "Azione",
        "kapat": "Arresta",
        "yeniden": "Riavvia",
        "zaman": "Data e ora",
        "tarih": "Data:",
        "saat": "Ora:",
        "hizli": "Rapido:",
        "hizli_butonlar": [("+15 min", 15), ("+30 min", 30), ("+1 ora", 60), ("+2 ore", 120)],
        "zamanla": "Pianifica",
        "iptal": "Annulla",
        "yok": "Nessun arresto pianificato.",
        "durum_kapat": "Il PC si spegnerà il {zaman}.",
        "durum_yeniden": "Il PC si riavvierà il {zaman}.",
        "kapaniyor": "Arresto in corso...",
        "gun": "giorno/i",
        "not": "Nota: il PC si spegnerà all'ora pianificata anche se\n"
               "chiudi questa finestra. Premi Annulla per interrompere.",
        "hata": "Errore",
        "uyari": "Avviso",
        "gecersiz": "Data od ora non valida.",
        "gecmis": "L'ora selezionata è nel passato.\nScegli una data/ora futura.",
        "cok_ileri": "Impossibile pianificare così avanti (max 10 anni).",
        "basarisiz": "Pianificazione non riuscita:\n{hata}",
        "yorum": "Pianificato da Shuteye.",
        "uyku": "Sospendi",
        "oturum": "Disconnetti",
        "durum_uyku": "Il PC verrà sospeso il {zaman}.",
        "durum_oturum": "La sessione verrà chiusa il {zaman}.",
        "not_acik_kal": "Nota: sospensione e disconnessione sono gestite da questa\napp; tieni aperta questa finestra.",
        "dis_soru": "È già pianificato un arresto (forse da un'altra app).\nAnnullarlo e pianificare il tuo?",
        "uygulaniyor": "Esecuzione...",
    },
    "pt": {
        "ad": "Português",
        "baslik": "Shuteye",
        "eylem": "Ação",
        "kapat": "Desligar",
        "yeniden": "Reiniciar",
        "zaman": "Data e hora",
        "tarih": "Data:",
        "saat": "Hora:",
        "hizli": "Rápido:",
        "hizli_butonlar": [("+15 min", 15), ("+30 min", 30), ("+1 hora", 60), ("+2 horas", 120)],
        "zamanla": "Agendar",
        "iptal": "Cancelar",
        "yok": "Nenhum desligamento agendado.",
        "durum_kapat": "O PC será desligado em {zaman}.",
        "durum_yeniden": "O PC será reiniciado em {zaman}.",
        "kapaniyor": "Desligando...",
        "gun": "dia(s)",
        "not": "Nota: o PC será desligado no horário agendado mesmo se\n"
               "você fechar esta janela. Clique em Cancelar para abortar.",
        "hata": "Erro",
        "uyari": "Aviso",
        "gecersiz": "Data ou hora inválida.",
        "gecmis": "O horário selecionado já passou.\nEscolha uma data/hora futura.",
        "cok_ileri": "Não é possível agendar tão longe (máx. 10 anos).",
        "basarisiz": "Falha no agendamento:\n{hata}",
        "yorum": "Agendado pelo Shuteye.",
        "uyku": "Suspender",
        "oturum": "Encerrar sessão",
        "durum_uyku": "O PC será suspenso em {zaman}.",
        "durum_oturum": "A sessão será encerrada em {zaman}.",
        "not_acik_kal": "Nota: suspensão e encerramento de sessão são geridos por\neste aplicativo; mantenha esta janela aberta.",
        "dis_soru": "Já existe um desligamento agendado (talvez por outro\naplicativo). Cancelá-lo e agendar o seu?",
        "uygulaniyor": "Executando...",
    },
    "ru": {
        "ad": "Русский",
        "baslik": "Shuteye",
        "eylem": "Действие",
        "kapat": "Выключить",
        "yeniden": "Перезагрузить",
        "zaman": "Дата и время",
        "tarih": "Дата:",
        "saat": "Время:",
        "hizli": "Быстро:",
        "hizli_butonlar": [("+15 мин", 15), ("+30 мин", 30), ("+1 час", 60), ("+2 часа", 120)],
        "zamanla": "Запланировать",
        "iptal": "Отмена",
        "yok": "Выключение не запланировано.",
        "durum_kapat": "ПК выключится {zaman}.",
        "durum_yeniden": "ПК перезагрузится {zaman}.",
        "kapaniyor": "Выключение...",
        "gun": "дн.",
        "not": "Примечание: ПК выключится в назначенное время, даже если\n"
               "вы закроете это окно. Нажмите «Отмена», чтобы отменить.",
        "hata": "Ошибка",
        "uyari": "Предупреждение",
        "gecersiz": "Неверная дата или время.",
        "gecmis": "Выбранное время уже прошло.\nВыберите будущую дату/время.",
        "cok_ileri": "Нельзя запланировать так далеко (макс. 10 лет).",
        "basarisiz": "Не удалось запланировать:\n{hata}",
        "yorum": "Запланировано Shuteye.",
        "uyku": "Спящий режим",
        "oturum": "Выйти из системы",
        "durum_uyku": "ПК перейдёт в спящий режим {zaman}.",
        "durum_oturum": "Выход из системы будет выполнен {zaman}.",
        "not_acik_kal": "Примечание: спящий режим и выход из системы выполняет это\nприложение; окно должно оставаться открытым.",
        "dis_soru": "Выключение уже запланировано (возможно, другим приложением).\nОтменить его и запланировать ваше?",
        "uygulaniyor": "Выполняется...",
    },
    "ar": {
        "ad": "العربية",
        "baslik": "Shuteye",
        "eylem": "الإجراء",
        "kapat": "إيقاف التشغيل",
        "yeniden": "إعادة التشغيل",
        "zaman": "التاريخ والوقت",
        "tarih": "التاريخ:",
        "saat": "الوقت:",
        "hizli": "سريع:",
        "hizli_butonlar": [("+15 د", 15), ("+30 د", 30), ("+1 س", 60), ("+2 س", 120)],
        "zamanla": "جدولة",
        "iptal": "إلغاء",
        "yok": "لا يوجد إيقاف تشغيل مجدول.",
        "durum_kapat": "سيتم إيقاف تشغيل الحاسوب في {zaman}.",
        "durum_yeniden": "سيُعاد تشغيل الحاسوب في {zaman}.",
        "kapaniyor": "جارٍ إيقاف التشغيل...",
        "gun": "يوم",
        "not": "ملاحظة: سيتم إيقاف تشغيل الحاسوب في الوقت المحدد حتى لو\n"
               "أغلقت هذه النافذة. اضغط إلغاء للتراجع.",
        "hata": "خطأ",
        "uyari": "تحذير",
        "gecersiz": "تاريخ أو وقت غير صالح.",
        "gecmis": "الوقت المحدد قد مضى.\nاختر تاريخًا/وقتًا مستقبليًا.",
        "cok_ileri": "لا يمكن الجدولة لهذا الحد (10 سنوات كحد أقصى).",
        "basarisiz": "فشلت الجدولة:\n{hata}",
        "yorum": "تمت الجدولة بواسطة Shuteye.",
        "uyku": "سكون",
        "oturum": "تسجيل الخروج",
        "durum_uyku": "سينتقل الحاسوب إلى وضع السكون في {zaman}.",
        "durum_oturum": "سيتم تسجيل الخروج في {zaman}.",
        "not_acik_kal": "ملاحظة: يتولى هذا التطبيق وضع السكون وتسجيل الخروج؛\nأبقِ هذه النافذة مفتوحة.",
        "dis_soru": "يوجد إيقاف تشغيل مجدول بالفعل (ربما من تطبيق آخر).\nهل تريد إلغاءه وجدولة إيقافك؟",
        "uygulaniyor": "جارٍ التنفيذ...",
    },
    "ja": {
        "ad": "日本語",
        "baslik": "Shuteye",
        "eylem": "動作",
        "kapat": "シャットダウン",
        "yeniden": "再起動",
        "zaman": "日付と時刻",
        "tarih": "日付:",
        "saat": "時刻:",
        "hizli": "クイック:",
        "hizli_butonlar": [("+15分", 15), ("+30分", 30), ("+1時間", 60), ("+2時間", 120)],
        "zamanla": "予約",
        "iptal": "キャンセル",
        "yok": "シャットダウンは予約されていません。",
        "durum_kapat": "{zaman} にPCをシャットダウンします。",
        "durum_yeniden": "{zaman} にPCを再起動します。",
        "kapaniyor": "シャットダウン中...",
        "gun": "日",
        "not": "注: このウィンドウを閉じても、予約した時刻に\n"
               "PCはシャットダウンされます。中止するにはキャンセルを押してください。",
        "hata": "エラー",
        "uyari": "警告",
        "gecersiz": "日付または時刻が無効です。",
        "gecmis": "選択した時刻は過去です。\n未来の日時を選んでください。",
        "cok_ileri": "そこまで先の予約はできません（最大10年）。",
        "basarisiz": "予約に失敗しました:\n{hata}",
        "yorum": "Shuteye により予約されました。",
        "uyku": "スリープ",
        "oturum": "サインアウト",
        "durum_uyku": "{zaman} にPCをスリープします。",
        "durum_oturum": "{zaman} にサインアウトします。",
        "not_acik_kal": "注: スリープとサインアウトはこのアプリが実行します。\nこのウィンドウを開いたままにしてください。",
        "dis_soru": "すでにシャットダウンが予約されています（他のアプリによる\n可能性があります）。取り消してこちらを予約しますか？",
        "uygulaniyor": "実行中...",
    },
    "zh": {
        "ad": "简体中文",
        "baslik": "Shuteye",
        "eylem": "操作",
        "kapat": "关机",
        "yeniden": "重启",
        "zaman": "日期和时间",
        "tarih": "日期:",
        "saat": "时间:",
        "hizli": "快捷:",
        "hizli_butonlar": [("+15分钟", 15), ("+30分钟", 30), ("+1小时", 60), ("+2小时", 120)],
        "zamanla": "定时",
        "iptal": "取消",
        "yok": "没有已计划的关机。",
        "durum_kapat": "电脑将于 {zaman} 关机。",
        "durum_yeniden": "电脑将于 {zaman} 重启。",
        "kapaniyor": "正在关机...",
        "gun": "天",
        "not": "注意：即使关闭此窗口，电脑仍会在预定时间关机。\n如需中止请点击“取消”。",
        "hata": "错误",
        "uyari": "警告",
        "gecersiz": "日期或时间无效。",
        "gecmis": "所选时间已过去。\n请选择将来的日期/时间。",
        "cok_ileri": "无法安排这么远的时间（最多10年）。",
        "basarisiz": "定时失败：\n{hata}",
        "yorum": "由 Shuteye 计划。",
        "uyku": "睡眠",
        "oturum": "注销",
        "durum_uyku": "电脑将于 {zaman} 进入睡眠。",
        "durum_oturum": "将于 {zaman} 注销。",
        "not_acik_kal": "注意：睡眠和注销由本应用执行，\n请保持此窗口打开。",
        "dis_soru": "已有计划中的关机（可能来自其他应用）。\n是否取消并改用您的计划？",
        "uygulaniyor": "正在执行...",
    },
    "ko": {
        "ad": "한국어",
        "baslik": "Shuteye",
        "eylem": "동작",
        "kapat": "시스템 종료",
        "yeniden": "다시 시작",
        "zaman": "날짜 및 시간",
        "tarih": "날짜:",
        "saat": "시간:",
        "hizli": "빠른 설정:",
        "hizli_butonlar": [("+15분", 15), ("+30분", 30), ("+1시간", 60), ("+2시간", 120)],
        "zamanla": "예약",
        "iptal": "취소",
        "yok": "예약된 종료가 없습니다.",
        "durum_kapat": "{zaman}에 PC가 종료됩니다.",
        "durum_yeniden": "{zaman}에 PC가 다시 시작됩니다.",
        "kapaniyor": "종료 중...",
        "gun": "일",
        "not": "참고: 이 창을 닫아도 예약된 시간에 PC가 종료됩니다.\n중단하려면 취소를 누르세요.",
        "hata": "오류",
        "uyari": "경고",
        "gecersiz": "날짜 또는 시간이 잘못되었습니다.",
        "gecmis": "선택한 시간이 이미 지났습니다.\n미래의 날짜/시간을 선택하세요.",
        "cok_ileri": "그렇게 먼 시간은 예약할 수 없습니다(최대 10년).",
        "basarisiz": "예약 실패:\n{hata}",
        "yorum": "Shuteye에서 예약함.",
        "uyku": "절전",
        "oturum": "로그아웃",
        "durum_uyku": "{zaman}에 PC가 절전 모드로 전환됩니다.",
        "durum_oturum": "{zaman}에 로그아웃됩니다.",
        "not_acik_kal": "참고: 절전과 로그아웃은 이 앱이 실행합니다.\n이 창을 열어 두세요.",
        "dis_soru": "이미 예약된 종료가 있습니다(다른 앱일 수 있음).\n취소하고 새로 예약할까요?",
        "uygulaniyor": "실행 중...",
    },
}


class Shuteye(tk.Tk):
    def __init__(self):
        super().__init__()
        self.resizable(False, False)

        self.dil = self._ayarlari_yukle().get("dil", "tr")
        if self.dil not in DILLER:
            self.dil = "tr"
        self.hedef_zaman = None  # datetime veya None
        self.aktif_eylem = None  # zamanlanmış eylemin türü ("kapat" vb.) veya None
        self.eylem = tk.StringVar(value="kapat")

        self._arayuzu_kur()
        self._durumu_yukle()
        self._cevir()
        self._geri_sayim_dongusu()

    def _m(self, anahtar):
        """Seçili dildeki metni döndürür."""
        return DILLER[self.dil][anahtar]

    # ---------- Arayüz ----------

    def _arayuzu_kur(self):
        ana = ttk.Frame(self, padding=15)
        ana.grid(sticky="nsew")

        # Dil seçimi (sağ üst)
        dil_cerceve = ttk.Frame(ana)
        dil_cerceve.grid(row=0, column=0, sticky="e")
        self.dil_kutusu = ttk.Combobox(dil_cerceve, state="readonly", width=12,
                                       values=[DILLER[k]["ad"] for k in DILLER])
        self.dil_kutusu.set(DILLER[self.dil]["ad"])
        self.dil_kutusu.grid(row=0, column=0)
        self.dil_kutusu.bind("<<ComboboxSelected>>", self._dil_degisti)

        # Eylem seçimi
        self.eylem_cerceve = ttk.LabelFrame(ana, padding=10)
        self.eylem_cerceve.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        self.kapat_radyo = ttk.Radiobutton(self.eylem_cerceve, variable=self.eylem,
                                           value="kapat", command=self._notu_guncelle)
        self.kapat_radyo.grid(row=0, column=0, padx=5, sticky="w")
        self.yeniden_radyo = ttk.Radiobutton(self.eylem_cerceve, variable=self.eylem,
                                             value="yenidenbaslat", command=self._notu_guncelle)
        self.yeniden_radyo.grid(row=0, column=1, padx=5, sticky="w")
        self.uyku_radyo = ttk.Radiobutton(self.eylem_cerceve, variable=self.eylem,
                                          value="uyku", command=self._notu_guncelle)
        self.uyku_radyo.grid(row=1, column=0, padx=5, sticky="w")
        self.oturum_radyo = ttk.Radiobutton(self.eylem_cerceve, variable=self.eylem,
                                            value="oturum", command=self._notu_guncelle)
        self.oturum_radyo.grid(row=1, column=1, padx=5, sticky="w")

        # Tarih / saat seçimi
        self.zaman_cerceve = ttk.LabelFrame(ana, padding=10)
        self.zaman_cerceve.grid(row=2, column=0, sticky="ew", pady=(10, 0))

        simdi = datetime.now()

        self.tarih_lbl = ttk.Label(self.zaman_cerceve)
        self.tarih_lbl.grid(row=0, column=0, sticky="w")
        self.gun = self._spin(self.zaman_cerceve, 1, 31, simdi.day, 0, 1)
        ttk.Label(self.zaman_cerceve, text=".").grid(row=0, column=2)
        self.ay = self._spin(self.zaman_cerceve, 1, 12, simdi.month, 0, 3)
        ttk.Label(self.zaman_cerceve, text=".").grid(row=0, column=4)
        self.yil = self._spin(self.zaman_cerceve, simdi.year, simdi.year + 5,
                              simdi.year, 0, 5, genislik=6)

        self.saat_lbl = ttk.Label(self.zaman_cerceve)
        self.saat_lbl.grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.saat = self._spin(self.zaman_cerceve, 0, 23, simdi.hour, 1, 1)
        ttk.Label(self.zaman_cerceve, text=":").grid(row=1, column=2, pady=(8, 0))
        self.dakika = self._spin(self.zaman_cerceve, 0, 59, (simdi.minute + 5) % 60, 1, 3)

        # Ay/yıl değişince gün üst sınırını uyarla (31 Şubat seçilemesin)
        for kutu in (self.ay, self.yil):
            kutu.config(command=self._gun_sinirini_guncelle)
            kutu.bind("<KeyRelease>", self._gun_sinirini_guncelle)
            kutu.bind("<FocusOut>", self._gun_sinirini_guncelle)
        self._gun_sinirini_guncelle()

        # Hızlı seçim butonları
        hizli = ttk.Frame(self.zaman_cerceve)
        hizli.grid(row=2, column=0, columnspan=6, pady=(10, 0), sticky="w")
        self.hizli_lbl = ttk.Label(hizli)
        self.hizli_lbl.grid(row=0, column=0, padx=(0, 5))
        self.hizli_butonlar = []
        for i in range(4):
            btn = ttk.Button(hizli, width=8)
            btn.grid(row=0, column=i + 1, padx=2)
            self.hizli_butonlar.append(btn)

        # Butonlar
        buton_cerceve = ttk.Frame(ana)
        buton_cerceve.grid(row=3, column=0, pady=(12, 0), sticky="ew")
        buton_cerceve.columnconfigure(0, weight=1)
        buton_cerceve.columnconfigure(1, weight=1)
        self.zamanla_btn = ttk.Button(buton_cerceve, command=self._zamanla)
        self.zamanla_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4), ipady=4)
        self.iptal_btn = ttk.Button(buton_cerceve, command=self._iptal, state="disabled")
        self.iptal_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0), ipady=4)

        # Durum / geri sayım
        self.durum_lbl = ttk.Label(ana, anchor="center", font=("Segoe UI", 10))
        self.durum_lbl.grid(row=4, column=0, pady=(12, 0), sticky="ew")
        self.geri_sayim_lbl = ttk.Label(ana, text="", anchor="center",
                                        font=("Segoe UI", 20, "bold"))
        self.geri_sayim_lbl.grid(row=5, column=0, pady=(2, 0), sticky="ew")

        self.bilgi_lbl = ttk.Label(ana, foreground="gray", justify="center")
        self.bilgi_lbl.grid(row=6, column=0, pady=(10, 0))

    def _spin(self, ebeveyn, en_az, en_cok, deger, satir, sutun, genislik=4):
        sp = ttk.Spinbox(ebeveyn, from_=en_az, to=en_cok, width=genislik,
                         format="%02.0f" if en_cok < 100 else "%.0f", wrap=True)
        sp.set(f"{deger:02d}" if en_cok < 100 else str(deger))
        sp.grid(row=satir, column=sutun, padx=2, pady=(8, 0) if satir == 1 else 0)
        return sp

    def _cevir(self):
        """Tüm arayüz metinlerini seçili dile göre günceller."""
        self.title(self._m("baslik"))
        self.eylem_cerceve.config(text=self._m("eylem"))
        self.kapat_radyo.config(text=self._m("kapat"))
        self.yeniden_radyo.config(text=self._m("yeniden"))
        self.uyku_radyo.config(text=self._m("uyku"))
        self.oturum_radyo.config(text=self._m("oturum"))
        self.zaman_cerceve.config(text=self._m("zaman"))
        self.tarih_lbl.config(text=self._m("tarih"))
        self.saat_lbl.config(text=self._m("saat"))
        self.hizli_lbl.config(text=self._m("hizli"))
        for btn, (metin, dakika) in zip(self.hizli_butonlar, self._m("hizli_butonlar")):
            btn.config(text=metin, command=lambda d=dakika: self._hizli_ayarla(d))
        self.zamanla_btn.config(text=self._m("zamanla"))
        self.iptal_btn.config(text=self._m("iptal"))
        self._butonlari_guncelle()

    def _dil_degisti(self, _olay=None):
        secilen = self.dil_kutusu.get()
        for kod, sozluk in DILLER.items():
            if sozluk["ad"] == secilen:
                self.dil = kod
                break
        self._ayarlari_kaydet()
        self._cevir()

    def _notu_guncelle(self, _olay=None):
        eylem = self.aktif_eylem or self.eylem.get()
        anahtar = "not_acik_kal" if eylem in ("uyku", "oturum") else "not"
        self.bilgi_lbl.config(text=self._m(anahtar))

    def _gun_sinirini_guncelle(self, _olay=None):
        try:
            son_gun = calendar.monthrange(int(self.yil.get()), int(self.ay.get()))[1]
        except ValueError:
            return
        self.gun.config(to=son_gun)
        try:
            if int(self.gun.get()) > son_gun:
                self.gun.set(f"{son_gun:02d}")
        except ValueError:
            pass

    # ---------- İşlevler ----------

    def _hizli_ayarla(self, dakika):
        hedef = datetime.now() + timedelta(minutes=dakika)
        self.gun.set(f"{hedef.day:02d}")
        self.ay.set(f"{hedef.month:02d}")
        self.yil.set(str(hedef.year))
        self.saat.set(f"{hedef.hour:02d}")
        self.dakika.set(f"{hedef.minute:02d}")
        self._gun_sinirini_guncelle()

    def _secili_zamani_oku(self):
        try:
            return datetime(int(self.yil.get()), int(self.ay.get()), int(self.gun.get()),
                            int(self.saat.get()), int(self.dakika.get()))
        except ValueError:
            return None

    def _zamanla(self):
        hedef = self._secili_zamani_oku()
        if hedef is None:
            messagebox.showerror(self._m("hata"), self._m("gecersiz"))
            return

        saniye = int((hedef - datetime.now()).total_seconds())
        if saniye <= 0:
            messagebox.showerror(self._m("hata"), self._m("gecmis"))
            return
        if saniye > MAKS_SANIYE:
            messagebox.showerror(self._m("hata"), self._m("cok_ileri"))
            return

        eylem = self.eylem.get()
        # Uyku ve oturum kapatma shutdown /t ile zamanlanamaz; onları
        # uygulama kendi geri sayımıyla yürütür (pencere açık kalmalı).
        if eylem in ("kapat", "yenidenbaslat") and not self._sistem_zamanla(eylem, saniye):
            return

        self.aktif_eylem = eylem
        self.hedef_zaman = hedef
        self._durumu_kaydet()
        self._butonlari_guncelle()

    def _sistem_zamanla(self, eylem, saniye, tekrar=True):
        """Kapat/yeniden başlat için Windows'un shutdown zamanlayıcısını kurar."""
        bayrak = "/s" if eylem == "kapat" else "/r"
        sonuc = subprocess.run(
            ["shutdown", bayrak, "/t", str(saniye), "/c", self._m("yorum")],
            capture_output=True, text=True, creationflags=CREATE_NO_WINDOW)
        if sonuc.returncode == 0:
            return True
        # 1190: zaten zamanlanmış bir kapatma var (muhtemelen başka bir uygulamadan)
        if tekrar and ("1190" in (sonuc.stderr or "") or sonuc.returncode == 1190):
            if messagebox.askyesno(self._m("uyari"), self._m("dis_soru")):
                subprocess.run(["shutdown", "/a"], capture_output=True,
                               creationflags=CREATE_NO_WINDOW)
                return self._sistem_zamanla(eylem, saniye, tekrar=False)
            return False
        messagebox.showerror(self._m("hata"), self._m("basarisiz").format(
            hata=sonuc.stderr or sonuc.stdout))
        return False

    def _iptal(self):
        if self.aktif_eylem in ("kapat", "yenidenbaslat"):
            subprocess.run(["shutdown", "/a"], capture_output=True,
                           creationflags=CREATE_NO_WINDOW)
        self.hedef_zaman = None
        self.aktif_eylem = None
        self._durumu_sil()
        self._butonlari_guncelle()

    # ---------- Ayarlar ve durum kalıcılığı ----------

    def _ayarlari_yukle(self):
        try:
            with open(AYAR_DOSYASI, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def _ayarlari_kaydet(self):
        try:
            with open(AYAR_DOSYASI, "w", encoding="utf-8") as f:
                json.dump({"dil": self.dil}, f, ensure_ascii=False)
        except OSError:
            pass

    def _durumu_kaydet(self):
        try:
            with open(DURUM_DOSYASI, "w", encoding="utf-8") as f:
                f.write(f"{self.hedef_zaman.isoformat()}\n{self.aktif_eylem}\n")
        except OSError:
            pass

    def _durumu_yukle(self):
        """Uygulama yeniden açıldığında önceki zamanlamayı hatırla."""
        try:
            with open(DURUM_DOSYASI, encoding="utf-8") as f:
                satirlar = f.read().splitlines()
            hedef = datetime.fromisoformat(satirlar[0])
            if hedef > datetime.now():
                self.hedef_zaman = hedef
                self.aktif_eylem = satirlar[1] if len(satirlar) > 1 else "kapat"
                self.eylem.set(self.aktif_eylem)
            else:
                self._durumu_sil()
        except (OSError, ValueError, IndexError):
            pass

    def _durumu_sil(self):
        try:
            os.remove(DURUM_DOSYASI)
        except OSError:
            pass

    # ---------- Geri sayım ----------

    def _butonlari_guncelle(self):
        zamanli = self.hedef_zaman is not None
        radyo_durum = "disabled" if zamanli else "normal"
        for radyo in (self.kapat_radyo, self.yeniden_radyo, self.uyku_radyo, self.oturum_radyo):
            radyo.config(state=radyo_durum)
        if zamanli:
            self.zamanla_btn.config(state="disabled")
            self.iptal_btn.config(state="normal")
            anahtar = {"kapat": "durum_kapat", "yenidenbaslat": "durum_yeniden",
                       "uyku": "durum_uyku", "oturum": "durum_oturum"}[self.aktif_eylem]
            self.durum_lbl.config(text=self._m(anahtar).format(
                zaman=self.hedef_zaman.strftime("%d.%m.%Y %H:%M")))
        else:
            self.zamanla_btn.config(state="normal")
            self.iptal_btn.config(state="disabled")
            self.durum_lbl.config(text=self._m("yok"))
            self.geri_sayim_lbl.config(text="")
        self._notu_guncelle()

    def _geri_sayim_dongusu(self):
        if self.hedef_zaman:
            kalan = int((self.hedef_zaman - datetime.now()).total_seconds())
            if kalan <= 0:
                self._suresi_doldu(kalan)
            else:
                gun, kalan_sn = divmod(kalan, 86400)
                saat, kalan_sn = divmod(kalan_sn, 3600)
                dakika, saniye = divmod(kalan_sn, 60)
                metin = f"{saat:02d}:{dakika:02d}:{saniye:02d}"
                if gun:
                    metin = f"{gun} {self._m('gun')} {metin}"
                self.geri_sayim_lbl.config(text=metin)
        self.after(1000, self._geri_sayim_dongusu)

    def _suresi_doldu(self, kalan):
        eylem = self.aktif_eylem
        if eylem in ("kapat", "yenidenbaslat"):
            # Kapatmayı Windows yürütüyor; 90 saniye geçtiyse dışarıdan
            # (shutdown /a ile) iptal edilmiş demektir, durumu sıfırla.
            if kalan < -90:
                self.hedef_zaman = None
                self.aktif_eylem = None
                self._durumu_sil()
                self._butonlari_guncelle()
            else:
                self.geri_sayim_lbl.config(text=self._m("kapaniyor"))
            return

        # Uyku ve oturum kapatmayı uygulama kendisi yürütür (tek seferlik)
        self.geri_sayim_lbl.config(text=self._m("uygulaniyor"))
        self.hedef_zaman = None
        self.aktif_eylem = None
        self._durumu_sil()
        self.update_idletasks()
        if eylem == "uyku":
            ctypes.windll.powrprof.SetSuspendState(False, True, False)
            self._butonlari_guncelle()
        elif eylem == "oturum":
            subprocess.run(["shutdown", "/l"], capture_output=True,
                           creationflags=CREATE_NO_WINDOW)


if __name__ == "__main__":
    if sys.platform != "win32":
        print("Bu uygulama yalnızca Windows'ta çalışır. / Windows only.")
        sys.exit(1)
    Shuteye().mainloop()
