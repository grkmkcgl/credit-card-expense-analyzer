# Harcama Analizi

Kredi kartı ekstrelerini ve banka dökümlerini **tamamen kendi cihazınızda** analiz eden, tek dosyalık bir web aracı.
A single-file web tool that analyzes credit card statements and bank exports **entirely on your own device**.

## Gizlilik / Privacy

- Dosyalar hiçbir sunucuya gönderilmez; tüm okuma ve hesaplama tarayıcıda yapılır. Sayfa açıldıktan sonra internet kapatılsa da çalışır.
- Ağ kilidi: sayfadaki güvenlik kuralı (`Content-Security-Policy`, `connect-src`) yalnızca kur servisinin iki sabit dosyasına (aşağıdaki istisna) bağlantıya izin verir. Kilit sunucuya değil tam dosya adresine açıktır: aynı sunuculardaki başka bir dosyaya da, başka hiçbir adrese de bağlantı kurulamaz; kod istese bile ekstre ve kayıt verisi dışarı gidemez.
- **Tek istisna, kurlar:** Birikim sekmesinde döviz/altın birikimi varsa, internet açıkken günlük kurlar sabit bir dosyadan okunur: önce jsDelivr'den (`cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/usd.json`), oraya ulaşılamazsa aynı dosyanın yedek adresinden (`latest.currency-api.pages.dev/v1/currencies/usd.json`). Bu isteğe hiçbir veriniz eklenmez, ama servis IP adresinizi ve uygulamayı ne zaman açtığınızı görebilir. İnternet yoksa kayıtlı son kurlar kullanılır; kurları elle de girebilirsiniz. Ağ kilidi bu iki dosya dışındaki her yere kapalıdır.
- Harcamalarınız **bu sitenin tarayıcınızdaki kendi deposunda** durur ve kendiliğinden hatırlanır; klasör ya da dosya seçilmez, hiçbir yere gönderilmez. O cihazı ve tarayıcıyı kullanan herkes görebilir; "Ayarlar → Tüm verileri sil" ile kaldırılır. Bunun dışında tarayıcıda yalnızca uygulamanın kendi dosyaları (sayfa, ikonlar) bulunur.
- PDF şifreleri sadece sayfa açıkken bellekte tutulur.
- `.gitignore`, ekstre ve kayıt dosyalarının yanlışlıkla depoya girmesini engeller. **Bu depoya asla gerçek ekstre veya `harcama-verisi.json` eklemeyin.**

Files are never uploaded anywhere; parsing and calculations run in the browser, and the page keeps working offline once loaded. The record is kept automatically in the browser's own storage for this site; `harcama-verisi.json` is an optional backup. Never commit real statements or data files to this repo. The single exception: when the budget tab holds foreign-currency or gold savings, daily exchange rates are read from one fixed file (jsDelivr first, the service's pages.dev copy as fallback; no user data in the request); the CSP allows only those two exact file URLs.

## Kullanım / Usage

Canlı adresin sonuna `?ornek=1` ekleyerek dosya yüklemeden deneyebilirsiniz. En üstteki **Test listesi** bölümünde 11 adımı sırayla işaretleyebilirsiniz. Örnek mod cihazdaki kaydı okumaz ve değişiklikleri saklamaz. **Çıkış** ile normal kayda dönün. Her önizleme adresinin kaydı ayrıdır.

- Canlı sayfayı açın, "Dosya seç" ile ekstrenizi ekleyin. Hepsi bu: harcamalarınız sonraki açılışlarda hazır gelir. Bilgisayarda da telefonda da aynıdır (iOS 16.4+).
- **Eski sürümden geçiş:** Önceden klasör seçtiyseniz aynı tarayıcıda "Önceki harcamalarınız bulundu" çıkar; "Geri yükle"ye basın. Çıkmazsa "Yedekten geri yükle" ile `harcama-verisi.json` dosyanızı bir kez seçin.
- **Yedek (isteğe bağlı):** "Ayarlar" ekranındaki "Yedek indir". Tarayıcı verilerini temizlerseniz harcamalarınız da silinir; cihazlar kendiliğinden eşitlenmez. Başka cihaza geçmek için yedeği orada "Yedekten geri yükle" ile açın.
- **iPhone:** Önce ana ekrana ekleyip oradan kullanın; Safari uzun süre açılmayan sitelerin kayıtlarını silebilir ve ana ekrandaki uygulama ayrı kayıt tutar.
- **Telefona uygulama olarak kurma (internetsiz çalışır):** Canlı sayfayı bir kez açın ve ana ekrana ekleyin: iPhone'da Safari → *Paylaş → Ana Ekrana Ekle*, Android'de Chrome → *⋮ → Uygulamayı yükle / Ana ekrana ekle*. Bundan sonra ikondan açılır, uçak modunda da çalışır. İnternet varken açıldığında yeni sürüm kendiliğinden alınır; dosya paylaşmaya gerek yoktur.
- Dosyaya iPhone'daki Dosyalar uygulamasından dokunmak önizleme açar ve sayfa çalışmaz; canlı adresi kullanın.
- **Yeni ekstre eklemek (uzun aradan sonra):** Özet ekranının üstündeki **"Yeni ekstre ekle"** kartı her kartın son ekstresini ve o günden bu yana eklenmemiş dönemleri ("Ağustos, Eylül dönemi eklenmedi"), hesap özetinin en son hangi tarihe kadar okunduğunu gösterir. Kredi kartı ekstresi için **"Kart ekstresi ekle"**, vadesiz hesap dökümü (maaş, kira, aidat) için **"Hesap özeti ekle"**. Ekledikten sonra ekstrenin tutup tutmadığı ve sıradaki dönem yazar. Yanlış dosya eklediyseniz "Bu yüklemeyi geri al"; yenilenen ya da kapanan kart için "Artık kullanmıyorum". Hesap özeti yanlışlıkla kart ekstresi olarak yüklenirse uyarı çıkar; birden çok dosyanın içindeyse harcamalara eklenmez.
- **Dönemler:** İşlemler takvim ayına değil, göründükleri **ekstrenin dönemine** yazılır (banka bir harcamayı geç işlerse sonraki ekstrede görünür). Ayın 1–5'inde kesilen bir ekstre önceki ayın dönemi sayılır; ay sonunda kesen kartlarda kesim 31 Ocak → 1 Mart → 31 Mart diye kaysa da her ay tek ekstre görünür.
- **Rapor:** Araç çubuğundaki "Yazdır" sade, beyaz zeminli bir baskı görünümü açar; tarayıcıdan "PDF olarak kaydet" ile rapor alınabilir.

## Özellikler / Features

**Görünüm**
- Açık tema (varsayılan), koyu, "Oto" (telefonun ayarına uyar) ve dört renk seçeneğiyle "Naruto" teması; küçük / normal / büyük yazı. Seçiminiz hatırlanır.
- Naruto seçiliyken Konoha (turuncu dalgalar), Akatsuki (koyu zemin ve kırmızı bulutlar), Susanoo (mor geometrik desen) veya Chakra (mavi halkalar) seçilebilir. Telefonda ilk açılışta **Görünüm**, kart ekstresi ekledikten sonra **Ayarlar → Görünüm** kullanılır.
- Telefonda altta, bilgisayarda solda menü: Özet, İşlemler, Analiz, Birikim, Ayarlar.
- Simgeli, ince satırlar; uzun listeler parça parça açılır. Kategori değiştirmek için alttan açılan büyük düğmeler; işlemler gün gün.

**Okuma**
- PDF (şifreli dahil), Excel ve CSV; birden çok ekstreyi aynı anda yükleme (sayfanın herhangi bir yerine sürükle-bırak)
- Hesap kesim tarihini, dönem borcunu ve maskeli kart numarasını dosyadan bulma
- Ödeme, iade ve puan (Worldpuan vb.) bölümlerini ayırma
- Dövizli harcamalarda TL tutarını alma; ay sonu/yıl başı (Aralık→Ocak) ekstrelerinde tarihleri doğru yıla yazma; borç/alacak (B/A) sütunlu ekstreler
- Ekstre kontrolü: hesaplanan tutarı dönem borcuyla karşılaştırma, okunamayan satırları tek tıkla ekleme

**Analiz**
- Toplam ve özet kartları; çubuk, pasta ve blok görünümü; tüm zamanlar, tek ekstre ya da tarih aralığı
- Önceki ekstreye göre kategori değişimi (▲/▼) ve "en çok artan" kategori
- Kategori trendleri: her kategorinin son 12 dönemi küçük grafiklerle, ortalamaya göre son dönem
- Hikâye: dönemin ya da yılın kart kart özeti; gün gün harcama çizgisi (önceki dönemle); para akışı (gelir nereye gitti)
- Yıllık özet: yıl toplamı, dönem ortalaması, en yüksek/düşük dönem, ödenen faiz ve ücretler, geçen yılın aynı dönemleriyle karşılaştırma, kategori tablosu ve en çok harcanan yerler
- Taksit takibi: geçmiş ve gelecek taksitler seriden hesaplanır; gelecek aylar için taksit takvimi
- Düzenli ödemeler (abonelikler, faturalar): aylık/yıllık tutar, "tutar arttı", "son 2 dönemde yok"
- Olağandışı harcama uyarıları: çift çekim şüphesi, bir yerin ortalamasının çok üstündeki harcama
- Yer bazında harcama analizi; birden fazla kart varsa karta göre süzme

**Son eklenenler**
- Son ödeme günü ve asgari tutar ekstreden okunur, Özet'te görünür; "Ödendi" ile kalkar.
- "+ Harcama" ile nakit harcama elle eklenir.
- Özet, harcama tutarını ve kategorileri gösterir. Grafikler düğmesiyle ayrıntıları açıp kapatabilirsiniz. Çubuk uzunlukları, dahil edilen harcamalar içindeki yüzde payını gösterir. İadeler hesaba katılmaz.
- Analiz → Abonelikler ve tasarruf bölümünde en az üç dönemde benzer tutarla tekrarlanan ödemeler listelenir. Aynı kartların dört ardışık ekstresi varsa önceki üç dönem ortalamasına göre harcaması en çok artan kategoriyi de görebilirsiniz. Vazgeçmek istediğiniz ödemeleri ve bir kategori için azaltma oranını seçebilirsiniz. Hesaplama, seçili ayın tüm kart ve nakit harcamalarını kullanır. Ay seçilmemişse son kayıtlı dönem esas alınır. Yıllık tahmin aynı tutarın 12 ay tekrarlanacağını varsayar. Seçimler abonelikleri iptal etmez.
- Analiz → Aylık kategori limitleri bölümünde TL cinsinden sınır belirleyebilirsiniz. Tüm kartlar için tek ay seçiliyken %80 kullanımda Özet'te uyarı çıkar. Limitler iadeler öncesi harcamaları izler.
- Analiz'de harcama takvimi ve biten taksitlerin etkisi.
- "Yedekle birleştir" iki cihazın kaydını birleştirir; "Excel'e aktar" dosyayı cihazda üretir.

**Birikim ve bütçe** (ayrı sekme)
- **Döviz ve altın kurları** toplam birikimin hemen altındadır. Döviz veya altın kaydınız varsa ilk girişte, kur bölümünü yeniden açtığınızda ve Güncelle düğmesine bastığınızda günlük kurlar kontrol edilir. Elle girilen kur korunur. Döviz veya altın kaydınız yoksa kurları elle girebilir ya da aynı bölümden varlık ekleyebilirsiniz.
- Günlük limit, gelirden sabit giderleri, kayıtlı harcamaları ve aylık birikim hedefi ile fiilen ayrılan tutarın büyük olanını düşer. Kalan tutarı bugün dahil kalan günlere böler. Eksik kart ekstresi saptanırsa kesin limit gösterilmez.
- Birikim → Kumbaralar → + Kumbara ile ayrı hedefler açabilirsiniz. Başlangıç bakiyesi aylık birikime dahil edilmez. Sonraki girişlerden çekimler düşülür. Eski tek hedefin adı ve tutarı korunur. Hedefe ayırdığınız tutarı kendiniz girin.
- Kumbara bakiyeleri diğer varlıklara eklenir. Aynı parayı iki yere girmeyin. Net varlık için güncel toplam borcu kartlar dahil elle girin. Kur eksikse kesin toplam gösterilmez.
- Sabit aylık gelir (maaş) ve sabit giderler (kira, aidat); zam/kira artışı o aydan itibaren geçerli olur, geçmiş aylar değişmez
- Her ay için gelir − sabit giderler − o ayın ekstresi = kalan; aylara göre tablo, gelecek aylar planlı taksitlerle tahmini; kartla ödenen sabit gider iki kez düşülmez
- Vadesiz hesap özetinden (PDF, Excel, CSV) düzenli gelir ve giderleri (maaş, kira, aidat) bulma; öneriler onaylanınca eklenir, hesap hareketleri kaydedilmez, kart ödemeleri atlanır, kira artışı tutar değişikliği olarak önerilir; önerilmeyen hareketler de nedeniyle listelenir ve oradan eklenebilir, yön yanlış okunduysa elle çevrilir
- Hesap özeti tablolarında işlem tarihi gün/ay/yıl veya YYYY-MM-DD biçiminde olabilir. Ayrı Borç ve Alacak sütunları veya Tutar ile B/A (B = borç, A = alacak) desteklenir. Yönü belirlenemeyen satırlar önizlemede ayrı listelenir ve bütçeye alınmaz. Önerileri eklemeden önce kontrol edin.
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
Sentetik ekstre PDF'leri üretip aracı Chromium'da uçtan uca test eder (126 senaryo, yaklaşık 3–4 dakika). `python tests/run_tests.py taksit` yalnızca adında "taksit" geçenleri çalıştırır; `BROWSER=webkit` Safari motorunda çalıştırır. Ayrıntılar `CLAUDE.md` içinde.

## Canlı sayfa / Live page

GitHub Pages, `.github/workflows/pages.yml` ile her push'ta yeniden kurulur:
- `main` → sitenin kökü
- diğer her branch → `/onizleme/<branch-adı>/` (`/` yerine `-`), liste: `/onizleme/`

Böylece bir branch'teki değişiklik, `index.html` indirmeden telefonda/bilgisayarda denenebilir. Yalnızca uygulama dosyaları yayınlanır: `index.html`, `sw.js`, `manifest.webmanifest`, `icons/`.
Ayar: *Settings → Pages → Source: Deploy from a branch → `gh-pages` / (root)*. `gh-pages` branch'i otomatik yazılır, elle değiştirmeyin.

The site is rebuilt by the workflow on every push: `main` at the root, every other branch under `/onizleme/<branch>/`. Only the app files are published (`index.html`, `sw.js`, `manifest.webmanifest`, `icons/`).

Canlı sayfa bağlantıyı bilen herkes tarafından açılabilir, ancak yalnızca boş aracı gösterir; kullanıcı verileri cihazdan çıkmaz.
Anyone with the link can open the page, but it is only the empty tool; user data never leaves the device.
