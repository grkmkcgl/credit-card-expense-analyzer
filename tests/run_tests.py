"""index.html için uçtan uca testler (Playwright + Chromium, sentetik PDF'lerle).

Kurulum:   pip install -r tests/requirements.txt && python -m playwright install chromium
Çalıştır:  python tests/run_tests.py            (hepsi)
           python tests/run_tests.py taksit     (adında "taksit" geçen testler)
           python tests/run_tests.py taksit kural   (adında "taksit" ya da "kural" geçenler)
           VERBOSE=1 python tests/run_tests.py  (hata ayrıntısıyla)
           BROWSER=webkit python tests/run_tests.py  (Safari motoru; önce: python -m playwright install webkit)

Her test aracı tertemiz bir tarayıcı bağlamında açar (hatırlanan kayıt dahil hiçbir şey paylaşılmaz), testler birbirini etkilemez.
Saat 28.09.2026'ya sabitlenir (gelecek/geçmiş taksit ayrımı buna bağlıdır).
"""
import json
import os
import re
import sys
import traceback

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fixtures  # noqa: E402

PAGE = "file://" + os.path.abspath(os.path.join(HERE, "..", "index.html"))
OUT = fixtures.OUT
NOW = "2026-09-28T09:00:00"
# izinli tek ağ istekleri (kurlar): önce jsDelivr, olmazsa yedek adres; ağ kilidi yalnızca bu iki tam dosya adresine açık
RATE_JSD = "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/usd.json"
RATE_PAGES = "https://latest.currency-api.pages.dev/v1/currencies/usd.json"
RATE_URLS = [RATE_JSD, RATE_PAGES]
TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def f(name):
    return os.path.join(OUT, name)


class App:
    """Sayfayı açar; kayıt açmadan dosya yüklenebilir."""

    def __init__(self, browser, width=1000, password=None, url=PAGE, init=None, touch=False):
        ctx = browser.new_context(viewport={"width": width, "height": 1300}, accept_downloads=True, has_touch=touch)
        # Testler ağa çıkmaz: kur servisi varsayılan olarak "internet yok" gibi davranır; kur testleri kendi sahte yanıtını verir
        for u in RATE_URLS:
            ctx.route(u, lambda r: r.abort())
        if init:
            ctx.add_init_script(init)
        self._setup(ctx.new_page(), password, url)

    def _setup(self, pg, password, url):
        self.pg, self.url = pg, url
        self.errors = []
        self.prompts = []
        self.pg.on("pageerror", lambda e: self.errors.append(str(e)))
        if password is not None:
            def dlg(d):
                self.prompts.append(d.message); d.accept(password)
            self.pg.on("dialog", dlg)
        self.pg.clock.set_fixed_time(NOW)
        self.pg.goto(url)
        self.ready()

    def ready(self):
        """Kütüphaneler açıldı ve (varsa) hatırlanan kayıt okundu."""
        self.pg.wait_for_function("window.libsReady && typeof pdfToRows==='function'")
        self.pg.evaluate("window.libsReady")
        self.pg.evaluate("window.bootReady")

    def reload(self):
        self.pg.reload(); self.ready()

    def second_tab(self):
        """Aynı tarayıcıda ikinci sekme."""
        t = App.__new__(App); t._setup(self.pg.context.new_page(), None, self.url); return t

    def answer(self, yes):
        """Sonraki onay pencerelerine evet/hayır; metinler self.prompts'ta."""
        self.prompts.clear()
        if not hasattr(self, "_ans"):
            def dlg(d):
                self.prompts.append(d.message); d.accept() if self._ans else d.dismiss()
            self.pg.on("dialog", dlg)
        self._ans = yes

    def ev(self, js, arg=None):
        return self.pg.evaluate(js, arg) if arg is not None else self.pg.evaluate(js)

    def screen(self, tab):
        """Menüden bir ekrana geçer (Özet=spend, İşlemler=tx, Aylar=trend, Birikim=budget, Daha fazla=more)."""
        if self.ev("document.body.dataset.tab") != tab:
            self.pg.click(f"#tabs [data-tab={tab}]"); self.pg.wait_for_timeout(100)

    def open_fold(self, fid):
        """Bölümün bulunduğu ekrana geçer ve bölüm kapalıysa açar."""
        self.screen(self.ev(f"$('{fid}').dataset.screen.split(' ')[0]"))
        if not self.ev(f"$('{fid}').open"):
            self.pg.click(f"#{fid} > summary"); self.pg.wait_for_timeout(100)

    def pick_cat(self, sel, cat):
        """Satırdaki kategori düğmesine basar ve alttan açılan pencereden kategoriyi seçer."""
        (self.pg.locator(sel) if isinstance(sel, str) else sel).click(); self.pg.wait_for_timeout(100)
        self.pg.click(f"#sheet .pk[data-cat='{cat}']"); self.pg.wait_for_timeout(150)

    def include(self, cat, on):
        """Kategorinin satırını açar, "Toplama dahil" kutusunu değiştirir, açtıysa geri kapatır."""
        row = f"#cats .row[data-cat='{cat}']"; closed = self.pg.get_attribute(row, "aria-expanded") == "false"
        if closed: self.pg.click(row)
        self.pg.set_checked(f"#cats input[data-inc='{cat}']", on)
        if closed: self.pg.click(row)

    def finger(self, sel, xs, dy=0, lift=True):
        """Gerçek parmak (CDP, yalnızca Chromium): öğenin genişliğine oranla xs noktalarından geçer; dy: her adımda aşağı kayma."""
        r = self.pg.locator(sel).bounding_box(); c = self.pg.context.new_cdp_session(self.pg)
        def yolla(tip, i): c.send("Input.dispatchTouchEvent", {"type": tip, "touchPoints": [] if tip == "touchEnd" else [{"x": r["x"] + r["width"] * xs[i], "y": r["y"] + r["height"] / 2 + dy * i}]})
        yolla("touchStart", 0)
        for i in range(1, len(xs)): yolla("touchMove", i); self.pg.wait_for_timeout(30)
        if lift: yolla("touchEnd", 0)
        self.pg.wait_for_timeout(80)
        return lambda: (yolla("touchEnd", 0), self.pg.wait_for_timeout(80))

    def text(self, sel):
        return self.pg.inner_text(sel)

    def load(self, name):
        """Tek dosya: önizlemeye kadar."""
        self.pg.set_input_files("#file", f(name))
        self.pg.wait_for_function("!document.getElementById('setup').classList.contains('hide') || /okunamadı|bulunamadı/.test(document.getElementById('msg').textContent)", timeout=20000)

    def import_(self, name):
        self.load(name)
        self.pg.click("#run")
        self.pg.wait_for_timeout(150)

    def upload_many(self, names):
        self.pg.set_input_files("#file", [f(n) for n in names])
        self.pg.wait_for_function("/dosya işlendi/.test(document.getElementById('msg').textContent)", timeout=60000)

    def period(self, value):
        self.pg.select_option("#period", value)
        self.pg.wait_for_timeout(100)

    def total(self):
        return self.text("#total")

    def close(self):
        assert not self.errors, f"Sayfa hataları: {self.errors}"
        self.pg.context.close()


def eq(a, b, what=""):
    assert a == b, f"{what}: beklenen {b!r}, bulunan {a!r}"


# ---------------------------------------------------------------- PDF okuma
@test
def pdf_buyuk_143_islem(b, info):
    a = App(b); a.load("buyuk.pdf")
    rows = a.ev("raw.slice(1)")
    eq(len(rows), info["big"]["count"], "işlem sayısı")
    a.ev("$('sign').value='pos'"); a.pg.click("#run"); a.pg.wait_for_timeout(100)
    spend = a.ev("history.filter(t=>!t.kind&&!t.est).reduce((s,t)=>s+t.amt,0)")
    assert abs(spend - info["big"]["spend"]) < 0.01, (spend, info["big"]["spend"])
    a.close()


@test
def pdf_taksit_bicimleri_ve_dikey_yazi(b, info):
    a = App(b); a.load("taksit.pdf")
    rows = a.ev("raw.slice(1)")
    eq(len(rows), 10, "işlem sayısı")
    got = {r[1]: (r[2], r[6]) for r in rows}
    eq(got["TEKNOSA ANKARA TR"], ("1.654,98", "2/3"), "aynı satır taksit")
    eq(got["MEDIAMARKT ANKARA TR"], ("1.500,00", "3/6"), "alt satır taksit")
    eq(got["KOTON ANKARA TR"], ("800,00", "1/3"), "tutar üstte, bilgi altta")
    eq(got["IKEA ANKARA TR"], ("500,00", "4/12"), "tarihsiz taksit satırı")
    eq(got["BOYNER"], ("600,00", "2/2"), "sadece toplam")
    for d in got:
        assert not d.endswith((" B", " A", " L")), f"dikey yazıdan harf sızmış: {d!r}"
    eq(a.ev("pdfMissed.length"), 0, "okunamayan satır")
    a.close()


@test
def pdf_arti_odemeler_harcama_sayilmaz(b, info):
    a = App(b); a.import_("arti.pdf")
    msg = a.text("#msg")
    assert "4 yeni harcama" in msg and "2 ödemeniz" in msg and "1 iade" in msg, msg
    kinds = a.ev("history.filter(t=>!t.est).map(t=>[t.desc,t.kind||''])")
    assert ["HESAPTAN ÖDEME", "payment"] in kinds and ["ZARA İADE", "refund"] in kinds, kinds
    a.close()


# ---------------------------------------------------------------- Kesim tarihi
@test
def kesim_tarihi_alti_duzen(b, info):
    a = App(b)
    a.import_("kes_A_ayni_satir.pdf")  # F'nin önceki ekstreden kesim gününü öğrenmesi için
    for k in ["A_ayni_satir", "B_tablo", "C_alt_satir", "D_harf_aralikli", "E_donem", "F_etiket_yok"]:
        a.load(f"kes_{k}.pdf")
        eq(a.ev("$('stmtDate').value"), "2026-08-26", f"kesim tarihi ({k})")
    assert "bulunamadı" in a.text("#stmtSrc"), "F düzeninde tahmin uyarısı gösterilmeli"
    a.close()


# ---------------------------------------------------------------- Dönemler ve taksitler
@test
def ekstre_donemi_gec_islenen_harcama(b, info):
    a = App(b)
    a.import_("k_agustos.pdf"); a.import_("k_temmuz.pdf")
    a.period("2026-08"); eq(a.total(), "₺1.150", "Ağustos ekstresi")
    a.period("2026-07"); eq(a.total(), "₺1.600", "Temmuz ekstresi")
    a.close()


def _series(b, order, expect):
    a = App(b)
    for mo in order:
        a.import_(f"ekstre{mo}.pdf")
    for m, v in expect.items():
        a.period(m); eq(a.total(), v, f"{m} (sıra {order})")
    return a


@test
def taksit_serisi_sirali(b, info):
    exp = {"2026-04": "₺1.500", "2026-05": "₺1.500", "2026-06": "₺1.800", "2026-07": "₺1.800", "2026-08": "₺1.800", "2026-09": "₺1.500"}
    a = _series(b, [4, 5, 6, 7, 8, 9], exp)
    a.period(""); assert a.total() == "₺9.900", a.total()
    a.close()


@test
def taksit_serisi_karisik_sira(b, info):
    exp = {"2026-04": "₺1.500", "2026-05": "₺1.500", "2026-06": "₺1.800", "2026-07": "₺1.800", "2026-08": "₺1.800", "2026-09": "₺1.500"}
    _series(b, [9, 4, 7, 5, 8, 6], exp).close()


@test
def taksit_sadece_son_ekstre_gecmisi_hesaplar(b, info):
    a = _series(b, [9], {"2026-04": "₺1.000", "2026-08": "₺1.000", "2026-09": "₺1.500"})
    eq(a.ev("history.filter(t=>t.est==='past').length"), 5, "hesaplanan geçmiş taksit")
    a.close()


@test
def ayni_ekstre_iki_kez_yuklenince_tekrar_etmez(b, info):
    a = App(b); a.import_("ekstre6.pdf"); n = a.ev("history.length")
    a.import_("ekstre6.pdf")
    eq(a.ev("history.length"), n, "kayıt sayısı")
    assert "zaten kayıtlıydı" in a.text("#msg")
    a.close()


# ---------------------------------------------------------------- Ekstre kontrolü
def _recon(a, stmt_month="2026-08"):
    a.period(stmt_month)
    a.ev("document.querySelectorAll('#recon details').forEach(d=>d.open=true)")  # varsayılan kapalı; sonuç başlıkta da yazar
    return a.ev("$('recon').textContent")


@test
def ekstre_kontrolu_tutuyor(b, info):
    for name in ["r_tutuyor.pdf", "r_oncekiyok.pdf"]:
        a = App(b); a.import_(name)
        assert "Tutuyor" in _recon(a), (name, _recon(a))
        a.close()


@test
def ekstre_kontrolu_fark_ve_ekle(b, info):
    a = App(b); a.import_("r_fark.pdf")
    r = _recon(a)
    assert "Fark: ₺150,00" in r, r
    a.pg.click("#recon button[data-mi]"); a.pg.wait_for_timeout(150)
    assert "Tutuyor" in a.ev("$('recon').textContent")
    a.close()


@test
def gercek_duzen_puan_ve_taksit_tutarlari(b, info):
    a = App(b); a.load("gercek_duzen.pdf")
    got = {r[1]: r[2] for r in a.ev("raw.slice(1)")}
    eq(got["PASTANE ORNEK ESKİŞEHİR TR"], "500,00", "puan sütunu tutar sanılmamalı")
    eq(got["SIGORTA ORNEK ISTANBUL TR"], "1.624,27", "çok tutarlı taksit satırı")
    eq(got["SEYAHAT ORNEK ISTANBUL TR"], "20.902,46", "çok tutarlı taksit satırı")
    a.pg.click("#run"); a.pg.wait_for_timeout(100)
    assert "Tutuyor" in _recon(a), _recon(a)
    a.close()


@test
def puan_detayi_bolumu_yok_sayilir(b, info):
    for name in ["wp_ayri.pdf", "wp_yapisik.pdf"]:
        a = App(b); a.import_(name)
        assert "Tutuyor" in _recon(a), (name, _recon(a))
        eq(a.ev("history.filter(t=>t.kind==='payment').length"), 0, f"ödeme sayısı ({name})")
        a.close()


@test
def eski_surum_kayitlari_tekrar_yuklemede_onarilir(b, info):
    old = [{"id": "2026-08-01|KAFE ORNEK ESKISEHIR TR|910#1", "date": "2026-08-01", "desc": "KAFE ORNEK ESKISEHIR TR", "amt": 910},
           {"id": "T|SIGORTA ORNEK ISTANBUL TR|10|16242.7|6", "date": "2026-03-04", "desc": "SIGORTA ORNEK ISTANBUL TR", "amt": 1624.27,
            "inst": {"n": 6, "m": 10, "total": 16242.7}, "note": "Taksit 6/10 (toplam 16.242,70 TL)"},
           {"id": "P|2026-08-26|X|37.75#1", "date": "2026-08-26", "stmt": "2026-08-26", "kind": "payment", "amt": 37.75,
            "desc": "WORLDPUAN DETAYI Bu Ay Kazanılan/Kullanılan DÖNEM İÇİ ALIŞVERİŞLERDEN KAZANILAN WORLDPUAN 3.775"}]
    a = App(b); a.ev("h=>{applyData({history:h});render()}", old)
    eq(a.ev("history.filter(t=>/WORLDPUAN DETAYI/.test(t.desc)).length"), 0, "yanlış puan kaydı silinmeli")
    a.import_("wp_ayri.pdf")
    eq(a.ev("history.filter(t=>!t.est&&!t.stmt).length"), 0, "ekstresiz kayıt kalmamalı")
    assert "Tutuyor" in _recon(a)
    a.close()


# ---------------------------------------------------------------- Çoklu yükleme
@test
def coklu_yukleme_sifreli_ve_bozuk(b, info):
    a = App(b, password="123456")
    a.upload_many(["ekstre4.pdf", "ekstre5.pdf", "ekstre6.pdf", "sifreli7.pdf", "sifreli8.pdf", "ekstre9.pdf", "wp_ayri.pdf", "bozuk.pdf"])
    msg = a.text("#msg")
    assert msg.startswith("7/8 dosya işlendi"), msg
    assert "bozuk.pdf" in msg and "okunamadı" in msg, msg
    eq(len(a.prompts), 1, "şifre bir kez sorulmalı")
    a.close()


# ---------------------------------------------------------------- Kategoriler
@test
def kategori_eslestirme(b, info):
    a = App(b); a.ev("parseRules()")
    cases = {"PATİ VETERİNER KLİNİĞİ ANKARA TR": "Veteriner ve evcil hayvan", "HAYVAN HASTANESI ANKARA": "Veteriner ve evcil hayvan",
             "PETSHOP DÜNYASI ANKARA": "Veteriner ve evcil hayvan", "ORNEK LOJISTIK PETROL KONYA TR": "Akaryakıt", "PETROL OFISI ANKARA": "Akaryakıt",
             "DİŞ HEKİMİ AHMET": "Sağlık", "ACIBADEM KLINIK": "Sağlık", "EGE PIDE SALONU ANKARA TR": "Kafe ve restoran",
             "BİM BIM-O001 ORNEK ANKARA TR": "Market", "OPET ANKARA": "Akaryakıt", "MEDIAMARKT ANKARA TR": "Elektronik",
             # kısa anahtarlar (PET, DIS) sadece ayrı kelime olarak eşleşmeli
             "PETEK APARTMAN YONETIMI": "Diğer", "YURT DISI SEYAHAT ACENTESI": "Diğer"}
    for d, c in cases.items():
        eq(a.ev("d=>categorize(d)", d), c, d)
    a.close()


@test
def kayitli_kurallara_yeni_anahtarlar_eklenir(b, info):
    a = App(b)
    a.ev("r=>{applyData({history:[],rules:r});parseRules()}", "Kafe ve restoran: STARBUCKS, CAFE\nSağlık: ECZANE, HASTANE, KLINIK\nAkaryakıt: SHELL")
    eq(a.ev("d=>categorize(d)", "EGE PIDE SALONU"), "Kafe ve restoran", "yeni anahtar")
    eq(a.ev("d=>categorize(d)", "HAYVAN HASTANESI"), "Veteriner ve evcil hayvan", "yeni kategori")
    eq(a.ev("$('rules').value.split('\\n')[0].split('CAFE').length-1"), 1, "anahtar tekrarlanmamalı")
    a.close()


def _write_json(name, obj):
    p = f(name)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False)
    return p


@test
def kategori_paylas_disa_aktar(b, info):
    a = App(b); a.import_("arti.pdf")
    a.ev("()=>{$('rules').value+='\\nHobi: ORNEKHOBI';overrides['ORNEK BUTIK']='Giyim';render()}")
    a.open_fold("rulesFold")
    with a.pg.expect_download() as dl:
        a.pg.click("#shareCats")
    d = dl.value
    eq(d.suggested_filename, "harcama-kategorileri.json", "dosya adı")
    data = json.loads(open(d.path(), encoding="utf-8").read())
    eq(data.get("type"), "kategoriler", "tür")
    assert "Hobi: ORNEKHOBI" in data["rules"], "kurallar paylaşılmalı"
    eq(data["overrides"].get("ORNEK BUTIK"), "Giyim", "yer seçimi paylaşılmalı")
    for k in ("history", "statements", "lastMap"):
        assert k not in data, f"paylaşım dosyasında {k} olmamalı"
    a.close()


SHARE_A = {
    "type": "kategoriler", "version": 1,
    "rules": "Market: MIGROS, KOSE BAKKALI ORNEK, migros, ORNEKMARKET\nHobi: ORNEKHOBI, MAKETCI",
    "overrides": {"ORNEK BUTIK": "Giyim", "ÖRNEK KAFE": "Market", "YENI DUKKAN": "Hobi"},
}


def _preview(a, path):
    a.pg.set_input_files("#importCats", path)
    a.pg.wait_for_function("!document.getElementById('sharePreview').classList.contains('hide') || /okunamadı|güncel/.test(document.getElementById('shareMsg').textContent)")


@test
def kategori_paylas_ice_aktar_onizleme_ve_secim(b, info):
    share = _write_json("paylas_a.json", SHARE_A)
    a = App(b); a.import_("arti.pdf")
    n = a.ev("history.length")
    a.ev("()=>{overrides['ORNEK KAFE']='Kafe ve restoran';render()}")
    rules0 = a.ev("$('rules').value")
    _preview(a, share)
    # onaydan önce hiçbir şey değişmez
    eq(a.ev("$('rules').value"), rules0, "önizlemede kurallar değişmemeli")
    eq(a.ev("overrides['ORNEK BUTIK']||null"), None, "önizlemede yer seçimi eklenmemeli")
    pv = a.text("#sharePreview")
    for s in ("KOSE BAKKALI ORNEK", "ORNEKMARKET", "Hobi", "MAKETCI", "ORNEK BUTIK", "YENI DUKKAN", "Kafe ve restoran", "Uygula", "Vazgeç"):
        assert s in pv, f"önizlemede '{s}' yok: {pv}"
    eq(a.ev("[...document.querySelectorAll('#sharePreview input[data-imp=keys]')].length"), 2, "tekrarlanan MIGROS listelenmemeli")
    eq(a.ev("document.querySelector('#sharePreview input[data-imp=conflicts]').checked"), False, "çakışma varsayılan olarak işaretsiz")
    eq(a.ev("[...document.querySelectorAll('#sharePreview input[data-imp]:not([data-imp=conflicts])')].every(c=>c.checked)"), True, "yeniler varsayılan işaretli")
    # ORNEKMARKET'i ve YENI DUKKAN'ı reddet, çakışmada karşı tarafı seç
    a.ev("()=>{const L=[...document.querySelectorAll('#sharePreview label')];"
         "L.find(l=>l.textContent.includes('ORNEKMARKET')).querySelector('input').checked=false;"
         "L.find(l=>l.textContent.includes('YENI DUKKAN')).querySelector('input').checked=false;"
         "document.querySelector('#sharePreview input[data-imp=conflicts]').checked=true}")
    a.pg.click("#impApply"); a.pg.wait_for_timeout(150)
    rules = a.ev("$('rules').value")
    market = [l for l in rules.split("\n") if l.startswith("Market:")][0]
    assert "KOSE BAKKALI ORNEK" in market, "onaylanan anahtar eklenmeli"
    assert "ORNEKMARKET" not in rules, "reddedilen anahtar eklenmemeli"
    eq(sum(l.startswith("Hobi:") for l in rules.split("\n")), 1, "yeni kategori bir kez eklenmeli")
    eq(a.ev("d=>categorize(d)", "MAKETCI DUNYASI"), "Hobi", "yeni kural uygulanmalı")
    eq(a.ev("overrides['ORNEK BUTIK']"), "Giyim", "onaylanan yer seçimi eklenmeli")
    eq(a.ev("overrides['YENI DUKKAN']||null"), None, "reddedilen yer seçimi eklenmemeli")
    eq(a.ev("overrides['ORNEK KAFE']"), "Market", "seçilen çakışmada karşı tarafınki alınmalı")
    eq(a.ev("history.length"), n, "işlemler değişmemeli")
    assert a.ev("document.getElementById('sharePreview').classList.contains('hide')"), "önizleme kapanmalı"
    msg = a.text("#shareMsg")
    for s in ("1 yeni anahtar kelime", "1 yeni kategori", "1 yer seçimi", "1 yer için karşı tarafın seçimi"):
        assert s in msg, f"mesajda '{s}' yok: {msg}"
    # tekrar: yalnızca reddedilenler listelenir
    _preview(a, share)
    eq(a.ev("[...document.querySelectorAll('#sharePreview input[data-imp]')].map(c=>c.dataset.imp).sort()"), ["keys", "picks"], "yalnızca reddedilenler kalmalı")
    a.close()


@test
def kategori_ice_aktar_vazgec_ve_guncel(b, info):
    share = _write_json("paylas_a.json", SHARE_A)
    a = App(b); a.import_("arti.pdf")
    rules0 = a.ev("$('rules').value"); ov0 = a.ev("JSON.stringify(overrides)")
    _preview(a, share)
    a.pg.click("#impCancel"); a.pg.wait_for_timeout(100)
    eq(a.ev("$('rules').value"), rules0, "vazgeçince kurallar aynı")
    eq(a.ev("JSON.stringify(overrides)"), ov0, "vazgeçince yer seçimleri aynı")
    assert "iptal" in a.text("#shareMsg"), a.text("#shareMsg")
    # hepsini onayla, sonra aynı dosya: önizleme açılmaz
    _preview(a, share); a.pg.click("#impApply"); a.pg.wait_for_timeout(100)
    _preview(a, share)
    assert a.ev("document.getElementById('sharePreview').classList.contains('hide')"), "değişiklik yoksa önizleme açılmamalı"
    assert "zaten güncel" in a.text("#shareMsg"), a.text("#shareMsg")
    a.close()


@test
def kategori_ice_aktar_tam_kayit_ve_bozuk_dosya(b, info):
    full = _write_json("paylas_tam.json", {
        "version": 1, "history": [{"id": "x1", "date": "2026-01-01", "desc": "BASKASININ ISLEMI", "amount": 999}],
        "statements": {}, "rules": "Hobi: ORNEKHOBI", "overrides": {"ORNEK BUTIK": "Giyim"},
    })
    bad = f("paylas_bozuk.json")
    with open(bad, "w") as fh:
        fh.write("{bozuk")
    a = App(b); a.import_("arti.pdf")
    n = a.ev("history.length")
    _preview(a, full); a.pg.click("#impApply"); a.pg.wait_for_timeout(150)
    eq(a.ev("history.length"), n, "başkasının işlemleri alınmamalı")
    eq(a.ev("d=>categorize(d)", "ORNEKHOBI MAGAZA"), "Hobi", "kurallar alınmalı")
    eq(a.ev("overrides['ORNEK BUTIK']"), "Giyim", "yer seçimi alınmalı")
    before = a.ev("$('rules').value")
    _preview(a, bad)
    assert "okunamadı" in a.text("#shareMsg"), a.text("#shareMsg")
    eq(a.ev("$('rules').value"), before, "bozuk dosya kuralları değiştirmemeli")
    a.close()


# ---------------------------------------------------------------- Görünümler
@test
def kategori_cikarma_ve_tarih_araligi(b, info):
    a = App(b); a.import_("wp_ayri.pdf"); a.period("2026-08")
    eq(a.total(), "₺28.339", "Ağustos toplam")
    a.include("Taksitler", False); a.pg.wait_for_timeout(100)
    eq(a.total(), "₺5.813", "taksitler çıkınca")
    snap = a.ev("snapshot()"); a.ev("s=>{applyData(JSON.parse(s));render()}", snap)
    eq(a.ev("[...excluded]"), ["Taksitler"], "çıkarma kaydediliyor")
    a.pg.click("#inclAll"); a.pg.wait_for_timeout(100)
    a.period("range"); a.pg.fill("#rFrom", "2026-08-01"); a.pg.fill("#rTo", "2026-08-03"); a.pg.dispatch_event("#rTo", "change"); a.pg.wait_for_timeout(100)
    eq(a.total(), "₺2.680", "1-3 Ağustos")
    assert "10 işlem" in a.text("#range"), a.text("#range")
    a.close()


@test
def pasta_grafik(b, info):
    a = App(b); a.import_("wp_ayri.pdf"); a.period("2026-08")
    a.pg.click("#chartToggle"); a.pg.click("#vPie"); a.include("Taksitler", False); a.pg.wait_for_timeout(150)
    labels = a.ev("[...document.querySelectorAll('#donut path')].map(p=>p.getAttribute('aria-label').split(':')[0])")
    assert "Taksitler" not in labels and "Akaryakıt" in labels, labels
    bb = a.pg.locator("#donut svg").bounding_box(); s = bb["width"] / 240
    a.pg.mouse.click(bb["x"] + 150 * s, bb["y"] + 35 * s); a.pg.wait_for_timeout(150)  # ilk dilimin halkası
    eq(a.ev("[...document.querySelectorAll('#cats .row[aria-expanded=true]')].map(x=>x.dataset.cat)"), [labels[0]], "dilime tıklayınca açılan")
    a.close()


# ---------------------------------------------------------------- Harcama analizi
def _pide_history():
    H, i = [], 0
    data = {"2026-04": [("EGE PIDE SALONU ANKARA TR", 420, "2026-04-15")],
            "2026-05": [("EGE PIDE SALONU ANKARA TR", 380, "2026-05-03"), ("EGE PIDE CANKAYA ANKARA TR", 510, "2026-05-20")],
            "2026-06": [], "2026-07": [("EGE PIDE SALONU ANKARA TR", 450, "2026-07-12")],
            "2026-08": [("EGE PIDE SALONU ANKARA TR", 600, "2026-08-02"), ("EGE PIDE SALONU ANKARA TR", 720, "2026-08-09"), ("EGE PIDE CANKAYA ANKARA TR", 540, "2026-08-20")]}
    for m, rows in data.items():
        st = m + "-26"; H.append({"id": f"x{i}", "date": m + "-10", "stmt": st, "desc": "MİGROS ANKARA TR", "amt": 2000}); i += 1
        for d, amt, dt in rows:
            H.append({"id": f"x{i}", "date": dt, "stmt": st, "desc": d, "amt": amt}); i += 1
    return H


@test
def harcama_analizi_kapsamlar(b, info):
    a = App(b); a.ev("h=>{applyData({history:h});render()}", _pide_history())
    a.pg.fill("#q", "ege pide"); a.pg.wait_for_timeout(300)
    q = a.text("#qOut"); assert "₺3.620" in q and "%323 fazla" in q, q
    a.period("2026-08"); q = a.text("#qOut"); assert "₺1.860" in q and "3 kez" in q and "Diğer ayların ortalaması" in q, q
    a.period("range"); a.pg.fill("#rFrom", "2026-05-01"); a.pg.fill("#rTo", "2026-07-31"); a.pg.dispatch_event("#rTo", "change"); a.pg.wait_for_timeout(150)
    assert "₺1.340" in a.text("#qOut"), a.text("#qOut")
    a.pg.fill("#rFrom", "2026-06-01"); a.pg.fill("#rTo", "2026-06-30"); a.pg.dispatch_event("#rTo", "change"); a.pg.wait_for_timeout(150)
    assert "bulunamadı" in a.text("#qOut")
    a.close()


@test
def harcama_analizi_listelerden_acilir(b, info):
    a = App(b); a.ev("h=>{applyData({history:h});render()}", _pide_history()); a.period("2026-08")
    a.pg.click("#chartToggle")
    for view in ["#vBar", "#vPie"]:
        a.pg.click(view); a.pg.fill("#q", ""); a.pg.dispatch_event("#q", "input")
        row = a.pg.locator("#cats button.row").filter(has_text="Kafe").first
        if row.get_attribute("aria-expanded") != "true": row.click(); a.pg.wait_for_timeout(100)
        a.pg.locator("#cats .catlist button[data-an]").filter(has_text="CANKAYA").first.click(); a.pg.wait_for_timeout(150)
        eq(a.ev("$('q').value"), "ege pide", f"kategori listesinden ({view})")
    a.open_fold("allFold"); a.open_fold("topFold")
    for sel in ["#top", "#alltx"]:
        a.open_fold("topFold" if sel == "#top" else "allFold")
        a.ev("$('q').value=''"); a.pg.dispatch_event("#q", "input")
        a.pg.locator(sel + " button[data-an]").first.click(); a.pg.wait_for_timeout(150)
        assert a.ev("$('q').value"), f"{sel} listesinden analiz açılmadı"
    a.close()


@test
def veri_yuklenince_sade_ust_kisim_ve_ozet_kartlari(b, info):
    a = App(b)
    assert a.pg.is_visible("#drop") and not a.pg.is_visible("#toolbar"), "boşken ekstre alanı görünmeli"
    a.import_("wp_ayri.pdf")
    for sel in ["#startBox button", "#drop", ".intro"]:
        assert not a.pg.is_visible(sel), f"veri varken {sel} gizlenmeli"
    assert not a.pg.is_visible("#toolbar") and a.pg.is_visible("#tabs"), "Özet'te yer kaplayan araç çubuğu yok"
    a.screen("more"); assert a.pg.is_visible("#toolbar"); a.screen("spend")
    a.screen("more"); assert a.pg.is_visible("#hist"), "kayıt bölümü Daha fazla ekranında"
    assert not a.pg.is_visible("#cats"), "başka ekrandayken kategori listesi gizli"
    a.screen("spend")
    a.period("2026-08")
    k = a.text("#kpis"); assert "Tutuyor" in k and "En büyük kategori" in k, k
    a.pg.click("#kpiRecon"); a.pg.wait_for_timeout(100)
    assert a.ev("document.querySelector('#recon details').open"), "kart ekstre kontrolünü açmalı"
    a.period("")
    assert "Gelecek taksitler" in a.text("#kpis"), a.text("#kpis")
    # Sayfaya bırakılan dosya da yüklenir
    data = list(open(f("arti.pdf"), "rb").read())
    a.ev("""d=>{const dt=new DataTransfer();dt.items.add(new File([new Uint8Array(d)],"arti.pdf",{type:"application/pdf"}));
      document.body.dispatchEvent(new DragEvent("drop",{dataTransfer:dt,bubbles:true,cancelable:true}))}""", data)
    a.pg.wait_for_function("!document.getElementById('setup').classList.contains('hide')", timeout=20000)
    assert not a.ev("document.body.classList.contains('dragging')")
    a.close()


@test
def islem_silmeden_once_onay_sorulur(b, info):
    a = App(b); a.import_("arti.pdf")
    real = "history.filter(t=>!t.est).length"
    n = a.ev(real)
    answers, msgs = [False, True], []
    def dlg(d):
        msgs.append(d.message); d.accept() if answers.pop(0) else d.dismiss()
    a.pg.on("dialog", dlg)
    a.open_fold("allFold")
    desc = a.pg.locator("#alltx tbody tr").first.locator("button[data-an]").inner_text()
    a.pg.locator("#alltx button.x").first.click(); a.pg.wait_for_timeout(100)
    eq(a.ev(real), n, "vazgeçince silinmemeli")
    assert "silinsin mi" in msgs[0] and desc in msgs[0], msgs
    a.pg.locator("#alltx button.x").first.click(); a.pg.wait_for_timeout(100)
    eq(a.ev(real), n - 1, "onaylayınca silinmeli")
    a.close()


@test
def katlanir_bolumler(b, info):
    a = App(b); a.import_("arti.pdf")
    for fid in ("allFold", "unkFold", "monthsFold", "rulesFold", "topFold"):
        eq(a.ev(f"$('{fid}').open"), False, f"{fid} başta kapalı")
    assert a.ev("$('top').tBodies[0].rows.length") > 0 and a.text("#topCount").endswith("yer)"), a.text("#topCount")
    assert not a.pg.is_visible("#alltx"), "kapalıyken tablo görünmemeli"
    n = a.ev("$('alltx').tBodies[0].rows.length")
    assert n > 0
    eq(a.text("#allCount"), f"({n} işlem)", "başlıktaki sayı")
    unk = a.ev("[...document.querySelectorAll('#unk select')].length")
    eq(a.text("#unkCount"), f"({unk})" if unk else "", "kategorisizler sayısı")
    months = a.ev("$('months').querySelectorAll('.mrow').length")
    assert months > 0
    eq(a.text("#monthsCount"), f"({months} dönem)", "dönem sayısı")
    cats = a.ev("new Set($('rules').value.split('\\n').filter(l=>l.indexOf(':')>0).map(l=>l.slice(0,l.indexOf(':')).trim())).size")
    eq(a.text("#rulesCount"), f"({cats} kategori)", "kategori sayısı")
    a.open_fold("allFold")
    assert a.pg.is_visible("#alltx"), "açınca tablo görünmeli"
    a.pick_cat("#alltx .catbtn >> nth=0", "Market")
    eq(a.ev("$('allFold').open"), True, "yeniden çizimde açık kalmalı")
    a.pg.click("#allFold > summary"); a.pg.wait_for_timeout(100)
    eq(a.ev("$('allFold').open"), False, "tekrar tıklayınca kapanmalı")
    _preview(a, _write_json("paylas_a.json", SHARE_A))
    eq(a.ev("$('rulesFold').open"), True, "içe aktarma önizlemesi kural bölümünü açmalı")
    assert a.pg.is_visible("#impApply")
    a.close()


# ---------------------------------------------------------------- Telefon
@test
def yedek_indir_baska_cihazda_geri_yukle(b, info):
    a = App(b, width=390); a.import_("arti.pdf"); a.period(""); total = a.total()
    a.screen("more")
    with a.pg.expect_download() as d:
        a.pg.click("#memBackup")
    path = os.path.join(OUT, "indirilen.json"); d.value.save_as(path)
    eq(d.value.suggested_filename, "harcama-verisi.json", "dosya adı")
    json.load(open(path, encoding="utf-8"))
    a.pg.wait_for_function("!mem.pending"); assert "Son yedek" in a.text("#recCard"), a.text("#recCard")
    a.close()
    a = App(b, width=390); eq(a.ev("history.length"), 0, "başka cihaz boş")
    with a.pg.expect_file_chooser() as c:
        a.pg.click("#startRestore")
    c.value.set_files(path); a.pg.wait_for_function("history.length&&!mem.pending")
    eq(a.total(), total, "geri yüklenen toplam"); a.reload(); eq(a.total(), total, "yenileyince de hazır")
    a.close()


@test
def yalniz_acmak_bir_sey_yazmaz(b, info):
    a = App(b); a.reload()
    eq(a.ev("indexedDB.databases()"), [], "yalnızca açmak hiçbir şey yazmaz")
    a.import_("arti.pdf"); a.pg.wait_for_function("!mem.pending")
    eq(a.ev("localStorage.length+sessionStorage.length"), 0, "localStorage/sessionStorage hep boş")
    eq([list(v) for v in a.ev(DEPO).values()], [["record"]], "yalnızca kaydın kendisi")
    a.close()


@test
def arayuz_kutuphanesi_gomulu_ve_ag_yok(b, info):
    ctx = b.new_context(viewport={"width": 1000, "height": 1300})
    pg = ctx.new_page()
    urls = []
    pg.on("request", lambda r: urls.append(r.url))
    pg.goto(PAGE); pg.wait_for_function("window.libsReady"); pg.evaluate("window.libsReady")
    bad = [u for u in urls if not u.startswith(("file:", "data:", "blob:", "about:"))]
    assert not bad, f"ağ isteği yapıldı: {bad}"
    eq(pg.evaluate("typeof preact.render+typeof hx"), "functionfunction", "Preact ve htm yüklenmeli")
    out = pg.evaluate("()=>{const d=document.createElement('div');preact.render(hx`<b class=x>${1+1} ok</b>`,d);return d.innerHTML}")
    eq(out, '<b class="x">2 ok</b>', "htm şablonu çizilmeli")
    ctx.close()


@test
def kategori_listesi_yerinde_guncellenir(b, info):
    a = App(b); a.import_("arti.pdf")
    a.ev("document.querySelector('#cats button.row').dataset.isaret='1'")
    rows = a.pg.locator("#cats button.row")
    rows.nth(1).click(); a.pg.wait_for_timeout(100)
    eq(rows.nth(1).get_attribute("aria-expanded"), "true", "satır açılmalı")
    assert a.pg.is_visible("#cats .catlist"), "işlem listesi görünmeli"
    eq(a.ev("document.querySelector('#cats button.row').dataset.isaret"), "1", "DOM yeniden yaratılmamalı, yerinde güncellenmeli")
    calls = a.ev("()=>{window._n=0;const o=openAnalysis;openAnalysis=d=>{window._n++;return o(d)};return 0}")
    a.pg.locator("#cats .catlist button[data-an]").first.click(); a.pg.wait_for_timeout(100)
    eq(a.ev("window._n"), 1, "analiz tek kez açılmalı (çift dinleyici yok)")
    rows.nth(1).click(); a.pg.wait_for_timeout(100)
    assert not a.pg.is_visible("#cats .catlist"), "tekrar tıklayınca kapanmalı"
    a.close()


@test
def ekstre_kontrolu_kapali_kalir(b, info):
    a = App(b); a.import_("wp_ayri.pdf"); a.period("2026-08")
    assert a.ev("!!$('recon').querySelector('details')"), "ekstre kontrolü görünmeli"
    eq(a.ev("$('recon').querySelector('details').open"), False, "ekstre kontrolü başta kapalı")
    assert "Tutuyor" in a.text("#recon summary"), "sonuç başlıkta görünmeli"
    a.ev("$('recon').querySelector('details').open=true")
    a.ev("$('recon').querySelector('details').open=false"); a.ev("render()")
    eq(a.ev("$('recon').querySelector('details').open"), False, "kullanıcının kapattığı kutu yeniden çizimde açılmamalı")
    a.pg.click("#kpiRecon"); a.pg.wait_for_timeout(100)
    eq(a.ev("$('recon').querySelector('details').open"), True, "özet kartı kutuyu açmalı")
    a.close()


@test
def pasta_grafik_yerinde_guncellenir(b, info):
    a = App(b); a.import_("arti.pdf"); a.pg.click("#chartToggle"); a.pg.click("#vPie"); a.pg.wait_for_timeout(700)
    n0 = a.ev("document.querySelectorAll('#donut path').length")
    a.ev("document.querySelector('#donut path').dataset.isaret='1'")
    total0 = a.text("#dVal")
    bb = a.pg.locator("#donut svg").bounding_box(); sc = bb["width"] / 240
    a.pg.mouse.move(bb["x"] + 150 * sc, bb["y"] + 35 * sc); a.pg.wait_for_timeout(100)  # ilk dilimin halkası
    assert a.text("#dName"), "üzerine gelince kategori adı görünmeli"
    assert a.text("#dVal") != total0, "üzerine gelince dilimin tutarı görünmeli"
    a.pg.mouse.move(2, 2); a.pg.wait_for_timeout(100)
    eq(a.text("#dName"), "", "ayrılınca ad silinmeli"); eq(a.text("#dVal"), total0, "ayrılınca toplam dönmeli")
    a.include("Ulaşım", False); a.pg.wait_for_timeout(500)
    eq(a.ev("document.querySelectorAll('#donut path').length"), n0 - 1, "dışlanan kategorinin dilimi kalkmalı")
    eq(a.ev("document.querySelector('#donut path').dataset.isaret"), "1", "dilim DOM'u yeniden yaratılmamalı")
    a.pg.focus("#donut path >> nth=1"); a.pg.keyboard.press("Enter"); a.pg.wait_for_timeout(150)
    assert a.pg.is_visible("#cats .catlist"), "Enter ile kategori açılmalı"
    assert not a.errors, a.errors
    a.close()


@test
def pasta_grafik_hareket_azaltilinca_animasyonsuz(b, info):
    ctx = b.new_context(viewport={"width": 1000, "height": 1300}, reduced_motion="reduce")
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.clock.set_fixed_time(NOW); pg.goto(PAGE); pg.wait_for_function("window.libsReady && typeof pdfToRows==='function'")
    pg.evaluate("window.libsReady")
    pg.evaluate("['drop','hist'].forEach(i=>document.getElementById(i).classList.remove('hide'))")
    pg.set_input_files("#file", f("arti.pdf"))
    pg.wait_for_function("!document.getElementById('setup').classList.contains('hide')", timeout=20000)
    pg.click("#run"); pg.wait_for_timeout(150); pg.click("#chartToggle"); pg.click("#vPie"); pg.wait_for_timeout(50)
    eq(pg.evaluate("getComputedStyle(document.querySelector('#donut path')).animationName"), "none", "animasyon kapalı olmalı")
    pg.click("#cats .row[data-cat='Ulaşım']"); pg.uncheck("input[data-inc='Ulaşım']"); pg.wait_for_timeout(50)
    eq(pg.evaluate("document.querySelectorAll('#donut path').length"), 3, "hemen son durumda olmalı")
    assert not errs, errs
    ctx.close()


@test
def tum_islemler_arama_suzgec_siralama(b, info):
    a = App(b); a.import_("arti.pdf"); a.open_fold("allFold")
    rows = lambda: a.ev("[...document.querySelectorAll('#alltx tbody button[data-an]')].map(b=>b.textContent)")
    n = len(rows()); assert n >= 5, rows()
    a.pg.fill("#txq", "teknosa"); a.pg.wait_for_timeout(300)
    r = rows(); assert r and all("TEKNOSA" in x for x in r), r
    assert "/" in a.text("#allCount"), a.text("#allCount")
    a.pg.fill("#txq", "akaryakıt"); a.pg.wait_for_timeout(300)
    assert rows() == ["SHELL ORNEK ANKARA TR"], rows()
    a.pg.fill("#txq", ""); a.pg.wait_for_timeout(300); eq(len(rows()), n, "arama temizlenince hepsi")
    a.pg.select_option("#txcat", "Ulaşım"); a.pg.wait_for_timeout(100)
    eq(rows(), ["OTOPARK B ISTANBUL TR"], "kategori süzgeci")
    a.pg.select_option("#txcat", ""); a.pg.wait_for_timeout(100)
    a.pg.click("#alltx button[data-sort=amt]"); a.pg.wait_for_timeout(100)
    amts = a.ev("[...document.querySelectorAll('#alltx tbody tr')].map(r=>r.cells[3].textContent)")
    first_desc = rows()[0]
    a.pg.click("#alltx button[data-sort=amt]"); a.pg.wait_for_timeout(100)
    assert rows()[0] != first_desc and rows()[-1] == first_desc, "tekrar tıklayınca ters sıralanmalı"
    assert "ZARA" in rows()[0], rows()
    a.pg.fill("#txq", "yokboyleyer"); a.pg.wait_for_timeout(300)
    assert "uyan işlem yok" in a.text("#alltx")
    assert not a.errors, a.errors
    a.close()


@test
def donem_karsilastirma(b, info):
    a = App(b); a.ev("h=>{applyData({history:h});render()}", _pide_history())
    a.period("2026-08")
    badges = a.ev("Object.fromEntries([...document.querySelectorAll('#cats .cat')].map(c=>[c.dataset.k,(c.querySelector('.delta')||{}).textContent||'']))")
    eq(badges.get("Kafe ve restoran"), "▲ %313", "Kafe 450 → 1.860")
    eq(badges.get("Market"), "", "değişmeyen kategoride rozet yok")
    k = a.text("#kpis"); assert "En çok artan" in k and "Kafe ve restoran" in k and "₺1.410" in k, k
    a.period("2026-07")
    badges = a.ev("Object.fromEntries([...document.querySelectorAll('#cats .cat')].map(c=>[c.dataset.k,(c.querySelector('.delta')||{}).textContent||'']))")
    eq(badges.get("Kafe ve restoran"), "yeni", "önceki dönemde yoksa 'yeni'")
    a.period("")
    eq(a.ev("document.querySelectorAll('#cats .delta').length"), 0, "tüm zamanlarda rozet yok")
    assert "En çok artan" not in a.text("#kpis")
    assert not a.errors, a.errors
    a.close()


@test
def donem_dugmeleri_ozet_farki_ve_simgeler(b, info):
    a = App(b); a.ev("h=>{applyData({history:h});render()}", _pide_history())
    a.period("")
    a.pg.click("#pPrev"); a.pg.wait_for_timeout(100)
    eq(a.ev("$('period').value"), "2026-08", "tüm zamanlardan ‹ son geçmiş döneme gider")
    assert a.ev("$('pNext').disabled"), "en yeni dönemde › kapalı"
    c = a.text("#totalCmp"); assert "Temmuz dönemine göre ₺1.410 fazla" in c, c
    a.pg.click("#pPrev"); a.pg.wait_for_timeout(100)
    eq(a.ev("$('period').value"), "2026-07", "‹ bir önceki dönem")
    assert "Haziran dönemine göre" in a.text("#totalCmp")
    a.pg.click("#pNext"); a.pg.wait_for_timeout(100)
    eq(a.ev("$('period').value"), "2026-08", "› bir sonraki dönem")
    a.period("2026-04")
    assert a.ev("$('pPrev').disabled"), "en eski dönemde ‹ kapalı"
    eq(a.ev("$('totalCmp').textContent"), "", "önceki dönem yoksa fark yazılmaz")
    assert a.ev("document.querySelectorAll('#cats .cat[data-k=\"Market\"] .cico svg path').length") > 0, "kategori simgesi"
    a.open_fold("monthsFold")
    a.pg.locator("#months .mrow").filter(has_text="Tem").click(); a.pg.wait_for_timeout(100)
    eq(a.ev("$('period').value"), "2026-07", "grafikte sütuna dokununca o dönem seçilir")
    eq(a.ev("document.querySelector('#months .mrow.sel').title"), "Temmuz 2026 ekstresi (kesim 26.07.2026): ₺2.450", "seçili sütun")
    assert "₺2.450" in a.text("#months .mhead"), a.text("#months .mhead")
    assert not a.errors, a.errors
    a.close()


@test
def menu_ve_ekranlar(b, info):
    a = App(b, width=390)
    eq(a.ev("[...document.querySelectorAll('#tabs button:not(.hide)')].map(b=>b.dataset.tab)"), ["spend", "budget"], "ekstre yokken yalnızca Özet ve Birikim")
    a.ev("h=>{applyData({history:h});openRecord()}", _pide_history())
    assert a.pg.is_visible("#tabs"), "menü görünür"
    box = a.pg.locator("#tabs").bounding_box()
    assert box["y"] + box["height"] >= 1300 - 2, "telefonda menü ekranın altında"
    eq(a.ev("document.body.dataset.tab"), "spend", "Özet ile açılır")
    assert a.pg.is_visible("#cats") and not a.pg.is_visible("#allFold") and not a.pg.is_visible("#rulesFold")
    eq(a.text("#pageTitle"), "Özet", "başlık ekranın adı")
    a.ev("$('msg').innerHTML='<span class=\"ok\">2/2 dosya işlendi</span><div class=\"flist\"></div>'")
    a.screen("tx")
    eq(a.text("#pageTitle"), "İşlemler", "başlık ekranla değişir")
    eq(a.ev("$('msg').textContent"), "", "eski yükleme sonucu yeni ekranın üstünde kalmaz")
    assert not a.pg.is_visible("#toolbar"), "dosya kutusu yalnızca Daha fazla'da"
    assert a.ev("$('allFold').open") and a.pg.is_visible("#alltx"), "İşlemler ekranında tüm işlemler açık"
    assert not a.pg.is_visible("#cats") and a.pg.is_visible("#period"), "dönem seçici İşlemler'de de var"
    a.screen("trend"); assert a.ev("$('monthsFold').open") and a.pg.is_visible("#yearFold") and a.pg.is_visible("#recurFold")
    a.screen("more"); assert a.pg.is_visible("#toolbar") and not a.pg.is_visible("#viewOpt"), "telefonda Görünüm Daha fazla'da"
    assert a.pg.is_visible("#rulesFold") and a.pg.is_visible("#hist") and not a.pg.is_visible("#period")
    a.pg.click(".morecard [data-theme-set=naruto]"); eq(a.ev("document.documentElement.dataset.theme"), "naruto", "Daha fazla'dan tema")
    a.screen("tx"); a.pg.locator("#alltx button[data-an]").first.click(); a.pg.wait_for_timeout(150)
    eq(a.ev("document.body.dataset.tab"), "spend", "harcama analizi Özet ekranında açılır"); assert a.pg.is_visible("#qOut")
    a.screen("budget"); assert a.pg.is_visible("#budget") and not a.pg.is_visible("#out")
    a.pg.click("#tabSpend"); a.pg.wait_for_timeout(100); assert a.pg.is_visible("#cats")
    assert not a.errors, a.errors
    a.close()
    a = App(b, width=1280)
    a.ev("h=>{applyData({history:h});render()}", _pide_history())
    box = a.pg.locator("#tabs").bounding_box()
    assert box["x"] == 0 and box["width"] <= 230 and box["height"] > 600, f"bilgisayarda menü solda: {box}"
    a.close()


@test
def islemler_telefonda_kart_ve_gun_basliklari(b, info):
    a = App(b, width=390)
    H = _pide_history() + [{"id": "ayni", "date": "2026-08-20", "stmt": "2026-08-26", "desc": "MAHALLE MANAVI", "amt": 50}]
    a.ev("h=>{applyData({history:h});openRecord()}", H)
    a.screen("tx")
    days = a.ev("[...document.querySelectorAll('#alltx tbody tr[data-day]')].map(r=>r.dataset.day)")
    n = a.ev("$('alltx').tBodies[0].rows.length")
    assert days and days[0].startswith("20 Ağustos"), days
    eq(len(days), len(set(days)), "her gün bir kez başlık")
    assert len(days) < n, "aynı günün işlemleri tek başlık altında"
    assert a.ev("getComputedStyle(document.querySelector('#alltx tbody tr')).display") == "grid", "telefonda kart"
    assert not a.pg.is_visible("#alltx .tdate"), "gruplu listede tarih başlıkta"
    a.pg.click("#alltx button[data-sort=amt]"); a.pg.wait_for_timeout(100)
    eq(a.ev("document.querySelectorAll('#alltx tbody tr[data-day]').length"), 0, "tutara göre sıralayınca gün başlığı yok")
    assert a.pg.is_visible("#alltx .tdate"), "gruplanmayınca tarih satırda"
    a.pg.locator("#alltx .catbtn").first.click(); a.pg.wait_for_timeout(450)  # açılış animasyonu bitsin
    box = a.pg.locator("#sheet .sheetbox").bounding_box()
    assert abs(box["y"] + box["height"] - 1300) < 2 and box["width"] == 390, f"telefonda pencere alttan: {box}"
    a.pg.click("#sheet .sheetbg", position={"x": 20, "y": 20}); a.pg.wait_for_timeout(100)
    assert not a.pg.is_visible("#sheet .sheetbox"), "dışarı dokununca kapanır"
    assert not a.errors, a.errors
    a.close()


@test
def telefonda_ilk_ekstre_eklenir(b, info):
    a = App(b, width=390)
    assert a.pg.is_visible("#drop"), "ekstre alanı ilk açılışta görünür"
    a.pg.set_input_files("#file", f("arti.pdf"))
    a.pg.wait_for_function("!document.getElementById('setup').classList.contains('hide')", timeout=20000)
    assert "işlem bulundu" in a.text("#msg") and a.pg.is_visible("#runTop"), a.text("#msg")
    a.pg.click("#runTop"); a.pg.wait_for_timeout(200)
    assert a.ev("history.length") > 0 and not a.pg.is_visible("#saveBar"), "üstteki düğme de ekler; kaydetmek istenmez"
    a.pg.set_input_files("#file", [f("r_tutuyor.pdf"), f("bozuk.pdf")])
    a.pg.wait_for_function("/dosya işlendi/.test(document.getElementById('msg').textContent)", timeout=30000)
    eq(a.ev("[...document.querySelectorAll('#msg .frow')].map(r=>r.className)"), ["frow fok", "frow fbad"], "sonuç kartları durumlarıyla")
    assert not a.errors, a.errors
    a.close()


@test
def dar_telefonda_yana_tasma_yok(b, info):
    # Samsung telefonların çoğu 360 px; bir şey taşarsa Android sayfayı büyütülmüş açar ve elle küçültmek gerekir
    for size in ("m", "l"):
        a = App(b, width=360)
        a.upload_many(["ekstre7.pdf", "ekstre9.pdf", "buyuk.pdf", "taksit.pdf", "arti.pdf"])
        if size == "l":
            a.ev("saveBar('Son değişiklik saklanamadı: cihazda yer kalmadı. Kaybetmemek için dosya olarak indirin.')")
        a.ev(f"()=>{{prefs.size='{size}';applyPrefs()}}")
        for t in ("spend", "tx", "trend", "budget", "more"):
            a.screen(t); a.ev("document.querySelectorAll('details').forEach(d=>d.open=true)"); a.pg.wait_for_timeout(150)
            w = a.ev("document.documentElement.scrollWidth")
            assert w <= 360, f"{t} ekranı ({size} yazı) {w} px, 360'a sığmalı: " + str(a.ev(
                "[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>361).slice(0,4).map(e=>e.tagName+'#'+e.id+'.'+e.className)"))
        eq(a.ev("getComputedStyle(document.documentElement).webkitTextSizeAdjust"), "100%", "tarayıcı yazıyı kendiliğinden büyütmesin")
        cut = a.ev("[...document.querySelectorAll('#tabs button span')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.textContent)")
        eq(cut, [], f"menü etiketleri kesilmemeli ({size} yazı)")
        a.close()


@test
def gorunum_tercihi_kayit_dosyasinda(b, info):
    a = App(b); a.ev("h=>{applyData({history:h});render()}", _pide_history())
    eq(a.ev("document.documentElement.dataset.theme"), "light", "varsayılan açık tema")
    a.pg.click("#viewOpt summary")
    a.pg.click("[data-theme-set=naruto]"); a.pg.click("[data-size-set=l]")
    eq(a.ev("[document.documentElement.dataset.theme,document.documentElement.dataset.size]"), ["naruto", "l"], "seçim uygulanır")
    eq(a.ev("JSON.parse(snapshot()).prefs"), {"theme": "naruto", "size": "l"}, "seçim kayıt dosyasına yazılır")
    eq(a.ev("getComputedStyle(document.documentElement).fontSize"), "21px", "büyük yazı")
    a.ev("h=>{applyData({history:h,prefs:{theme:'dark',size:'s'}});render()}", _pide_history())
    eq(a.ev("[document.documentElement.dataset.theme,document.documentElement.dataset.size]"), ["dark", "s"], "dosyadaki tercih yüklenir")
    a.ev("h=>{applyData({history:h});render()}", _pide_history())
    eq(a.ev("document.documentElement.dataset.theme"), "dark", "tercihi olmayan eski dosya mevcut seçimi bozmaz")
    eq(a.ev("document.querySelector('meta[name=theme-color]').content"), "#000", "tarayıcı çubuğu rengi temaya uyar")
    assert not a.errors, a.errors
    a.close()


@test
def duzenli_odemeler(b, info):
    H, i = [], 0
    def add(d, desc, amt, **kw):
        nonlocal i; H.append({"id": f"r{i}", "date": d, "stmt": d[:7] + "-26", "desc": desc, "amt": amt, **kw}); i += 1
    for m, net, spo, gym, kafe in [("2026-04", 199.99, 59.99, 900, 120), ("2026-05", 199.99, 59.99, 900, 800),
                                    ("2026-06", 199.99, 59.99, 900, 60), ("2026-07", 229.99, 59.99, None, 300), ("2026-08", 229.99, 59.99, None, 45)]:
        add(m + "-05", "NETFLIX.COM ISTANBUL TR", net); add(m + "-07", "SPOTIFY AB STOCKHOLM SE", spo)
        if gym: add(m + "-02", "ORNEK SPOR SALONU ANKARA TR", gym)
        add(m + "-15", "KAHVE DURAGI ANKARA TR", kafe)
        add(m + "-20", "TAKSITLI MAGAZA TR", 500, inst={"n": 1, "m": 6, "total": 3000})
    a = App(b); a.ev("h=>{applyData({history:h});render()}", H)
    a.open_fold("recurFold")
    rows = a.ev("[...document.querySelectorAll('#recur tbody tr')].map(r=>r.textContent)")
    names = " | ".join(rows)
    assert "NETFLIX" in names and "SPOTIFY" in names and "ORNEK SPOR" in names, rows
    assert "KAHVE" not in names, "değişken tutarlı kahve düzenli sayılmamalı"
    assert "TAKSITLI" not in names, "taksitler dahil edilmemeli"
    net = next(r for r in rows if "NETFLIX" in r); assert "tutar arttı" in net and "yılda" in net, net
    gym = next(r for r in rows if "ORNEK SPOR" in r); assert "son 2 dönemde yok" in gym, gym
    spo = next(r for r in rows if "SPOTIFY" in r); assert "₺60" in spo and "arttı" not in spo, spo
    assert "(2 ·" in a.text("#recurCount"), a.text("#recurCount")
    a.pg.locator("#recur button[data-an]").filter(has_text="SPOTIFY").click(); a.pg.wait_for_timeout(150)
    eq(a.ev("$('q').value"), "spotify", "satır analizi açmalı")
    assert not a.errors, a.errors
    a.close()


@test
def olagandisi_harcamalar(b, info):
    H, i = [], 0
    def add(d, desc, amt, **kw):
        nonlocal i; H.append({"id": f"a{i}", "date": d, "stmt": d[:7] + "-26", "desc": desc, "amt": amt, **kw}); i += 1
    for m in ["2026-05", "2026-06", "2026-07"]:
        add(m + "-03", "ORNEK MARKET ANKARA TR", 400)
    add("2026-08-04", "ORNEK MARKET ANKARA TR", 1500)            # ortalamanın 3,75 katı
    add("2026-08-10", "ORNEK MARKET ANKARA TR", 450)             # normal
    add("2026-08-12", "KAFE ORNEK TR", 180); add("2026-08-12", "KAFE ORNEK TR", 180)  # çift çekim
    add("2026-08-20", "TEK SEFERLIK ALIS TR", 9000)              # geçmişi yok: uyarı yok
    a = App(b); a.ev("h=>{applyData({history:h});render()}", H); a.period("2026-08")
    eq(a.ev("document.querySelector('#anom .anom').open"), False, "uyarılar varsayılan kapalı")
    a.pg.click("#anom summary"); a.pg.wait_for_timeout(100)
    eq(a.ev("document.querySelector('#anom .anom').open"), True, "başlığa tıklayınca açılmalı")
    t = a.text("#anom")
    assert "2 harcama" in t and "Çift çekim" in t and "ORNEK MARKET" in t and "4 katı" in t, t
    assert "TEK SEFERLIK" not in t, t
    a.pg.click("#anom button[data-dismiss^='D|']"); a.pg.wait_for_timeout(150)
    t = a.text("#anom"); assert "1 harcama" in t and "Çift çekim" not in t, t
    eq(a.ev("document.querySelector('#anom .anom').open"), True, "yeniden çizimde açık kalmalı")
    data = json.loads(a.ev("snapshot()"))
    eq(len(data["dismissed"]), 1, "gizlenen uyarı dosyaya yazılmalı")
    a.ev("d=>{applyData(d);render()}", data); a.period("2026-08")
    assert "Çift çekim" not in a.text("#anom"), "yeniden açınca gizli kalmalı"
    a.period("2026-07"); eq(a.text("#anom"), "", "başka dönemde uyarı yok")
    a.ev("h=>{applyData({history:h,rules:'Market: MARKET'});render()}", H)   # eski dosya: yeni alanlar yok
    eq(a.ev("[Object.keys(notes).length,dismissed.size]"), [0, 0], "eski dosya varsayılanlarla açılmalı")
    assert not a.errors, a.errors
    a.close()


@test
def gelecek_taksit_takvimi(b, info):
    H = [{"id": "i1", "date": "2026-08-01", "pdate": "2026-08-01", "stmt": "2026-09-26", "desc": "ORNEK ELEKTRONIK TR", "amt": 500, "inst": {"n": 2, "m": 4, "total": 2000}},
         {"id": "i2", "date": "2026-09-10", "pdate": "2026-09-10", "stmt": "2026-09-26", "desc": "ORNEK GIYIM TR", "amt": 300, "inst": {"n": 1, "m": 2, "total": 600}}]
    a = App(b); a.ev("h=>{applyData({history:h});render()}", H); a.open_fold("instFold")
    rows = a.ev("[...document.querySelectorAll('#instCal .mrow')].map(r=>r.textContent)")
    eq(len(rows), 2, "iki gelecek dönem")
    assert rows[0].startswith("Eki") and "₺800" in rows[0] and "2 taksit" in rows[0] and "1 seri biter" in rows[0], rows
    assert rows[1].startswith("Kas") and "₺500" in rows[1] and "1 seri biter" in rows[1], rows
    assert "Toplam kalan₺1.300" in a.ev("$('instCal').textContent")
    eq(a.text("#instCount"), "(₺1.300 kalan)", "başlıkta kalan")
    ser = a.ev("[...document.querySelectorAll('#instCal .iser')].map(r=>r.textContent)")
    eq(len(ser), 2, "iki devam eden seri")
    assert "ORNEK GIYIM" in ser[0] and "1/2 ödendi" in ser[0] and "1 × ₺300" in ser[0] and "Ekim'de biter" in ser[0], ser
    assert "ORNEK ELEKTRONIK" in ser[1] and "2/4 ödendi" in ser[1] and "2 × ₺500" in ser[1] and "Kasım'da biter" in ser[1], ser
    eq(a.ev("document.querySelectorAll('#instCal .iser')[1].querySelectorAll('.idots i.p').length"), 2, "ödenen noktalar")
    a.ev("()=>{window.__an=0;const o=openAnalysis;window.openAnalysis=d=>{window.__an++;o(d)}}")
    a.pg.locator("#instCal .iser button[data-an]").first.click(); a.pg.wait_for_timeout(150)
    eq(a.ev("window.__an"), 1, "analiz tek sefer açılmalı")
    a.ev("()=>{applyData({history:[{id:'n1',date:'2026-09-01',stmt:'2026-09-26',desc:'ORNEK MARKET TR',amt:100}]});render()}")
    eq(a.ev("$('instCal').textContent"), "", "taksit yoksa bölüm yok")
    assert not a.pg.is_visible("#instFold"), "taksit yoksa başlık da gizli"
    assert not a.errors, a.errors
    a.close()


@test
def kategorisiz_icin_kural_onerisi(b, info):
    a = App(b); a.import_("arti.pdf"); a.period(""); a.open_fold("unkFold")
    eq(a.ev("document.querySelector('#unk input[data-kw]').value"), "FATURA", "önerilen anahtar kelime (düzenlenebilir)")
    eq(a.ev("getComputedStyle(document.querySelector('#unk .kwsug')).display"), "flex", "öneri satırının stili yüklü olmalı")
    a.pg.select_option("#unk select", "Faturalar"); a.pg.wait_for_timeout(150)
    assert "FATURA" in [l for l in a.ev("$('rules').value").split("\n") if l.startswith("Faturalar:")][0]
    eq(a.ev("Object.keys(overrides).length"), 0, "kural eklenince override gerekmez")
    eq(a.ev("categorize('FATURA ODEME NOKTASI IZMIR TR')"), "Faturalar", "aynı yerin yeni işlemleri de kategorilenir")
    assert "Hepsi kategorilendi" in a.text("#unk")
    # işaret kaldırılırsa yalnızca bu açıklama için seçim yapılır
    a.ev("h=>{history.push(...h);render()}", [{"id": "u1", "date": "2026-08-15", "stmt": "2026-08-26", "desc": "ORNEK YENI YER TR", "amt": 99}])
    a.pg.uncheck("#unk input[data-asrule]"); a.pg.select_option("#unk select", "Faturalar"); a.pg.wait_for_timeout(150)
    eq(a.ev("overrides['ORNEK YENI YER TR']"), "Faturalar", "override olarak kaydedilmeli")
    assert "ORNEK YENI" not in a.ev("$('rules').value")
    assert not a.errors, a.errors
    a.close()


@test
def geri_al(b, info):
    a = App(b); a.import_("arti.pdf"); a.open_fold("allFold")
    before = a.ev("JSON.stringify({h:history,o:overrides,e:[...excluded]})"); total = a.total()
    a.pick_cat("#alltx tbody .catbtn >> nth=0", "Market")
    assert "Market" in a.text("#toast") and a.pg.is_visible("#undoBtn"), a.text("#toast")
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(150)
    eq(a.ev("JSON.stringify({h:history,o:overrides,e:[...excluded]})"), before, "kategori değişikliği geri alınmalı")
    assert "Geri alındı" in a.text("#toast")
    a.pg.on("dialog", lambda d: d.accept())
    n = a.ev("history.length")
    a.pg.locator("#alltx tbody tr").filter(has_text="SHELL").locator("button.x").click(); a.pg.wait_for_timeout(150)
    eq(a.ev("history.length"), n - 1, "silindi")
    a.ev("document.activeElement&&document.activeElement.blur()"); a.pg.keyboard.press("Control+z"); a.pg.wait_for_timeout(150)
    eq(a.ev("history.length"), n, "Ctrl+Z silmeyi geri almalı"); eq(a.total(), total, "toplam aynı")
    a.screen("spend"); a.include("Akaryakıt", False); a.pg.wait_for_timeout(150)
    assert a.total() != total
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(150); eq(a.total(), total, "dışlama geri alınmalı")
    a.include("Akaryakıt", False); a.pg.wait_for_timeout(6300)
    eq(a.ev("$('toast').textContent"), "", "bildirim 6 sn sonra kaybolmalı")
    assert not a.errors, a.errors
    a.close()


@test
def islem_notu_ve_etiket(b, info):
    a = App(b); a.import_("arti.pdf"); a.open_fold("allFold")
    tr = a.pg.locator("#alltx tbody tr").filter(has_text="SHELL")
    tr.locator(".notebtn").click(); a.pg.wait_for_timeout(100)
    a.pg.fill("#alltx input[data-note]", "Yaz tatili yolu #tatil #araba"); a.pg.keyboard.press("Enter"); a.pg.wait_for_timeout(200)
    assert "Yaz tatili yolu" in tr.inner_text(), tr.inner_text()
    n = json.loads(a.ev("snapshot()"))["notes"]; eq(list(n.values()), ["Yaz tatili yolu #tatil #araba"], "not dosyaya yazılmalı")
    chips = a.ev("[...document.querySelectorAll('#tagbar .tagchip')].map(c=>c.textContent)")
    assert len(chips) == 2 and chips[0].startswith("#tatil") and "₺2.000" in chips[0], chips
    a.pg.fill("#txq", "yaz tatili"); a.pg.wait_for_timeout(300)   # not içinde arama
    eq(a.ev("[...document.querySelectorAll('#alltx tbody button[data-an]')].map(b=>b.textContent)"), ["SHELL ORNEK ANKARA TR"], "not aranabilmeli")
    a.pg.fill("#txq", ""); a.pg.wait_for_timeout(300)
    a.pg.click("#tagbar .tagchip >> nth=0"); a.pg.wait_for_timeout(200)
    eq(a.ev("$('txq').value"), "#tatil", "çip aramayı doldurur")
    eq(a.ev("document.querySelectorAll('#alltx tbody button[data-an]').length"), 1, "yalnızca etiketli işlem")
    a.pg.click("#tagbar .tagchip.on"); a.pg.wait_for_timeout(200)
    assert a.ev("document.querySelectorAll('#alltx tbody button[data-an]').length") > 1
    # Esc vazgeçer, boş kaydetmek notu siler, geri al notu döndürür
    tr.locator(".notebtn").click(); a.pg.keyboard.press("Escape"); a.pg.wait_for_timeout(100)
    eq(len(json.loads(a.ev("snapshot()"))["notes"]), 1, "Esc notu değiştirmemeli")
    tr.locator(".notebtn").click(); a.pg.fill("#alltx input[data-note]", ""); a.pg.keyboard.press("Enter"); a.pg.wait_for_timeout(200)
    eq(json.loads(a.ev("snapshot()"))["notes"], {}, "boş not silinir")
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(150)
    eq(len(json.loads(a.ev("snapshot()"))["notes"]), 1, "geri al notu döndürür")
    # yeniden açınca not durur
    data = json.loads(a.ev("snapshot()")); a.ev("d=>{applyData(d);render()}", data)
    assert "Yaz tatili yolu" in a.text("#alltx")
    assert not a.errors, a.errors
    a.close()


@test
def ayni_gun_kesilen_iki_kart(b, info):
    """İki kart aynı gün kesilirse ekstreleri ayrı tutulur; ortak satır ve ortak taksit iki kez sayılır, ikisi de tutar."""
    a = App(b); a.upload_many(["gun_a.pdf", "gun_b.pdf"])
    eq(a.ev("Object.keys(statements).sort()"), ["2026-08-26", "2026-08-26|5678"], "kart başına ekstre")
    eq(a.ev("Object.keys(statements).map(k=>Math.round(reconDiff(k)*100))"), [0, 0], "ikisi de tutmalı")
    eq(a.ev("history.filter(t=>!t.est&&t.desc.includes('KAFE')).length"), 2, "iki karttaki aynı harcama")
    eq(a.ev("history.filter(t=>!t.est&&t.inst).map(t=>t.card).sort()"), ["1234", "5678"], "iki ayrı taksit")
    eq(a.ev("history.filter(t=>t.est==='future').length"), 2, "her seri için bir taksit kaldı")
    n = a.ev("history.length"); a.period("2026-08")
    eq(a.total(), "₺3.660"); assert a.pg.locator("#recon .recon.good").count() == 2, a.ev("$('recon').textContent")
    assert "Kart •5678" in a.ev("$('recon').textContent") and "Fark" not in a.ev("$('recon').textContent")
    a.pg.click("#cardSel [data-card='5678']")
    a.pg.wait_for_timeout(200); eq(a.total(), "₺1.580"); eq(a.pg.locator("#recon .recon").count(), 1)
    a.upload_many(["gun_b.pdf", "gun_a.pdf"]); eq(a.ev("history.length"), n, "yeniden yükleme çoğaltmaz")
    eq(a.ev("Object.keys(statements).map(k=>Math.round(reconDiff(k)*100))"), [0, 0], "sıra değişse de tutar")
    a.ev("()=>{const s=snapshot();resetData();applyData(JSON.parse(s));render()}"); eq(a.ev("history.length"), n, "kaydedilip açılınca aynı")
    assert not a.errors, a.errors
    a.close()


@test
def isaretsiz_odeme_harcama_degil(b, info):
    a = App(b); a.import_("gun_a.pdf"); a.period("2026-08")
    eq(a.total(), "₺2.080", "ödeme harcamaya katılmaz")
    eq(a.ev("history.filter(t=>t.kind==='payment').map(t=>t.amt)"), [700]); assert "Tutuyor" in a.ev("$('recon').textContent")
    n = a.ev("history.length"); a.import_("gun_a.pdf"); eq(a.ev("history.length"), n, "yeniden yükleme çoğaltmaz")
    # önceki sürümde harcama olarak kaydedilmiş satır açılışta düzelir, mağaza adı ödeme sayılmaz
    a.ev("""()=>{applyData({history:[{id:"2026-08-12|ODEMENIZ ICIN TESEKKUR EDERIZ|700#1",date:"2026-08-12",stmt:"2026-08-26",desc:"ÖDEMENİZ İÇİN TEŞEKKÜR EDERİZ",amt:700},
      {id:"2026-08-13|FATURA ODEME MERKEZI|50#1",date:"2026-08-13",stmt:"2026-08-26",desc:"FATURA ODEME MERKEZI",amt:50}]});render()}""")
    a.period("2026-08"); eq(a.total(), "₺50")
    assert not a.errors, a.errors
    a.close()


@test
def kalan_taksit_her_ekranda_ayni(b, info):
    """Ekstresi yüklenmemiş geçmiş ayların taksitleri 'kalan' sayılmaz; Özet ve Aylar aynı tutarı gösterir."""
    a = App(b); a.ev("""()=>{applyData({history:[{id:"1",date:"2026-06-26",pdate:"2026-06-10",stmt:"2026-06-26",desc:"ORNEK TEKNOLOJI",amt:100,inst:{n:1,m:6,total:600}}]});render()}""")
    eq(a.ev("history.filter(t=>t.est==='future').length"), 5, "Haziran'dan sonra 5 tahmin (Tem–Eyl geçmişte)")
    a.period(""); assert "₺200" in a.text("#kpis"), a.text("#kpis")
    a.open_fold("instFold"); eq(a.text("#instCount"), "(₺200 kalan)"); f = "₺200"
    assert f in a.ev("$('instCal').textContent")
    assert not a.errors, a.errors
    a.close()


@test
def son_odeme_gunu(b, info):
    """Son ödeme günü ve asgari tutar ekstreden okunur; "Ödendi" ile kalkar, günü geçen uyarılır."""
    a = App(b, width=360); a.import_("vade_eylul.pdf"); a.screen("spend")
    eq(a.ev("[statements['2026-09-26'].pay,statements['2026-09-26'].min]"), ["2026-10-05", 180])
    t = a.text("#payBox"); assert "₺900,00" in t and "7 gün sonra" in t and "Asgari ₺180" in t and "•1234" in t, t
    a.pg.click("#payBox [data-paid]"); a.pg.wait_for_timeout(150); eq(a.text("#payBox"), "", "ödenince kalkar")
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(150); assert "₺900,00" in a.text("#payBox"), "geri al"
    a.pg.click("#payBox [data-paid]"); a.pg.wait_for_timeout(100); a.import_("vade_eylul.pdf"); eq(a.text("#payBox"), "", "yeniden yükleyince ödendi kalır")
    a.import_("gun_a.pdf"); eq(a.ev("statements['2026-08-26'].pay"), "2026-09-05"); assert "23 gün önce" in a.text("#payBox"), "günü geçmiş ekstre"
    # kesimden önceki ya da çok sonraki tarih ve borçtan büyük asgari tutar yazılmaz
    eq(a.ev("()=>{pdfSummary={pays:['2026-08-20','2027-01-01'],min:10,due:100};return payInfo('2026-08-26')}"), {})
    eq(a.ev("()=>{pdfSummary={pays:['2026-09-05'],min:500,due:100};return payInfo('2026-08-26')}"), {"pay": "2026-09-05"})
    assert not a.errors, a.errors
    a.close()


@test
def elle_harcama(b, info):
    a = App(b, width=360); a.import_("vade_eylul.pdf"); a.screen("tx")
    a.pg.click("#txAdd"); a.pg.click("#mAdd"); assert "Tutarı" in a.text("#mMsg"), "boş tutar uyarısı"
    a.pg.fill("#mAmt", "1.250,50"); a.pg.fill("#mDesc", "Pazar alışverişi"); a.pg.fill("#mDate", "2026-10-20"); a.pg.click("#mAdd")
    assert "sonra olamaz" in a.text("#mMsg"), "gelecek tarih"
    assert a.ev("document.documentElement.scrollWidth") <= 360, "pencere 360 px'e sığar"
    a.pg.fill("#mDate", "2026-09-10"); a.pg.select_option("#mCat", "Market"); a.pg.click("#mAdd"); a.pg.wait_for_timeout(200)
    eq(a.pg.locator("#mSheet").count(), 0, "pencere kapanır"); eq(a.ev("history.filter(t=>t.manual).map(t=>[t.date,t.amt,catOfTx(t)])"), [["2026-09-10", 1250.5, "Market"]])
    a.period("2026-09"); eq(a.total(), "₺2.151"); eq(a.ev("Math.round(reconDiff('2026-09-26')*100)"), 0, "ekstre kontrolüne girmez")
    assert "Excel/CSV" not in a.ev("$('addCard').textContent"), "elle harcama döküm sayılmaz"
    a.screen("tx"); assert "Pazar alışverişi" in a.text("#alltx") and a.ev("[...document.querySelectorAll('#alltx [data-sum]')].some(r=>r.dataset.sum==='₺1.251')"), "günün toplamı"
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(150); eq(a.ev("history.filter(t=>t.manual).length"), 0, "geri al")
    a.pg.click("#txAdd"); a.pg.keyboard.press("Escape"); a.pg.wait_for_timeout(100); eq(a.pg.locator("#mSheet").count(), 0, "Esc kapatır")
    assert not a.errors, a.errors
    a.close()


@test
def yedekle_birlestir(b, info):
    """Başka cihazın yedeğindeki eksikler eklenir; bu cihazın seçimleri korunur, aynı işlem iki kez eklenmez."""
    a = App(b); a.upload_many(["gun_b.pdf", "gun_a.pdf"])
    a.ev("()=>{overrides[norm('SHELL ORNEK ANKARA TR')]='Market';history.push({id:'E|x',date:'2026-09-01',desc:'Nakit',amt:40,manual:true});notes['E|x']='#pazar';budget.items.push({id:'i9',kind:'expense',name:'Kira',amts:[{from:'2026-01',v:9000}],to:''});budget.goal={name:'Tatil',target:1000};statements['2026-08-26'].paid=true}")
    yedek = a.ev("snapshot()"); a.close()
    a = App(b); a.upload_many(["gun_a.pdf", "vade_eylul.pdf"]); a.ev("()=>{overrides[norm('SHELL ORNEK ANKARA TR')]='Ulaşım';budget.items.push({id:'k1',kind:'expense',name:'KİRA',amts:[{from:'2026-01',v:8000}],to:''});save()}")
    once = a.ev("snapshot()"); a.screen("more")
    def birlestir(text):
        with a.pg.expect_file_chooser() as fc: a.pg.click("#memMerge")
        fc.value.set_files({"name": "harcama-verisi.json", "mimeType": "application/json", "buffer": text.encode()}); a.pg.wait_for_timeout(400)
    birlestir(yedek)
    eq(a.ev("Object.keys(statements).sort()"), ["2026-08-26", "2026-08-26|5678", "2026-09-26"], "eksik ekstre gelir")
    eq(a.ev("Object.keys(statements).map(k=>Math.round(reconDiff(k)*100))"), [0, 0, 0], "hepsi tutar, çift satır yok")
    eq(a.ev("[overrides[norm('SHELL ORNEK ANKARA TR')],budget.items.length,budget.items[0].amts[0].v,budget.pots[0].name,notes['E|x']]"), ["Ulaşım", 1, 8000, "Tatil", "#pazar"], "buradaki seçim kazanır")
    assert "işlem eklendi" in a.text("#toast"), a.text("#toast")
    n = a.ev("history.length"); birlestir(yedek); eq(a.ev("history.length"), n); assert "yeni bir şey yok" in a.text("#toast"), a.text("#toast")
    birlestir('{"type":"kategoriler","rules":""}'); assert "okunamadı" in a.text("#msg"); eq(a.ev("history.length"), n)
    a.ev("s=>{applyData(JSON.parse(s));budget.items=[];render()}", once); birlestir(yedek); a.pg.click("#undoBtn"); a.pg.wait_for_timeout(200)
    eq(a.ev("Object.keys(statements).length"), 2, "geri al")
    assert not a.errors, a.errors
    a.close()


@test
def excele_aktar(b, info):
    a = App(b); a.upload_many(["gun_a.pdf", "gun_b.pdf"]); a.ev("()=>{history.push({id:'E|f',date:'2026-09-01',desc:'=1+1',amt:40,manual:true})}"); a.screen("more")
    with a.pg.expect_download() as d: a.pg.click("#tbXls")
    eq(d.value.suggested_filename, "harcamalar.xlsx"); data = list(open(d.value.path(), "rb").read())
    w = a.ev("d=>{const w=XLSX.read(new Uint8Array(d),{type:'array'}),A=w.Sheets['İşlemler'],K=w.Sheets['Kategoriler'];return {n:w.SheetNames,rows:XLSX.utils.sheet_to_json(A,{header:1}),kat:XLSX.utils.sheet_to_json(K,{header:1}),f:Object.values(A).some(c=>c&&c.f)}}", data)
    eq(w["n"], ["İşlemler", "Kategoriler"]); eq(w["rows"][0][:5], ["Tarih", "Dönem", "Açıklama", "Kategori", "Tutar"])
    top = a.ev("history.filter(t=>t.kind!=='payment'&&!isUpcoming(t,'2026-09-28')).reduce((s,t)=>s+t.amt,0)")
    eq(round(sum(x[4] for x in w["rows"][1:]), 2), round(top, 2), "tutarlar"); eq(w["kat"][-1][-1], round(top, 2), "genel toplam")
    assert not any("TEŞEKKÜR" in x[2] for x in w["rows"][1:]), "ödemeler yok"; assert any(x[2] == "=1+1" for x in w["rows"][1:]) and not w["f"], "metin formüle dönüşmez"
    assert not a.errors, a.errors
    a.close()


@test
def birikim_yeni_gorunum(b, info):
    """Renkli üst alan, aylık kalan sütunları, birikim halkası ve hedef."""
    a = _butce_app(b); a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    eq(a.text("#bRate"), "Gelirin %61'i"); eq(a.ev("[1,3,6,9,10,20,40,60,90,100].map(ekI)"), ["i", "ü", "sı", "u", "u", "si", "ı", "ı", "ı", "ü"], "ekler")
    # üç parça üç ayrı renk, her nokta kendi parçasıyla aynı renkte (Naruto'da da)
    for th in ("light", "dark", "naruto"):
        a.ev("t=>{prefs.theme=t;applyPrefs()}", th)
        seg = a.ev("[...document.querySelectorAll('.flow i')].map(e=>getComputedStyle(e).backgroundColor)")
        dots = a.ev("['#bFixed small','#bCardKpi small','.bhero h2'].map(q=>getComputedStyle(document.querySelector(q),'::before').backgroundColor)")
        eq(len(set(seg)), 3, f"{th}: parçalar ayrı renk"); eq(dots, seg, f"{th}: noktalar parçalarla aynı renk")
    a.ev("()=>{prefs.theme='light';applyPrefs()}"); assert a.pg.is_visible("#gOpen"), "sıfırdan hedef açılabilir"
    eq(a.ev("[...document.querySelectorAll('.lchart button')].map(e=>e.dataset.lm)")[-4:], ["2026-09", "2026-10", "2026-11", "2026-12"], "son aylar ve 3 aylık tahmin")
    a.pg.click(".lchart [data-lm='2026-10']"); a.pg.wait_for_timeout(100); eq(a.ev("$('bMonth').value"), "2026-10", "sütun ayı seçer")
    assert "taksit" in a.text("#bStatus") and "₺1.688 harcama" in a.text("#bStatus"), a.text("#bStatus")
    a.pg.click("#bPrev"); a.pg.wait_for_timeout(100); eq(a.text("#bLeft"), "₺27.350", "‹ önceki ay")
    a.ev("()=>{budget.items[0].amts=[{from:'2026-01',v:16000}];render()}"); assert a.pg.locator(".lchart .sel.neg").count() == 1 and "aşıldı" in a.text("#bRate"), "açık veren ay çizginin altında"
    a.ev("()=>{budget.items[0].amts=[{from:'2026-01',v:45000}];budget.assets=[{id:'x',name:'Vadesiz',type:'TRY',qty:60000,upd:''}];render()}")
    eq(a.text("#gOpen"), "+ Kumbara"); a.pg.click("#gOpen"); a.pg.click("#gSave"); assert "Hedef tutarını" in a.text("#budget"); a.pg.fill("#gName", "Tatil"); a.pg.fill("#gTarget", "150.000"); a.pg.click("#gSave"); a.pg.wait_for_timeout(150)
    t = a.text("#goalBox"); assert "%0" in t and "₺150.000 kaldı" in t, t
    a.ev("()=>{const s=snapshot();applyData(JSON.parse(s));render()}"); eq(a.ev("budget.pots.map(g=>[g.name,g.target])"), [["Tatil",150000]])
    assert "Tatil" not in a.ev("shareSnapshot()"); a.pg.click("[data-edit-pot]"); a.pg.click("#gDel"); a.pg.wait_for_timeout(100); assert a.pg.is_visible("#gOpen")
    assert not a.errors, a.errors
    a.close()


@test
def aylik_biriktirme_hedefi(b, info):
    """Gelirin %… kadarı: hedef, kart sınırı, tuttu/eksik, aydan itibaren değişme, geri al, saklama, Özet."""
    a = _butce_app(b); a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100); W = lambda: a.pg.wait_for_timeout(120)
    eq(a.text("#sOpen"), "+ Her ay biriktir"); eq(a.pg.locator(".lcol em,.fmark,#sStreak").count(), 0, "hedef yokken işaret yok")
    # geçersiz yüzde kaydedilmez, vazgeç bir şey değiştirmez
    a.pg.click("#sOpen"); W(); eq(a.text("#sAmt"), "ayda ₺9.000", "45.000'in %20'si")
    for bad in ("0", "95", "abc", "", "-20"):
        a.pg.fill("#sPct", bad); a.pg.click("#sSave"); W(); assert "1 ile 90" in a.text(".sform"), bad; eq(a.ev("budget.save"), None, bad)
    a.pg.click("#sCancel"); W(); eq(a.ev("budget.save"), None, "vazgeç")
    # Ağustos'tan itibaren %20: 45.000 − 15.000 − 9.000 = 21.000 kart sınırı
    a.pg.select_option("#bMonth", "2026-08"); a.pg.click("#sOpen"); a.pg.click("[data-sp='10']"); W(); eq(a.text("#sAmt"), "ayda ₺4.500"); a.pg.click("[data-sp='20']"); a.pg.click("#sSave"); W()
    eq(a.ev("budget.save"), [{"from": "2026-08", "p": 20}]); eq(a.text("#bLeft"), "₺28.500", "hedef kalanı değiştirmez")
    eq(a.text("#sRow small"), "₺9.000 · harcama sınırı ₺21.000 · ₺19.500 pay var"); eq(a.text("#sState"), "Bütçe yeterli"); eq(a.text("#sStreak"), "2 ayın 0'ı tuttu")
    assert "sonrası" in a.text("#toast") and "%20'si" in a.text("#toast"), a.text("#toast")
    # Eylül'den itibaren %65: 29.250 hedef, 27.350 kalan → 1.900 eksik; Ağustos eskisi gibi
    a.pg.select_option("#bMonth", "2026-09"); a.pg.click("#sRow"); a.pg.fill("#sPct", "65"); a.pg.press("#sPct", "Enter"); W()
    eq(a.text("#sState"), "₺1.900 eksik"); eq(a.text("#sRow small"), "₺29.250 · harcama sınırı ₺750"); eq(a.text("#sStreak"), "2 ayın 0'ı tuttu")
    x = a.ev("()=>{const f=document.querySelector('.flow').getBoundingClientRect(),k=document.querySelector('.fmark').getBoundingClientRect();return (k.x+k.width/2-f.x-3)/(f.width-6)}"); assert abs(x - .35) < .01, x
    eq(a.ev("[...document.querySelectorAll('.lchart button')].filter(e=>e.querySelector('em')).map(e=>e.dataset.lm)"), ["2026-08", "2026-09", "2026-10", "2026-11", "2026-12"], "yalnızca hedefli aylar")
    a.pg.select_option("#bMonth", "2026-10"); W(); assert a.text("#sState").startswith("tahmini ₺"), a.text("#sState")
    a.pg.select_option("#bMonth", "2026-08"); W(); assert "%20" in a.text("#sRow") and a.text("#sState") == "Bütçe yeterli", a.text("#sRow")
    a.pg.select_option("#bMonth", "2026-07"); W(); assert a.pg.is_visible("#sOpen"), "önceki aylar etkilenmez"
    # sabit gider hedefe yer bırakmıyorsa kart sınırı yazılmaz
    a.ev("()=>{bView.month='2026-09';budget.save[1].p=70;render()}"); eq(a.text("#sRow small"), "₺31.500"); a.ev("()=>{budget.save[1].p=65;render()}")
    # Özet aynı sonucu gösterir
    a.screen("spend"); a.period("2026-09"); assert "₺45.000 gelirden · hedef ₺1.900 eksik" in a.text("#kpiLeft"), a.text("#kpiLeft")
    a.period("2026-08"); assert "hedef bütçeye sığıyor" in a.text("#kpiLeft"), a.text("#kpiLeft")
    # saklanır, paylaşımda yok; bozuk değerler ayıklanır, eski dosya açılır
    a.ev("()=>{const s=snapshot();applyData(JSON.parse(s));render()}"); eq(a.ev("budget.save"), [{"from": "2026-08", "p": 20}, {"from": "2026-09", "p": 65}])
    assert '"save"' not in a.ev("shareSnapshot()"); eq(a.ev("normBudget({save:[{from:'x',p:20},{from:'2026-01',p:95},{from:'2026-02',p:'15'},null]}).save"), [{"from": "2026-02", "p": 15}])
    eq(a.ev("['save' in normBudget({}),'save' in normBudget({save:'x'})]"), [False, False])
    # yedekle birleştirme: yalnızca burada hedef yoksa gelir
    yedek = a.ev("snapshot()"); a.ev("s=>{budget.save=[{from:'2026-06',p:5}];mergeRecord(JSON.parse(s))}", yedek); eq(a.ev("budget.save"), [{"from": "2026-06", "p": 5}], "buradaki kalır")
    a.ev("s=>{delete budget.save;mergeRecord(JSON.parse(s))}", yedek); eq(len(a.ev("budget.save")), 2, "eksikse eklenir")
    # kaldır ve geri al
    a.screen("budget"); a.pg.select_option("#bMonth", "2026-09"); a.pg.click("#sRow"); a.pg.click("#sDel"); W(); eq(a.ev("budget.save"), None); assert a.pg.is_visible("#sOpen")
    a.pg.click("#undoBtn"); W(); eq(a.text("#sState"), "₺1.900 eksik", "geri al")
    # ekstresi eksik geçmiş ayda "tuttu" denmez; gelir yoksa hiçbir şey görünmez
    a.ev("()=>{budget.save=[{from:'2026-01',p:20}];render()}"); a.ev("()=>{bView.month='2026-05';render()}"); assert a.pg.is_visible("#sRow") and a.pg.locator("#sState").count() == 0
    a.ev("()=>{budget.items=budget.items.filter(i=>i.kind!=='income');bView.month='2026-09';render()}"); eq(a.pg.locator("#sRow,#sOpen,.fmark").count(), 0, "gelir yok")
    assert not a.errors, a.errors
    a.close()


@test
def harcama_takvimi(b, info):
    a = App(b); a.import_("gun_a.pdf"); a.period("2026-08"); a.open_fold("calFold")
    D = a.ev("[...document.querySelectorAll('#cal .cday')].map(e=>e.dataset.day)"); eq([D[0], D[-1]], ["2026-07-27", "2026-08-26"], "dönem kesimden kesime")
    eq(a.ev("[...document.querySelectorAll('#cal .cday:not([disabled])')].map(e=>e.dataset.day)"), ["2026-08-02", "2026-08-03"], "taksit ve ödeme sayılmaz")
    a.pg.click("#cal [data-day='2026-08-02']"); a.pg.wait_for_timeout(100); t = a.text("#cal .calsel"); assert "MİGROS" in t and "₺1.000" in t, t
    a.pg.click("#cal [data-day='2026-08-02']"); a.pg.wait_for_timeout(100); eq(a.pg.locator("#cal .calsel").count(), 0, "ikinci dokunuş kapatır")
    assert not a.errors, a.errors
    a.close()


@test
def kart_ayrimi(b, info):
    a = App(b)
    a.import_("kart_a.pdf"); assert not a.pg.is_visible("#cardSel"), "tek kartta seçici yok"
    a.import_("kart_b.pdf")
    eq(a.ev("[...new Set(history.map(t=>t.card))].sort()"), ["1234", "5678"], "kartlar okunmalı")
    eq(a.ev("statements['2026-08-26'].card+statements['2026-08-20'].card"), "12345678", "ekstre başına kart")
    assert a.pg.is_visible("#cardSel"), "iki kartta seçici görünmeli"
    a.period("2026-08"); eq(a.total(), "₺2.000", "tüm kartlar")
    a.pg.click("#cardSel [data-card='1234']"); a.pg.wait_for_timeout(150)
    eq(a.total(), "₺1.500", "yalnızca 1234"); assert "Tutuyor" in a.ev("$('recon').textContent") and a.ev("document.querySelectorAll('#recon details').length") == 1
    a.pg.click("#cardSel [data-card='5678']"); a.pg.wait_for_timeout(150)
    eq(a.total(), "₺500", "yalnızca 5678"); a.ev("$('topFold').open=true"); assert "SINEMA" in a.text("#top") and "MIGROS" not in a.text("#top")
    a.pg.click("#cardSel [data-card='']"); a.pg.wait_for_timeout(150)
    eq(a.total(), "₺2.000", "tekrar tüm kartlar")
    # eski dosya / kartsız ekstre: seçici çıkmaz
    a.ev("()=>{applyData({history:[{id:'k1',date:'2026-08-01',stmt:'2026-08-26',desc:'ORNEK TR',amt:10}]});render()}")
    assert not a.pg.is_visible("#cardSel")
    assert not a.errors, a.errors
    a.close()


@test
def yazdirma_gorunumu(b, info):
    a = App(b); a.import_("arti.pdf")
    called = a.ev("()=>{window._p=0;window.print=()=>{window._p++};return 0}")
    a.screen("more"); a.pg.click("#tbPrint"); eq(a.ev("window._p"), 1, "Yazdır düğmesi print çağırmalı")
    a.pg.emulate_media(media="print")
    css = lambda sel, prop: a.ev(f"getComputedStyle(document.querySelector('{sel}')).{prop}")
    eq(css("body", "backgroundColor"), "rgb(255, 255, 255)", "baskıda beyaz zemin")
    eq(css("#toolbar", "display"), "none", "araç çubuğu gizli")
    eq(css("#tabs", "display"), "none", "sekmeler baskıda yok")
    eq(css("#rulesFold", "display"), "none", "kurallar baskıda yok")
    assert css("body", "color") != "rgb(233, 237, 235)", "koyu tema rengi baskıda kalmamalı"
    a.ev("window.dispatchEvent(new Event('beforeprint'))")
    assert a.ev("document.getElementById('monthsFold').open && document.getElementById('allFold').open"), "yazdırırken bölümler açılmalı"
    eq(css(".scroll", "maxHeight"), "none", "liste tam uzunlukta")
    a.ev("window.dispatchEvent(new Event('afterprint'))")
    assert not a.ev("document.getElementById('allFold').open"), "sonra eski durum"
    a.pg.emulate_media(media="screen")
    eq(css("#toolbar", "display") != "none", True, "ekranda görünür")
    assert not a.errors, a.errors
    a.close()


def _rules_app(b):
    a = App(b); a.ev("h=>{applyData({history:h});render()}", _pide_history()); a.open_fold("rulesFold")
    return a


def _card(a, name):
    row = a.pg.locator(f"#rulesEd .rcard[data-k='{name}'] button.rhead")
    if row.get_attribute("aria-expanded") != "true": row.click(); a.pg.wait_for_timeout(100)


@test
def kural_duzenleyici_ekle_sil(b, info):
    a = _rules_app(b)
    assert a.pg.locator("#rulesEd .rcard").count() >= 10, "kategori kartları listelenmeli"
    eq(a.ev("categorize('ZZYX DUKKANI ANKARA TR')"), "Diğer")
    _card(a, "Market")
    a.pg.fill("input[data-addkey='Market']", "zzyx dukkani, ikinci yer"); a.pg.keyboard.press("Enter"); a.pg.wait_for_timeout(150)
    eq(a.ev("categorize('ZZYX DUKKANI ANKARA TR')"), "Market", "yeni kelime kategoriyi değiştirmeli")
    line = [l for l in a.ev("$('rules').value").split("\n") if l.startswith("Market:")][0]
    assert "ZZYX DUKKANI" in line and "IKINCI YER" in line, line
    assert "ZZYX DUKKANI" in json.loads(a.ev("snapshot()"))["rules"], "dosyaya yazılmalı"
    a.pg.locator("#rulesEd .rcard[data-k='Market'] .kchip").filter(has_text="ZZYX DUKKANI").locator("button.kx").click(); a.pg.wait_for_timeout(150)
    eq(a.ev("categorize('ZZYX DUKKANI ANKARA TR')"), "Diğer", "silince eski hâl")
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(150)
    eq(a.ev("categorize('ZZYX DUKKANI ANKARA TR')"), "Market", "geri al kelimeyi döndürmeli")
    # varsayılan bir kelimeyi silince yeniden açınca geri gelmemeli
    a.pg.locator("#rulesEd .rcard[data-k='Market'] .kchip").filter(has_text="MIGROS").first.locator("button.kx").click(); a.pg.wait_for_timeout(150)
    data = json.loads(a.ev("snapshot()")); assert "Market|MIGROS" in data["removedDefaults"], data["removedDefaults"]
    a.ev("d=>{applyData(d);render()}", data)
    assert "MIGROS" not in [l for l in a.ev("$('rules').value").split("\n") if l.startswith("Market:")][0], "silinen varsayılan geri gelmemeli"
    assert not a.errors, a.errors
    a.close()


@test
def kural_duzenleyici_cakisma_ve_tasi(b, info):
    a = _rules_app(b)
    src = [l for l in a.ev("$('rules').value").split("\n") if "MIGROS" in l][0].split(":")[0]
    _card(a, "Faturalar")
    a.pg.fill("input[data-addkey='Faturalar']", "migros"); a.pg.keyboard.press("Enter"); a.pg.wait_for_timeout(150)
    assert f'"{src}"' in a.text("#rulesEd .rcard[data-k='Faturalar'] .rmsg"), a.text("#rulesEd")
    eq(a.ev("categorize('MIGROS ANKARA TR')"), src, "çakışmada ekleme yapılmamalı")
    a.pg.click("#rulesEd [data-move]"); a.pg.wait_for_timeout(150)
    eq(a.ev("categorize('MIGROS ANKARA TR')"), "Faturalar", "taşınınca yeni kategori")
    assert "MIGROS" not in [l for l in a.ev("$('rules').value").split("\n") if l.startswith(src + ":")][0]
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(150)
    eq(a.ev("categorize('MIGROS ANKARA TR')"), src, "geri al taşımayı geri almalı")
    assert not a.errors, a.errors
    a.close()


@test
def kural_duzenleyici_kategori_yeniden_adlandir_sil(b, info):
    a = _rules_app(b)
    a.ev("()=>{overrides[norm('ORNEK BUTIK')]='Kafe ve restoran';excluded.add('Kafe ve restoran');render()}")
    _card(a, "Kafe ve restoran")
    a.pg.fill("#rulesEd input[data-rename='Kafe ve restoran']", "Yeme içme"); a.pg.keyboard.press("Enter"); a.pg.wait_for_timeout(200)
    eq(a.ev("overrides[norm('ORNEK BUTIK')]"), "Yeme içme", "override değeri güncellenmeli")
    eq(a.ev("[...excluded]"), ["Yeme içme"], "hariç tutulan ad güncellenmeli")
    assert a.ev("$('rules').value").count("Yeme içme:") == 1 and "Kafe ve restoran:" not in a.ev("$('rules').value")
    data = json.loads(a.ev("snapshot()")); assert "Kafe ve restoran|*" in data["removedDefaults"]
    a.ev("d=>{applyData(d);render()}", data)
    assert "Kafe ve restoran:" not in a.ev("$('rules').value"), "eski ad varsayılanlarla geri gelmemeli"
    a.pg.click("#addCat") if False else None
    _card(a, "Yeme içme")
    a.pg.on("dialog", lambda d: d.accept())
    a.pg.locator("#rulesEd .rcard[data-k='Yeme içme'] [data-delcat]").click(); a.pg.wait_for_timeout(200)
    assert "Yeme içme" not in a.ev("$('rules').value"), "kategori silinmeli"
    eq(a.ev("overrides[norm('ORNEK BUTIK')]"), None, "kategoriye bağlı override temizlenmeli")
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(200)
    assert "Yeme içme:" in a.ev("$('rules').value") and a.ev("overrides[norm('ORNEK BUTIK')]") == "Yeme içme", "geri al hepsini döndürmeli"
    # özel ad ve çift ad reddedilir, yeni kategori eklenir
    a.pg.fill("#newCat", "Diğer"); a.pg.click("#addCat"); a.pg.wait_for_timeout(100)
    assert "özel bir kategori" in a.text("#rulesEd"), a.text("#rulesEd")
    a.pg.fill("#newCat", "Hobi"); a.pg.fill("#newKey", "ornekhobi, oyuncak"); a.pg.click("#addCat"); a.pg.wait_for_timeout(200)
    eq(a.ev("categorize('ORNEKHOBI TR')"), "Hobi", "yeni kategori kuralı çalışmalı")
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(150)
    assert "Hobi:" not in a.ev("$('rules').value"), "tek geri al kategoriyi ve kelimeleri birlikte kaldırmalı"
    assert not a.errors, a.errors
    a.close()


@test
def kural_duzenleyici_arama_ve_dene(b, info):
    a = _rules_app(b)
    a.pg.fill("#rq", "migros"); a.pg.wait_for_timeout(150)
    assert 1 <= a.pg.locator("#rulesEd .rcard").count() <= 3, "yalnızca eşleşen kategoriler"
    assert a.pg.is_visible("#rulesEd .kchip.hit"), "eşleşen kelime vurgulanmalı"
    a.pg.fill("#rq", "yokyokyok"); a.pg.wait_for_timeout(150)
    assert "Eşleşen kategori ya da anahtar kelime yok" in a.text("#rulesEd")
    a.pg.fill("#rq", "")
    a.pg.fill("#rtest", "MIGROS ANKARA TR"); a.pg.wait_for_timeout(150)
    t = a.text("#rtestRes"); assert "MIGROS" in t and "eşleşti" in t, t
    a.pg.fill("#rtest", "TAMAMEN BILINMEYEN YER"); a.pg.wait_for_timeout(150)
    assert "Diğer" in a.text("#rtestRes") and "eşleşen anahtar kelime yok" in a.text("#rtestRes")
    a.ev("()=>{overrides[norm('ORNEK BUTIK')]='Giyim';render()}")
    a.pg.fill("#rtest", "ORNEK BUTIK"); a.pg.wait_for_timeout(150)
    assert "Kendi seçiminiz" in a.text("#rtestRes") and "Giyim" in a.text("#rtestRes"), a.text("#rtestRes")
    assert not a.errors, a.errors
    a.close()


@test
def kural_duzenleyici_metin_ve_varsayilan(b, info):
    a = _rules_app(b)
    a.pg.click("#rulesText > summary")
    a.ev("()=>{$('rules').value+='\\nHobi: ORNEKHOBI'}"); a.pg.click("#reapply"); a.pg.wait_for_timeout(200)
    assert a.pg.locator("#rulesEd .rcard[data-k='Hobi']").count() == 1, "metin değişikliği kartlara yansımalı"
    a.pg.locator("#rulesEd .rcard[data-k='Market'] button.rhead").click(); a.pg.wait_for_timeout(100)
    a.pg.locator("#rulesEd .rcard[data-k='Market'] .kchip").first.locator("button.kx").click(); a.pg.wait_for_timeout(150)
    n_before = len(a.ev("$('rules').value")); assert a.ev("removedDefaults.size") == 1
    a.pg.click("#completeDef"); a.pg.wait_for_timeout(200)
    eq(a.ev("removedDefaults.size"), 0, "tamamla, silinen varsayılanları geri getirir")
    assert len(a.ev("$('rules').value")) > n_before and "Hobi: ORNEKHOBI" in a.ev("$('rules').value"), "özel kurallar korunmalı"
    eq(a.ev("[Object.keys(overrides).length, typeof notes, dismissed.size]"), [0, "object", 0])
    # eski dosya (removedDefaults yok) açılır
    a.ev("()=>{applyData({history:[],rules:'Market: MIGROS'});render()}")
    assert "MIGROS" in a.ev("$('rules').value")
    assert not a.errors, a.errors
    a.close()



@test
def ag_kilidi_baglantiya_izin_vermez(b, info):
    a = App(b)
    # Bu adresler sayfa içinde cevap verir: "kapalı" çıkan istek ağ yüzünden değil, ağ kilidi (CSP) yüzünden kapalıdır
    for host in ["https://example.com/**", "https://baska.pages.dev/**", "https://cdn.jsdelivr.net/**", "https://latest.currency-api.pages.dev/**"]:
        a.pg.route(host, lambda r: r.fulfill(status=200, headers=CORS, json=KUR))
    urls = ['https://example.com/', 'data:text/plain,x', 'https://baska.pages.dev/x', 'https://cdn.jsdelivr.net/npm/x',
            RATE_JSD.replace("usd.json", "eur.json"), RATE_PAGES.replace("usd.json", "eur.json"),
            "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/", *RATE_URLS]
    blocked = a.ev("""async urls => {
      const out = [];
      for (const u of urls) {
        try { await fetch(u, {credentials: 'omit'}); out.push('açık'); } catch (e) { out.push('kapalı'); }
      }
      try { const x = new XMLHttpRequest(); x.open('GET', 'https://example.com/', false); x.send(); out.push('açık'); }
      catch (e) { out.push('kapalı'); }
      return out;
    }""", urls)
    eq(blocked, ["kapalı"] * 7 + ["açık"] * 2 + ["kapalı"], "fetch/XHR engellenmeli (iki kur dosyası dışında her yer kapalı)")
    csp = a.ev("document.querySelector('meta[http-equiv=Content-Security-Policy]').content")
    assert f"connect-src {RATE_JSD} {RATE_PAGES};" in csp and "*" not in csp, csp
    a.import_("arti.pdf")  # kilit varken PDF okuma (eval + blob worker) çalışmalı
    assert "₺" in a.total(), a.total()
    a.close()


@test
def pwa_internetsiz_acilir_ve_guncellenir(b, info):
    import shutil
    import threading
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
    root = os.path.abspath(os.path.join(HERE, ".."))
    site = os.path.join(OUT, "site")
    shutil.rmtree(site, ignore_errors=True)
    os.makedirs(site)
    for name in ["index.html", "sw.js", "manifest.webmanifest", "icons"]:
        (shutil.copytree if os.path.isdir(os.path.join(root, name)) else shutil.copy)(os.path.join(root, name), os.path.join(site, name))

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a): pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=site))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    ctx = b.new_context()
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    try:
        pg.goto(url)
        pg.evaluate("navigator.serviceWorker.ready")
        pg.reload()
        assert pg.evaluate("!!navigator.serviceWorker.controller"), "sayfa service worker'a bağlanmalı"
        man = pg.evaluate("fetch('manifest.webmanifest').then(r=>r.json()).catch(()=>null)")
        eq(man, None, "sayfanın kendisi manifest'i bile fetch edememeli (ağ kilidi)")

        # İnternet varken yeni sürüm hemen gelir
        html = open(os.path.join(site, "index.html"), encoding="utf-8").read()
        open(os.path.join(site, "index.html"), "w", encoding="utf-8").write(html.replace("<title>Harcama Analizi", "<title>YENİ Harcama Analizi", 1))
        st = os.stat(os.path.join(site, "index.html")); os.utime(os.path.join(site, "index.html"), (st.st_atime, st.st_mtime + 5))  # sunucu saniye çözünürlüklü
        pg.reload()
        assert pg.title().startswith("YENİ"), pg.title()

        # Sunucu kapanınca (internet yok) kayıtlı son sürüm açılır ve PDF okunur
        srv.shutdown(); srv.server_close()
        ctx.set_offline(True)
        pg.reload()
        assert pg.title().startswith("YENİ"), pg.title()
        pg.wait_for_function("window.libsReady && typeof pdfToRows==='function'")
        pg.evaluate("window.libsReady")
        pg.evaluate("document.getElementById('drop').classList.remove('hide')")
        pg.set_input_files("#file", f("arti.pdf"))
        pg.wait_for_function("!document.getElementById('setup').classList.contains('hide')", timeout=20000)

        # Önbellekte yalnızca uygulama dosyaları var
        cached = pg.evaluate("""async () => {
          const out = [];
          for (const k of await caches.keys()) for (const r of await (await caches.open(k)).keys()) out.push(new URL(r.url).pathname);
          return out.sort();
        }""")
        eq(cached, sorted(["/", "/manifest.webmanifest", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/apple-touch-icon.png"]), "önbellek içeriği")
        assert not errors, errors
    finally:
        ctx.close()
        try: srv.shutdown(); srv.server_close()
        except Exception: pass


@test
def ay_sonu_kesim_kaymasi(b, info):
    a = App(b)
    a.import_("kayma_ocak.pdf")
    eq(a.ev("history.filter(t=>t.inst&&t.inst.n===3).map(t=>[periodKey(t),t.est])"), [["2026-02", "future"]], "yalnız Ocak varken 3/6 Şubat'a tahmin edilmeli")
    a.import_("kayma_subat.pdf"); a.import_("kayma_mart.pdf")
    eq(a.ev("history.filter(t=>t.inst&&t.inst.n===3).map(t=>[periodKey(t),!!t.est])"), [["2026-02", False]], "tahmin gerçekle değişmeli, kopya yok")
    opts = a.ev("[...document.querySelectorAll('#period option')].map(o=>o.value).filter(v=>/^\\d{4}-\\d{2}$/.test(v))")
    for m in ["2026-01", "2026-02", "2026-03"]:
        eq(opts.count(m), 1, f"{m} dönemi bir kez")
    eq(a.ev("document.querySelector('#period option[value=\"2026-02\"]').textContent"), "Şubat 2026 ekstresi", "seçicide kısa ad")
    a.period("2026-02"); assert a.text("#range").startswith("Kesim 01.03.2026 · "), a.text("#range")  # 1 Mart kesimi Şubat dönemi
    for m, v in [("2026-01", "₺1.300"), ("2026-02", "₺1.200"), ("2026-03", "₺1.400")]:
        a.period(m); eq(a.total(), v, f"{m} toplamı")
        eq(a.ev("document.querySelectorAll('#recon details').length"), 1, f"{m} tek ekstre kontrolü")
        assert "Tutuyor" in a.ev("$('recon').textContent"), (m, a.ev("$('recon').textContent"))
    eq(a.ev("history.filter(t=>t.inst).map(t=>[t.inst.n,periodKey(t)]).sort((x,y)=>x[0]-y[0])"),
       [[1, "2025-12"], [2, "2026-01"], [3, "2026-02"], [4, "2026-03"], [5, "2026-04"], [6, "2026-05"]], "her dönemde tek taksit, doğru ay")
    a.period("2026-03")
    eq(a.ev("document.querySelector('#cats .cat[data-k=\"Taksitler\"] .delta')"), None, "Mart taksiti Şubat'la aynı: rozet yok")
    assert not a.errors, a.errors
    a.close()


# ---------------------------------------------------------------- PDF ayrıştırma sınır durumları
def _real_rows(a):
    return a.ev("history.filter(t=>!t.est).map(t=>({d:t.date,desc:t.desc,amt:t.amt,kind:t.kind||'',note:t.note||'',inst:t.inst?t.inst.n+'/'+t.inst.m:''}))")


@test
def pdf_dovizli_islemde_tl_tutar_alinir(b, info):
    a = App(b); a.import_("dovizli.pdf")
    rows = {r["desc"]: r for r in _real_rows(a)}
    eq(sorted(r["amt"] for r in rows.values()), [100, 405, 1012.5, 1620], "TL tutarlar (döviz tutarı değil)")
    eq(sorted(rows), ["AMAZON ORNEK LU", "BOOKING ORNEK NL", "ORNEK MARKET ANKARA TR", "ORNEK YAZILIM IE"], "açıklamada döviz kodu kalmamalı")
    assert "25,00 USD" in rows["AMAZON ORNEK LU"]["note"], rows["AMAZON ORNEK LU"]
    assert "Tutuyor" in _recon(a), _recon(a)
    assert not a.errors, a.errors
    a.close()


@test
def pdf_yilsiz_tarihlerde_yil_kesime_gore_cozulur(b, info):
    a = App(b); a.load("yilsiz_ocak.pdf")
    src = a.text("#stmtSrc"); assert "uyumsuz" not in src and "Dosyadan okundu" in src, src
    a.pg.click("#run"); a.pg.wait_for_timeout(150)
    eq(sorted(r["d"] for r in _real_rows(a)), ["2025-12-28", "2025-12-30", "2026-01-05", "2026-01-12"], "Aralık işlemleri önceki yılda")
    assert "Tutuyor" in _recon(a, "2026-01"), _recon(a, "2026-01")
    a.close()


@test
def pdf_vade_cumlesi_islem_sayilmaz(b, info):
    a = App(b); a.load("vade_cumlesi.pdf")
    src = a.text("#stmtSrc"); assert "uyumsuz" not in src and "Dosyadan okundu" in src, src
    a.pg.click("#run"); a.pg.wait_for_timeout(150)
    rows = _real_rows(a); eq(sorted(r["desc"] for r in rows), ["MIGROS ORNEK", "SHELL ORNEK"], "yalnızca gerçek işlemler")
    eq(sum(r["amt"] for r in rows), 300, "toplam")
    assert "Tutuyor" in _recon(a), _recon(a)
    a.close()


@test
def pdf_isaret_sutunu_silinmez(b, info):
    a = App(b); a.import_("isaret_ba.pdf")
    kinds = {r["desc"]: (r["kind"], r["amt"]) for r in _real_rows(a)}
    eq(kinds["ZARA ORNEK IADE"], ("refund", -50), "A = alacak: iade")
    eq(kinds["HESABINIZDAN ODEME"][0], "payment", "A = alacak: ödeme")
    eq(kinds["MIGROS ORNEK"], ("", 100), "B = borç: harcama")
    assert "Tutuyor" in _recon(a), _recon(a)
    a.close()
    a = App(b); a.import_("isaret_eksi.pdf")
    eq(a.ev("history.filter(t=>t.kind==='refund').length"), 4, "ayrı '-' sütunu iade olarak okunmalı")
    assert "Tutuyor" in _recon(a), _recon(a)
    a.close()


@test
def pdf_saat_kucuk_harfli_ay_ve_taksit_bicimleri(b, info):
    a = App(b); a.import_("kucuk_ayrintilar.pdf")
    rows = _real_rows(a)
    eq(len(rows), 5, "küçük harfli aylı satır da okunmalı")
    descs = [r["desc"] for r in rows if "MIGROS" in r["desc"]]
    eq(descs, ["MIGROS ORNEK ANKARA TR"] * 2, "saat açıklamada kalmamalı")
    eq(a.ev("[...new Set(history.filter(t=>/MIGROS/.test(t.desc)).map(t=>merchantKey(t.desc)))]"), ["migros"], "aynı yer tek yer sayılmalı")
    eq(sorted((r["desc"], r["inst"]) for r in rows if r["inst"]), [("GIYIM ORNEK TR", "2/3"), ("TEKNO ORNEK TR", "2/3")], "(2/3) ve alt satırdaki '2/3 Taksit'")
    assert "(2/3)" not in " ".join(r["desc"] for r in rows)
    eq(a.ev("history.find(t=>t.desc==='KAFE ORNEK ISTANBUL TR').date"), "2026-07-26", "küçük harfli ay")
    assert "Tutuyor" in _recon(a), _recon(a)
    a.close()


# ---------------------------------------------------------------- Grafik altındaki listeden düzenleme
def _liste_app(b):
    H = _pide_history() + [
        {"id": "t1", "date": "2026-08-05", "stmt": "2026-08-26", "desc": "ORNEK ELEKTRONIK TR", "amt": 500, "inst": {"n": 1, "m": 3, "total": 1500}},
        {"id": "r1", "date": "2026-08-06", "stmt": "2026-08-26", "desc": "ORNEK IADE TR", "amt": -100, "kind": "refund"},
        {"id": "u1", "date": "2026-08-07", "stmt": "2026-08-26", "desc": "ZZQ BILINMEYEN YER TR", "amt": 70},
        {"id": "u2", "date": "2026-08-21", "stmt": "2026-08-26", "desc": "ZZQ BILINMEYEN YER ANKARA TR", "amt": 30}]
    a = App(b); a.ev("h=>{applyData({history:h});render()}", H); a.period("2026-08")
    return a


def _ac(a, name):
    row = a.pg.locator(f"#cats .cat[data-k='{name}'] button.row")
    if row.get_attribute("aria-expanded") != "true": row.click(); a.pg.wait_for_timeout(120)


@test
def liste_icinden_kategori_duzenleme(b, info):
    a = _liste_app(b)
    sel = lambda c: a.pg.locator(f"#cats .cat[data-k='{c}'] .catlist .rowcat .catbtn")
    # kapalıyken hiçbir seçici yok
    eq(a.ev("document.querySelectorAll('#cats .rowcat').length"), 0, "kapalı listede seçici yok")
    # 1) Kafe: aynı açıklamalı iki satır birlikte taşınır
    _ac(a, "Kafe ve restoran"); eq(sel("Kafe ve restoran").count(), 3, "her satırın altında seçici")
    sel("Kafe ve restoran").nth(0).click(); a.pg.wait_for_timeout(100)
    assert a.pg.is_visible("#sheet .sheetbox"), "kategori penceresi açılmalı"
    eq(a.ev("document.querySelector('#sheet .pk.on').dataset.cat"), "Kafe ve restoran", "şimdiki kategori işaretli")
    eq(a.ev("document.activeElement.dataset.cat"), "Kafe ve restoran", "odak seçili kategoride")
    a.pg.keyboard.press("Escape"); a.pg.wait_for_timeout(100)
    assert not a.pg.is_visible("#sheet .sheetbox"), "Esc kapatmalı"
    eq(a.ev("overrides[norm('EGE PIDE SALONU ANKARA TR')]"), None, "vazgeçince değişiklik yok")
    a.pick_cat(sel("Kafe ve restoran").nth(0), "Market")
    eq(a.ev("overrides[norm('EGE PIDE SALONU ANKARA TR')]"), "Market", "seçim override olarak yazılmalı")
    eq(sel("Kafe ve restoran").count(), 1, "taşınan satırlar Kafe listesinden kalkmalı")
    assert "₺540" in a.text("#cats .cat[data-k='Kafe ve restoran'] button.row") and "₺3.320" in a.text("#cats .cat[data-k='Market'] button.row"), a.text("#cats")
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(200)
    eq(sel("Kafe ve restoran").count(), 3, "Geri al satırları döndürmeli")
    # 2) Taksitler: seçici var, satır Taksitler'de kalır, alt kategori değişir
    _ac(a, "Taksitler"); eq(sel("Taksitler").count(), 1)
    a.pick_cat(sel("Taksitler").nth(0), "Market")
    eq(sel("Taksitler").count(), 1, "taksit satırı Taksitler'de kalmalı")
    eq(a.ev("categorize('ORNEK ELEKTRONIK TR')"), "Market", "alt kategori güncellenmeli")
    eq(sel("Taksitler").nth(0).inner_text().strip(" ▾\n"), "Market", "seçici yeni alt kategoriyi göstermeli")
    # 3) İadeler: seçici yok
    _ac(a, "İadeler ve indirimler"); eq(sel("İadeler ve indirimler").count(), 0, "iadede seçici olmamalı")
    assert not a.errors, a.errors
    a.close()


@test
def liste_icinden_diger_icin_kural_onerisi(b, info):
    a = _liste_app(b)
    _ac(a, "Diğer")
    blk = a.pg.locator("#cats .cat[data-k='Diğer'] .catlist")
    eq(blk.locator(".kwsug").count(), 2, "iki farklı yer, ikisinde de kural önerisi")
    eq(blk.locator("input[data-kw]").first.input_value(), "ZZQ BİLİNMEYEN", "önerilen anahtar kelime")
    assert blk.locator("input[data-asrule]").first.is_checked(), "varsayılan işaretli"
    blk.locator("select").first.select_option("Market"); a.pg.wait_for_timeout(200)
    assert "ZZQ BİLİNMEYEN" in [l for l in a.ev("$('rules').value").split("\n") if l.startswith("Market:")][0], "kural eklenmeli"
    eq(a.ev("categorize('ZZQ BILINMEYEN YER ANKARA TR')"), "Market", "aynı yerin diğer işlemi de kategorilenir")
    eq(a.ev("Object.keys(overrides).filter(k=>/ZZQ/.test(k)).length"), 0, "kural varken override gerekmez")
    assert a.pg.locator("#cats .cat[data-k='Diğer']").count() == 0, "Diğer boşalınca satır kalkmalı"
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(200)
    eq(a.ev("categorize('ZZQ BILINMEYEN YER ANKARA TR')"), "Diğer", "Geri al kuralı kaldırmalı")
    # işaret kaldırılırsa yalnızca bu açıklama için seçim
    _ac(a, "Diğer"); blk = a.pg.locator("#cats .cat[data-k='Diğer'] .catlist")
    blk.locator("input[data-asrule]").first.uncheck(); blk.locator("select").first.select_option("Market"); a.pg.wait_for_timeout(200)
    eq(a.ev("categorize('ZZQ BILINMEYEN YER ANKARA TR')"), "Diğer", "öbür açıklama etkilenmemeli")
    assert a.ev("Object.keys(overrides).some(k=>/ZZQ BILINMEYEN YER TR/.test(k))"), "override yazılmalı"
    assert not a.errors, a.errors
    a.close()


# ---------------------------------------------------------------- yıllık özet ve kategori trendleri
def _yil_app(b):
    """2025-07…2025-12 ve 2026-01…2026-09 dönemleri; iki kart (Kafe 2026 satırları 5678'de)."""
    H, i = [], 0
    def add(m, desc, amt, card="1234", **kw):
        nonlocal i; H.append({"id": f"y{i}", "date": m + "-10", "stmt": m + "-26", "desc": desc, "amt": amt, "card": card, **kw}); i += 1
    for m in ["2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12"]:
        add(m, "MİGROS ANKARA TR", 1000)
    for m in ["2025-07", "2025-08", "2025-09"]:
        add(m, "ORNEK KAFE TR", 200)
    for k in range(1, 10):
        add(f"2026-{k:02d}", "MİGROS ANKARA TR", 1500)
    for m in ["2026-07", "2026-08", "2026-09"]:
        add(m, "ORNEK KAFE TR", 300, card="5678")
    add("2026-03", "FAIZ TUTARI", 120); add("2026-03", "BSMV", 18)
    add("2026-05", "ORNEK ELEKTRONIK TEKNOSA", 6000)
    add("2026-06", "ORNEK IADE TR", -250, kind="refund")
    add("2026-09", "ORNEK MOBILYA IKEA", 400, inst={"n": 1, "m": 2, "total": 800})   # 2/2 gelecekte: sayılmaz
    a = App(b); a.ev("h=>{applyData({history:h});render()}", H)
    return a


@test
def yillik_ozet(b, info):
    a = _yil_app(b)
    eq(a.ev("$('yearFold').open"), False, "varsayılan kapalı")
    eq(a.text("#yearCount"), "(2 yıl)", "başlıkta yıl sayısı")
    a.open_fold("yearFold")
    eq(a.ev("document.querySelector('#yearSum select').value"), "2026", "varsayılan son yıl")
    t = a.text("#yearSum")
    for s in ["₺20.688", "9 dönem", "₺2.299", "₺7.500", "₺1.250", "ORNEK ELEKTRONIK TEKNOSA", "₺6.000", "₺138", "₺400", "₺250", "₺5.800", "▲ %61"]:
        assert s in t, f"{s!r} yıllık özette yok:\n{t}"
    eq(a.total(), "₺27.288", "tüm zamanlar = 2025 (6.600) + 2026 (20.688)")
    # kategori tablosu: Market dönem başına 1.500, geçen yıl 1.000 → ▲ %50; Kafe dönem başına aynı (100) → rozet yok
    rows = a.pg.locator("#yearSum tr[data-k='Market']")
    eq(rows.count(), 1, "Market satırı")
    rt = rows.inner_text(); assert "₺13.500" in rt and "▲ %50" in rt, rt
    assert "▲" not in a.pg.locator("#yearSum tr[data-k='Kafe ve restoran']").inner_text()
    eq(a.pg.locator("#yearSum tr[data-k='İadeler ve indirimler']").count(), 0, "iadeler kategori tablosunda değil")
    # en çok harcanan yerler: 5 yer, ilki MİGROS; tıklayınca analiz bir kez açılır
    eq(a.pg.locator("#yearSum .ytop [data-an]").count(), 5, "5 yer")
    a.ev("()=>{window.__an=0;const o=openAnalysis;window.openAnalysis=d=>{window.__an++;o(d)}}")
    a.pg.locator("#yearSum .ytop [data-an]").first.click(); a.pg.wait_for_timeout(150)
    eq(a.ev("window.__an"), 1, "analiz tek sefer açılmalı"); eq(a.ev("$('q').value"), "migros", "analiz MİGROS için")
    eq(a.ev("document.body.dataset.tab"), "spend", "analiz Özet ekranında açılır")
    # yıl değişince
    a.screen("trend"); a.pg.select_option("#yearSum select", "2025"); a.pg.wait_for_timeout(100)
    t = a.text("#yearSum"); assert "₺6.600" in t and "6 dönem" in t and "₺1.100" in t, t
    assert "aynı dönemleri" not in t, "önceki yıl yoksa karşılaştırma yok"
    eq(a.ev("$('yearFold').open"), True, "yeniden çizimde açık kalmalı")
    # kategori çıkarma ve kart süzgeci
    a.pg.select_option("#yearSum select", "2026"); a.ev("()=>{excluded.add('Elektronik');render()}")
    t = a.text("#yearSum"); assert "₺14.688" in t and "Elektronik" in t and "dahil değil" in t, t
    a.ev("()=>{excluded.clear();render()}")
    a.pg.click("#cardSel [data-card='5678']"); a.pg.wait_for_timeout(100)
    assert "₺900" in a.text("#yearSum"), a.text("#yearSum")
    a.close()


@test
def kategori_trendleri(b, info):
    a = _yil_app(b)
    eq(a.ev("$('trendFold').open"), False, "varsayılan kapalı")
    eq(a.text("#trendCount"), "(5 kategori)", "başlıkta kategori sayısı")
    a.open_fold("trendFold")
    eq(a.ev("[...document.querySelectorAll('#trends .trend')].map(e=>e.dataset.k)"),
       ["Market", "Elektronik", "Kafe ve restoran", "Taksitler", "Faiz ve ücretler"], "pencere toplamına göre sıra, iadeler yok")
    m = "#trends .trend[data-k='Market']"
    eq(a.pg.locator(m + " .tbars span").count(), 12, "son 12 dönem")
    eq(a.pg.locator("#trends .trend[data-k='Kafe ve restoran'] .tbars span").count(), 12, "boş dönemler de çubuk")
    mt = a.text(m); assert "₺16.500" in mt and "₺1.375" in mt and "%9" in mt, mt
    assert "₺1.500" in a.ev(f"document.querySelector(\"{m} .tbars span:last-child\").title")
    a.period("2026-05")
    eq(a.pg.locator(m + " .tbars span").count(), 11, "pencere seçili dönemde biter")
    assert a.ev(f"document.querySelector(\"{m} .tbars span:last-child\").classList.contains('on')"), "seçili dönem vurgulu"
    a.ev("()=>{excluded.add('Elektronik');render()}")
    eq(a.pg.locator("#trends .trend[data-k='Elektronik']").count(), 0, "çıkarılan kategori yok")
    eq(a.ev("$('trendFold').open"), True, "yeniden çizimde açık kalmalı")
    a.close()


# ---------------------------------------------------------------- Birikim ve bütçe
def _butce_app(b, budget=True):
    """2026-06…09 MİGROS 1.500/dönem; Eylül'de kartla ödenen aidat 750 ve 2 taksitlik IKEA (2/2 Ekim'de planlı)."""
    H = [{"id": f"m{i}", "date": m + "-10", "stmt": m + "-26", "desc": "MİGROS ANKARA TR", "amt": 1500}
         for i, m in enumerate(["2026-06", "2026-07", "2026-08", "2026-09"])]
    H += [{"id": "a1", "date": "2026-09-05", "stmt": "2026-09-26", "desc": "ORNEK SITE AIDAT", "amt": 750},
          {"id": "t1", "date": "2026-09-26", "stmt": "2026-09-26", "pdate": "2026-09-03", "desc": "ORNEK MOBILYA IKEA", "amt": 400,
           "inst": {"n": 1, "m": 2, "total": 800}}]
    B = {"items": [
        {"id": "i1", "kind": "income", "name": "Maaş", "amts": [{"from": "2026-01", "v": 40000}, {"from": "2026-08", "v": 45000}]},
        {"id": "e1", "kind": "expense", "name": "Kira", "amts": [{"from": "2026-01", "v": 15000}]},
        {"id": "e2", "kind": "expense", "name": "Aidat", "amts": [{"from": "2026-01", "v": 750}], "card": True}]}
    a = App(b)
    a.ev("([h,bd])=>{applyData(bd?{history:h,budget:bd}:{history:h});render()}", [H, B if budget else None])
    return a


def _row(a, m):
    return a.pg.locator(f"#budget tr[data-m='{m}']").text_content()  # "Aylara göre" kapalı durur


@test
def birikim_gelir_gider_kalan(b, info):
    a = _butce_app(b)
    assert a.pg.is_visible("#tabs") and a.pg.is_visible("#out") and not a.pg.is_visible("#budget")
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    assert not a.pg.is_visible("#out") and a.pg.is_visible("#budget"), "sekme değişmeli"
    eq(a.ev("$('bMonth').value"), "2026-09", "varsayılan: son ekstreli dönem")
    # Eylül: 45.000 − 15.000 (kira; aidat kartla ödendiği için düşülmez) − 2.650 (1.500 + 750 + 400)
    eq(a.text("#bLeft"), "₺27.350", "Eylül kalanı")
    for s in ["₺45.000", "₺15.000", "₺2.650", "₺750 kartla ödenen"]:
        assert s in a.text("#budget .hero"), s
    assert "₺23.500" in _row(a, "2026-07"), "Temmuz: eski maaş 40.000"
    # Ekim: 45.000 − 15.000 − 400 taksit − son dönemlerin taksit dışı ortalaması (1.500×3 + 2.250)/4 = 1.688
    assert "₺27.912" in _row(a, "2026-10") and "fut" in a.ev("document.querySelector(\"#budget tr[data-m='2026-10']\").className"), "Ekim tahmini"
    assert "–" in _row(a, "2026-03"), "ekstresiz ay"
    a.pg.click("#bMonths > summary")
    a.pg.click("#budget tr[data-m='2026-10']"); a.pg.wait_for_timeout(100)
    assert "henüz yok" in a.text("#bStatus") and "₺400" in a.text("#bStatus"), a.text("#bStatus")
    a.pg.select_option("#bMonth", "2026-09"); a.pg.wait_for_timeout(100)
    # Kira Eylül'den itibaren 17.500: Eylül değişir, Temmuz değişmez
    a.pg.click("[data-item='e1'] .bihead"); a.pg.wait_for_timeout(100)
    a.pg.fill("[data-item='e1'] [data-newamt]", "17.500"); a.pg.click("[data-item='e1'] [data-setamt]"); a.pg.wait_for_timeout(150)
    eq(a.text("#bLeft"), "₺24.850", "zam sonrası Eylül"); assert "₺23.500" in _row(a, "2026-07"), "Temmuz aynı kalmalı"
    eq(a.ev("budget.items.find(i=>i.id==='e1').amts.length"), 2, "tutar geçmişi")
    # Aidat kart dışı yapılınca ikinci kez düşülür ve ekstrede geçtiği hatırlatılır
    a.pg.click("[data-item='e2'] .bihead"); a.pg.wait_for_timeout(100)
    a.pg.uncheck("[data-item='e2'] [data-card]"); a.pg.wait_for_timeout(150)
    eq(a.text("#bLeft"), "₺24.100", "aidat kart dışı")
    assert "ORNEK SITE AIDAT" in a.text("[data-item='e2'] .bhint"), "çift sayım ipucu"
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(150)
    eq(a.text("#bLeft"), "₺24.850", "geri al"); eq(a.pg.locator("[data-item='e2'] .bhint").count(), 0)
    # Çıkarılan kategori kart harcamasından düşer
    a.ev("()=>{excluded.add('Market');render()}")
    eq(a.text("#bLeft"), "₺26.350", "Market çıkarılınca"); assert "Market" in a.text("#budget") and "dahil değil" in a.text("#budget")
    a.ev("()=>{excluded.clear();render()}")
    # Kart harcaması kartı Harcamalar sekmesinde o dönemi açar
    a.pg.select_option("#bMonth", "2026-08"); a.pg.click("#bCardKpi"); a.pg.wait_for_timeout(150)
    assert a.pg.is_visible("#out") and not a.pg.is_visible("#budget"); eq(a.ev("$('period').value"), "2026-08", "dönem")
    # Harcamalar'da "Gelirden kalan" kartı ve geri dönüş
    a.period("2026-09")
    k = a.text("#kpis"); assert "Gelirden kalan" in k and "₺24.850" in k, k
    a.pg.click("#kpiLeft"); a.pg.wait_for_timeout(150)
    assert a.pg.is_visible("#budget"); eq(a.ev("$('bMonth').value"), "2026-09", "Birikim sekmesi o ayla açılır")
    a.close()


@test
def birikim_varliklar_ve_kur(b, info):
    a = _butce_app(b, budget=False)   # bütçesiz eski dosya hatasız açılır
    eq(a.ev("JSON.stringify(budget)"), '{"items":[],"assets":[],"rates":{}}', "boş bütçe")
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    def add(name, typ, qty):
        if a.pg.locator("#aOpen").count(): a.pg.click("#aOpen")
        a.pg.fill("#aName", name); a.pg.select_option("#aType", typ); a.pg.fill("#aQty", qty); a.pg.click("#aAdd"); a.pg.wait_for_timeout(120)
    add("Vadeli hesap", "TRY", "50.000"); add("Dolar", "USD", "1.000"); add("Bilezik", "GAU", "10")
    eq(a.text("#aTotal"), "₺50.000", "kursuz varlıklar toplama katılmaz")
    m = a.text("#aMissing"); assert "Dolar" in m and "Gram altın" in m, m
    a.pg.fill("#rate-USD", "41,50"); a.pg.press("#rate-USD", "Enter"); a.pg.wait_for_timeout(120)
    a.pg.fill("#rate-GAU", "4.200"); a.pg.press("#rate-GAU", "Enter"); a.pg.wait_for_timeout(120)
    eq(a.text("#aTotal"), "₺133.500", "50.000 + 41.500 + 42.000")
    eq(a.pg.locator("#aMissing").count(), 0)
    eq(a.ev("budget.rates.USD"), {"v": 41.5, "date": "2026-09-28"}, "kur ve tarihi")
    usd = a.ev("budget.assets.find(x=>x.type==='USD').id")
    a.pg.fill(f"[data-asset='{usd}'] [data-qty]", "1.500"); a.pg.press(f"[data-asset='{usd}'] [data-qty]", "Enter"); a.pg.wait_for_timeout(120)
    eq(a.text("#aTotal"), "₺154.250", "miktar düzenleme")
    answers = [False, True]
    a.pg.on("dialog", lambda d: d.accept() if answers.pop(0) else d.dismiss())
    gau = a.ev("budget.assets.find(x=>x.type==='GAU').id")
    a.pg.click(f"[data-asset='{gau}'] [data-del]"); a.pg.wait_for_timeout(100); eq(a.text("#aTotal"), "₺154.250", "vazgeçince kalır")
    a.pg.click(f"[data-asset='{gau}'] [data-del]"); a.pg.wait_for_timeout(120); eq(a.text("#aTotal"), "₺112.250", "silindi")
    assert "Diğer varlıklar yeter" in a.text("#bRunway"), "birikim / ortalama gider"
    # 22 ayar gram altın: ayrı tür, kendi kuru
    a.pg.click("#aOpen"); assert "Gram altın (22 ayar)" in a.text("#aType"), a.text("#aType")
    add("Bilezik 22", "G22", "20")
    a.pg.fill("#rate-G22", "3.850"); a.pg.press("#rate-G22", "Enter"); a.pg.wait_for_timeout(120)
    eq(a.text("#aTotal"), "₺189.250", "112.250 + 20 gr × 3.850")
    snap = json.loads(a.ev("snapshot()"))
    eq(len(snap["budget"]["assets"]), 3, "dosyada birikimler"); eq(snap["budget"]["rates"]["USD"]["v"], 41.5)
    a.ev("s=>{applyData(JSON.parse(s));render()}", a.ev("snapshot()")); a.pg.wait_for_timeout(100)
    eq(a.ev("[budget.assets.find(x=>x.name==='Bilezik 22').type,budget.rates.G22.v]"), ["G22", 3850], "dosyadan geri okunur")
    assert "budget" not in json.loads(a.ev("shareSnapshot()")), "kategori paylaşımına bütçe girmez"
    eq(a.ev("localStorage.length+sessionStorage.length"), 0, "tarayıcıda saklanmaz")
    a.close()


@test
def birikim_ekstresiz_telefonda(b, info):
    a = App(b, width=390)
    assert a.pg.is_visible("#tabs"), "ekstre yokken de menü var"
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    assert not a.pg.is_visible("#drop") and not a.pg.is_visible("#startBox button")
    assert not a.pg.is_visible("#iName"), "form düğmeyle açılır"; a.pg.click("#iOpen")
    a.pg.fill("#iName", "Maaş"); a.pg.fill("#iAmt", "45.000"); a.pg.click("#iAdd"); a.pg.wait_for_timeout(120)
    a.pg.click("#eOpen"); a.pg.fill("#eName", "Kira"); a.pg.fill("#eAmt", "15000"); a.pg.click("#eAdd"); a.pg.wait_for_timeout(120)
    eq(a.text("#bLeft"), "₺30.000", "gelir − kira")
    a.pg.click("#eOpen"); a.pg.fill("#eName", ""); a.pg.click("#eAdd"); a.pg.wait_for_timeout(100)
    assert "ad ve sıfırdan" in a.text("#budget").lower() or "Bir ad" in a.text("#budget"), "boş form uyarısı"
    assert not a.pg.is_visible("#saveBar"); a.pg.wait_for_function("!mem.pending"); a.reload()
    assert a.pg.is_visible("#startBackup") and a.pg.is_visible("#startForget"), "ekstre yokken de yedek ve silme var"
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    eq(a.text("#bLeft"), "₺30.000", "tekrar açınca bütçe yerinde")
    a.close()


@test
def yazilar_kisa_ve_ekranlar_sikisik(b, info):
    """Uygulama kendini anlatmaz: görünen hiçbir metin paragraf değil; bilgi kapalı "?" altında. Ekranlar telefonda aşırı uzamaz."""
    UZUN = """()=>[...document.querySelectorAll('main p,main small,main span,main li,main label')].filter(e=>e.checkVisibility()&&e.innerText&&
      !e.querySelector('p,small,span,button,div')&&e.innerText.trim().length>75).map(e=>e.innerText)"""
    a = App(b, width=390); a.pg.set_viewport_size({"width": 390, "height": 844})
    eq(a.ev(UZUN), [], "ilk ekran"); assert a.ev("document.documentElement.scrollHeight") <= 844, "ilk ekran kaydırmadan sığar"
    a.pg.click(".lock > summary"); assert "hiçbir yere gönderilmez" in a.text(".lock"), "? açılınca bilgi görünür"
    a.upload_many(["ekstre7.pdf", "ekstre9.pdf", "buyuk.pdf", "taksit.pdf", "arti.pdf"]); a.ev("$('msg').textContent=''"); a.period("")
    boy = {}
    for t in ("spend", "tx", "trend", "budget", "more"):
        a.screen(t); a.pg.wait_for_timeout(100); eq(a.ev(UZUN), [], t); boy[t] = round(a.ev("document.documentElement.scrollHeight") / 844, 1)
    for t, en in (("spend", 2.4), ("tx", 4.2), ("trend", 2.4), ("budget", 1.8), ("more", 1.2)):
        assert boy[t] <= en, f"{t} ekranı çok uzun: {boy}"
    # uzun liste parça parça; arama her zaman hepsinde
    a.screen("tx"); N = "$('alltx').tBodies[0].rows.length"
    eq(a.ev(N), 30); a.pg.click("#txMoreBtn"); a.pg.wait_for_timeout(100); eq(a.ev(N), 60)
    a.ev("()=>{window.dispatchEvent(new Event('beforeprint'))}"); assert a.ev(N) > 200, "yazdırınca hepsi"
    a.ev("()=>{window.dispatchEvent(new Event('afterprint'))}"); eq(a.ev(N), 30)
    a.close()


@test
def kategori_rengi_donemden_bagimsiz(b, info):
    a = App(b)
    # Haziran'da Market, Temmuz'da Akaryakıt önde; Ağustos'ta yeni kategoriler gelir, sekiz kategoriden altısı renkli
    veri = [(6, "MIGROS", 900), (6, "SHELL", 300), (6, "NETFLIX", 200), (7, "SHELL", 950), (7, "MIGROS", 400), (7, "ECZANE", 100), (7, "IKEA", 90), (7, "UDEMY", 80)]
    yeni = [(8, "OTEL", 5000), (8, "MIGROS", 100), (8, "ZARA", 10)]
    kur = "h=>{applyData({history:h});openRecord()}"
    H = lambda v: [{"id": str(i), "date": f"2026-0{m}-10", "stmt": f"2026-0{m}-26", "desc": d, "amt": t} for i, (m, d, t) in enumerate(v)]
    renk = lambda: a.ev("Object.fromEntries([...document.querySelectorAll('#cats .cat')].map(c=>[c.dataset.k,c.style.getPropertyValue('--c')]))")
    a.ev(kur, H(veri)); a.period(""); hepsi = renk(); eq(len(set(hepsi.values())), 6, "altı ayrı renk")
    for p in ("2026-06", "2026-07"):
        a.period(p)
        for k, v in renk().items(): eq(v, hepsi[k], f"{p} {k}")
    a.ev("()=>{excluded.add('Market');render()}"); eq(renk()["Akaryakıt"], hepsi["Akaryakıt"], "çıkarınca"); a.ev("()=>{excluded.clear();render()}")
    # yeni ekstre: Konaklama ilk 6'ya girer ve çıkanın (Eğitim) rengini alır, ötekiler yerinde kalır
    a.ev(kur, H(veri + yeni)); a.period(""); sonra = renk()
    eq({k: sonra[k] for k in hepsi if k != "Eğitim"}, {k: v for k, v in hepsi.items() if k != "Eğitim"}, "yeni ekstreden sonra")
    eq((sonra["Konaklama"], sonra["Eğitim"], sonra["Giyim"]), (hepsi["Eğitim"], a.ev("GRAY"), a.ev("GRAY")))
    eq(a.ev("sliceOrder([0,1,2,3,4,5],false)"), [0, 1, 2, 3, 4, 5]); eq(a.ev("sliceOrder([0,1,3],false)"), [1, 0, 3], "karışan renkler ayrılır")
    a.close()


@test
def sade_gorunum_olculeri(b, info):
    """En çok 5 yazı boyutu, 3 köşe yuvarlaklığı; Özet'te toplam en üstte ve tek büyük rakam; kutu içinde kutu ve sebepsiz kırmızı yok."""
    css = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "index.html"), encoding="utf-8").read(); css = css[css.index("<style>"):css.index("</style>")]
    eq(re.findall(r"font-size:[\d.]+r?em", css), [], "yazı boyutu yalnızca --fs-* ile")
    eq([x for x in re.findall(r"border-radius:([^;}]+)", css) if re.search(r"\d", x) and x not in ("0", "50%", "999px") and re.sub(r"var\(--r-[sml]\)|\b0\b|\s", "", x)], [], "köşe yalnızca --r-* ile")
    a = App(b, width=390); a.pg.set_viewport_size({"width": 390, "height": 844})
    a.upload_many(["e_mayis.pdf", "e_temmuz.pdf"]); a.ev("$('msg').textContent=''"); a.period("2026-07")
    BOY = "()=>[...new Set([...document.querySelectorAll('body *')].filter(e=>!e.closest('[data-size-set]')&&e.checkVisibility()&&[...e.childNodes].some(n=>n.nodeType===3&&n.data.trim())).map(e=>getComputedStyle(e).fontSize))]"
    for t in ("spend", "tx", "trend", "budget", "more"):
        a.screen(t); a.ev("()=>document.querySelectorAll('details').forEach(d=>d.open=true)"); a.pg.wait_for_timeout(100)
        boy = a.ev(BOY); assert len(boy) <= 5, f"{t}: {boy}"
        a.ev("()=>document.querySelectorAll('details').forEach(d=>d.open=false)")
    a.screen("spend"); y = lambda s: a.pg.locator(s).bounding_box()["y"]
    assert y("#total") < 260 and y("#total") < y("#addBox"), f"toplam üstte: {y('#total')}"
    buyuk = a.ev("()=>[...document.querySelectorAll('#out *')].filter(e=>e.checkVisibility()&&!e.children.length&&e.textContent.trim()&&parseFloat(getComputedStyle(e).fontSize)>30).map(e=>e.id)"); eq(buyuk, ["total"], "tek büyük rakam")
    eq(a.ev("[...document.querySelectorAll('#kpis .kpi')].map(e=>getComputedStyle(e).backgroundColor+getComputedStyle(e).borderLeftWidth).filter(x=>x!=='rgba(0, 0, 0, 0)0px')"), [], "göstergeler kutusuz satır")
    kirmizi = a.ev("()=>{const r=document.createElement('i');r.style.color='var(--red)';document.body.append(r);const c=getComputedStyle(r).color;r.remove();return [...document.querySelectorAll('#out *')].filter(e=>e.checkVisibility()&&!e.children.length&&getComputedStyle(e).color===c).map(e=>e.textContent)}")
    eq([x for x in kirmizi if "Fark" not in x], [], "kırmızı yalnızca sorunlarda")
    a.screen("tx"); eq(a.ev("getComputedStyle($('alltx').tBodies[0].rows[0]).borderLeftWidth"), "0px", "işlemler kutusuz satır")
    a.close()


@test
def ortalama_cizgisi_dogru_yukseklikte(b, info):
    a = App(b, width=390)
    a.ev("h=>{applyData({history:h});openRecord()}", [{"id": str(i), "date": f"2026-0{m}-10", "stmt": f"2026-0{m}-26", "desc": "MARKET", "amt": v} for i, (m, v) in enumerate([(6, 1000), (7, 2000), (8, 3000)])])
    a.screen("trend"); a.pg.wait_for_timeout(700)
    # ortalama 2.000: çizgi, Temmuz sütununun tepesiyle aynı hizada
    y = a.ev("[document.querySelector('.mavg').getBoundingClientRect().top,document.querySelectorAll('.mchart .mcol i')[1].getBoundingClientRect().top]")
    assert abs(y[0] - y[1]) <= 3, f"ortalama çizgisi yanlış yükseklikte: {y}"
    a.close()


@test
def canli_gorunum(b, info):
    """Renkli toplam alanı ve son dönemler çizgisi, sayarak değişen toplam, satırın içindeki "Toplama dahil", pastanın ortasındaki simge."""
    H = [{"id": f"{m}{i}", "date": f"2026-0{m}-10", "stmt": f"2026-0{m}-26", "desc": d, "amt": v * m} for m in (5, 6, 7, 8) for i, (d, v) in enumerate([("MIGROS", 1000), ("SHELL", 400)])]
    a = App(b, width=360); a.pg.set_viewport_size({"width": 360, "height": 800})
    assert a.pg.is_visible(".welcome .art") and "gradient" in a.ev("getComputedStyle(document.body).backgroundImage"), "çizimli, renkli ilk ekran"
    a.ev("h=>{applyData({history:h});openRecord()}", H); a.screen("spend"); a.period("2026-07")
    kutu = a.ev("(()=>{const r=$('band').getBoundingClientRect();return [r.left,r.top+scrollY,r.width]})()"); eq(kutu, [0, 0, 360], "renkli alan ekranın üstüne ve kenarlarına yapışık")
    assert "gradient" in a.ev("getComputedStyle($('band')).backgroundImage")
    a.pg.click("#chartToggle")
    eq(a.ev("[document.querySelectorAll('.spark .shit').length,document.querySelector('.spark>i').style.left.slice(0,4)]"), [4, "66.6"], "4 dönem, nokta seçili dönemde")
    # sayaç: gerçek rakam hemen yerinde, sayan rakam üstte; sonunda temizlenir ve aynı rakamda biter
    a.pg.wait_for_timeout(800)
    r = a.ev("()=>{window._s=[];const o=new MutationObserver(()=>{const n=$('total').dataset.n;if(n)_s.push(n)});o.observe($('total'),{attributes:true});$('period').value='2026-08';render();return [$('total').textContent,$('total').classList.contains('counting')]}")
    eq(r, ["₺11.200", True]); a.pg.wait_for_timeout(900)
    s = a.ev("[_s.length>2,_s[0],_s.at(-1),$('total').classList.contains('counting'),$('total').textContent]")
    eq(s, [True, "₺9.800", "₺11.200", False, "₺11.200"], "sayaç eski rakamdan yenisine")
    a.pg.emulate_media(reduced_motion="reduce"); a.ev("()=>{$('period').value='2026-07';render()}"); assert not a.ev("$('total').classList.contains('counting')"), "hareket azaltılınca saymaz"; a.pg.emulate_media(reduced_motion="no-preference")
    # onay kutusu yalnızca açılan satırda
    eq(a.ev("document.querySelectorAll('#cats input[type=checkbox]').length"), 0, "kapalı satırda kutu yok")
    a.pg.click("#cats .row[data-cat='Market']"); a.pg.click("#cats .inc >> text=Toplama dahil"); a.pg.wait_for_timeout(100)
    eq(a.total(), "₺2.800"); assert "çıkarıldı" in a.text("#cats .cat[data-k='Market']"); a.pg.click("#cats .inc"); a.pg.wait_for_timeout(100); eq(a.total(), "₺9.800")
    # dokunulan dilim ortada simgesiyle kalır, ikinci dokunuşta toplam döner
    a.pg.click("#vPie"); eq(a.pg.locator("#donut .dcenter .cico").count(), 0)
    a.ev("document.querySelector('#donut path').dispatchEvent(new MouseEvent('click',{bubbles:true}))"); a.pg.wait_for_timeout(100)
    eq([a.text("#dName"), a.pg.locator("#donut .dcenter .cico").count()], ["Market", 1])
    a.ev("document.querySelector('#donut>svg path').dispatchEvent(new MouseEvent('click',{bubbles:true}))"); a.pg.wait_for_timeout(100); eq(a.text("#dVal"), "₺9.800")
    # öteki ekranlarda renkli alan yok; Birikim'de kalan renkli
    a.screen("tx"); assert not a.ev("$('band').classList.contains('paint')"); a.screen("budget"); eq(a.pg.locator("#budget .paint #bLeft").count(), 1)
    a.close()


@test
def eksik_donemin_yaninda_ekle(b, info):
    a = App(b, width=360); a.import_("e_temmuz.pdf"); row = "#addCard li[data-card='4321']"
    ekle, kapat = a.pg.locator(f"{row} [data-add]").bounding_box(), a.pg.locator(f"{row} [data-close]").bounding_box()
    assert ekle["x"] + ekle["width"] + 12 <= kapat["x"], f"Ekle solda, arada boşluk: {ekle} {kapat}"
    assert kapat["height"] < ekle["height"] and a.ev(f"parseFloat(getComputedStyle(document.querySelector(\"{row} [data-close]\")).fontSize)") < 14, "Kullanmıyorum küçük"
    _choose(a, f"{row} [data-add]", "e_eylul.pdf"); a.pg.wait_for_selector("#setup", state="visible")  # Ekle dosya seçtirir
    a.close()


# ---------------------------------------------------------------- Vadesiz hesap özeti (Birikim sekmesi)
SUGS = "bView.bank.sugs.map(s=>[s.type,s.kind,s.name,s.amts.at(-1).v,s.amts[0].from,s.on])"
BEKLENEN = [["new", "income", "Maaş", 45000, "2026-07", True], ["new", "expense", "Kira", 15000, "2026-07", True],
            ["new", "expense", "BES", 1500, "2026-07", True], ["new", "expense", "Aidat", 750, "2026-07", True]]


def _bank(a, name):
    a.ev("bView.bank=null")
    a.pg.set_input_files("#bankFile", f(name))
    a.pg.wait_for_function("bView.bank&&!bView.bank.busy", timeout=20000)
    a.pg.wait_for_timeout(100)


@test
def naruto_telefonda_ekstresiz_ve_kayitli(b, info):
    a = App(b, width=320, touch=True)
    a.pg.set_viewport_size({"width": 320, "height": 640})
    a.pg.click("#viewOpt summary")
    a.pg.click("#viewOpt [data-theme-set=naruto]")
    a.pg.click("#viewOpt [data-size-set=l]")
    for palette in ["susanoo", "chakra", "konoha", "akatsuki"]:
        sel = f"#viewOpt [data-palette-set={palette}]"
        a.pg.tap(sel)
        eq(a.pg.get_attribute(sel, "aria-pressed"), "true")
        eq(a.ev("document.documentElement.dataset.palette"), palette)
        eq(a.ev("document.documentElement.scrollWidth<=innerWidth"), True)
        eq(a.ev("[...document.querySelectorAll('#viewOpt button')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.textContent)"), [])
    a.pg.wait_for_function("!mem.pending")
    a.reload()
    eq(a.ev("prefs.palette"), "akatsuki")
    gorsel_kayit(a)
    a.screen("more")
    a.pg.click(".morecard [data-palette-set=chakra]")
    eq(a.ev("JSON.parse(snapshot()).prefs.palette"), "chakra")
    a.pg.click(".morecard [data-theme-set=light]")
    assert not a.pg.is_visible(".morecard .palettePicker")
    a.close()


@test
def hesap_ozeti_belirsiz_hareket_ve_kurus(b, info):
    a = App(b, width=390)
    a.screen("budget")
    csv = "Tarih;Açıklama;Tutar;Bakiye\n01.09.2026;Devreden;0;1.000,00\n02.09.2026;Deneme;100,00;899,99"
    a.pg.set_input_files("#bankFile", {"name": "ornek.csv", "mimeType": "text/csv", "buffer": csv.encode()})
    a.pg.click("#bankUnknown summary", timeout=5000)
    assert "Deneme" in a.text("#bankUnknown") and "100,00" in a.text("#bankUnknown")
    eq(a.ev("[bView.bank.n,bView.bank.unk]"), [0, 1])
    a.pg.click("#bankCancel")
    assert "Deneme" not in a.ev("snapshot()")
    a.close()


@test
def hesap_ozeti_excel_ve_ortusen_csv(b, info):
    """Excel seri tarihi, sayısal hücreler ve CSV ile çakışan dönem tek sayılır."""
    a = App(b, width=390, touch=True)
    a.screen("budget")
    a.ev("""async()=>{
      const wb=XLSX.utils.book_new();
      const serial=(m,d)=>Date.UTC(2026,m-1,d)/86400000+25569;
      const data=[["İşlem Tarihi","Açıklama","Tutar"],
        [serial(7,1),"Maaş",40000.5],[serial(7,22),"Kira",-15000],
        [serial(8,1),"Maaş",40000.5],[serial(8,22),"Kira",-15000]];
      XLSX.utils.book_append_sheet(wb,XLSX.utils.aoa_to_sheet(data),"Hesap");
      const xlsx=new File([XLSX.write(wb,{type:"array",bookType:"xlsx"})],"deneme.xlsx");
      const csv=new File(["Tarih;Açıklama;Tutar\\n01.08.2026;Maaş;40.000,50\\n22.08.2026;Kira;-15.000"],"deneme.csv");
      await readBankFiles([xlsx,csv])
    }""")
    eq(a.ev("[bView.bank.n,bView.bank.unk,bView.bank.errs]"), [4, 0, []])
    a.pg.click("#bankApply")
    eq(a.ev("monthBudget('2026-08').left"), 25000.5)
    eq(a.ev("budget.bankLast"), "2026-08-22")
    a.close()


@test
def hesap_ozeti_csv_tarih_yon_ve_tutar(b, info):
    """İşlem tipi açıklama değildir. ISO tarihler, ayrı B/A ve Türkçe binlik ayırıcı."""
    a = App(b, width=375, touch=True)
    a.pg.click("#tabBudget")
    csv = """İşlem Tarihi;İşlem Tipi;Açıklama;Tutar;B/A
2026-07-22;EFT;Kira;15.000;B
2026-08-22;EFT;Kira;15.000;B
2026-07-01;EFT;Maaş;40.000,50;A
2026-08-01;EFT;Maaş;40.000,50;A"""
    a.pg.set_input_files("#bankFile", {"name": "deneme.csv", "mimeType": "text/csv", "buffer": csv.encode()})
    a.pg.wait_for_function("bView.bank&&!bView.bank.busy")
    eq(a.ev("[bView.bank.n,bView.bank.unk,bView.bank.last]"), [4, 0, "2026-08-22"])
    eq(a.ev("bView.bank.sugs.map(s=>[s.kind,s.desc,s.per])"), [
        ["income", "Maaş", {"2026-07": 40000.5, "2026-08": 40000.5}],
        ["expense", "Kira", {"2026-07": 15000, "2026-08": 15000}]])
    assert "40.000,50" in a.text("#bankPrev"), "aylık tutar kuruşuyla gösterilir"
    amt = a.pg.locator("#bankBox [data-amt]").first
    amt.fill("0")
    a.pg.click("#bankApply")
    eq(a.ev("budget.items.length"), 0, "geçersiz tutar otomatik olarak eski tutarla kaydedilmez")
    amt.fill("42.000,25")
    a.pg.click("#bankApply")
    eq(a.ev("budget.items.map(i=>i.amts[0].v)"), [42000.25, 15000])
    eq(a.errors, [])
    a.close()


@test
def hesap_ozeti_sutunlar_ve_ters_sira(b, info):
    a = App(b)
    parse = "tab=>signFromBalance(bankRowsFromTable(tab))"
    result = a.ev(parse, [["İşlem Tarihi Aralığı", "Temmuz"], ["Tarih", "Açıklama", "Borç Tutarı", "Alacak Tutarı"],
                          ["01.07.2026", "Kira", "-12.500", ""], ["02.07.2026", "Maaş", "", "38.000,01"]])
    eq([r["amt"] for r in result["rows"]], [-12500, 38000.01])
    result = a.ev(parse, [["Tarih", "Açıklama", "Tutar", "Bakiye"],
                          ["03.07.2026", "Kira", "500", "1.000"], ["02.07.2026", "Kira", "500", "1.500"],
                          ["01.07.2026", "Kira", "−500", "2.000"]])
    eq([r["amt"] for r in result["rows"]], [-500, -500, -500], "eşit tutarlar, yeni tarihten eskiye")
    eq(a.ev("parseDate('31.02.2026')"), None, "geçersiz tarih Mart'a taşınmaz")
    eq(a.errors, [])
    a.close()


@test
def hesap_ozeti_duzenli_kalemleri_onerir(b, info):
    a = _butce_app(b, budget=False)
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    hist = a.ev("JSON.stringify(history)")
    _bank(a, "hesap_isaretli.pdf")
    eq(a.ev(SUGS), BEKLENEN, "öneriler: maaş, kira, aidat; kart ödemesi ve tek seferlikler yok")
    t = a.text("#bankInfo"); assert "20 hareket" in t and "3 kredi kartı ödemesi (₺24.650) atlandı" in t, t
    eq(a.ev("budget.items.length"), 0, "Ekle'den önce bütçe değişmez")
    a.pg.uncheck("[data-sug='expense|AIDAT SITE YONETIMI'] [data-on]")
    a.pg.uncheck("[data-sug='expense|BES'] [data-on]")
    a.pg.fill("[data-sug='expense|AYSE KIRA ORNEKOGLU'] [data-name]", "Ev kirası")
    a.pg.click("#bankApply"); a.pg.wait_for_timeout(150)
    eq(a.ev("budget.items.map(i=>[i.kind,i.name,i.amts,i.src])"),
       [["income", "Maaş", [{"from": "2026-07", "v": 45000}], "MAAS ORNEK YAZILIM"],
        ["expense", "Ev kirası", [{"from": "2026-07", "v": 15000}], "AYSE KIRA ORNEKOGLU"]], "seçilenler eklendi")
    eq(a.text("#bLeft"), "₺27.350", "Eylül: 45.000 − 15.000 − 2.650")
    eq(a.ev("JSON.stringify(history)"), hist, "kart geçmişine hesap hareketi girmez")
    snap = a.ev("snapshot()")
    assert "KREDI KARTI ODEMESI" not in snap and "HAVALE GELEN" not in snap, "hesap hareketleri dosyaya yazılmaz"
    assert "Hesap özetinden 2 kalem" in a.text("#bankMsg") or "2 kalem" in a.text("#bankMsg")
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(150)
    eq(a.ev("budget.items.length"), 0, "geri al")
    # tekrar: hepsini ekle, sonra aynı özet yeni öneri getirmez
    _bank(a, "hesap_isaretli.pdf"); a.pg.click("#bankApply"); a.pg.wait_for_timeout(150)
    eq(a.ev("budget.items.length"), 4)
    _bank(a, "hesap_isaretli.pdf")
    eq(a.ev("bView.bank.sugs.length"), 0, "kayıtlı kalemler tekrar önerilmez")
    assert "bulunamadı" in a.text("#bankPrev")
    a.pg.click("#bankCancel"); a.pg.wait_for_timeout(100)
    eq(a.pg.locator("#bankPrev").count(), 0)
    eq(a.ev("localStorage.length+sessionStorage.length"), 0)
    a.close()


@test
def hesap_ozeti_isaret_bakiyeden_ve_csv(b, info):
    a = _butce_app(b, budget=False)
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    for name in ["hesap_bakiye.pdf", "hesap_borc_alacak.csv"]:
        _bank(a, name)
        eq(a.ev(SUGS), BEKLENEN, f"{name}: öneriler")
        eq(a.ev("[bView.bank.n,bView.bank.unk,bView.bank.cardN]"), [20, 0, 3], f"{name}: tüm satırların yönü bulundu")
    a.pg.click("#bankCancel"); a.pg.wait_for_timeout(100)
    eq(a.ev("budget.items.length"), 0, "vazgeçince bir şey değişmez")
    a.close()


@test
def hesap_ozeti_tutar_degisikligi(b, info):
    a = _butce_app(b)   # Maaş, Kira 15.000, Aidat 750 kayıtlı
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    _bank(a, "hesap_zam.pdf")
    eq(a.ev("bView.bank.sugs.map(s=>[s.type,s.name,s.itemName,s.from,s.amts.at(-1).v,s.cur])"),
       [["new", "BES", None, None, 1500, None], ["change", "Kira", "Kira", "2026-09", 17500, 15000]], "BES yeni; kira (açıklaması da değişen) tek öneri")
    assert "Kayıtlı ₺15.000" in a.text("#bankPrev")
    a.pg.click("#bankApply"); a.pg.wait_for_timeout(150)
    eq(a.ev("budget.items.find(i=>i.id==='e1').amts"), [{"from": "2026-01", "v": 15000}, {"from": "2026-09", "v": 17500}], "Eylül'den yeni tutar")
    # Eylül: 45.000 − 17.500 (kira) − 1.500 (yeni BES) − 2.650 (kart); aidat kartla ödendiği için düşülmez
    eq(a.text("#bLeft"), "₺23.350", "Eylül kalanı"); assert "₺22.000" in _row(a, "2026-07"), "Temmuz: kira eski tutarda (40.000 − 15.000 − 1.500 − 1.500)"
    _bank(a, "hesap_zam.pdf"); eq(a.ev("bView.bank.sugs.length"), 0, "artık güncel")


@test
def hesap_ozeti_benzer_aciklamalar_birlesir(b, info):
    a = _butce_app(b, budget=False)
    rows = [{"date": f"2026-0{m}-08", "desc": d, "amt": v} for m in (7, 8, 9) for d, v in
            [("FATURA ODEMESI ENERJISA " + str(m), -900), ("FATURA ODEMESI IGDAS", -400), ("SGK PRIM ODEMESI", -2000)]]
    rows.append({"date": "2026-08-12", "desc": "DIGER SGK PRIM", "amt": -2000})   # aynı ay: toplanır
    got = a.ev("r=>detectFixedFromBank(r).sugs.map(s=>[s.key,s.name,s.amts.map(x=>[x.from,x.v])])", rows)
    eq(got, [["PRIM SGK", "SGK Prim", [["2026-07", 2000]]],   # Ağustos'taki ikinci ödeme aylık tutarı ikiye katlamaz
             ["ENERJISA", "Enerjisa", [["2026-07", 900]]], ["IGDAS", "Igdas", [["2026-07", 400]]]],
       "farklı kurumlar ayrı, aynı kurumun farklı yazılışı tek")
    # eski sürümün sıralı anahtarıyla kayıtlı kira tekrar önerilmez
    a.ev("()=>{budget.items=[{id:'k',kind:'expense',name:'Ev',amts:[{from:'2026-07',v:15000}],to:'',card:false,src:'AYSE ORNEKOGLU KIRA'}];render()}")
    got = a.ev("r=>detectFixedFromBank(r).sugs.map(s=>s.key)", [{"date": f"2026-0{m}-03", "desc": "EFT GIDEN AYSE ORNEKOGLU KIRA", "amt": -15000} for m in (7, 8)])
    eq(got, [], "eski src ile eşleşir")
    a.close()
    a.close()



@test
def hesap_ozeti_hareketleri_gosterir_ve_ayirir(b, info):
    a = _butce_app(b, budget=False)
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    _bank(a, "hesap_isaretli.pdf")
    bes = "[data-sug='expense|BES']"
    assert "Tem 26 ₺1.500 · Ağu 26 ₺1.500 · Eyl 26 ₺1.500" in a.text(bes), a.text(bes)
    a.pg.click(bes + " .bdet summary"); a.pg.wait_for_timeout(100)
    t = a.text(bes + " .bdet")
    assert "DIGER DIGER BES ODEMESI 1234" in t and "FATURA ODEMESI DIGER BES 5678" in t and "₺1.500,00" in t and "01.07.2026" not in t, t
    eq(a.pg.locator(bes + " .bdet .brow").count(), 3, "BES'in 3 hareketi")
    # bir hareketi çıkarınca aylar yeniden hesaplanır ve açık liste kapanmaz
    a.pg.uncheck(bes + " .brow[data-row='2'] [data-inc]"); a.pg.wait_for_timeout(100)
    eq(a.ev("bView.bank.sugs.find(s=>s.key==='BES').months"), ["2026-07", "2026-08"], "Eylül çıkarıldı")
    eq(a.ev("document.querySelector(\"[data-sug='expense|BES'] .bdet\").open"), True, "liste açık kalır")
    # kira iki yazılışlı: EYLUL KIRASI ayrı kalem yapılır
    kira = "[data-sug='expense|AYSE KIRA ORNEKOGLU']"
    a.pg.click(kira + " .bdet summary"); a.pg.wait_for_timeout(100)
    assert "2 farklı yazılış" in a.text(kira), a.text(kira)
    a.pg.click(kira + " [data-split='AYSE KIRASI ORNEKOGLU']"); a.pg.wait_for_timeout(100)
    eq(a.ev("bView.bank.sugs.filter(s=>s.kind==='expense').map(s=>[s.key,s.months.length,s.on])"),
       [["AYSE KIRA ORNEKOGLU", 2, True], ["AYSE KIRASI ORNEKOGLU", 1, False], ["BES", 2, True], ["AIDAT SITE YONETIMI", 3, True]], "ayrılan yazılış ayrı öneri")
    a.pg.click("#bankApply"); a.pg.wait_for_timeout(150)
    eq(a.ev("budget.items.map(i=>[i.name,i.amts.length])"), [["Maaş", 1], ["Kira", 1], ["BES", 1], ["Aidat", 1]], "işaretsiz ayrılan eklenmez")
    a.close()


@test
def hesap_ozeti_onerilmeyenler_listelenir_ve_eklenir(b, info):
    a = _butce_app(b, budget=False)
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    assert a.ev("$('bankBox').compareDocumentPosition($('iOpen'))&Node.DOCUMENT_POSITION_FOLLOWING"), "kutu doldurduğu listelerin üstünde"
    _bank(a, "hesap_isaretli.pdf")
    eq(a.ev("bView.bank.rest.reduce((n,g)=>n+g.rows.length,0)"), 8, "önerilmeyen 8 hareket")
    a.pg.click("#bankRest > summary"); a.pg.wait_for_timeout(100)
    t = a.text("#bankRest")
    for s in ["Önerilmeyen 8 hareket", "ORNEK MARKET ANKARA", "FAST GIDEN 77123 MEHMET ORNEK", "−₺5.000,00", "HAVALE GELEN ORNEK KISI", "+₺2.500,00",
              "ATM PARA CEKME", "ORNEK KAFE", "küçük tutar", "kredi kartı ödemesi", "tek seferlik"]:
        assert s in t, f"{s!r} listede yok:\n{t}"
    a.pg.fill("#restQ", "havale"); a.pg.wait_for_timeout(100)
    eq(a.pg.locator("#bankRest .brow").count(), 1, "arama süzer")
    a.pg.click("#bankRest [data-promote]"); a.pg.wait_for_timeout(100)
    eq(a.ev("bView.bank.sugs.filter(s=>s.kind==='income').map(s=>[s.name,s.on,s.amts.at(-1).v])"), [["Maaş", True, 45000], ["Ornek Kisi", True, 2500]], "öneriye taşındı")
    eq(a.ev("bView.bank.rest.reduce((n,g)=>n+g.rows.length,0)"), 7, "listeden kalktı")
    a.pg.click("#bankApply"); a.pg.wait_for_timeout(150)
    assert ["income", "Ornek Kisi"] in a.ev("budget.items.map(i=>[i.kind,i.name])"), a.ev("budget.items.map(i=>i.name)")
    snap = a.ev("snapshot()"); assert "ATM PARA CEKME" not in snap and "ORNEK MARKET" not in snap, "hareketler kaydedilmez"
    a.close()


@test
def hesap_ozeti_yon_bakiyeden_ve_elle(b, info):
    a = _butce_app(b, budget=False)
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    for name in ["hesap_gelen_fast.pdf", "hesap_gelen_fast.csv"]:
        _bank(a, name)
        eq(a.ev(SUGS), [["new", "income", "Ornek Kisi", 3000, "2026-08", True]], f"{name}: gelen para gelir")
    a.pg.click("[data-sug='income|KISI ORNEK'] [data-flip]"); a.pg.wait_for_timeout(100)
    eq(a.ev("bView.bank.sugs.map(s=>s.kind)"), ["expense"], "elle gidere çevrildi")
    assert a.pg.locator("[data-sug='expense|KISI ORNEK']").count() == 1
    a.pg.click("#bankApply"); a.pg.wait_for_timeout(150)
    eq(a.ev("budget.items.map(i=>[i.kind,i.name])"), [["expense", "Ornek Kisi"]], "seçilen yönde eklendi")
    a.close()


@test
def birikim_geri_al_telefonda_sigar(b, info):
    """Uzun etiketli Geri al bildirimi dar ekranda taşmaz; düğme ekranda kalır."""
    a = App(b, width=360)
    a.ev("()=>undoable('Gram altın (24 ayar) kuru internetten: ₺5.337,02',()=>{})"); a.pg.wait_for_timeout(100)
    for sel in ("#toast .toast", "#undoBtn"):
        box = a.pg.locator(sel).bounding_box()
        assert box and box["x"] >= 0 and box["x"] + box["width"] <= 360, f"{sel}: {box}"
    lines = "s=>{const r=document.createRange();r.selectNodeContents(document.querySelector(s));return r.getClientRects().length}"
    eq(a.ev(lines, "#undoBtn"), 1, "Geri al tek satır")
    eq(a.ev("(e=>e.scrollWidth<=e.clientWidth)(document.querySelector('#toast .toast span'))"), True, "etiket kesilmez, satır kırar")
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(100)
    assert "Geri alındı" in a.text("#toast"), a.text("#toast")
    a.close()


@test
def birikim_suzgec(b, info):
    """Süzgeç etkilediği listenin hemen üstünde; ayrı ay seçimi yok, her şey üstteki "Ay"a göre."""
    a = _butce_app(b)
    a.ev("()=>{budget.items.push({id:'s1',kind:'expense',name:'Spor salonu',amts:[{from:'2026-01',v:600}],to:'',card:false},"
         "{id:'s2',kind:'expense',name:'Eski abonelik',amts:[{from:'2026-01',v:200}],to:'2026-08',card:false});render()}")
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    left, nrows = a.text("#bLeft"), a.pg.locator("#budget tr[data-m]").count()
    items = lambda: a.ev("[...document.querySelectorAll('[data-item]')].map(e=>e.dataset.item)")
    clear = lambda: (a.pg.click("#ifClear"), a.pg.wait_for_timeout(100))
    eq(a.pg.locator("#bFilter, #bfRange").count(), 0, "ikinci ay seçimi yok")
    eq(a.ev("$('iFilter').nextElementSibling.textContent.startsWith('Sabit gelirler')"), True, "süzgeç listelerin hemen üstünde")
    _bank(a, "hesap_isaretli.pdf")
    sugs = lambda: a.ev("[...document.querySelectorAll('#bankBox [data-sug]')].map(e=>e.dataset.sug)")
    all_sugs = sugs()
    assert a.ev("!!($('bkFilter').compareDocumentPosition(document.querySelector('#bankBox [data-sug]'))&4)"), "hesap süzgeci önerilerin üstünde"
    # kalem süzgeci: yön
    assert not a.pg.is_visible("#ifQ"), "süzgeç kapalı başlar"; a.pg.click("#iFilter > summary")
    a.pg.click("#iFilter [data-dir='expense']"); a.pg.wait_for_timeout(100)
    eq(a.pg.locator("#iOpen").count(), 0, "sabit gelirler gizli"); assert a.pg.locator("#eOpen").count() == 1
    eq(sugs(), all_sugs, "kalem süzgeci hesap önerilerini etkilemez")
    assert "4 / 5 kalem gösteriliyor" in a.text("#iFilter"), a.text("#iFilter")
    clear()
    # adda arama
    a.pg.fill("#ifQ", "spor"); a.pg.wait_for_timeout(100)
    eq(items(), ["s1"], "ad araması")
    clear(); eq(a.ev("$('ifQ').value"), "", "temizle aramayı da siler")
    # tür: yalnızca seçilen
    a.pg.click("#iFilter [data-type='iCard']"); a.pg.wait_for_timeout(100)
    eq(items(), ["e2"], "yalnızca kartla ödenen")
    clear()
    # tutar
    a.pg.fill("#ifMin", "1.000"); a.pg.press("#ifMin", "Enter"); a.pg.wait_for_timeout(100)
    eq(items(), ["i1", "e1"], "en az 1.000")
    assert "2 / 5 kalem gösteriliyor" in a.text("#iFilter"), a.text("#iFilter")
    eq(a.text("#bLeft"), left, "kalan süzgeçten etkilenmez")
    eq(a.pg.locator("#budget tr[data-m]").count(), nrows, "aylar tablosu süzgeçten etkilenmez")
    clear()
    # ay: üstteki "Ay"
    a.pg.check("#ifMonth"); a.pg.wait_for_timeout(100)
    assert "Eylül 2026" in a.text("#iFilter"), a.text("#iFilter")
    eq(items(), ["i1", "e1", "e2", "s1"], "Ağustos'ta biten kalem Eylül'de gizli")
    a.pg.select_option("#bMonth", "2026-08"); a.pg.wait_for_timeout(100)
    assert "s2" in items() and "Ağustos 2026" in a.text("#iFilter"), items()
    clear(); eq(len(items()), 5, "temizle hepsini geri getirir")
    # hesap özeti süzgeci
    a.pg.click("#bankRest > summary"); a.pg.wait_for_timeout(100)
    rest = lambda: a.text("#bankRest")
    a.pg.click("#bkFilter [data-dir='expense']"); a.pg.wait_for_timeout(100)
    eq({s.split("|")[0] for s in sugs()}, {"expense"}, "önerilerde gelir yok")
    eq(a.pg.locator("#bankRest .bsign.in").count(), 0, "önerilmeyenlerde gelen yok")
    eq(len(items()), 5, "hesap süzgeci kalemleri etkilemez")
    a.pg.click("#bkClear"); a.pg.wait_for_timeout(100)
    a.pg.fill("#bkMin", "1.000"); a.pg.press("#bkMin", "Enter"); a.pg.wait_for_timeout(100)
    assert "ORNEK MARKET" not in rest() and "ORNEK KAFE" not in rest() and "ATM PARA" in rest(), rest()
    a.pg.click("#bkClear"); a.pg.wait_for_timeout(100)
    # neden çipleri listenin içinde, yalnızca seçilen neden
    assert "ATM PARA" in rest() and "KREDI KARTI ODEMESI" in rest(), rest()
    a.pg.click("#bankRest [data-why='card']"); a.pg.wait_for_timeout(100)
    assert "KREDI KARTI ODEMESI" in rest() and "ATM PARA" not in rest(), rest()
    a.pg.click("#bankRest [data-why='']"); a.pg.wait_for_timeout(100)
    assert "ATM PARA" in rest(), rest()
    # dönem: süzgecin kendi listesi (yalnızca özetteki dönemler); üstteki "Ay"a bağlı değil, onu değiştirmez
    eq(a.pg.locator("#bkMonth").count(), 0, "üstteki Ay'a bağlı kutu yok")
    month = a.ev("$('bMonth').value")
    opts = a.ev("[...$('bkPer').options].map(o=>o.value)")
    eq(opts[0], "", "Tüm dönemler"); assert "2026-08" in opts and opts[1:] == sorted(opts[1:], reverse=True), opts
    a.pg.select_option("#bkPer", "2026-08"); a.pg.wait_for_timeout(100)
    dates = lambda: a.ev("[...document.querySelectorAll('#bankRest .brow')].map(e=>e.innerText.match(/\\d\\d\\.(\\d\\d)\\.2026/)[1])")
    assert dates() and set(dates()) == {"08"}, dates()
    eq(a.ev("$('bMonth').value"), month, "üstteki Ay değişmez")
    a.pg.select_option("#bkPer", ""); a.pg.wait_for_timeout(100)
    assert len(set(dates())) > 1, dates()
    # süzgeçle gizlenen işaretli öneri eklenmez
    a.pg.click("#bkFilter [data-dir='income']"); a.pg.wait_for_timeout(100)
    assert "gizlenen 1 işaretli öneri" in a.text("#bankHidden"), a.text("#bankBox")
    a.pg.click("#bankApply"); a.pg.wait_for_timeout(150)
    eq(a.ev("budget.items.length"), 5, "gizli BES eklenmedi")
    eq(sorted(json.loads(a.ev("snapshot()"))["budget"].keys()), ["assets", "bankLast", "items", "rates"], "süzgeç dosyaya yazılmaz (yalnızca okunma tarihi)")
    a.close()


@test
def hesap_ozeti_para_gonderme_ayri(b, info):
    """Bankanın her havaleye yazdığı genel sözcükler (PARA GÖNDERME, banka adı, kanal) farklı kişilere gönderimleri birleştirmez;
    "Öneri yap" yalnızca tıklanan satıra benzeyenleri taşır."""
    a = _butce_app(b, budget=False)
    # ORNEKBANK DIJITAL KANAL: sabit listede olmayan, bu özetteki her havalede geçen sözcükler
    R = lambda d, who, v: {"date": d, "desc": f"ORNEKBANK DIJITAL KANAL PARA GONDERME {who}", "amt": -v}
    rows = [R(f"2026-0{m}-03", "AHMET ORNEKCI KIRA", 15000) for m in (7, 8, 9)]
    rows += [R("2026-07-12", "MEHMET DENEME", 2000), R("2026-08-21", "MEHMET DENEME", 3500), R("2026-09-02", "MEHMET DENEME", 750)]
    rows += [R("2026-07-18", "ZEYNEP TESTOGLU", 400), R("2026-09-15", "ALI ORNEK", 5000)]
    who = "x=>x.desc.split(' ').slice(5).join(' ')"
    det = a.ev(f"r=>{{const d=detectFixedFromBank(r);return {{s:d.sugs.map(s=>[s.name,s.rows.map({who})]),r:d.rest.map(s=>[...new Set(s.rows.map({who}))])}}}}", rows)
    eq(det["s"], [["Kira", ["AHMET ORNEKCI KIRA"] * 3]], "kira ayrı öneri, yalnızca kendi 3 hareketi")
    eq(sorted(det["r"]), [["ALI ORNEK"], ["MEHMET DENEME"], ["ZEYNEP TESTOGLU"]], "diğer gönderimler kişi kişi ayrı")
    # arayüz: Mehmet satırında "Öneri yap" yalnızca Mehmet'i taşır
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    a.ev("r=>{const d=detectFixedFromBank(r),ms=[...new Set([...d.sugs,...d.rest].flatMap(s=>s.rows.map(x=>x.p)))].sort();"
         "bView.bank={...d,n:r.length,unk:0,errs:[],files:['ornek.csv'],ms};renderBudget()}", rows)
    a.pg.click("#bankRest > summary"); a.pg.wait_for_timeout(100)
    a.pg.locator("#bankRest .brow", has_text="MEHMET DENEME").first.locator("[data-promote]").click(); a.pg.wait_for_timeout(100)
    got = a.ev(f"[bView.bank.sugs.map(s=>[s.name,[...new Set(s.rows.map({who}))]]),bView.bank.rest.map(s=>[...new Set(s.rows.map({who}))])]")
    eq(got[0], [["Kira", ["AHMET ORNEKCI KIRA"]], ["Mehmet Deneme", ["MEHMET DENEME"]]], "yalnızca Mehmet öneriye geçti")
    eq(sorted(got[1]), [["ALI ORNEK"], ["ZEYNEP TESTOGLU"]], "diğerleri listede kalır")
    # yanlışlıkla birleşmiş bir grupta bile yalnızca tıklanan satıra benzeyenler taşınır
    got = a.ev("""()=>{const B=bView.bank, row=(d,desc,v)=>({date:d,p:d.slice(0,7),desc,amt:v,k0:bankKey(desc)});
      const s=fillSug({kind:'expense',key:'karisik',toks:['karisik'],rows:[row('2026-07-05','EFT AYSE KIRA',9000),row('2026-08-05','EFT AYSE KIRA',9000),row('2026-08-09','EFT BURAK SPOR',1200)]});
      s.why='once'; B.rest.push(s); promoteRest(s,s.rows[2]);
      return [B.sugs.at(-1).rows.map(r=>r.desc),B.rest.filter(x=>x.rows.some(r=>r.desc==='EFT AYSE KIRA')).map(x=>[x.why,x.rows.length])]}""")
    eq(got, [["EFT BURAK SPOR"], [["once", 2]]], "tıklanan satır taşındı, AYŞE satırları listede kaldı")
    a.close()


@test
def hesap_ozeti_kesim_donemi_baslangic_ve_kalem_listesi(b, info):
    a = _butce_app(b, budget=False)   # ekstreler her ayın 26'sında kesiliyor
    rows = [{"date": d, "desc": "EFT GIDEN ORNEK EV SAHIBI KIRA", "amt": -15000} for d in ("2026-07-28", "2026-08-28", "2026-09-28")]
    rows += [{"date": d, "desc": "SITE AIDAT", "amt": -750} for d in ("2026-07-20", "2026-08-20", "2026-09-20")]
    got = a.ev("r=>detectFixedFromBank(r).sugs.map(s=>[s.name,s.months])", rows)
    eq(got, [["Kira", ["2026-08", "2026-09", "2026-10"]], ["Aidat", ["2026-07", "2026-08", "2026-09"]]],
       "kesimden (26) sonraki ödeme sonraki ekstre dönemine")
    a.close()
    # ekstre yoksa takvim ayı
    a = App(b)
    eq(a.ev("r=>detectFixedFromBank(r).sugs.map(s=>s.months[0])", rows), ["2026-07", "2026-07"], "ekstresiz: takvim ayı")
    a.close()
    # önizlemede başlangıç ayı, kalemde başlangıç ayı değiştirme
    a = _butce_app(b, budget=False)
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    _bank(a, "hesap_isaretli.pdf")
    a.pg.fill("[data-sug='expense|AYSE KIRA ORNEKOGLU'] [data-from]", "2026-05")
    a.pg.click("#bankApply"); a.pg.wait_for_timeout(150)
    kira = a.ev("budget.items.find(i=>i.name==='Kira').id")
    eq(a.ev(f"budget.items.find(i=>i.id==='{kira}').amts"), [{"from": "2026-05", "v": 15000}], "seçilen başlangıç")
    a.pg.click(f"[data-item='{kira}'] .bihead"); a.pg.wait_for_timeout(100)
    a.pg.fill(f"[data-item='{kira}'] [data-start]", "2026-08"); a.pg.press(f"[data-item='{kira}'] [data-start]", "Tab"); a.pg.wait_for_timeout(150)
    eq(a.ev(f"budget.items.find(i=>i.id==='{kira}').amts"), [{"from": "2026-08", "v": 15000}], "kalemde başlangıç değişti")
    # Gelir / Sabit giderler kartı kalemleri listeler; etkin olmayanlar ayrıca yazar
    a.pg.select_option("#bMonth", "2026-07"); a.pg.wait_for_timeout(100)
    a.pg.click("#bFixed"); a.pg.wait_for_timeout(100)
    t = a.text("#bKpiList")
    assert "Temmuz 2026 · sabit giderler" in t and "Aidat" in t and "₺750" in t and "Bu ay etkin değil: Kira (Ağustos 2026 başından)" in t, t
    a.pg.click("#bIncome"); a.pg.wait_for_timeout(100)
    t = a.text("#bKpiList"); assert "gelirler" in t and "Maaş" in t and "₺45.000" in t, t
    a.pg.click("#bKpiList [data-kitem] button"); a.pg.wait_for_timeout(100)
    eq(a.pg.locator("#bKpiList").count(), 0, "kaleme gidince liste kapanır")
    assert a.ev("bView.open.has(budget.items.find(i=>i.name==='Maaş').id)"), "Maaş ayrıntısı açıldı"
    # tek ay seçimi: süzgeçte ayrı ay yok
    eq(a.pg.locator("#bfRange, #bFilter").count(), 0, "ikinci ay seçimi yok")
    a.close()


@test
def hesap_ozeti_ayni_doneme_iki_odeme_ve_tarihler(b, info):
    a = _butce_app(b, budget=False)   # kesim her ayın 26'sı
    R = lambda d, desc, v: {"date": d, "desc": desc, "amt": v}
    rows = [R("2026-07-25", "MAAS ODEMESI ORNEK AS", 45000), R("2026-08-27", "MAAS ODEMESI ORNEK AS", 45000), R("2026-09-25", "MAAS ODEMESI ORNEK AS", 45000)]
    rows += [R(f"2026-0{m}-05", "SITE AIDAT", -v) for m, v in ((7, 750), (8, 750), (9, 900))]
    rows += [R(f"2026-0{m}-10", "ORNEK SPOR KULUBU", -v) for m, v in ((7, 600), (8, 1800), (9, 600))]
    got = a.ev("r=>Object.fromEntries(detectFixedFromBank(r).sugs.map(s=>[s.name,[s.regular,s.amts.map(x=>[x.from,x.v]),s.per['2026-09']]]))", rows)
    # maaş kesimden sonra yattığı için Eylül döneminde iki maaş var: aylık tutar yine 45.000, Eylül toplamı 90.000 olarak gösterilir
    eq(got["Maaş"], [True, [["2026-07", 45000]], 90000], "aynı döneme düşen iki ödeme aylık tutarı ikiye katlamaz")
    eq(got["Aidat"], [True, [["2026-07", 750], ["2026-09", 900]], 900], "kalıcı değişiklik tutar geçmişine girer")
    eq(got["Ornek Spor Kulubu"], [True, [["2026-07", 600]], 600], "tek seferlik sıçrama tutar geçmişine girmez")
    # arayüz: dönemde iki ödeme yazar; eklenen kalemde ödeme tarihleri görünür ve dosyada kalır
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    a.ev("r=>{bView.bank={...detectFixedFromBank(r),n:r.length,unk:0,errs:[],files:['x'],ms:[]};renderBudget()}", rows)
    assert "Eyl 26 ₺90.000 (2 ödeme)" in a.text("[data-sug='income|MAAS ORNEK']"), a.text("[data-sug='income|MAAS ORNEK']")
    a.pg.click("#bankApply"); a.pg.wait_for_timeout(150)
    a.ev("()=>{applyData(JSON.parse(snapshot()));render()}")
    a.pg.select_option("#bMonth", "2026-09"); a.pg.wait_for_timeout(100)
    eq(a.text("#bIncome b"), "₺45.000", "Eylül geliri bir maaş")
    a.pg.click("#bIncome"); a.pg.wait_for_timeout(100)
    t = a.text("#bKpiList")
    assert "27.08.2026" in t and "25.09.2026" in t and "MAAS ODEMESI ORNEK AS" in t and "25.07.2026" not in t, t
    mid = a.ev("budget.items.find(i=>i.name==='Maaş').id")
    eq(len(a.ev(f"budget.items.find(i=>i.id==='{mid}').seen")), 3, "kalemin ödemeleri tarihleriyle dosyada")
    a.pg.click(f"#bKpiList [data-kitem='{mid}'] button"); a.pg.wait_for_timeout(200)
    a.pg.click(f"[data-item='{mid}'] .bdet > summary"); a.pg.wait_for_timeout(100)
    t = a.text(f"[data-item='{mid}']"); assert "Hesap özetindeki 3 ödeme" in t and "25.07.2026" in t, t
    a.close()


@test
def hesap_ozeti_bakiye_once_yazilmis(b, info):
    a = _butce_app(b, budget=False)
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    _bank(a, "hesap_bakiye_once.pdf")
    eq(a.ev(SUGS), BEKLENEN, "Bakiye sütunu Tutar'dan önce: tutar ve yön yine doğru")
    eq(a.ev("[bView.bank.n,bView.bank.unk]"), [20, 0])
    a.close()


@test
def hesap_ozeti_eski_kayit_onarimi_ve_kendi_hesap(b, info):
    a = _butce_app(b, budget=False)
    items = [{"id": "m", "kind": "income", "name": "Maaş", "src": "MAAS ORNEK", "amts": [{"from": "2026-07", "v": 45000}, {"from": "2026-09", "v": 90000}, {"from": "2026-10", "v": 45000}]},
             {"id": "k", "kind": "expense", "name": "Kira", "src": "KIRA", "amts": [{"from": "2026-07", "v": 15000}, {"from": "2026-09", "v": 30000}]},
             {"id": "z", "kind": "expense", "name": "Aidat", "src": "AIDAT", "amts": [{"from": "2026-07", "v": 750}, {"from": "2026-09", "v": 900}]},
             {"id": "e", "kind": "income", "name": "Elle", "amts": [{"from": "2026-07", "v": 1000}, {"from": "2026-09", "v": 2000}]}]
    got = a.ev("it=>{applyData({history:[],budget:{items:it}});return Object.fromEntries(budget.items.map(i=>[i.id,i.amts.map(x=>x.v)]))}", items)
    eq(got, {"m": [45000], "k": [15000], "z": [750, 900], "e": [1000, 2000]}, "eski sürümün iki katı tutarları atılır; gerçek değişiklik ve elle girilen kalır")
    rows = [{"date": f"2026-0{m}-15", "desc": "VIRMAN KENDI HESABIMA", "amt": 10000} for m in (7, 8, 9)]
    eq(a.ev("r=>detectFixedFromBank(r).sugs.map(s=>[s.own,s.on])", rows), [[True, False]], "kendi hesaplar arası aktarım işaretsiz")
    a.close()


@test
def hesap_ozeti_uc_ayda_bir_ikramiye(b, info):
    a = _butce_app(b, budget=False)   # kesim her ayın 26'sı
    R = lambda d, desc, v: {"date": d, "desc": desc, "amt": v}
    # maaş her ay (Ağustos'ta kesimden sonra yatıyor), ikramiye 3 ayda bir
    rows = [R(d, "MAAS ODEMESI ORNEK AS", 45000) for d in ("2026-04-15", "2026-05-15", "2026-06-15", "2026-07-25", "2026-08-27", "2026-09-25")]
    rows += [R("2026-04-20", "IKRAMIYE ODEMESI ORNEK AS", 30000), R("2026-07-20", "IKRAMIYE ODEMESI ORNEK AS", 30000)]
    got = a.ev("r=>Object.fromEntries(detectFixedFromBank(r).sugs.map(s=>[s.name,[s.every,s.regular,s.amts.map(x=>[x.from,x.v])]]))", rows)
    eq(got["Maaş"], [1, True, [["2026-04", 45000]]], "maaş her ay (dönemler atlasa da tarihler aylık)")
    eq(got["İkramiye"], [3, True, [["2026-04", 30000]]], "ikramiye 3 ayda bir")
    eq(a.ev("r=>detectFixedFromBank([...r,{date:'2026-05-02',desc:'ORNEK DANISMANLIK',amt:5000},{date:'2026-06-01',desc:'ORNEK DANISMANLIK',amt:5000},{date:'2026-09-28',desc:'ORNEK DANISMANLIK',amt:5000}]).rest.filter(s=>s.irregular).map(s=>s.name)", rows),
       ["Ornek Danismanlik"], "düzensiz aralıklı ödeme önerilmez")
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    a.ev("r=>{bView.bank={...detectFixedFromBank(r),n:r.length,unk:0,errs:[],files:['x'],ms:[]};renderBudget()}", rows)
    eq(a.ev("document.querySelector(\"[data-sug='income|IKRAMIYE ORNEK'] [data-every]\").value"), "3", "önizlemede sıklık")
    a.pg.click("#bankApply"); a.pg.wait_for_timeout(150)
    inc = lambda m: a.ev(f"monthBudget('{m}').income")
    eq([inc(m) for m in ("2026-07", "2026-08", "2026-09", "2026-10")], [75000, 45000, 45000, 75000], "ikramiye yalnızca Temmuz ve Ekim'de")
    ik = a.ev("budget.items.find(i=>i.name==='İkramiye').id")
    assert "3 ayda bir" in a.text(f"[data-item='{ik}'] .bihead")
    a.pg.select_option("#bMonth", "2026-08"); a.pg.click("#bIncome"); a.pg.wait_for_timeout(100)
    assert "İkramiye (3 ayda bir, sonraki Ekim 2026)" in a.text("#bKpiList"), a.text("#bKpiList")
    # elle her aya çevirince her ay sayılır; geri al
    a.pg.click(f"[data-item='{ik}'] .bihead"); a.pg.wait_for_timeout(100)
    a.pg.select_option(f"[data-item='{ik}'] [data-every]", "1"); a.pg.wait_for_timeout(150)
    eq(inc("2026-08"), 75000, "her ay"); a.pg.click("#undoBtn"); a.pg.wait_for_timeout(150); eq(inc("2026-08"), 45000, "geri al")
    # önceki sürümle (sıklıksız) eklenmiş ikramiye açılışta ödeme tarihlerinden 3 ayda bire döner
    old = {"id": "o", "kind": "income", "name": "İkramiye", "src": "IKRAMIYE ORNEK", "amts": [{"from": "2026-04", "v": 30000}],
           "seen": [{"d": "2026-04-20", "p": "2026-04", "desc": "IKRAMIYE", "v": 30000}, {"d": "2026-07-20", "p": "2026-07", "desc": "IKRAMIYE", "v": 30000}]}
    eq(a.ev("o=>{applyData({history:[],budget:{items:[o]}});return [budget.items[0].every,monthBudget('2026-08').income]}", old), [3, 0], "eski kayıt onarıldı")
    # elle her ay olarak kaydedilmiş ikramiye: yeniden yüklemede sıklık değişikliği önerilir
    a.ev("o=>{applyData({history:[],budget:{items:[{...o,every:1}]}});render()}", old)
    eq(a.ev("r=>detectFixedFromBank(r).sugs.filter(s=>s.type==='change').map(s=>[s.itemName,s.freqFrom,s.every,s.amtCh])", rows), [["İkramiye", 1, 3, False]], "sıklık değişikliği önerisi")
    a.close()


def _kur_app(b, respond, respond2=None):
    """USD ve gram altın birikimi olan bir sayfa; kur servisi taklit edilir: jsDelivr `respond(route)`,
    yedek adres `respond2` (verilmezse o da `respond`). İstekler geliş sırasıyla `reqs`'e yazılır."""
    a = _butce_app(b, budget=False)
    reqs = []
    def handler(fn):
        def h(route):
            reqs.append(route.request); fn(route)
        return h
    a.pg.route(RATE_JSD, handler(respond))
    a.pg.route(RATE_PAGES, handler(respond2 or respond))
    a.ev("()=>{budget.assets=[{id:'u',name:'Dolar',type:'USD',qty:1000,upd:''},{id:'g',name:'Bilezik',type:'GAU',qty:10,upd:''},{id:'c',name:'Çeyrek',type:'CEYREK',qty:2,upd:''},{id:'b',name:'Bilezik 22',type:'G22',qty:5,upd:''}];render()}")
    return a, reqs


KUR = {"date": "2026-09-27", "usd": {"try": 41.5, "eur": 0.86, "xau": 0.00025, "gbp": 0.75}}
CORS = {"Access-Control-Allow-Origin": "*"}
GRAM = 41.5 / 0.00025 / 31.1034768


def tl2(v):
    """fmt2 gibi: ₺1.234,56"""
    return "₺" + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@test
def birikim_kurlar_internetten(b, info):
    a, reqs = _kur_app(b, lambda r: r.fulfill(status=200, headers=CORS, json=KUR))
    eq(len(reqs), 0, "Harcamalar sekmesi istek atmaz")
    a.pg.click("#tabBudget"); a.pg.wait_for_function("document.querySelector('#rateStatus')&&/Güncellendi/.test(document.querySelector('#rateStatus').textContent)", timeout=10000)
    eq(len(reqs), 1, "tek istek (ilk adres çalışınca yedek denenmez)")
    r = reqs[0]
    eq(r.url, RATE_JSD, "sabit adres, veri eklenmez"); eq(r.method, "GET")
    h = r.headers; assert "cookie" not in h and "referer" not in h, h
    gram = 41.5 / 0.00025 / 31.1034768
    eq(a.ev("budget.rates"), {"USD": {"v": 41.5, "date": "2026-09-27", "auto": True}, "EUR": {"v": round(41.5 / 0.86, 2), "date": "2026-09-27", "auto": True},
                              "GAU": {"v": round(gram, 2), "date": "2026-09-27", "auto": True}, "G22": {"v": round(gram * 22 / 24, 2), "date": "2026-09-27", "auto": True},
                              "CEYREK": {"v": round(gram * 1.6038, 2), "date": "2026-09-27", "auto": True}}, "kurlar (22 ayar = 24 ayar × 22/24)")
    t = a.ev("document.querySelector('#budget .rates').textContent")
    assert "internetten" in t and "27.09.2026" in t and "ons fiyatından" in t and "cdn.jsdelivr.net" in t, t
    assert "pages.dev" not in t and "korundu" not in t, t
    # güncellemeden sonra kısa özet: dört kurun yeni fiyatı
    s = a.text("#rateSum")
    for want in ("Yeni kurlar", "Dolar", tl2(41.5), "Euro", tl2(round(41.5 / 0.86, 2)), "Gram altın (24 ayar)", tl2(round(GRAM, 2)),
                 "Gram altın (22 ayar)", tl2(round(GRAM * 22 / 24, 2)), "Çeyrek altın", tl2(round(GRAM * 1.6038, 2))):
        assert want in s, f"{want}: {s}"
    eq(s.count("yeni"), 5, "önceki kayıt yoktu"); assert "elle" not in s, s
    assert '"auto": true' in a.ev("snapshot()"), "kurlar dosyaya yazılır"
    eq(a.text("#aTotal"), f"₺{round(41.5*1000 + round(gram,2)*10 + round(gram*1.6038,2)*2 + round(gram*22/24,2)*5):,}".replace(",", "."), "toplam")
    # sekme değiştirip dönünce yeni istek yok; düğmeyle yenilenir
    a.pg.click("#tabSpend"); a.pg.click("#tabBudget"); a.pg.wait_for_timeout(200); eq(len(reqs), 1, "oturumda bir kez")
    a.ev("$('rateFold').open=true"); a.pg.click("#rateRefresh"); a.pg.wait_for_timeout(300); eq(len(reqs), 2, "Kurları güncelle")
    a.close()


@test
def birikim_kurlar_internet_yoksa_kayitli(b, info):
    a, reqs = _kur_app(b, lambda r: r.abort())
    a.ev("()=>{budget.rates={USD:{v:40,date:'2026-09-20',auto:true},GAU:{v:5000,date:'2026-09-28'}}}")
    a.pg.click("#tabBudget"); a.pg.wait_for_function("/güncellenemedi/.test((document.querySelector('#rateStatus')||{}).textContent||'')", timeout=10000)
    eq(a.ev("budget.rates"), {"USD": {"v": 40, "date": "2026-09-20", "auto": True}, "GAU": {"v": 5000, "date": "2026-09-28"}}, "kayıtlı kurlar korunur")
    assert "kayıtlı" in a.text("#budget .rates") and "elle girildi" in a.text("#budget .rates"), a.text("#budget .rates")
    a.close()
    # internet varken: elle girilen kur tarihi ne olursa olsun ezilmez (sahibin kararı), eski otomatik dolar güncellenir
    a, reqs = _kur_app(b, lambda r: r.fulfill(status=200, headers=CORS, json=KUR))
    a.ev("()=>{budget.rates={USD:{v:40,date:'2026-09-20',auto:true},GAU:{v:5000,date:'2026-09-28'},EUR:{v:45,date:'2026-09-01'}}}")
    a.pg.click("#tabBudget"); a.pg.wait_for_function("/Güncellendi/.test((document.querySelector('#rateStatus')||{}).textContent||'')", timeout=10000)
    eq(a.ev("[budget.rates.USD.v,budget.rates.GAU.v,!!budget.rates.GAU.auto,budget.rates.EUR.v,!!budget.rates.EUR.auto]"), [41.5, 5000, False, 45, False],
       "elle girilen kurlar (yeni ve eski tarihli) korunur")
    assert "elle girdiğiniz 2 kur korundu" in a.text("#rateStatus"), a.text("#rateStatus")
    s = a.text("#rateSum")
    assert "▲ %3,8" in s and "önceki ₺40,00" in s, s
    assert "elle girdiğiniz ₺5.000,00 korunuyor" in s and f"internette {tl2(round(GRAM, 2))}" in s, s
    assert "elle girdiğiniz ₺45,00 korunuyor" in s, s
    # "Bunu kullan": internetteki gram fiyatına geçer, geri alınabilir
    a.pg.click("#rateSum [data-use='GAU']"); a.pg.wait_for_timeout(150)
    eq(a.ev("budget.rates.GAU"), {"v": round(GRAM, 2), "date": "2026-09-27", "auto": True}, "internetteki kur kullanıldı")
    eq(json.loads(a.ev("snapshot()"))["budget"]["rates"]["GAU"], {"v": round(GRAM, 2), "date": "2026-09-27", "auto": True}, "kayıt dosyasına da yazılır")
    s = a.text("#rateSum"); assert "elle girdiğiniz ₺5.000,00" not in s and "Gram altın" in s, s
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(150)
    eq(a.ev("budget.rates.GAU"), {"v": 5000, "date": "2026-09-28"}, "geri al")
    a.close()
    # döviz/altın birikimi yoksa hiç istek yok
    a = _butce_app(b); n = []
    for u in RATE_URLS:
        a.pg.route(u, lambda r: (n.append(1), r.abort()))
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(300)
    eq(len(n), 0, "birikimsiz istek yok"); eq(a.pg.locator("#rateStatus").count(), 0)
    a.close()


RATE_DONE = "(document.querySelector('#rateStatus')||{}).textContent&&!/güncelleniyor/.test(document.querySelector('#rateStatus').textContent)"


@test
def birikim_kurlar_yedek_adres(b, info):
    """jsDelivr cevap vermezse yedek adres (pages.dev) denenir; ilk adresin neden çalışmadığı yazılır."""
    ok = lambda r: r.fulfill(status=200, headers=CORS, json=KUR)
    hang = []   # cevapsız bırakılan istekler; sayfa kapanmadan önce kapatılır
    cases = [
        ("bağlantı kesik", lambda r: r.abort(), None, "bağlantı kurulamadı"),
        ("404", lambda r: r.fulfill(status=404, headers=CORS, body="yok"), None, "HTTP 404"),
        ("yanıt yok", hang.append, "RATE_TIMEOUT=1500", "zaman aşımı"),
    ]
    for name, respond, setup, want in cases:
        a, reqs = _kur_app(b, respond, ok)
        a.ev("()=>{budget.rates={USD:{v:40,date:'2026-09-20',auto:true}}}")
        if setup: a.ev(setup)
        a.pg.click("#tabBudget")
        a.pg.wait_for_function(RATE_DONE, timeout=15000)
        eq([r.url for r in reqs], RATE_URLS, f"{name}: önce jsDelivr, sonra yedek")
        t = a.ev("$('rateStatus').textContent")
        assert "Güncellendi" in t and "Kaynak: latest.currency-api.pages.dev" in t, f"{name}: {t}"
        assert "cdn.jsdelivr.net" in t and want in t, f"{name}: {t}"
        eq(a.ev("budget.rates.USD"), {"v": 41.5, "date": "2026-09-27", "auto": True}, f"{name}: yedekten gelen kur")
        for r in hang:
            try: r.abort()
            except Exception: pass   # tarayıcı isteği zaten iptal etmiş olabilir
        hang.clear()
        a.close()


@test
def birikim_kurlar_hata_ayrintisi(b, info):
    hang = []   # cevapsız bırakılan istekler; sayfa kapanmadan önce kapatılır
    cases = [
        ("bağlantı kesik", lambda r: r.abort(), None, "bağlantı kurulamadı"),
        ("404", lambda r: r.fulfill(status=404, headers=CORS, body="yok"), None, "HTTP 404"),
        ("bozuk JSON", lambda r: r.fulfill(status=200, headers=CORS, body="<html>"), None, "beklenmeyen yanıt"),
        # cevap hiç gelmez: 1 ms'lik süre yük altında isteği gönderilmeden iptal edebiliyordu (ilk adres reqs'e düşmüyordu)
        ("zaman aşımı", hang.append, "RATE_TIMEOUT=300", "zaman aşımı"),
        ("yönlendirme", lambda r: r.fulfill(status=302, headers={**CORS, "Location": "https://example.com/kur.json"}), None, "ağ kilidi engelledi"),
    ]
    for name, respond, setup, want in cases:
        a, reqs = _kur_app(b, respond)
        a.ev("()=>{budget.rates={USD:{v:40,date:'2026-09-20',auto:true}}}")
        if setup: a.ev(setup)
        a.pg.click("#tabBudget")
        a.pg.wait_for_function(RATE_DONE, timeout=15000)
        eq([r.url for r in reqs], RATE_URLS, f"{name}: iki adres de denenir")
        t = a.ev("$('rateStatus').textContent")
        assert "Kayıtlı kurlar kullanılıyor" in t and "cdn.jsdelivr.net" in t and "latest.currency-api.pages.dev" in t, f"{name}: {t}"
        assert t.count(want) == 2, f"{name}: her adresin nedeni yazılır: {t}"
        eq(a.ev("budget.rates.USD.v"), 40, f"{name}: kayıtlı kur korunur")
        for r in hang:
            try: r.abort()
            except Exception: pass   # tarayıcı isteği zaten iptal etmiş olabilir
        hang.clear()
        a.close()

# ---------------------------------------------------------------- Yeni ekstre ekle kartı
def _choose(a, btn, name):
    """Karttaki düğmeye basar, açılan dosya seçicide dosyayı seçer."""
    with a.pg.expect_file_chooser() as fc:
        a.pg.click(btn)
    fc.value.set_files(f(name))


@test
def ekstre_ekle_karti_eksik_donemler(b, info):
    a = App(b)
    a.upload_many(["e_mayis.pdf", "e_temmuz.pdf"])
    row = "#addCard li[data-card='4321']"
    assert "Kart •4321" in a.text(row), a.text(row)
    assert not a.pg.is_visible("#addCard [data-info]"), "ayrıntı kapalı başlar"
    a.pg.click("#acMore > summary"); a.pg.wait_for_timeout(100)
    assert "son ekstre 26.07.2026" in a.text("#addCard [data-info='4321']")
    # 28.09: Ağustos (26.08) ve Eylül (26.09 + 2 gün) gelmiş olmalı; Haziran ilk ile son ekstre arasında eksik
    eq(a.text(row + " [data-miss]"), "Ağustos, Eylül dönemi eklenmedi")
    eq(a.text(row + " [data-gap]"), "arada eksik: Haziran")
    eq(a.text("#acMissN"), "3 dönem eksik")
    assert "henüz eklenmedi" in a.text("#addCard li[data-bank]")
    assert "Sırada: Kart •4321 → Haziran, Ağustos, Eylül dönemi" in a.text("#nextStep"), a.text("#msg")
    # Özet'te tek ekleme yeri kart; üst çubuktaki düğme Daha fazla'da kalır; kart başka ekranda görünmez
    assert not a.pg.is_visible("#tbAdd")
    a.screen("tx"); eq(a.pg.locator("#addBox").count(), 0, "İşlemler ekranında kart yok")
    a.screen("more"); assert a.pg.is_visible("#tbAdd")
    a.screen("spend")
    # karttan tek dosya: önizleme (son adım uyarısı) → Ekle ve göster → sonuç kartı ve sıradaki dönem
    _choose(a, row + " [data-add]", "e_eylul.pdf")
    a.pg.wait_for_function("!document.getElementById('setup').classList.contains('hide')", timeout=20000)
    assert "Henüz eklenmedi" in a.text("#setupLast")
    assert not a.pg.is_visible("#bankHint"), "kart ekstresinde hesap özeti uyarısı yok"
    a.pg.click("#run"); a.pg.wait_for_timeout(150)
    t = a.text("#msg .flist"); assert "e_eylul.pdf" in t and "Kesim 26.09.2026 · 1 yeni" in t and "✓ Tutuyor" in t, t
    assert "Sırada: Kart •4321 → Haziran, Ağustos dönemi" in a.text("#nextStep"), a.text("#nextStep")
    eq(a.pg.locator(row + " [data-miss]").count(), 0, "son dönemden sonra eksik yok")
    assert "güncel" not in a.text(row), "arada eksik varken güncel denmez"
    eq(a.text(row + " [data-gap]"), "arada eksik: Haziran, Ağustos")
    a.close()


@test
def ekstre_ekle_karti_iki_kart_ve_guncel(b, info):
    a = App(b)
    a.upload_many(["kart_a.pdf", "kart_b.pdf"])
    eq(a.ev("[...document.querySelectorAll('#addCard li[data-card]')].map(l=>l.dataset.card)"), ["1234", "5678"], "kart başına bir satır")
    a.ev("$('acMore').open=true")
    assert "son ekstre 26.08.2026" in a.text("#addCard [data-info='1234']")
    assert "son ekstre 20.08.2026" in a.text("#addCard [data-info='5678']")
    eq(a.text("#addCard li[data-card='5678'] [data-miss]"), "Eylül dönemi eklenmedi")
    a.close()
    a = App(b)
    a.import_("e_eylul.pdf")
    assert "✓ Kart ekstreleri güncel" in a.text("#acMore > summary"), a.text("#addBox")
    # güncelken tek satır: başlık ve ekleme düğmesi; liste ve hesap özeti kapalı ayrıntıda
    eq(a.pg.locator("#addCard li[data-card]").count(), 0); assert a.pg.is_visible("#acCard") and not a.pg.is_visible("#acBank")
    assert a.pg.locator("#addBox").bounding_box()["height"] <= 56, "tek satır"
    a.pg.click("#acMore > summary"); a.pg.wait_for_timeout(100)
    assert "son ekstre 26.09.2026" in a.text("#addCard [data-info='4321']") and a.pg.is_visible("#acBank")
    assert "✓ Kart ekstreleri güncel" in a.text("#nextStep")
    a.close()


@test
def ekstre_ekle_karti_hesap_ozeti(b, info):
    a = _butce_app(b, budget=False)
    hist = a.ev("JSON.stringify(history)")
    a.pg.click("#acMore > summary"); a.pg.wait_for_timeout(100)
    assert "henüz eklenmedi" in a.text("#addCard li[data-bank]")
    # "Hesap özeti ekle": Birikim'e geçer ve hesap özeti seçicisini açar
    _choose(a, "#acBank", "hesap_isaretli.pdf")
    eq(a.ev("tab"), "budget")
    a.pg.wait_for_function("bView.bank&&!bView.bank.busy", timeout=20000); a.pg.wait_for_timeout(100)
    a.pg.click("#bankApply"); a.pg.wait_for_timeout(150)
    eq(a.ev("budget.bankLast"), "2026-09-22", "okunan en yeni hareketin günü")
    assert "Son hareket 22.09.2026" in a.text("#bankLastInfo")
    snap = json.loads(a.ev("snapshot()"))
    eq(snap["budget"]["bankLast"], "2026-09-22", "kayıt dosyasına yazılır")
    assert "KREDI KARTI ODEMESI" not in json.dumps(snap) and "ATM PARA" not in json.dumps(snap), "hareketler yazılmaz"
    eq(a.ev("JSON.stringify(history)"), hist, "kart geçmişi değişmez")
    a.screen("spend")
    a.ev("$('acMore').open=true")
    assert "son hareket 22.09.2026" in a.text("#addCard li[data-bank]")
    # dosyadan yeniden açılınca korunur; geri al ile silinir
    a.ev("s=>{applyData(JSON.parse(s));render()}", json.dumps(snap))
    eq(a.ev("budget.bankLast"), "2026-09-22", "yeniden açılınca")
    a.close()
    a = _butce_app(b, budget=False)
    a.pg.click("#tabBudget"); a.pg.wait_for_timeout(100)
    _bank(a, "hesap_isaretli.pdf")
    a.pg.click("#bankApply"); a.pg.wait_for_timeout(150)
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(150)
    eq(a.ev("budget.bankLast===undefined&&budget.items.length"), 0, "geri al")
    # hiçbir öneri seçilmese de okunduğu not edilir; "Vazgeç" hiçbir şeyi değiştirmez
    _bank(a, "hesap_isaretli.pdf")
    a.pg.click("#bankCancel"); a.pg.wait_for_timeout(100)
    eq(a.ev("budget.bankLast===undefined"), True, "vazgeç")
    _bank(a, "hesap_isaretli.pdf")
    for c in a.pg.locator("#bankBox [data-on]").all():
        c.uncheck()
    a.pg.click("#bankApply"); a.pg.wait_for_timeout(150)
    eq([a.ev("budget.bankLast"), a.ev("budget.items.length")], ["2026-09-22", 0], "seçilmese de okundu")
    assert "22.09.2026" in a.text("#bankLastInfo"), a.text("#bankLastInfo")
    a.close()


@test
def hesap_ozeti_kart_akisinda_uyari(b, info):
    a = App(b, width=360)
    a.load("k_temmuz.pdf")
    assert not a.pg.is_visible("#bankHint"), "kart ekstresinde uyarı yok"
    for name in ["hesap_borc_alacak.csv", "hesap_isaretli.pdf"]:
        a.load(name)
        assert a.pg.is_visible("#bankHint"), name
        assert "vadesiz hesap özeti gibi görünüyor" in a.text("#bankHint"), name
    # "Hesap özeti olarak oku": aynı dosya Birikim'deki önerilere gider, kart geçmişine bir şey eklenmez
    a.pg.click("#asBank")
    a.pg.wait_for_function("bView.bank&&!bView.bank.busy", timeout=20000); a.pg.wait_for_timeout(100)
    eq(a.ev("tab"), "budget")
    assert a.ev("bView.bank.sugs.length") > 0
    eq(a.ev("history.length"), 0, "kart geçmişi boş kalır")
    assert not a.pg.is_visible("#setup") and not a.pg.is_visible("#bankHint")
    a.close()
    # çoklu yüklemede hesap özeti harcama olarak eklenmez; tek düğmeyle önerilere gider
    a = App(b)
    a.upload_many(["kart_a.pdf", "hesap_isaretli.pdf"])
    t = a.text("#msg .frow.fwarn"); assert "hesap_isaretli.pdf" in t and "Eklenmedi: vadesiz hesap özeti gibi görünüyor" in t, t
    assert "1/2 dosya işlendi, 2 yeni kayıt" in a.text("#msg"), a.text("#msg")
    hist = a.ev("JSON.stringify(history)")
    eq(a.ev("history.filter(t=>!t.est).map(t=>t.desc).sort()"), ["MİGROS ANKARA TR", "SHELL ORNEK ANKARA TR"], "yalnızca kart harcamaları")
    a.pg.click("#msgBank")
    a.pg.wait_for_function("bView.bank&&!bView.bank.busy", timeout=20000); a.pg.wait_for_timeout(100)
    assert a.ev("tab") == "budget" and a.ev("bView.bank.sugs.length") > 0
    eq(a.ev("JSON.stringify(history)"), hist, "hareketler harcamalara girmez")
    a.close()


ST = "cardStatus().map(c=>[c.card,c.last,c.missing,c.gaps])"


@test
def ekstre_ekle_karti_kart_eslestirme(b, info):
    # aynı gün kesilen iki kart: ikincisi birincisini ezmez
    a = App(b)
    a.upload_many(["ayni_a.pdf", "ayni_b.pdf"])
    eq(a.ev(ST), [["1111", "2026-09-26", [], []], ["2222", "2026-09-26", [], []]], "aynı gün kesilen iki kart")
    a.close()
    # numarasız eski ekstre (26'sı), aynı gün kesilen numaralı karta aittir; ayrı kart sayılıp hep eksik görünmez
    a = App(b)
    a.upload_many(["k_temmuz.pdf", "k_agustos.pdf", "e_eylul.pdf"])
    eq(a.ev(ST), [["4321", "2026-09-26", [], []]], "numarasız ekstreler birleşir")
    a.close()
    # kesim günü uymuyorsa (26 / 20) ayrı satır kalır
    a = App(b)
    a.upload_many(["k_temmuz.pdf", "kart_b.pdf"])
    eq(a.ev(ST), [["5678", "2026-08-20", ["2026-09"], []], ["", "2026-07-26", ["2026-08", "2026-09"], []]], "uymayan numarasız ekstre ayrı")
    a.close()


@test
def ekstre_ekle_karti_ekstresiz_guncel_demez(b, info):
    a = App(b)
    a.ev("()=>{applyData({history:[{id:'x1',date:'2026-05-10',desc:'ORNEK MARKET',amt:100}]});render()}")
    a.ev("$('acMore').open=true"); t = a.text("#addCard")
    assert "güncel" not in t and "Yeni ekstre ekle" in t, t
    assert "son işlem 10.05.2026" in t, t
    eq(a.ev("nextHint()"), "", "ekstre yokken sıradaki dönem de güncel de denmez")
    a.close()


@test
def ekstre_ekle_karti_artik_kullanmiyorum(b, info):
    a = App(b)
    a.upload_many(["kart_a.pdf", "kart_b.pdf"])
    eq(a.text("#acMissN"), "2 dönem eksik")
    a.pg.click("#addCard li[data-card='5678'] [data-close]"); a.pg.wait_for_timeout(150)
    eq(a.text("#acMissN"), "1 dönem eksik")
    assert "5678" not in a.ev("nextHint()"), a.ev("nextHint()")
    eq(a.ev("history.filter(t=>t.card==='5678').length"), 2, "işlemler silinmez")
    snap = a.ev("snapshot()")
    a.pg.click("#undoBtn"); a.pg.wait_for_timeout(150)
    eq(a.text("#acMissN"), "2 dönem eksik", "geri al")
    # dosyadan açılınca korunur, "Yeniden takip et" ile döner
    a.ev("s=>{applyData(JSON.parse(s));render()}", snap)
    eq(a.text("#acMissN"), "1 dönem eksik", "dosyada korunur")
    a.ev("$('acMore').open=true"); a.pg.click("#acClosed > summary"); a.pg.wait_for_timeout(100)
    assert "•5678" in a.text("#acClosed")
    a.pg.click("#acClosed [data-reopen='5678']"); a.pg.wait_for_timeout(150)
    eq(a.text("#acMissN"), "2 dönem eksik", "yeniden takip")
    # kapatılan karta yeni ekstre gelirse kendiliğinden yeniden takip edilir
    a.ev("()=>{closedCards={'5678':'2026-07-20'};render()}")
    eq(a.text("#acMissN"), "2 dönem eksik", "yeni ekstre gelince")
    # eski dosyada alan yoksa sorunsuz açılır; kategori paylaşımına girmez
    a.ev("()=>{const d=JSON.parse(snapshot());delete d.closedCards;applyData(d);render()}")
    eq(a.ev("Object.keys(closedCards).length"), 0)
    a.close()


@test
def ekstre_listesi_silinince_temizlenir(b, info):
    a = App(b)
    a.pg.on("dialog", lambda d: d.accept())
    a.upload_many(["e_mayis.pdf", "e_temmuz.pdf"])
    a.ev("$('clr').click()"); a.pg.wait_for_timeout(200)
    eq(a.ev("[history.length,Object.keys(statements).length]"), [0, 0], "geçmişi sil")
    a.import_("e_eylul.pdf")
    eq(a.ev(ST), [["4321", "2026-09-26", [], []]], "silinen ekstreler eklenmiş sayılmaz")
    # yeni boş kayda önceki dosyanın ekstreleri taşınmaz
    a.ev("()=>{closedCards={'4321':'2026-09-26'};resetData();openRecord()}")
    eq(a.ev("[history.length,Object.keys(statements).length,Object.keys(closedCards).length]"), [0, 0, 0], "yeni kayıt")
    a.close()


@test
def yukleme_sonucu_ekranda_ve_geri_alinir(b, info):
    a = App(b, width=360)
    a.pg.set_viewport_size({"width": 360, "height": 740})
    a.import_("e_temmuz.pdf"); a.pg.wait_for_timeout(1200)
    # sonuç satırı ekranda, Kaydet çubuğunun altında kalmıyor
    r = a.ev("(()=>{const m=document.querySelector('#msg .frow').getBoundingClientRect(),s=$('saveBar').getBoundingClientRect(),n=$('nextStep').getBoundingClientRect();return [m.top-s.bottom,innerHeight-90-n.top]})()")
    assert r[0] >= 0 and r[1] > 0, f"sonuç görünmüyor: {r}"
    assert not a.pg.is_visible("#saveBar"), "kaydetme düğmesi yok; kendiliğinden saklanır"
    K = "JSON.stringify([history,statements])"
    one = a.ev(K)
    # çoklu yükleme geri alınır: önceki hale birebir döner, 6 sn'lik bildirime bağlı değil
    a.upload_many(["e_eylul.pdf", "kart_a.pdf"])
    assert a.ev(K) != one
    a.pg.wait_for_timeout(300)
    a.pg.click("#undoImport"); a.pg.wait_for_timeout(200)
    eq(a.ev(K), one, "çoklu yükleme geri alındı")
    assert "geri alındı" in a.text("#msg"), a.text("#msg")
    # tek yükleme geri alınır
    a.import_("e_eylul.pdf"); assert a.ev(K) != one
    a.pg.click("#undoImport"); a.pg.wait_for_timeout(200)
    eq(a.ev(K), one, "tek yükleme geri alındı")
    # sonraki değişiklikten sonra düğme kalkar (o değişikliği de silmesin)
    a.import_("e_eylul.pdf")
    a.ev("undoable('deneme',()=>{notes.x='y'})"); a.pg.wait_for_timeout(100)
    eq(a.pg.locator("#undoImport").count(), 0, "başka değişiklikten sonra")
    a.close()


@test
def cevrimdisi_yazisi_yok(b, info):
    a = App(b)
    no = lambda: "çevrimdışı" not in a.ev("(document.title+document.body.innerText+[...document.querySelectorAll('[title]')].map(e=>e.title).join()).toLocaleLowerCase('tr')")
    assert no(), "giriş ekranı"
    assert "cihazınızda kalır" in a.text(".lock"), a.text(".lock")
    a.import_("e_eylul.pdf")
    for s in ("spend", "tx", "trend", "budget", "more"):
        a.screen(s); assert no(), s
    a.close()


# ---------------------------------------------------------------- Hatırlama (kayıt kendiliğinden tarayıcıda)
class Site:
    """Uygulamayı kökte ve /onizleme/x/ altında yayınlayan yerel sunucu (GitHub Pages düzeni)."""

    def __enter__(self):
        import shutil
        import tempfile
        import threading
        from functools import partial
        from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
        root = os.path.abspath(os.path.join(HERE, ".."))
        self.dir = tempfile.mkdtemp(prefix="site_", dir=OUT)
        for d in (self.dir, os.path.join(self.dir, "onizleme", "x")):
            os.makedirs(d, exist_ok=True)
            for n in ["index.html", "sw.js", "manifest.webmanifest"]:
                shutil.copy(os.path.join(root, n), d)
            shutil.copytree(os.path.join(root, "icons"), os.path.join(d, "icons"))

        class Quiet(SimpleHTTPRequestHandler):
            def log_message(self, *a): pass

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=self.dir))
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}/"
        return self

    def __exit__(self, *a):
        import shutil
        self.srv.shutdown(); self.srv.server_close(); shutil.rmtree(self.dir, ignore_errors=True)


# Tarayıcı deposundaki her şey: {veritabanı: {anahtar: kayıt}}
DEPO = """async()=>{const out={};
  for(const {name} of await indexedDB.databases()){
    const db=await new Promise((r,j)=>{const q=indexedDB.open(name);q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error)});
    out[name]={};
    for(const st of db.objectStoreNames){const s=db.transaction(st).objectStore(st), g=x=>new Promise(r=>{x.onsuccess=()=>r(x.result)});
      const ks=await g(s.getAllKeys()), vs=await g(s.getAll()); ks.forEach((k,i)=>{const v=vs[i];out[name][k]=v})}
    db.close();
  } return out}"""


def _kayit(a):
    """Telefonda saklanan kayıt (yoksa None)."""
    a.ev("window.memIdle&&memIdle()")
    return next((v["record"] for v in a.ev(DEPO).values() if "record" in v), None)


def _depoya(a, js):
    """Saklanan kaydı elle değiştirir (bozuk kayıt senaryosu)."""
    a.ev("""async js=>{const [{name}]=await indexedDB.databases();
      const db=await new Promise(r=>{const q=indexedDB.open(name);q.onsuccess=()=>r(q.result)});
      const tx=db.transaction(db.objectStoreNames[0],"readwrite"), s=tx.objectStore(db.objectStoreNames[0]);
      const g=s.get("record"); g.onsuccess=()=>{const r=g.result; (new Function("r",js))(r); s.put(r,"record")};
      await new Promise(r=>{tx.oncomplete=r}); db.close()}""", js)


def _dosya(name, d):
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(d, fh)
    return path


def _dosya_ac(a, path):
    a.pg.set_input_files("#openData", path); a.pg.wait_for_timeout(250)


ICERIK = "(()=>{const s=JSON.parse(snapshot());delete s.updated;return s})()"


@test
def kendiliginden_hatirlanir(b, info):
    """Normal site gibi: ekstre eklenir, sayfa kapanıp açılınca her şey hazır; hiçbir şey sorulmaz."""
    for width in (360, 1200):
        with Site() as site:
            a = App(b, width=width, url=site.url, init="window._klasor=0;window.showDirectoryPicker=async()=>{window._klasor++;throw new DOMException('x','AbortError')}")
            ilk = a.text("body").lower()
            for soz in ("klasör", "kaydet", "hatırla'", "json", "kayıt dosya", "yeni başla"):
                assert soz not in ilk, f"ilk ekranda '{soz}' geçmez: {ilk}"
            eq(a.pg.locator("main button:visible, main label.btn:visible, .drop .btn:visible").filter(has_text="Dosya seç").count(), 1, "tek ekleme düğmesi")
            a.import_("arti.pdf"); a.period(""); assert not a.pg.is_visible("#saveBar"), "kaydetmek istenmez"
            a.ev("undoable('bütçe',()=>{budget.items.push({id:'m',kind:'income',name:'Maaş',amts:[{from:'2026-01',v:45000}],to:'',card:false,every:1})})")
            a.ev("setPref('theme','dark')")
            eq(json.loads(_kayit(a)["text"])["prefs"]["theme"], "dark", "her değişiklik hemen saklanır")
            icerik, toplam = a.ev(ICERIK), a.total()
            a.pg.goto("about:blank"); a.pg.goto(site.url); a.ready()
            eq(a.total(), toplam, "açılışta hazır"); eq(a.ev(ICERIK), icerik, "bütçe, tema ve kurallar dahil aynen")
            for sel in ["#drop", ".intro", "#saveBar", "#startBox button", "#oldRestore"]:
                assert not a.pg.is_visible(sel), f"{sel}: açılışta hiçbir şey sorulmaz"
            # yeni ekstre ve geri alma da saklanır
            a.import_("e_eylul.pdf"); n = a.ev("history.length")
            eq(len(json.loads(_kayit(a)["text"])["history"]), n, "yeni ekstre saklandı")
            a.pg.click("#undoImport"); a.pg.wait_for_timeout(150)
            eq(len(json.loads(_kayit(a)["text"])["history"]), len(icerik["history"]), "geri alma saklandı")
            a.screen("more"); a.pg.click("#recCard .help > summary"); assert "görebilir" in a.text("#recCard"), "cihazı kullananın görebileceği yazar"
            eq(a.ev("window._klasor"), 0, "klasör penceresi hiç açılmaz")
            a.close()


@test
def tum_verilerimi_sil(b, info):
    with Site() as site:
        a = App(b, width=390, url=site.url)
        a.import_("arti.pdf"); assert _kayit(a)
        a.screen("more"); a.answer(False); a.pg.click("#memOff"); a.pg.wait_for_timeout(150)
        assert "yedek" in a.prompts[0].lower() and "geri alınamaz" in a.prompts[0], a.prompts
        assert _kayit(a) and a.ev("history.length") > 0, "vazgeçince her şey durur"
        a.ev("undoable('x',()=>{excluded.add('Market')})")
        a.answer(True); a.pg.click("#memOff"); a.pg.wait_for_function("!history.length"); a.pg.wait_for_timeout(200)
        eq(a.ev("indexedDB.databases()"), [], "depo boş"); eq(a.ev("[...excluded]"), [])
        assert a.pg.is_visible("#drop") and not a.pg.is_visible("#saveBar"), "ilk ekrana döner"
        assert not a.pg.locator("#toast button").count(), "geri alma silinen veriyi getirmez"
        a.reload(); eq(a.ev("history.length"), 0, "sonraki açılış boş")
        a.import_("arti.pdf"); assert _kayit(a), "yeni ekstre yine saklanır"
        a.close()


@test
def yedekten_geri_yuklerken_onay(b, info):
    H = lambda d: [{"id": d, "date": "2026-08-01", "desc": d, "amt": 10}]
    with Site() as site:
        a = App(b, width=390, url=site.url)
        a.answer(False); _dosya_ac(a, _dosya("k_ilk.json", {"updated": "2026-09-20T09:00:00.000Z", "history": H("ILK")}))
        eq(a.prompts, [], "boşken sorulmaz"); assert "1 işlem" in a.text("#msg"), a.text("#msg")
        # daha eski yedek: onay; vazgeçince hiçbir şey değişmez
        eski = _dosya("k_eski.json", {"updated": "2026-06-01T09:00:00.000Z", "history": H("ESKI")})
        _dosya_ac(a, eski)
        assert "daha eski" in a.prompts[0], a.prompts
        eq(a.ev("history[0].desc"), "ILK"); eq(json.loads(_kayit(a)["text"])["history"][0]["desc"], "ILK")
        a.answer(True); _dosya_ac(a, eski)
        eq(json.loads(_kayit(a)["text"])["history"][0]["desc"], "ESKI", "onaylanınca saklanan da değişir")
        # daha yeni yedek, yedeklenmemiş değişiklik yok: sorulmaz
        a.answer(False); _dosya_ac(a, _dosya("k_yeni.json", {"updated": "2026-09-28T10:00:00.000Z", "history": H("YENI")}))
        eq(a.prompts, []); eq(a.ev("history[0].desc"), "YENI")
        # yedeklenmemiş değişiklik varken yeni yedek de sorulur
        a.ev("undoable('x',()=>{notes.x='y'})")
        a.answer(False); _dosya_ac(a, _dosya("k_yeni2.json", {"updated": "2027-01-01T00:00:00.000Z", "history": H("YENI2")}))
        assert "Yedeklenmemiş" in a.prompts[0], a.prompts; eq(a.ev("history[0].desc"), "YENI")
        # yedek olmayan dosya (kategori paylaşımı, bozuk) hiçbir şeyi değiştirmez
        for name, body in (("k_kat.json", {"type": "kategoriler", "rules": "Market: X", "overrides": {}}), ("k_dizi.json", [1])):
            a.answer(True); _dosya_ac(a, _dosya(name, body))
            assert "okunamadı" in a.text("#msg"), a.text("#msg"); eq(a.ev("history[0].desc"), "YENI", name)
        # geçmişi sil: önceki hal tutulmuyor
        a.screen("more"); a.open_fold("hist"); a.answer(False); a.pg.click("#clr")
        assert "geri alınamaz" in a.prompts[0], a.prompts
        a.close()


@test
def bozuk_kayit_silinmez(b, info):
    with Site() as site:
        a = App(b, width=390, url=site.url)
        a.import_("arti.pdf"); _kayit(a)
        _depoya(a, "r.text=r.text.slice(0,200)"); bozuk = _kayit(a)["text"]
        a.reload()
        assert "açılamadı" in a.text("#msg") and "silinmedi" in a.text("#msg"), a.text("#msg")
        a.import_("e_eylul.pdf")
        eq(_kayit(a)["text"], bozuk, "üzerine kendiliğinden yazılmaz")
        assert a.pg.is_visible("#saveBar") and "kaydedilmiyor" in a.text("#saveBar"), a.text("#saveBar")
        yedek = _dosya("k_bozuk_yerine.json", {"updated": "2026-09-20T09:00:00.000Z", "history": [{"id": "x", "date": "2026-08-01", "desc": "ORNEK", "amt": 10}]})
        a.answer(False); _dosya_ac(a, yedek)
        assert "açılamayan" in a.prompts[0], a.prompts; eq(_kayit(a)["text"], bozuk)
        a.answer(True); _dosya_ac(a, yedek)
        assert _kayit(a)["text"] != bozuk and not a.pg.is_visible("#saveBar"); a.reload(); eq(a.ev("history[0].desc"), "ORNEK")
        a.close()


@test
def iki_sekme_birbirini_ezmez(b, info):
    with Site() as site:
        a = App(b, width=390, url=site.url)
        a.import_("arti.pdf"); _kayit(a)
        c = a.second_tab()
        c.import_("e_eylul.pdf"); _kayit(c); n = c.ev("history.length")
        # sekmeye dönünce son hali gelir, buradaki değişiklik onun üstüne eklenir
        a.ev("document.dispatchEvent(new Event('visibilitychange'))"); a.pg.wait_for_function(f"history.length==={n}")
        a.ev("undoable('x',()=>{notes.a='birinci'})"); d = json.loads(_kayit(a)["text"])
        eq([len(d["history"]), d["notes"]["a"]], [n, "birinci"]); assert not a.pg.is_visible("#saveBar")
        # sekme habersizken yazarsa yeni kaydı ezmez, nedenini söyler
        a.ev("undoable('x',()=>{notes.b='yeni'})"); yeni = _kayit(a)["text"]
        c.ev("undoable('x',()=>{notes.c='eski sekme'})"); eq(_kayit(c)["text"], yeni, "eski sekme yeni kaydı ezmez")
        assert c.pg.is_visible("#saveBar") and "başka bir sekmede" in c.text("#saveBar"), c.text("#saveBar")
        # başka sekmede silinen kayıt geri yazılmaz
        a.reload(); c.reload(); c.screen("more"); c.answer(True); c.pg.click("#memOff"); c.pg.wait_for_timeout(300)
        a.ev("undoable('x',()=>{notes.a='2'})")
        eq(_kayit(a), None, "silinen kayıt geri gelmez"); assert a.pg.is_visible("#saveBar")
        a.close()


@test
def saklanamazsa_nedeni_yazar(b, info):
    with Site() as site:
        a = App(b, width=390, url=site.url)
        a.import_("arti.pdf"); _kayit(a)
        a.ev("()=>{window._put=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=()=>{throw new DOMException('dolu','QuotaExceededError')}}")
        a.ev("undoable('x',()=>{notes.x='y'})"); a.pg.wait_for_function("!mem.pending")
        assert a.pg.is_visible("#saveBar") and "yer kalmadı" in a.text("#saveBar"), a.text("#saveBar")
        a.ev("()=>{IDBObjectStore.prototype.put=window._put}")
        a.ev("undoable('x',()=>{notes.x='z'})"); a.pg.wait_for_function("!mem.pending")
        assert not a.pg.is_visible("#saveBar"), "sonraki kayıt başarılıysa çubuk kalkar"
        eq(json.loads(_kayit(a)["text"])["notes"]["x"], "z")
        a.close()
        # depo hiç yoksa uygulama çalışır, dosya olarak indirilebilir
        a = App(b, width=390, url=site.url, init="Object.defineProperty(window,'indexedDB',{get(){throw new DOMException('x','SecurityError')}})")
        assert "izin vermiyor" in a.text("#msg"), a.text("#msg")
        a.import_("arti.pdf"); assert a.pg.is_visible("#saveBar") and "izin vermiyor" in a.text("#saveBar"), a.text("#saveBar")
        with a.pg.expect_download():
            a.pg.click("#dl")
        assert not a.pg.is_visible("#saveBar")
        a.close()


@test
def canli_ve_onizleme_ayri(b, info):
    with Site() as site:
        a = App(b, width=390, url=site.url + "onizleme/x/")
        a.import_("arti.pdf"); _kayit(a)
        a.pg.goto(site.url); a.ready()
        eq(a.ev("history.length"), 0, "önizlemedeki kayıt canlı sayfaya karışmaz")
        a.pg.goto(site.url + "onizleme/x/index.html"); a.ready()
        assert a.ev("history.length") > 0, "index.html'li adres aynı kaydı açar"
        a.close()


# Eski sürümün hatırladığı klasör: tarayıcının iç dosya alanından (OPFS) gerçek bir klasör tutamacı; izin sorusu taklit edilir
IZIN = "window._izin='granted';window._mod=[];FileSystemHandle.prototype.requestPermission=async o=>{window._mod.push(o.mode);return window._izin};"
ESKI = """async t=>{const h=await (await navigator.storage.getDirectory()).getDirectoryHandle('harcamalar',{create:true});
  if(t!==null){const w=await (await h.getFileHandle('harcama-verisi.json',{create:true})).createWritable();await w.write(t);await w.close()}
  await dbOp('readwrite',s=>s.put({handle:h},'dir'))}"""


@test
def eski_klasordeki_kayit_tek_tikla_gelir(b, info):
    with Site() as site:
        a = App(b, width=1200, url=site.url, init=IZIN)
        kayit = json.dumps({"updated": "2026-09-20T09:00:00.000Z", "history": [{"id": "x", "date": "2026-08-01", "desc": "ORNEK", "amt": 10}]})
        a.ev(ESKI, kayit); a.reload()
        assert a.pg.is_visible("#oldRestore") and "bulundu" in a.text("#oldBox"), a.text("#oldBox"); eq(a.ev("window._mod"), [], "tıklamadan izin istenmez")
        a.pg.click("#oldLater"); assert not a.pg.is_visible("#oldBox .membox"), "Şimdi değil gizler"; a.reload(); assert a.pg.is_visible("#oldRestore"), "ama unutmaz"
        # tema değiştirmek (ilk yazma) eski kaydın yerini unutturmaz
        a.ev("setPref('size','l')"); _kayit(a); a.reload(); assert a.pg.is_visible("#oldRestore")
        # izin verilmezse bir şey kaybolmaz
        a.ev("()=>{window._izin='denied'}"); a.pg.click("#oldRestore"); a.pg.wait_for_timeout(200)
        assert "İzin verilmedi" in a.text("#oldBox"), a.text("#oldBox"); eq(a.ev("history.length"), 0)
        a.ev("()=>{window._izin='granted'}"); a.pg.click("#oldRestore"); a.pg.wait_for_function("history.length===1&&!mem.pending"); a.pg.wait_for_timeout(200)
        eq(a.ev("window._mod"), ["read", "read"], "yalnızca okuma izni")
        eq([list(v) for v in a.ev(DEPO).values()], [["record"]], "klasörün yeri silindi")
        a.reload(); eq(a.ev("history[0].desc"), "ORNEK"); assert not a.pg.is_visible("#oldRestore")
        eq(a.ev("async()=>(await (await (await (await navigator.storage.getDirectory()).getDirectoryHandle('harcamalar')).getFileHandle('harcama-verisi.json')).getFile()).text()"), kayit, "klasöre yazılmaz")
        a.close()


@test
def eski_klasordeki_kayit_okunamazsa(b, info):
    with Site() as site:
        a = App(b, width=390, url=site.url, init=IZIN)
        a.ev(ESKI, None); a.reload(); a.pg.click("#oldRestore"); a.pg.wait_for_timeout(200)
        assert "bulunamadı" in a.text("#oldBox") and "Yedekten geri yükle" in a.text("#oldBox"), a.text("#oldBox")
        a.ev(ESKI, '{"history":[{"id":"a'); a.pg.click("#oldRestore"); a.pg.wait_for_timeout(200)
        assert "okunamadı" in a.text("#oldBox"), a.text("#oldBox"); eq(a.ev("history.length"), 0)
        # önce yeni ekstre eklense de eski kayıt Daha fazla'dan getirilebilir; değişiklik varsa sorar
        a.import_("arti.pdf"); n = a.ev("history.length"); a.screen("more")
        a.ev(ESKI, json.dumps({"history": [{"id": "x", "date": "2026-08-01", "desc": "ORNEK", "amt": 10}]}))
        a.answer(False); a.pg.click("#recCard #oldRestore"); a.pg.wait_for_timeout(200)
        eq(len(a.prompts), 1); eq(a.ev("history.length"), n); assert a.pg.is_visible("#recCard #oldRestore"), "vazgeçince öneri durur"
        a.pg.click("#recCard #oldForget"); a.pg.wait_for_function("async()=>!(await dbGet('dir'))"); a.reload(); eq(a.ev("!!oldDir"), False, "Kaldır: bir daha sorulmaz"); eq(a.ev("history.length"), n)
        a.close()


@test
def iphone_ana_ekran_onerisi(b, info):
    a = App(b, width=390, init="Object.defineProperty(navigator,'standalone',{value:false})")
    assert "Ana Ekrana Ekle" in a.text("#startBox"), a.text("#startBox"); a.close()
    a = App(b, width=390, init="Object.defineProperty(navigator,'standalone',{value:true})")
    assert "Ana Ekrana Ekle" not in a.text("#startBox"), "ana ekrandan açılınca öneri yok"; a.close()


# ----------------------------------------------------------------
def gorsel_kayit(a, **ek):
    """Dört dönem (Mayıs–Ağustos), kesim ayın 26'sı; taksit ve iade dahil. Tutarlar elle toplanabilir."""
    H = [{"id": f"{m}{i}", "date": f"2026-0{m}-{g:02d}", "stmt": f"2026-0{m}-26", "desc": d, "amt": v} for m in (5, 6, 7, 8)
         for i, (g, d, v) in enumerate([(5, "MIGROS", 1000 * m), (12, "MIGROS", 500), (12, "A101", 300), (20, "SHELL", 400 * (10 - m)), (24, "NETFLIX", 200)])]
    H += [{"id": "t1", "date": "2026-07-28", "stmt": "2026-08-26", "desc": "TEKNOSA", "amt": 600, "inst": {"n": 1, "m": 3, "total": 1800}},
          {"id": "r1", "date": "2026-08-22", "stmt": "2026-08-26", "desc": "TRENDYOL", "amt": -150, "kind": "refund"}]
    a.ev("d=>{applyData(d);openRecord()}", {"history": H, **ek}); a.period("2026-08")


# Ağustos: 8000 + 500 + 300 + 800 + 200 + 600 taksit − 150 iade
AGU = "₺10.250"


@test
def blok_gorunumu(b, info):
    a = App(b, width=390); gorsel_kayit(a); a.pg.click("#chartToggle"); a.pg.click("#vMap"); a.pg.wait_for_timeout(500)
    KUTU = "[...document.querySelectorAll('#tmap .tile')].map(e=>{const r=e.getBoundingClientRect(),m=$('tmap').getBoundingClientRect();return {k:e.dataset.tile,x:r.left-m.left,y:r.top-m.top,w:r.width,h:r.height,W:m.width,H:m.height}})"
    k = a.ev(KUTU); assert k[0]["k"] == "Market", k
    alan = {x["k"]: x["w"] * x["h"] / (x["W"] * x["H"]) for x in k}
    assert abs(sum(alan.values()) - 1) < .01, f"bloklar alanı tam doldurur: {alan}"
    assert abs(alan["Market"] - 8800 / 10400) < .01 and abs(alan["Akaryakıt"] - 800 / 10400) < .01, f"alan = tutar: {alan}"
    for x in k: assert x["x"] > -1 and x["y"] > -1 and x["x"] + x["w"] < x["W"] + 1 and x["y"] + x["h"] < x["H"] + 1, f"taşan blok: {x}"
    # kategoriye dokununca yerler, yere dokununca harcama analizi; Geri çalışır
    a.pg.click("[data-tile=Market]"); a.pg.wait_for_timeout(450); eq([x["k"] for x in a.ev(KUTU)], ["MIGROS", "A101"]); assert "₺8.800" in a.text(".tcrumb")
    a.pg.click("[data-tile=MIGROS]"); a.pg.wait_for_timeout(100); eq(a.ev("$('q').value"), "migros"); a.pg.click("#mapBack"); assert a.pg.locator("[data-tile='Akaryakıt']").count()
    # çıkarılan kategori blokta yok; görünüm kaydedilir; eski görünümler çalışır
    a.include("Market", False); a.pg.wait_for_timeout(100); assert not a.pg.locator("[data-tile=Market]").count(); a.include("Market", True)
    eq(json.loads(a.ev("snapshot()"))["viewMode"], "map"); a.pg.click("#vPie"); assert a.pg.locator("#donut").count() and not a.pg.locator("#tmap").count()
    a.pg.click("#vBar"); assert a.pg.is_hidden("#pieBox")
    # basılamayacak kadar küçükler tek blokta; içine girilir
    a.ev("()=>{overrides['A101']='Giyim';overrides['NETFLIX']='Eğitim';history.push({id:'b',date:'2026-08-10',stmt:'2026-08-26',desc:'IKEA',amt:90000});viewMode='map';render()}"); a.pg.wait_for_timeout(450)
    assert a.pg.locator("[data-tile=rest]").count(), a.ev(KUTU); a.pg.click("[data-tile=rest]"); a.pg.wait_for_timeout(100); assert "Giyim" in [x["k"] for x in a.ev(KUTU)]
    eq(a.errors, []); a.close()


@test
def gun_gun_cizgisi(b, info):
    a = App(b, width=390); gorsel_kayit(a); a.screen("trend"); assert a.pg.is_hidden("#pace")
    a.pg.click("#mPace"); a.pg.wait_for_timeout(100); assert a.pg.is_hidden("#months")
    eq([a.text("#pNow"), a.text("#pWas")], [AGU, "₺9.200"], "çizgi dönem toplamında biter")
    # Dönem 27 Temmuz'da başlar: taksit ilk gün, 5 Ağustos 10. gün
    eq(a.ev("[paceData.now.cum[0],paceData.now.cum[1],paceData.now.cum[9],paceData.now.n]"), [600, 600, 8600, 31]); eq(a.text("#pHalf"), "Yarısı ilk 10 günde")
    r = a.pg.locator("#pBox").bounding_box(); a.pg.mouse.move(r["x"] + r["width"] * 9 / 30, r["y"] + 40); a.pg.wait_for_timeout(50)
    eq(a.text("#pNow"), "₺8.600"); assert "5 Ağu" in a.text(".pleg"); a.pg.mouse.move(5, 5); a.pg.wait_for_timeout(50); eq(a.text("#pNow"), AGU)
    # dönemden önceki tarihli (geç işlenen) harcama da ilk güne yazılır; ilk dönemin öncesi yok
    a.ev("()=>{history.push({id:'gec',date:'2026-07-20',stmt:'2026-08-26',desc:'A101',amt:50});render()}"); eq(a.ev("paceData.now.cum[0]"), 650); a.ev("()=>{history.pop();render()}")
    a.period("2026-05"); eq(a.pg.locator("#pWas").count(), 0); a.pg.click("#mBars"); assert a.pg.is_visible("#months") and a.pg.is_hidden("#pace")
    a.ev("()=>{excluded.add('Market');$('period').value='2026-08';paceOn=true;render()}"); eq(a.text("#pNow"), "₺1.450", "çıkarılan kategori sayılmaz")
    eq(a.errors, []); a.close()


@test
def para_akisi(b, info):
    butce = {"items": [{"id": "g", "kind": "income", "name": "Maaş", "amts": [{"from": "2026-01", "v": 30000}]}, {"id": "k", "kind": "expense", "name": "Kira", "amts": [{"from": "2026-01", "v": 9000}]},
                       {"id": "n", "kind": "expense", "name": "Netflix", "card": True, "amts": [{"from": "2026-01", "v": 200}]}], "assets": [], "rates": {}}
    a = App(b, width=360); gorsel_kayit(a, budget=butce); a.screen("budget"); assert a.pg.is_visible(".lchart"); a.pg.click("[data-bv=flow]"); a.pg.wait_for_timeout(100)
    AK = "(()=>{const f=flowOf(monthBudget(bView.month));return [f.L,f.R].map(l=>Object.fromEntries(l.map(x=>[x.n,x.v])))})()"
    L, R = a.ev(AK); eq(L, {"Maaş": 30000, "İadeler": 150})
    eq(R, {"Kira": 9000, "Market": 8800, "Akaryakıt": 800, "Taksitler": 600, "Abonelik": 200, "Kalan": 10750}, "kartla ödenen sabit gider iki kez sayılmaz"); eq(sum(L.values()), sum(R.values()))
    assert "₺10.750" in a.text("#flowBox") and a.text("#bLeft") == "₺10.750", "Kalan, üstteki rakamla aynı"
    assert a.ev("document.documentElement.scrollWidth") <= 360
    a.pg.click("[data-flow=Kira]"); assert a.pg.is_visible("#bKpiList")
    a.pg.click("[data-flow='Akaryakıt']"); a.pg.wait_for_timeout(100); eq([a.ev("tab"), a.ev("$('period').value")], ["spend", "2026-08"]); eq(a.pg.get_attribute("#cats .row[data-cat='Akaryakıt']", "aria-expanded"), "true")
    # gelir yetmezse aşan tutar solda ayrı kaynak; iki taraf yine eşit. Gelir yokken de açılır
    a.ev("()=>{budget.items[0].amts[0].v=15000;setTab('budget')}"); L, R = a.ev(AK); eq((L["Gelir aşımı"], "Kalan" in R, sum(L.values())), (4250, False, sum(R.values())))
    a.ev("()=>{budget.items=[];renderBudget()}"); L, R = a.ev(AK); eq((L["Harcama"], sum(L.values())), (10250, sum(R.values())))
    eq(a.errors, []); a.close()


@test
def hikaye(b, info):
    a = App(b, width=360); a.pg.set_viewport_size({"width": 360, "height": 640}); gorsel_kayit(a, budget={"items": [{"id": "g", "kind": "income", "name": "Maaş", "amts": [{"from": "2026-01", "v": 30000}]}], "assets": [], "rates": {}})
    a.pg.click("#chartToggle")
    once = a.ev("()=>{const d=JSON.parse(snapshot());delete d.updated;return JSON.stringify(d)}"); a.pg.click("#storyBtn"); kart = lambda: a.pg.get_attribute(".scard", "data-card")
    gor = {}
    while True:
        a.pg.wait_for_timeout(50); gor[kart()] = a.text(".scard"); assert a.ev("document.documentElement.scrollWidth") <= 360
        if a.pg.get_attribute("#sNext", "aria-label") == "Kapat": break
        a.pg.keyboard.press("ArrowRight")
    eq(list(gor), ["total", "cat", "place", "day", "big", "change", "end"])
    for k, v in (("total", [AGU, "₺1.050 fazla"]), ("cat", ["Market", "₺8.800", "%85"]), ("place", ["MIGROS", "₺8.500", "2 işlem"]), ("day", ["Çarşamba", "5 Ağustos", "₺8.800"]), ("big", ["₺8.000", "MIGROS"]), ("change", ["+₺1.000", "−₺400"]), ("end", ["₺19.750", "₺600"])):
        for x in v: assert x in gor[k], f"{k}: {x} yok → {gor[k]}"
    # geri: sol yarı, kaydırma, Esc; telefonun geri tuşu sayfadan çıkmaz, hikâyeyi kapatır
    a.pg.mouse.click(40, 300); eq(kart(), "change"); a.pg.mouse.click(300, 300); eq(kart(), "end")
    KAY = "([x0,x1])=>{const e=document.querySelector('.story'),t=x=>new Touch({identifier:1,target:e,clientX:x,clientY:300});e.dispatchEvent(new TouchEvent('touchstart',{touches:[t(x0)],bubbles:true}));e.dispatchEvent(new TouchEvent('touchend',{changedTouches:[t(x1)],bubbles:true,cancelable:true}))}"
    a.ev(KAY, [100, 250]); a.pg.wait_for_timeout(50); eq(kart(), "change"); a.ev(KAY, [250, 100]); a.pg.wait_for_timeout(50); eq(kart(), "end")
    a.pg.keyboard.press("Escape"); a.pg.wait_for_timeout(150); eq(a.pg.locator(".story").count(), 0); eq(a.ev("document.activeElement.id"), "storyBtn")
    a.pg.click("#storyBtn"); a.pg.wait_for_timeout(50); a.pg.go_back(); a.pg.wait_for_timeout(150); eq([a.pg.locator(".story").count(), a.total()], [0, AGU])
    a.pg.click("#storyBtn"); eq(kart(), "total"); a.pg.click("#sClose"); a.pg.wait_for_timeout(150)
    # yıl hikâyesi; tüm zamanlarda son dönem; tarih aralığında ve gelecek dönemde düğme yok
    a.open_fold("yearFold"); a.pg.click("#yStory"); assert "₺36.650" in a.text(".scard") and "2026" in a.text(".stop"), a.text(".scard"); a.pg.click("#sClose"); a.pg.wait_for_timeout(150)
    a.screen("spend"); a.period(""); a.pg.click("#storyBtn"); assert AGU in a.text(".scard"), "yalnızca tahmini taksit bulunan Eylül değil, son gerçek dönem"; a.pg.click("#sClose"); a.pg.wait_for_timeout(150)
    a.period("range"); assert a.pg.is_hidden("#storyBtn"); a.period("2026-09"); assert a.pg.is_hidden("#storyBtn"); a.period("2026-08")
    eq(a.ev("()=>{const d=JSON.parse(snapshot());delete d.updated;return JSON.stringify(d)}"), once, "hikâye kayda dokunmaz"); eq(a.errors, []); a.close()


@test
def kategori_ici_grafik(b, info):
    a = App(b, width=360); gorsel_kayit(a); a.pg.click("#cats .row[data-cat=Market]"); a.pg.wait_for_timeout(100)
    eq(a.ev("[...document.querySelectorAll('.cmini button')].map(e=>[e.dataset.ck,e.querySelector('small').textContent])"), [["2026-05", "5,8 B"], ["2026-06", "6,8 B"], ["2026-07", "7,8 B"], ["2026-08", "8,8 B"]])
    eq(a.ev("document.querySelector('.cmini .sel').dataset.ck"), "2026-08"); a.pg.click(".cmini [data-ck='2026-06']"); a.pg.wait_for_timeout(100); eq(a.ev("$('period').value"), "2026-06")
    eq(a.ev("[950,6960,12400,1234567].map(kNum)"), ["950", "7 B", "12 B", "1,2 Mn"]); assert a.ev("document.documentElement.scrollWidth") <= 360
    eq(a.errors, []); a.close()


@test
def gun_gun_pdf_taksiti_ilk_gunde(b, info):
    """PDF'ten okunan taksidin kayıttaki tarihi kesim günüdür; çizgide ve listede kesim gününün harcaması sanılmaz."""
    a = App(b, width=390); a.import_("k_temmuz.pdf"); a.screen("trend"); a.pg.click("#mPace"); a.pg.wait_for_timeout(100)
    # 28 Haziran 100, 15 Temmuz 200, 26 Temmuz (kesim günü) 300, taksit 1.000
    c = a.ev("paceData.now.cum"); eq([c[0], c[1], c[-2], c[-1]], [1000, 1100, 1300, 1600]); eq(a.text("#pHalf"), "Yarısı ilk 1 günde")
    a.screen("tx"); eq(a.ev("[...document.querySelectorAll('#alltx tr[data-day]')].map(r=>[r.dataset.day,r.dataset.sum])")[:2], [["Taksitler", "₺1.000"], ["26 Temmuz Pazar", "₺300"]])
    # tüm zamanlarda her dönemin taksitleri ayrı başlıkta ve bir kez
    a.period(""); g = a.ev("[...document.querySelectorAll('#alltx tr[data-day]')].map(r=>r.dataset.day)"); eq(len(g), len(set(g)), f"tekrar eden başlık: {g}")
    eq([x for x in g if x.startswith("Taksitler")], ["Taksitler · Eyl 26", "Taksitler · Ağu 26", "Taksitler · Tem 26", "Taksitler · Haz 26", "Taksitler · May 26", "Taksitler · Nis 26"][-len([x for x in g if x.startswith("Taksitler")]):])
    eq(a.errors, []); a.close()


@test
def eklenen_ekstrenin_donemi_acilir(b, info):
    P = "$('period').value"
    a = App(b, width=390); a.import_("ekstre7.pdf"); eq(a.ev(P), "2026-07", "ilk ekstre")
    a.import_("ekstre8.pdf"); eq([a.ev(P), a.ev("tab")], ["2026-08", "spend"]); eq(a.total(), "₺1.800")
    a.pg.click("#undoImport"); a.pg.wait_for_timeout(100); eq(a.ev(P), "2026-07", "geri alınca önceki dönem")
    a.upload_many(["ekstre9.pdf", "ekstre4.pdf"]); eq(a.ev(P), "2026-09", "birden çoksa en yenisi")
    a.import_("ekstre4.pdf"); eq(a.ev(P), "2026-04", "zaten kayıtlı ekstre de açılır"); a.close()
    # başka kart süzülüyken eklenen kart görünür
    a = App(b, width=390); a.import_("kart_a.pdf"); a.import_("kart_b.pdf"); a.pg.click("#cardSel [data-card='1234']"); a.import_("kart_b.pdf")
    eq(a.ev("cardSel"), ""); eq(a.errors, []); a.close()


@test
def geri_tusu_pencereyi_kapatir(b, info):
    a = App(b, width=390); gorsel_kayit(a); a.screen("tx"); URL = a.pg.url
    acik = lambda: a.pg.locator("#sheet .sheetbox").count()
    a.pg.click("#alltx .catbtn >> nth=0"); eq(acik(), 1); a.pg.go_back(); a.pg.wait_for_timeout(100); eq([acik(), a.pg.url, a.ev("tab")], [0, URL, "tx"], "kategori penceresi")
    a.pg.click("#txAdd"); eq(acik(), 1); a.pg.go_back(); a.pg.wait_for_timeout(100); eq([acik(), a.pg.url], [0, URL], "elle harcama")
    # başka yolla kapanınca fazladan geçmiş kaydı kalmaz; kapanır kapanmaz açılan pencere de geri tuşuyla kapanır
    a.pg.click("#alltx .catbtn >> nth=0"); a.pg.wait_for_function("document.activeElement.closest('#sheet')"); a.pg.keyboard.press("Escape"); a.pg.wait_for_timeout(150); eq(a.ev("[window.history.state,backHas,backWait]"), [None, False, False])
    a.ev("()=>{openManual();closeManual();openManual()}"); a.pg.wait_for_timeout(150); eq(acik(), 1); a.pg.go_back(); a.pg.wait_for_timeout(100); eq([acik(), a.pg.url, a.ev("window.history.state")], [0, URL, None])
    a.pick_cat("#alltx .catbtn >> nth=0", "Giyim"); eq(a.ev("Object.values(overrides)"), ["Giyim"]); eq(a.errors, []); a.close()


@test
def diger_icindeki_secici_kesilmez(b, info):
    for w, size in ((390, "m"), (360, "l")):
        a = App(b, width=w); gorsel_kayit(a, prefs={"theme": "light", "size": size}); a.ev("()=>{history.push({id:'u',date:'2026-08-10',stmt:'2026-08-26',desc:'BILINMEYEN UZUN ADLI BIR YER',amt:400});openCats.add('Diğer');render()}"); a.pg.wait_for_timeout(100)
        k = a.ev("(()=>{const s=document.querySelector('#cats .unk select').getBoundingClientRect(),c=document.querySelector('#cats .cat[data-k=\"Diğer\"]').getBoundingClientRect();return [c.left,s.left,s.right,c.right]})()")
        assert k == sorted(k) and k[2] - k[1] > 200, f"seçici kartın içinde ve rahat: {k}"
        a.pg.select_option("#cats .unk select", "Giyim"); a.pg.wait_for_timeout(100); eq(a.ev("history.some(t=>catOfTx(t)==='Diğer')"), False); eq(a.errors, []); a.close()


@test
def ozet_cizgisi_parmakla(b, info):
    a = App(b, width=390, touch=True); a.pg.set_viewport_size({"width": 390, "height": 700}); gorsel_kayit(a); a.pg.wait_for_timeout(700)
    a.pg.click("#chartToggle"); a.pg.wait_for_timeout(500)
    GOR = "()=>[getComputedStyle($('total'),'::after').content.replaceAll('\"',''),$('totalTitle').textContent,$('period').value]"
    birak = a.finger(".spark", [1, .8, .6, .34], lift=False); eq(a.ev(GOR), ["₺8.600", "Haziran 2026 ekstresi", "2026-08"], "gezerken büyük rakam o dönem, seçim değişmez")
    eq(a.total(), AGU, "gerçek metin bozulmaz"); birak(); a.pg.wait_for_timeout(100)
    eq([a.ev("$('period').value"), a.text("#totalTitle"), a.ev("$('total').classList.contains('counting')")], ["2026-06", "Toplam harcama", False], "bırakınca dönem açılır")
    a.finger(".spark", [0.02]); eq(a.ev("$('period').value"), "2026-05", "tek dokunuş")
    # sayfayı aşağı yukarı kaydırmak dönemi değiştirmez
    a.finger(".spark", [.7, .7, .7, .7, .7, .7], dy=-25); a.pg.wait_for_timeout(200); eq([a.ev("$('period').value"), a.ev("sparkAt")], ["2026-05", None]); assert a.ev("scrollY") > 20, "sayfa kaydı"
    a.pg.focus(".spark"); a.pg.keyboard.press("ArrowRight"); eq(a.ev("$('period').value"), "2026-06"); assert "Haz 26" in a.pg.get_attribute(".spark", "aria-valuetext")
    a.period(""); a.pg.focus(".spark"); a.pg.keyboard.press("ArrowLeft"); eq(a.ev("$('period').value"), a.ev("sparkData.pts.at(-1)[0]"), "tüm zamanlardan son döneme")
    # 12'den uzun geçmişte pencere, içinden seçilen dönemle kaymaz
    a.ev("()=>{for(let i=1;i<=9;i++)history.push({id:'e'+i,date:`2025-0${i}-10`,stmt:`2025-0${i}-26`,desc:'MIGROS',amt:100*i});$('period').value='2025-09';render()}")
    w = a.ev("sparkData.pts.map(x=>x[0])"); a.ev("sparkDone(8)"); eq(a.ev("sparkData.pts.map(x=>x[0])"), w); eq(a.ev("$('period').value"), w[8])
    eq(a.errors, []); a.close()


@test
def aylar_grafikleri_parmakla(b, info):
    a = App(b, width=390, touch=True); gorsel_kayit(a); a.screen("trend"); a.pg.click("#mPace"); a.pg.wait_for_timeout(100)
    # gün gün: parmak kalkınca okunan gün kalır; başka yere dokununca ya da dönem değişince silinir
    a.finger("#pBox", [.6, .5, .3]); eq(a.text("#pNow"), "₺8.600"); a.pg.wait_for_timeout(200); eq(a.text("#pNow"), "₺8.600", "parmak kalkınca kalır"); assert "5 Ağu" in a.pg.get_attribute("#pBox", "aria-valuetext")
    a.pg.touchscreen.tap(200, 20); a.pg.wait_for_timeout(100); eq(a.text("#pNow"), AGU, "başka yere dokununca"); a.finger("#pBox", [.3]); eq(a.text("#pNow"), "₺8.600"); a.period("2026-07"); eq(a.text("#pNow"), "₺9.200", "dönem değişince"); a.period("2026-08")
    # trendler: dokunulan sütunun tutarı bütün kartlarda; seçili dönem değişmez
    a.open_fold("trendFold"); m = "#trends .trend[data-k=Market]"; eq(a.text(m + " .tnum span:first-child"), "Son dönem\n₺8.800")
    a.finger(m + " .tbars", [.4]); eq(a.text(m + " .tnum span:first-child"), "Haz 26\n₺6.800"); assert "Haz 26" in a.text("#trends .trend[data-k='Akaryakıt'] .tnum") and "₺1.600" in a.text("#trends .trend[data-k='Akaryakıt'] .tnum")
    eq(a.ev(f"[...document.querySelectorAll('{m} .tbars span')].map(e=>e.className)"), ["", "on", "", ""]); eq(a.ev("$('period').value"), "2026-08")
    a.pg.focus(m + " .tbars"); a.pg.keyboard.press("ArrowLeft"); assert "₺5.800" in a.text(m + " .tnum"); a.finger(m + " .tbars", [.95]); assert "Son dönem" in a.text(m)
    # yıllık özet: dönem kartı o dönemi açar, kategori satırı yerlerini gösterir
    a.open_fold("yearFold"); a.pg.click("#yearSum .ycats tr[data-k=Market] button"); eq(a.ev("[...document.querySelectorAll('.yplace')].map(r=>[r.cells[0].innerText,r.cells[1].innerText])"), [["MIGROS", "₺28.000"], ["A101", "₺1.200"]])
    a.pg.click("#yearSum .ycats tr[data-k=Market] button"); eq(a.pg.locator(".yplace").count(), 0); a.pg.click("#yearSum .kpi:has-text('En yüksek dönem')"); a.pg.wait_for_timeout(100); eq([a.ev("tab"), a.ev("$('period').value"), a.total()], ["spend", "2026-08", AGU])
    eq(a.errors, []); a.close()


@test
def gostergeler_ilgili_yere_goturur(b, info):
    a = App(b, width=390); gorsel_kayit(a, budget={"items": [], "assets": [{"id": "a", "name": "Vadeli", "type": "TRY", "qty": 3000}, {"id": "b", "name": "Dolar hesabı", "type": "USD", "qty": 20}], "rates": {"USD": {"v": 50, "date": "2026-09-27"}}})
    acik = lambda c: a.pg.get_attribute(f"#cats .row[data-cat='{c}']", "aria-expanded")
    a.pg.click("#kpiCat"); a.pg.wait_for_timeout(100); eq(acik("Market"), "true"); a.pg.click("#cats .row[data-cat=Market]")
    ad = a.text("#kpiUp b").replace("›", "").strip(); a.pg.click("#kpiUp"); a.pg.wait_for_timeout(100); eq(acik(ad), "true")
    if acik("Market") == "false": a.pg.click("#cats .row[data-cat=Market]")
    a.ev("()=>{txView.q='shell';$('txq').value='shell'}"); a.pg.click("[data-list=Market]"); a.pg.wait_for_timeout(100)
    eq([a.ev("tab"), a.ev("$('txcat').value"), a.ev("$('txq').value"), a.ev("$('period').value")], ["tx", "Market", "", "2026-08"]); eq(a.pg.locator("#alltx tbody tr").count(), 3)
    a.screen("spend"); a.pg.set_checked("#cats input[data-inc=Market]", False); eq(a.pg.locator("[data-list=Market]").count(), 0, "çıkarılan kategori listede yok, düğmesi de yok")
    a.screen("budget"); eq(a.text("#aTotal"), "₺4.000"); a.pg.click("[data-ring=USD]"); eq([a.text("#aTotal"), a.ev("document.querySelector('.atab tr.on').dataset.asset")], ["₺1.000", "b"]); assert "Dolar" in a.text(".aring")
    a.pg.click("[data-ring=USD]"); eq(a.text("#aTotal"), "₺4.000"); eq(a.errors, []); a.close()


@test
def secili_sutun_gorunur(b, info):
    a = App(b, width=360); gorsel_kayit(a, prefs={"theme": "light", "size": "l"})
    a.ev("()=>{for(let i=1;i<=12;i++)history.push({id:'e'+i,date:`2025-${String(i).padStart(2,'0')}-10`,stmt:`2025-${String(i).padStart(2,'0')}-26`,desc:'MIGROS',amt:5000});for(let i=2;i<9;i++)history.push({id:'f'+i,date:iso(new Date(2026,7+i,26)),stmt:iso(new Date(2026,7+i,26)),desc:'KOLTUK',amt:500,est:'future',inst:{n:i,m:9,total:4500}});render()}")
    a.screen("trend"); a.pg.wait_for_timeout(200); K = "(()=>{const c=document.querySelector('.mchart').getBoundingClientRect(),s=document.querySelector('.mchart .sel').getBoundingClientRect();return [s.left-c.left,c.right-s.right]})()"
    k = a.ev(K); assert k[0] >= -1 and k[1] >= 36, f"seçili sütun solan kenarın dışında: {k}"; assert a.ev("document.querySelector('.mchart').classList.contains('sagda')")
    assert a.ev("document.querySelector('.mavg').offsetWidth>document.querySelector('.mchart').clientWidth"), "ortalama çizgisi bütün sütunlara uzanır"
    a.open_fold("yearFold"); eq(a.ev("(()=>{const e=document.querySelector('#yearSum .scroll');return e.scrollWidth-e.clientWidth})()"), 0, "yıl tablosu büyük yazıda taşmaz")
    for w in (360, 1280):
        a.pg.set_viewport_size({"width": w, "height": 1300}); eq(a.ev("[...document.querySelectorAll('#yearSum .kpi b')].filter(e=>e.scrollWidth>e.clientWidth||e.offsetHeight>40).map(e=>e.innerText)"), [], f"{w} px: yıl tutarları kesilmez ve bölünmez")
    a.ev("()=>{$('period').value=[...document.querySelectorAll('.mchart .mrow')].length&&'2025-10';render()}"); a.pg.wait_for_timeout(100); k = a.ev(K); assert k[0] >= -1, k
    a.ev("()=>{const m=document.querySelector('.mchart');m.scrollLeft=9999}"); a.pg.wait_for_timeout(150); assert not a.ev("document.querySelector('.mchart').classList.contains('sagda')"), "sona gelince kenar solmaz"
    eq(a.errors, []); a.close()


@test
def secicide_adlar_bolunmez(b, info):
    """Kategori seçicide ad kelime ortasından bölünmez ve düğmeden taşmaz; birikim miktarı kutuya sığar (büyük yazı, 360 px)."""
    for w, size in ((390, "m"), (360, "l")):
        a = App(b, width=w); gorsel_kayit(a, prefs={"theme": "light", "size": size}, budget={"items": [], "assets": [{"id": "a", "name": "Vadeli", "type": "TRY", "qty": 1250000}], "rates": {}})
        a.screen("tx"); a.pg.click("#alltx .catbtn >> nth=0"); a.pg.wait_for_timeout(300)
        kotu = a.ev("""()=>[...document.querySelectorAll('#sheet .pk')].filter(p=>{const s=p.querySelector('span:not(.cico)'),t=s.firstChild,sat=i=>{const r=document.createRange();r.setStart(t,i);r.setEnd(t,i+1);return Math.round(r.getBoundingClientRect().top)};
          if(s.getBoundingClientRect().right>p.getBoundingClientRect().right-3)return true;
          for(let i=1;i<t.length;i++)if(t.data[i]!==' '&&t.data[i-1]!==' '&&sat(i)!==sat(i-1))return true;return false}).map(p=>p.dataset.cat)""")
        eq(kotu, [], f"{w}/{size}: bölünen ya da taşan ad"); a.pg.keyboard.press("Escape"); a.screen("budget")
        eq(a.ev("(()=>{const i=document.querySelector('[data-qty]');return [i.value,i.scrollWidth>i.clientWidth]})()"), ["1.250.000", False]); eq(a.errors, []); a.close()


@test
def ozet_grafigine_dokununca_sayfa_kaymaz(b, info):
    a = App(b, width=390, touch=True); a.pg.set_viewport_size({"width": 390, "height": 700}); gorsel_kayit(a)
    a.pg.click("#chartToggle"); a.pg.click("#vPie"); a.ev("$('pieBox').scrollIntoView({block:'center'})"); a.pg.wait_for_timeout(500); y = a.ev("scrollY"); assert y > 50, y
    # pasta: dilimin adı ve tutarı ortada, kategorisi listede açık, sayfa yerinde
    for i in (0, 1):
        ad = a.ev(f"document.querySelector('#donut path[data-i=\"{i}\"]').getAttribute('aria-label').split(':')[0]")
        a.ev(f"document.querySelector('#donut path[data-i=\"{i}\"]').dispatchEvent(new MouseEvent('click',{{bubbles:true}}))"); a.pg.wait_for_timeout(700)
        eq([a.ev("scrollY"), a.text("#dName")], [y, ad]); eq(a.ev("[...document.querySelectorAll('#cats .row[aria-expanded=true]')].map(e=>e.dataset.cat)"), [ad], "listede yalnızca dokunulan kategori açık")
    a.ev("document.querySelector('#donut path[data-i=\"1\"]').dispatchEvent(new MouseEvent('click',{bubbles:true}))"); a.pg.wait_for_timeout(300)
    eq([a.pg.locator("#cats .row[aria-expanded=true]").count(), a.ev("scrollY")], [0, y], "aynı dilime ikinci dokunuş kapatır")
    eq(a.ev("['#donut path','#cats .row','#tabs button'].map(s=>getComputedStyle(document.querySelector(s)).webkitTapHighlightColor)"), ["rgba(0, 0, 0, 0)"] * 3, "mavi dokunma kutusu yok")
    # blok: kategoriye girmek ve yere dokunmak da kaydırmaz
    a.pg.click("#vMap"); a.ev("$('pieBox').scrollIntoView({block:'center'})"); a.pg.wait_for_timeout(500); y = a.ev("scrollY")
    a.pg.click("#tmap [data-tile=Market]"); a.pg.wait_for_timeout(700); eq([a.ev("scrollY"), a.text(".tcrumb span")], [y, "Market"])
    top = a.text(".tcrumb b"); a.pg.click("#tmap [data-tile=MIGROS]"); a.pg.wait_for_timeout(700)
    eq([a.ev("scrollY"), a.text(".tcrumb span"), a.ev("$('q').value"), a.ev("document.querySelector('#tmap .on').dataset.tile")], [y, "MIGROS", "migros", "MIGROS"]); assert a.text(".tcrumb b") != top, "dokunulan yerin tutarı"
    a.pg.click("#tmap [data-tile=MIGROS]"); a.pg.wait_for_timeout(200); eq([a.text(".tcrumb span"), a.text(".tcrumb b")], ["Market", top], "ikinci dokunuş kategoriye döner")
    # gösterge grafik değildir: kategoriye götürmeye devam eder
    a.ev("scrollTo(0,0)"); a.pg.click("#kpiCat"); a.pg.wait_for_timeout(700); assert a.ev("scrollY") > 0
    eq(a.errors, []); a.close()


@test
def plan_eksik_kart_nakit_kur(b, info):
    a = App(b, width=390)
    a.ev("""()=>{history=[['1234','08',1800],['5678','08',2000],['1234','09',12000]].map(([card,m,amt],id)=>({id:String(id),desc:'MARKET',date:'2026-'+m+'-10',stmt:'2026-'+m+'-22',card,amt}));
      budget=normBudget({items:[{name:'Maaş',kind:'income',amts:[{from:'2026-08',v:40000}]}],save:[{from:'2026-08',p:25}],assets:[{name:'USD',type:'USD',qty:1}]});setTab('budget')}""")
    assert "5678" in a.text("#missingCards") and not a.pg.is_visible("#sState")
    eq(a.text("#aTotal"), "—")
    a.ev("()=>{history.push({id:'x',manual:true,date:'2026-09-10',desc:'Nakit',amt:500});render()}")
    assert "₺12.000" in a.text("#bCardKpi") and "₺500" in a.text("#cashLine")
    eq(a.text("#bLeft"), "₺27.500")
    a.close()

@test
def plan_sade_ozet(b, info):
    a = App(b, width=375)
    assert a.pg.is_visible("#startBank")
    gorsel_kayit(a)
    assert a.pg.is_visible("#cats") and not a.pg.is_visible("#spark") and not a.pg.is_visible("#vPie")
    a.pg.click("#chartToggle"); a.pg.click("#vPie")
    assert a.pg.is_visible("#donut")
    a.pg.click("#chartToggle")
    assert not a.pg.is_visible("#pieBox")
    eq(a.text("#tabTrend"), "Analiz")
    a.close()

@test
def plan_gunluk_limit(b, info):
    a = _butce_app(b)
    a.screen("budget")
    a.ev("()=>{budget.save=[{from:'2026-09',p:20}];renderBudget()}")
    eq(a.ev("dailyPlan(monthBudget('2026-09')).limit"), 6116.66, "bugün dahil 3 güne aşağı yuvarla")
    a.pg.click("#daily summary")
    a.pg.click("#dailyCash"); a.pg.fill("#mAmt", "300"); a.pg.press("#mAmt", "Enter")
    a.pg.wait_for_timeout(200)
    eq(a.ev("dailyPlan(monthBudget('2026-09')).limit"), 6016.66)
    eq(a.ev("dailyPlan(monthBudget('2026-08'))"), None)
    eq(a.ev("dailyPlan({...monthBudget('2026-09'),partial:true}).limit"), None)
    eq(a.ev("dailyPlan({...monthBudget('2026-09'),left:-1}).limit"), 0)
    a.close()

@test
def plan_kumbaralar(b, info):
    a = App(b, width=375, touch=True)
    a.screen("budget")
    for name in ("Acil durum", "Tatil"):
        a.pg.click("#gOpen")
        a.pg.fill("#gName", name); a.pg.fill("#gTarget", "30.000")
        a.pg.fill("#gDue", "2027-02"); a.pg.click("#gSave")
    def entry(i, value, kind):
        a.pg.locator("[data-pot-add]").nth(i).click()
        a.pg.select_option("#potKind", kind); a.pg.fill("#potValue", value); a.pg.click("#potSave")
        a.pg.wait_for_timeout(120)
    entry(0,"30.000","initial")
    assert "Hedefe ulaşıldı" in a.pg.locator(".pot").first.inner_text()
    assert "₺30.000 kaldı" in a.pg.locator(".pot").last.inner_text()
    entry(1,"2.100,50","in")
    entry(1,"100,50","out")
    eq(a.ev("[savedIn('2026-09'),potTotal()]"), [2000,32000])
    entry(1,"3.000","out")
    assert "yetersiz" in a.text("#goalBox")
    a.pg.wait_for_function("!mem.pending")
    a.reload(); a.screen("budget")
    eq(a.ev("[savedIn('2026-09'),potTotal()]"), [2000,32000])
    a.ev("()=>mergeRecord(JSON.parse(snapshot()))")
    eq(a.ev("potTotal()"),32000)
    assert "Tatil" not in a.ev("shareSnapshot()")
    eq(a.ev("document.body.scrollWidth<=innerWidth"),True)
    a.close()

@test
def plan_tasarruf_limit_borc(b, info):
    a = App(b, width=375)
    gorsel_kayit(a, budget={"assets":[{"name":"Vadeli","type":"TRY","qty":50000}]})
    a.screen("trend")
    a.pg.click("#simulate summary")
    a.pg.locator("label.recCheck", has_text="NETFLIX").locator("input").check()
    a.pg.select_option("#cutCat", a.ev("categorize('NETFLIX')"))
    a.pg.locator("#cutPct").fill("100")
    eq(a.text("#planResult"),"₺200 / ay", "aynı ödeme iki kez sayılmaz")
    a.pg.click("#limits summary")
    a.pg.select_option("#limitCat", "Market")
    a.pg.fill("#limitAmount", "8.000")
    a.pg.click("#limitSave")
    a.screen("spend")
    assert "Market" in a.text("#limitNotice")
    a.pg.click("#limitNotice")
    assert a.ev("$('limits').open")
    a.screen("budget")
    a.pg.click("#netWorth summary"); a.pg.fill("#debtValue","13.000"); a.pg.click("#debtSave")
    assert "₺37.000" in a.text("#netWorth")
    a.pg.wait_for_function("!mem.pending")
    a.reload()
    eq(a.ev("[budget.limits[0].v,budget.debt]"),[8000,13000])
    a.close()

@test
def plan_ornek_ayri(b, info):
    a = App(b, width=375, touch=True)
    a.ev("()=>{budget.debt=123;return storeRecord()}")
    a.pg.goto(a.url+"?ornek=1"); a.ready()
    assert a.pg.is_visible("#demoBar") and a.ev("!mem.on && budget.debt==null")
    a.screen("trend")
    a.pg.click("#simulate summary")
    assert "Yemek siparişi" in a.text("#tryCut")
    a.pg.click("#tryCut")
    eq(a.text("#planResult"),"₺1.240 / ay")
    a.pg.locator("#cutPct").fill("0")
    assert a.pg.locator(".recCheck").count() == 2
    a.pg.locator(".recCheck input").first.check()
    assert "₺250" in a.text("#planResult")
    a.screen("budget")
    assert a.pg.is_visible("#daily")
    eq(a.ev("potTotal()"),37500)
    a.ev("()=>{budget.debt=999;save()}")
    a.pg.click("#demoBar a"); a.ready()
    eq(a.ev("[budget.debt,history.length]"),[123,0])
    a.close()

@test
def plan6_cubuk_ve_liste(b, info):
    a = App(b, width=375, touch=True)
    pg=a.pg
    pg.goto(a.url+"?ornek=1"); a.ready()
    pg.tap("#demoTests summary"); pg.locator("#demoTests input").first.check()
    eq(a.text("#testScore"),"1 / 11")
    pg.tap("#demoTests summary")
    pg.tap("#chartToggle")
    for sel in ("#vPie","#vMap","#vBar"):
        pg.tap(sel)
        eq(pg.locator("#cats .cbar").count(), 5 if sel=="#vBar" else 0)
    pg.wait_for_timeout(550)
    bars=a.ev("[...document.querySelectorAll('#cats .cbar')].map(e=>[e.offsetWidth,e.firstChild.getBoundingClientRect().width/e.getBoundingClientRect().width])")
    eq(len(set(w for w,_ in bars)),1)
    for (_,ratio),amount in zip(bars,[4600,3100,1550,1200,350]):
        assert abs(ratio-amount/10800)<.001
    a.screen("trend")
    pg.locator("#months .mrow").nth(2).tap()
    assert "₺6.990" in a.text("#months .mhead")
    a.close()


@test
def plan6_kur_tetikleme(b, info):
    a=App(b,width=375,touch=True)
    pg=a.pg
    calls=[]
    def serve(route):
        calls.append(1)
        route.fulfill(status=200, headers=CORS, json=KUR)
    pg.route(RATE_JSD,serve)
    a.screen("budget")
    pg.tap("#rateFold > summary")
    eq(len(calls),0)
    assert pg.is_disabled("#rateRefresh")
    pg.tap("#rateAdd")
    eq(pg.input_value("#aType"),"USD")
    pg.fill("#aQty","10"); pg.tap("#aAdd")
    pg.wait_for_function("rateFetch.state==='ok'")
    eq(len(calls),1)
    pg.fill("#rate-USD","40"); pg.press("#rate-USD","Enter")
    pg.tap("#rateFold > summary"); pg.wait_for_timeout(150)
    pg.tap("#rateFold > summary"); pg.wait_for_timeout(400)
    eq(len(calls),2)
    eq(a.ev("budget.rates.USD.v"),40)
    eq(a.text("#aTotal"),"₺400")
    a.close()


@test
def plan6_eski_hedef(b, info):
    a=App(b,width=390)
    a.ev("""()=>{applyData({budget:{goal:{name:"Tatil",target:30000},assets:[{type:"TRY",qty:12000}]}});setTab('budget')}""")
    assert "Eski hedefin aktarıldı" in a.text("#goalBox")
    a.ev("()=>{applyData(JSON.parse(snapshot()));render()}")
    eq(a.ev("[budget.pots.length,budget.pots[0].target,potTotal()]"),[1,30000,0])
    assert "₺12.000" in a.text("#savingSummary")
    a.close()


def main():
    only = sys.argv[1:]
    print("Sentetik PDF'ler üretiliyor…")
    info = fixtures.build_all()
    selected = [t for t in TESTS if not only or any(o in t.__name__ for o in only)]
    ok = 0
    with sync_playwright() as p:
        b = getattr(p, os.environ.get("BROWSER", "chromium")).launch()
        for t in selected:
            try:
                t(b, info); ok += 1; print(f"  GEÇTİ  {t.__name__}")
            except Exception as e:
                print(f"  HATA   {t.__name__}: {e}")
                if os.environ.get("VERBOSE"): traceback.print_exc()
        b.close()
    print(f"\n{ok}/{len(selected)} test geçti.")
    sys.exit(0 if ok == len(selected) else 1)


if __name__ == "__main__":
    main()
