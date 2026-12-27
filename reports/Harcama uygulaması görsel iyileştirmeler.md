# Önce dokunmayı düzeltin, sonra süsleyin

Uygulamanın yeni bir grafik türüne ihtiyacı yok; büyük finans uygulamalarındaki türlerin çoğu zaten var. Eksik olan üç şey: grafiklere parmakla dokunabilmek, gezinirken yerini kaybetmemek ve her dokunuşa hemen yanıt almak. **İlk yapılacak üç iş şunlar: (1) aşağıdaki hataları düzeltmek, (2) uygulamayı hızlandırıp kaldığınız yeri hatırlatmak, (3) Özet'teki çizgiyi ve Aylar'daki grafikleri parmakla okunur yapmak.** Özet'in en göze çarpan grafiği olan çizgi bugün dokunmaya hiç yanıt vermiyor. Ekran değiştirip dönünce liste başa sarıyor. 1.500 işlemlik kayıtla yavaş telefonu taklit eden denemede her dokunuş ekranı yaklaşık yarım saniye tutuyor. Animasyonlar bundan sonra gelmeli, çünkü geç başlayan bir geçiş akıcı değil bozuk görünür. Yeni özellik olarak tek önerim, "bu dönem neden farklı?" sorusunu yanıtlayan bir fark görünümü.

## Süslemeden önce düzeltilecek beş hata var

Uygulama, uydurma 14 ekstreyle telefon boyutunda gezildi. On dört ekstre de "✓ Tutuyor" çıktı ve sayfa hiçbir ekranda yana taşmadı. Yine de şu hatalar görüldü:

| Hata | Ne görüyorsunuz | Önem |
|---|---|---|
| **"Gün gün" çizgisi taksitleri yanlış güne koyuyor** | PDF'ten okunan taksitler ilk güne değil son güne yazılıyor. Denemede çizgi son gün ₺17.638'den ₺29.913'e fırladı ve "Yarısı ilk 27 günde" yazdı. Dönem toplamı doğru; eğri ve bu cümle yanlış. | Yüksek |
| **Yeni ekstre eklenince o dönem açılmıyor** | Ağustos seçiliyken Eylül ekstresi eklenince ekranda Ağustos toplamı kalıyor. | Yüksek |
| **Telefonun geri tuşu uygulamadan çıkarıyor** | Kategori penceresi açıkken "geri" pencereyi değil sayfayı kapatıyor. Yalnızca Hikâye'de doğru çalışıyor. | Yüksek |
| **"Diğer" açılınca kategori seçici kesiliyor** | "Seç…" kutusu kartın dışına taşıyor. Dar ekranda büyük yazıyla oku görünmüyor. | Yüksek |
| **İşlemler'de taksitler kesim gününün altında toplanıyor** | "26 Eylül ₺12.071" yazıyor, ama bu o günün harcaması değil. Taksitler kendi başlığı altında durmalı. | Orta |

İlk ve son hatanın kaynağı aynı: uygulama taksidin tarihi olarak kesim tarihini saklıyor. Mevcut test elle yazılmış bir satır kullandığı için hatayı yakalamıyor; düzeltmeye gerçek bir taksitli PDF testi eklenmeli.

Aynı işte küçük kusurlar da giderilebilir:
- "Blok" görünümünde "Akaryakı", "Faturala" gibi kesik adlar.
- Büyük yazıda "Eylül 2026 ekstres" diye kesilen dönem kutusu.
- Aylar'da sağda gizli kalan planlı aylar.
- Naruto temasında "Hikâye" yazısının üstüne binen shuriken.
- Koyu temada hangi düğmenin seçili olduğunun zor görünmesi.
- Bir yerin kategorisini değiştirince başka bir kategorinin de renk değiştirmesi (denemede Taksitler yeşilden hardala döndü).

## Seçebileceğiniz altı paket, önerdiğim sırayla

Her paket tek başına bir iş olabilir. Dayanak sütununda **ölçüldü** uygulamada denendiğini, **araştırma** yayımlanmış bir çalışma ya da resmî rehber bulunduğunu, **örnek** başka uygulamalarda görüldüğünü ama yararının ölçülmediğini, **görüş** ise bizim değerlendirmemizi anlatır. Tabloda "ikisi de" yazanlar Android ve iPhone'da çalışması beklenenlerdir; gerçek telefonda denenmedi. Paketlerin hepsi birden çok ekranı ya da rakamları etkilediği için kuralınıza göre ayrı dalda yapılıp onayınızı beklemeli.

### Paket 1: Hataları düzelt

Yukarıdaki beş hata ve küçük kusurlar. **İş: küçük-orta. Risk: düşük**; yalnızca "Gün gün" rakamları değişir. Android ve iPhone. Dayanak: ölçüldü.

### Paket 2: Hızlandır ve yerimi koru

| No | Ne göreceksiniz | Dayanak | İş | Risk | Telefon |
|---|---|---|---|---|---|
| 1 | Her dokunuşa daha çabuk yanıt. Bugün uygulama her dokunuşta görünmeyen ekranları da yeniden çiziyor. | Ölçüldü | Orta | Orta: yazdırma ve toplamlar bozulmamalı | İkisi de |
| 2 | Ekran değiştirip dönünce liste bıraktığınız yerde durur. | Ölçüldü | Küçük | Düşük | İkisi de |
| 3 | Bir yer adına dokununca harcama analizi alttan açılan pencerede gelir; kapatınca aynı satırdasınız. Bugün sizi Özet'in en altına atıyor. | Ölçüldü | Orta | Orta: alışılan yol değişir | İkisi de |
| 4 | Aşağı kaydırınca dönem satırı (‹ ›) ince bir şerit olarak üstte kalır. | Görüş | Küçük | Düşük: biraz yer kaplar | İkisi de |

En büyük kazanç 1 numarada. Yavaş telefon taklidinde dönem değiştirme, kategori sonuçları aynı kalarak **475 milisaniyeden 133'e indi**. Google'ın "iyi" saydığı sınır 200 milisaniye ([web.dev](https://web.dev/articles/inp)). Çok beğenilen Copilot uygulamasının ekibi de akıcılığı, verinin cihazda durup anında yanıt vermesine bağlıyor ([Apple](https://developer.apple.com/articles/copilot-money)). Sizin uygulamanız aynı üstünlüğe sahip ama kullanmıyor.

### Paket 3: Grafiklere parmakla dokun

| No | Ne göreceksiniz | Dayanak | İş | Risk | Telefon |
|---|---|---|---|---|---|
| 5 | Özet'teki çizgide parmağınızı gezdirirsiniz; büyük rakam o dönemin toplamı olur, bırakınca o dönem açılır. | Araştırma + örnek | Küçük-orta | Düşük | İkisi de |
| 6 | "Gün gün"de parmağınızı kaldırınca okuduğunuz gün ekranda kalır. Bugün kayboluyor. | Araştırma + ölçüldü | Küçük | Düşük | İkisi de |
| 7 | "Kategori trendleri" sütunlarına dokununca tutar görünür. Bugün telefonda okunamıyor. | Araştırma + ölçüldü | Küçük-orta | Düşük | İkisi de |
| 8 | "En çok artan", "En büyük kategori", Birikim halkası ve Yıllık özet satırları ilgili listeye götürür. Açık kategoriden aranabilir İşlemler listesine tek dokunuşla geçilir. | Ölçüldü | Orta | Düşük | İkisi de |
| 9 | Renkli üst alanı sağa sola kaydırınca dönem değişir. | Örnek | Küçük-orta | Orta: 5 ile ve telefonun kenardan geri hareketiyle karışabilir | İkisi de |

Apple'ın rehberi, küçük işaretlerde bütün grafik alanının dokunulur olmasını ve değerin parmakla gezilerek okunmasını öneriyor; önemli bilginin yalnızca dokununca görünmemesini de istiyor ([Apple](https://developer.apple.com/design/human-interface-guidelines/charts.md)). Dönemi kaydırarak değiştirmek Copilot'ta ([Copilot](https://www.copilot.money/dispatch/end-of-year-improvements)) ve Monzo'da ([Monzo](https://community.monzo.com/t/trends-graphs-for-all/141468)) var. Ancak 5 ve 9 aynı yerde aynı parmak hareketini kullanıyor. Önce 5'i yapın; 9 ancak çizginin dışındaki alanda ve hâlâ eksikliği duyuluyorsa eklensin.

### Paket 4: Açılıp kapanmaları akıcı yap

| No | Ne göreceksiniz | Dayanak | İş | Risk | Telefon |
|---|---|---|---|---|---|
| 10 | Alttan açılan pencereyi tutamağından aşağı çekip kapatırsınız; pencere kayarak gider. Bugün tutamak çizili ama çalışmıyor. | Ölçüldü (denemesi yapıldı) | Küçük | Düşük | İkisi de |
| 11 | Kapanan kategori, silinen satır, Hikâye ve "Geri al" bildirimi birden yok olmaz, kısa bir hareketle çekilir. | Görüş | Orta | Düşük | İkisi de |
| 12 | Bölümler yumuşak açılır. | Görüş | Küçük | Orta: 6 test uyarlanmalı | Android'de boy uzar, iPhone'da yalnızca belirir |
| 13 | Menüde ekranlar arasında çok kısa bir geçiş olur. | Ölçüldü (denemesi yapıldı) | Küçük | Orta: Paket 2'den önce takılır | İkisi de |

Hareket, aynı şeyin bir durumdan ötekine gidişini gösterdiğinde işe yarıyor ([Heer ve Robertson](http://vis.stanford.edu/papers/animated-transitions)). Uygulamadaki kayan satırlar ve dönen pasta bu türden, kalsın. Apple ise sık yapılan işlemlere hareket eklemekten kaçınılmasını söylüyor ([Apple](https://developer.apple.com/design/human-interface-guidelines/motion.md)). Bu yüzden ‹ › ile dönem değiştirmeye yeni bir geçiş eklemeyin; bugünkü 450 milisaniyelik grafik hareketlerini de 250-300'e indirin. Bu süre uzman önerisidir ([NN/g](https://www.nngroup.com/articles/animation-duration/)), ölçülmüş bir sorunun çözümü değil. Telefonunda "hareketi azalt" açık olanlarda hepsi kapalı kalmalı.

### Paket 5: "Bu dönem neden farklı?"

**14. Fark görünümü.** Özet'te Çubuk / Pasta / Blok'un yanına dördüncü bir düğme gelir: **Fark**. Her kategori, önceki döneme göre arttıysa sağa, azaldıysa sola uzanan bir çubuk olur; en büyük fark en üstte durur ve tutar yanında yazar. "Ağustos dönemine göre…" yazısına dokununca da burası açılır, çubuğa dokununca kategori açılır. **İş: orta. Risk: düşük.** Android ve iPhone.

Bugün kategori satırlarında ▲/▼ işaretleri ve Hikâye'de en çok değişen birkaç kategori var, ama bütün resmi tek bakışta gösteren bir yer yok. Dayanağı en güçlü yeni özellik bu. Bir saha deneyinde, kişinin harcamasını **kendi geçmişiyle** belirgin biçimde karşılaştırmak, zorunlu olmayan harcamayı diğer gösterimlere göre yaklaşık %15 azalttı ([Levi](https://jfqa.org/wp-content/uploads/2025/10/24988_Personal_Financial_Info.pdf)). Sizde veri ekstreyle, yani geç geldiği için aynı etkiyi beklemeyin. Karşılaştırmanın yararı araştırmaya, çubuk biçimi bizim yorumumuza dayanıyor. Monzo kullanıcıları iki ayı yan yana görmeyi de istemiş ([Monzo](https://community.monzo.com/t/monthly-spending-comparison/7110)); önceki dönemle başlamak yeterli. Mevcut kutunun içinde kaldığı için ekran uzamaz. Artış kırmızı olmamalı.

### Paket 6: Düzenlemeyi kolaylaştır, birkaç özellik ekle

| No | Ne göreceksiniz | Dayanak | İş | Risk | Telefon |
|---|---|---|---|---|---|
| 15 | İşlemler satırları incelir. Kategori düğmesi yerinde kalır; ✎ ve "Sil", satıra dokununca açılan pencereye (3 numara) taşınır. | Ölçüldü | Orta | Orta: alışkanlık değişir | İkisi de |
| 16 | Kategori penceresinin başında sık kullandığınız birkaç kategori durur; geri kalanın sırası değişmez. | Ölçüldü | Küçük | Düşük | İkisi de |
| 17 | Ekstre ekledikten sonra kategorisi bulunamayan yerler tek tek kart olarak gelir: büyük düğmeyle seçer ya da kaydırıp geçersiniz. Liste yine durur. | Örnek | Orta | Orta: "Geri al" yalnızca son seçimi geri alır | İkisi de |
| 18 | Göz simgesine dokununca bütün tutarlar bulanıklaşır, grafiklerin biçimi kalır. | Örnek | Orta | Orta: her ekranda eksiksiz olmalı | İkisi de |
| 19 | Birikim'de "her ay biriktir" yüzdesini sürgüyle ayarlarsınız; kart sınırı ve kalan anında değişir. Yazma alanı ve hazır düğmeler kalır. | Örnek | Orta | Düşük | İkisi de |
| 20 | Aylar'daki kapalı bölümlerin başlığında küçük bir çizim, içeride ne olduğunu gösterir. | Görüş | Orta | Orta: ekran boyu sınırı | İkisi de |
| 21 | Uygulama simgesine uzun basınca "Ekstre ekle" ve "Harcama ekle" çıkar. | Teknik destek var | Küçük | Düşük | **Yalnızca Android** |

Bugün bir telefon ekranına yaklaşık 7 işlem sığıyor. ✎ ve "Sil" düğmeleri 30×30 civarında; erişilebilirlik standardının alt sınırı 24×24, rahat ölçüsü 44×44 ([W3C](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)). Kart kart gözden geçirme YNAB'de Eylül 2026'da çıktı; hareketin yanında düğme, geri alma ve eski liste korunuyor ([YNAB](https://www.ynab.com/whats-new/meet-card-mode-transactions-meant-to-be-swiped)). Kullanıcı tepkisi henüz bulunamadı. Tutar gizleme Papara'nın "Gizli Mod"unda var ([Papara](https://blog.papara.com/paparadaki-son-yenilikleri-kacirma-karsinda-aylik-hesap-ozeti-gizlilik-ayarlari-ve-gizli-mod/)) ve uygulamanızın gizlilik anlayışına uyuyor. Bu paketin içinden ilk olarak 16 ve 18'i seçerdim.

## Bekletin ya da hiç yapmayın

**Bekletilecekler.** "Yaklaşan ödemeler" şeridi diğer uygulamalarda var, ama Özet'te ilk kategori satırı zaten alt menünün arkasında kalıyor. Şerit ancak son ödeme kutusunun yerine geçerse sığar, düzenli ödemelerin günleri de tahmin olur. Yer adlarının baş harflerinden simge yapmanın yararına kanıt yok; satırda zaten kategori simgesi var. Aylar'daki sütunları kategori renklerine bölmek de az şey söyler: denemede 14 kategorinin 8'i griydi. Hikâye'ye "sizce ne kadardı?" kartı eklemek eğlenceli olabilir, ama kişisel harcamada denenmiş değil.

**Yapılmayacaklar:**
- **Daha çok grafik türü** (baloncuk, şelale, dairesel): her biri yeniden öğrenme ister.
- **Ayları film gibi oynatan animasyon:** telefonda yapılan deneyde yan yana küçük grafikler daha hızlı okundu ([Brehmer ve ark.](https://arxiv.org/abs/1907.03919)).
- **Konfeti, rozet ve "seri bozuldu" uyarısı:** Robinhood konfetiyi oyunlaştırma eleştirileri sürerken kaldırdı ([CNBC](https://www.cnbc.com/2021/03/31/robinhood-gets-rid-of-confetti-feature-amid-scrutiny-over-gamification.html)). Bozulan seriyi öne çıkarmak da ilgiyi düşürüyor ([Silverman ve Barasch](https://udspace.udel.edu/items/42ce576b-8e1f-429a-8541-e29e48dbcfbb)). "6 ayın 4'ü tuttu" böyle değil, kalsın.
- **Yargılayan ya da öğüt veren sözler:** Harcama analizindeki "ortalamaya inseydiniz… daha az harcardınız" cümlesi bu çizgiye ve kısa yazı kuralınıza yakın duruyor; kısaltılmasını öneririm.
- **Titreşim:** iPhone tarayıcısı desteklemiyor ([W3C](https://w3c.github.io/vibration/reports/implementation.html)). Android'de de değer okurken rahatsız edebilir.
- **Gerçek marka logoları ve başkalarıyla karşılaştırma:** ikisi de dışarıdan veri ister, gizlilik kuralınıza aykırı.
- **Hazır animasyon kütüphanesi:** gereken hareketler onsuz yapılabiliyor.

## Yalnızca sizin verebileceğiniz dört karar

**Android'in "Paylaş" menüsünden PDF almak.** Banka uygulamasından doğrudan ekstre göndermek çok kolaylık sağlar, ama yalnızca Android'de çalışır. Dosyayı cihazda karşılayan, uygulamanın arka plandaki küçük yardımcısıdır (`sw.js`). Denemede yardımcı yokken **PDF'in tamamı web sunucusuna gitti**. Canlı sitede bu, ekstrenizin GitHub'a ulaşması demek. Bunun ne sıklıkla olacağı bilinmiyor ve sayfa tarafından tümüyle önlenemiyor. Önerim: yapmayın; "ekstre cihazdan çıkmaz" sözünü bozabilir.

**Silmeden önceki "silinsin mi?" sorusu.** Silinen işlem zaten "Geri al" ile dönüyor, yani soru fazladan bir adım. Ama "Geri al" altı saniye görünüyor ve tek adımlık. Önerim: "Sil" satırdan pencereye taşınırsa (15 numara) soruyu kaldırın, taşınmazsa bırakın. "Tüm verileri sil" sorusu her durumda kalsın.

**İşlemler satırının sadeleşmesi.** Daha ferah bir liste karşılığında not ve silme bir dokunuş uzağa gider. Bu ekranı en çok neye bakmak için açtığınızı siz bilirsiniz.

**Hikâye kartını resim olarak paylaşmak.** İki telefonda da mümkün ve resim cihazda hazırlanır. Ama paylaşılan resim harcama bilginizi dışarı taşır. İsterseniz tutarlar baştan gizli gelsin.

## Bu sonuçlara ne kadar güvenebilirsiniz

Uygulamayla ilgili bulgular sağlam: gerçek sayfa çalıştırılarak ve kodu okunarak elde edildi; "Gün gün" hatası kodda ayrıca doğrulandı. Ancak her şey bilgisayarda telefon taklidiyle ve uydurma verilerle yapıldı. **Gerçek telefonda ve iPhone'un tarayıcısı Safari'de hiçbir deneme yapılmadı.** Parmak hareketleri ve hız, yayına almadan önce en az bir Android ve bir iPhone'da denenmeli.

Dış kaynaklar daha zayıf. Birçok site bu ortamdan açılamadığı için araştırmaların çoğu özetinden, diğer uygulamaların özellikleri arama sonuçlarındaki alıntılardan alındı; Apple'ın sayfaları doğrudan okundu. Paketlerin sırası bizim değerlendirmemizdir, kullanıcı denemesine dayanmaz.

## Uygulayacak kişi için teknik notlar

Satır numaraları 96fc44d sürümüne aittir.

- **"Gün gün":** içe aktarma taksitte `date:stmt, pdate:date` yazıyor ([index.html:2350](../index.html#L2350)), `paceLine` ise `t.date` kullanıyor ([3075](../index.html#L3075)). `t.inst` olanlar ilk güne yazılmalı; önceki dönemin çizgisi de aynı işlevden geçtiği için birlikte düzelir. `gun_gun_cizgisi` testi elle yazılmış satır kullanıyor; taksitli PDF ile ek test gerekir.
- **Hız:** `render()` ([4342](../index.html#L4342)) gizli ekranları da çiziyor. Denemede `categorize`, `norm` ve `periodLabel` sonuçları saklandı, dört gizli bölüm atlandı. Saklanan sonuçlar kurallar veya `overrides` değişince silinmeli; `beforeprint` her şeyi çizmeye devam etmeli.
- **Yer koruma ve geri tuşu:** `setTab` ([3339](../index.html#L3339)) her seferinde başa sarıyor; `openAnalysis` ([2626](../index.html#L2626)) Özet'e atlıyor. Hikâye'deki `pushState`/`popstate` düzeni pencereler için ortaklaştırılabilir.
- **Çizgi:** `Spark` ([2872](../index.html#L2872)), `Pace`'teki dokunma düzenini `touch-action:pan-y` ile kullanabilir. "Gün gün"de sıfırlama yalnızca fare için kalmalı.
- **"Diğer" taşması:** `UnkRow` için telefon düzeni yalnızca `#unk` altında tanımlı ([681](../index.html#L681)); `#cats` içine de gerekli.
- **Pencereyi çekerek kapatma:** deneme yaklaşık 1 KB ek kodla 131 testin tamamını geçti.
- **Ekran geçişi:** `startViewTransition` yalnızca menü tıklamasını sarmalı; bu haliyle 131 test geçti. `setTab`'ın kendisi sarılınca 2 test ve "Hesap özeti ekle" düğmesi bozuldu.
- **Kapanış hareketleri:** Preact öğeyi hemen kaldırdığı için önce `element.animate()`, bitince çizim gerekir. "Hareketi azalt" kuralı bu çağrıları kendiliğinden kapsamaz.
- **Fark görünümü:** `viewMode` yeni bir değer alır; bu, veri dosyasına yazılan bir alandır. Eski sürümlerin bu değeri çubuk olarak açtığı doğrulanmalı.
- **Sınırlar:** 5 yazı boyutu, 3 köşe ölçüsü, 75 karakter ve ekran boyu testleri aynen kalmalı. Tutar gizleme durumu yalnızca bellekte tutulursa veri dosyası değişmez.
