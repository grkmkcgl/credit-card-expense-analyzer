# Harcama Analizi

Kredi kartı ekstrelerini ve banka dökümlerini **tamamen kendi cihazınızda** analiz eden, tek dosyalık bir web aracı.
A single-file web tool that analyzes credit card statements and bank exports **entirely on your own device**.

## Gizlilik / Privacy

- Dosyalar hiçbir sunucuya gönderilmez; tüm okuma ve hesaplama tarayıcıda yapılır. Sayfa açıldıktan sonra internet kapatılsa da çalışır.
- Ağ kilidi: sayfadaki güvenlik kuralı (`Content-Security-Policy`, `connect-src`) yalnızca kur servisinin iki sabit dosyasına (aşağıdaki istisna) bağlantıya izin verir. Kilit sunucuya değil tam dosya adresine açıktır: aynı sunuculardaki başka bir dosyaya da, başka hiçbir adrese de bağlantı kurulamaz; kod istese bile ekstre ve kayıt verisi dışarı gidemez.
- **Tek istisna, kurlar:** Birikim sekmesinde döviz/altın birikimi varsa, internet açıkken günlük kurlar sabit bir dosyadan okunur: önce jsDelivr'den (`cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/usd.json`), oraya ulaşılamazsa aynı dosyanın yedek adresinden (`latest.currency-api.pages.dev/v1/currencies/usd.json`). Bu isteğe hiçbir veriniz eklenmez, ama servis IP adresinizi ve uygulamayı ne zaman açtığınızı görebilir. İnternet yoksa kayıt dosyanızdaki son kurlar kullanılır; kurları elle de girebilirsiniz. Ağ kilidi bu iki dosya dışındaki her yere kapalıdır.
- Kayıtlar kullanıcının `harcama-verisi.json` dosyasında tutulur. Tarayıcıda yalnızca şunlar durabilir:
  - **Telefonda**, yalnızca siz "Bu telefonda hatırla"ya basarsanız kaydın kendisi. O telefonu ve tarayıcıyı kullanan herkes görebilir; "Bu telefondan sil" ile kaldırılır.
  - **Bilgisayarda** yalnızca kayıt klasörünün yeri; harcama verisi değil. "Klasörü unut" ile kaldırılır.
  - İnternetsiz açılabilmesi için uygulamanın kendi dosyaları (sayfa, ikonlar).
- PDF şifreleri sadece sayfa açıkken bellekte tutulur.
- `.gitignore`, ekstre ve kayıt dosyalarının yanlışlıkla depoya girmesini engeller. **Bu depoya asla gerçek ekstre veya `harcama-verisi.json` eklemeyin.**

Files are never uploaded anywhere; parsing and calculations run in the browser, and the page keeps working offline once loaded. Records live in the user's own `harcama-verisi.json`. The browser keeps the record only on phones and only if the user turns on "Bu telefonda hatırla"; on desktop it keeps only the folder's location. Never commit real statements or data files to this repo. The single exception: when the budget tab holds foreign-currency or gold savings, daily exchange rates are read from one fixed file (jsDelivr first, the service's pages.dev copy as fallback; no user data in the request); the CSP allows only those two exact file URLs.

## Kullanım / Usage

- **Bilgisayar:** Chrome veya Edge ile açın, "Klasör seç" ile kayıt klasörünü seçin (ör. Masaüstü/harcamalar), ekstreleri yükleyin. Sonraki açılışlarda klasör seçmek yerine "Devam et"e basın; tarayıcı izni duruyorsa klasör kendiliğinden açılır.
- **Telefon (iOS/Android):** Canlı sayfayı açın; ilk kez kullanıyorsanız doğrudan "Dosya seç" ile ekstrenizi ekleyin. Daha önce kaydettiyseniz önce "Kayıt dosyasını aç" ile `harcama-verisi.json` dosyanızı açın; değişiklikler "Kaydet" ile indirilir. Her seferinde dosya seçmemek için **"Bu telefonda hatırla"**ya basın: kayıt açılışta hazır gelir, değişiklikler hemen saklanır. Tarayıcı verisi silinirse kayıt da silinir; bu yüzden uygulama ayda bir yedek indirmenizi hatırlatır. Telefon ile bilgisayar kendiliğinden eşitlenmez. iOS 16.4+ gerekir.
- **Telefona uygulama olarak kurma (internetsiz çalışır):** Canlı sayfayı bir kez açın ve ana ekrana ekleyin: iPhone'da Safari → *Paylaş → Ana Ekrana Ekle*, Android'de Chrome → *⋮ → Uygulamayı yükle / Ana ekrana ekle*. Bundan sonra ikondan açılır, uçak modunda da çalışır. İnternet varken açıldığında yeni sürüm kendiliğinden alınır; dosya paylaşmaya gerek yoktur.
- Dosyaya iPhone'daki Dosyalar uygulamasından dokunmak önizleme açar ve sayfa çalışmaz; canlı adresi kullanın.
- **Yeni ekstre eklemek (uzun aradan sonra):** Kayıt klasörünü (telefonda kayıt dosyasını) açın. Özet ekranının üstündeki **"Yeni ekstre ekle"** kartı her kartın son ekstresini ve o günden bu yana eklenmemiş dönemleri ("Ağustos, Eylül dönemi eklenmedi"), hesap özetinin en son hangi tarihe kadar okunduğunu gösterir. Kredi kartı ekstresi için **"Kart ekstresi ekle"**, vadesiz hesap dökümü (maaş, kira, aidat) için **"Hesap özeti ekle"**. Ekledikten sonra ekstrenin tutup tutmadığı ve sıradaki dönem yazar; telefonda en sonda "Kaydet". Yanlış dosya eklediyseniz "Bu yüklemeyi geri al"; yenilenen ya da kapanan kart için "Artık kullanmıyorum". Hesap özeti yanlışlıkla kart ekstresi olarak yüklenirse uyarı çıkar; birden çok dosyanın içindeyse harcamalara eklenmez.
- **Dönemler:** İşlemler takvim ayına değil, göründükleri **ekstrenin dönemine** yazılır (banka bir harcamayı geç işlerse sonraki ekstrede görünür). Ayın 1–5'inde kesilen bir ekstre önceki ayın dönemi sayılır; ay sonunda kesen kartlarda kesim 31 Ocak → 1 Mart → 31 Mart diye kaysa da her ay tek ekstre görünür.
- **Rapor:** Araç çubuğundaki "Yazdır" sade, beyaz zeminli bir baskı görünümü açar; tarayıcıdan "PDF olarak kaydet" ile rapor alınabilir.

## Özellikler / Features

**Görünüm**
- Açık tema (varsayılan), koyu, "Oto" (telefonun ayarına uyar) ve turuncu-lacivert "Naruto" teması; küçük / normal / büyük yazı. Seçim kayıt dosyasına yazılır.
- Telefonda altta, bilgisayarda solda menü: Özet, İşlemler, Aylar, Birikim, Daha fazla.
- Büyük, simgeli kategori kartları; kategori değiştirmek için alttan açılan büyük düğmeler; işlemler gün gün kartlar hâlinde.

**Okuma**
- PDF (şifreli dahil), Excel ve CSV; birden çok ekstreyi aynı anda yükleme (sayfanın herhangi bir yerine sürükle-bırak)
- Hesap kesim tarihini, dönem borcunu ve maskeli kart numarasını dosyadan bulma
- Ödeme, iade ve puan (Worldpuan vb.) bölümlerini ayırma
- Dövizli harcamalarda TL tutarını alma; ay sonu/yıl başı (Aralık→Ocak) ekstrelerinde tarihleri doğru yıla yazma; borç/alacak (B/A) sütunlu ekstreler
- Ekstre kontrolü: hesaplanan tutarı dönem borcuyla karşılaştırma, okunamayan satırları tek tıkla ekleme

**Analiz**
- Toplam ve özet kartları; çubuk ve pasta grafik; tüm zamanlar, tek ekstre ya da tarih aralığı
- Önceki ekstreye göre kategori değişimi (▲/▼) ve "en çok artan" kategori
- Kategori trendleri: her kategorinin son 12 dönemi küçük grafiklerle, ortalamaya göre son dönem
- Yıllık özet: yıl toplamı, dönem ortalaması, en yüksek/düşük dönem, ödenen faiz ve ücretler, geçen yılın aynı dönemleriyle karşılaştırma, kategori tablosu ve en çok harcanan yerler
- Taksit takibi: geçmiş ve gelecek taksitler seriden hesaplanır; gelecek aylar için taksit takvimi
- Düzenli ödemeler (abonelikler, faturalar): aylık/yıllık tutar, "tutar arttı", "son 2 dönemde yok"
- Olağandışı harcama uyarıları: çift çekim şüphesi, bir yerin ortalamasının çok üstündeki harcama
- Yer bazında harcama analizi; birden fazla kart varsa karta göre süzme

**Birikim ve bütçe** (ayrı sekme)
- Sabit aylık gelir (maaş) ve sabit giderler (kira, aidat); zam/kira artışı o aydan itibaren geçerli olur, geçmiş aylar değişmez
- Her ay için gelir − sabit giderler − o ayın ekstresi = kalan; aylara göre tablo, gelecek aylar planlı taksitlerle tahmini; kartla ödenen sabit gider iki kez düşülmez
- Vadesiz hesap özetinden (PDF, Excel, CSV) düzenli gelir ve giderleri (maaş, kira, aidat) bulma; öneriler onaylanınca eklenir, hesap hareketleri kaydedilmez, kart ödemeleri atlanır, kira artışı tutar değişikliği olarak önerilir; önerilmeyen hareketler de nedeniyle listelenir ve oradan eklenebilir, yön yanlış okunduysa elle çevrilir
- Süzgeç: gelir/gider, dönem, tutar aralığı ve türe göre (kartla ödenen, hesap özetinden eklenen, tek seferlik, kart ödemesi…) listeleri daraltma; özet rakamlar değişmez
- TL, dolar, euro, gram (24/22 ayar)/çeyrek altın birikimleri; kurlar internetten okunur ya da elle girilir (yukarıdaki istisna), toplam TL karşılığı ve birikimin kaç aylık gidere yettiği

**Kategoriler**
- Otomatik kategori; kuralları kartlar ve anahtar kelime çipleriyle düzenleme, "Kural dene"
- Kategorisiz yerler için tek tıkla kural önerisi; kategoriyi toplamdan çıkarma
- Kuralları ve yer seçimlerini dosya ile başkasıyla paylaşma (işlem/tutar paylaşılmaz; eklenecekler önce listelenir, yalnızca onaylananlar kaydedilir)

**Düzenleme**
- Tüm işlemlerde arama, kategori süzgeci ve sıralama
- İşlemlere not ve `#etiket` ekleme, etiket toplamları
- Geri al (bildirimden ya da Ctrl/Cmd+Z)
- Uzun bölümler açılır/kapanır; yazdırma/PDF rapor görünümü

## Geliştirme / Development

Tüm uygulama `index.html` içindedir. Excel (SheetJS), PDF (PDF.js) ve arayüz (Preact + htm) kütüphaneleri dosyanın içine sıkıştırılmış olarak gömülüdür; harici bağımlılık veya derleme adımı yoktur. Telefona kurulum için yanında yalnızca `sw.js`, `manifest.webmanifest` ve `icons/` vardır.
The whole app is `index.html`. SheetJS, PDF.js and Preact + htm are embedded (gzip + base64), so there is no build step and no network dependency. `sw.js`, `manifest.webmanifest` and `icons/` only make it installable/offline on phones.

`index.html` içinde iki `<script>` bloğu vardır: ilki gömülü kütüphaneleri açar (ve service worker'ı kaydeder), ikincisi uygulama kodudur. Kod yapısı, kurallar ve dikkat edilecek noktalar `CLAUDE.md` içindedir.

**Testler / Tests:** `pip install -r tests/requirements.txt && python -m playwright install chromium && python tests/run_tests.py`
Sentetik ekstre PDF'leri üretip aracı Chromium'da uçtan uca test eder (111 senaryo, yaklaşık 3–4 dakika). `python tests/run_tests.py taksit` yalnızca adında "taksit" geçenleri çalıştırır; `BROWSER=webkit` Safari motorunda çalıştırır. Ayrıntılar `CLAUDE.md` içinde.

## Canlı sayfa / Live page

GitHub Pages, `.github/workflows/pages.yml` ile her push'ta yeniden kurulur:
- `main` → sitenin kökü
- diğer her branch → `/onizleme/<branch-adı>/` (`/` yerine `-`), liste: `/onizleme/`

Böylece bir branch'teki değişiklik, `index.html` indirmeden telefonda/bilgisayarda denenebilir. Yalnızca uygulama dosyaları yayınlanır: `index.html`, `sw.js`, `manifest.webmanifest`, `icons/`.
Ayar: *Settings → Pages → Source: Deploy from a branch → `gh-pages` / (root)*. `gh-pages` branch'i otomatik yazılır, elle değiştirmeyin.

The site is rebuilt by the workflow on every push: `main` at the root, every other branch under `/onizleme/<branch>/`. Only the app files are published (`index.html`, `sw.js`, `manifest.webmanifest`, `icons/`).

Canlı sayfa bağlantıyı bilen herkes tarafından açılabilir, ancak yalnızca boş aracı gösterir; kullanıcı verileri cihazdan çıkmaz.
Anyone with the link can open the page, but it is only the empty tool; user data never leaves the device.
