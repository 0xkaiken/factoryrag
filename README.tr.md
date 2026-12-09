# FabrikaRAG

[🇬🇧 English](README.md)

**Üretim ve kalite mühendisleri için yerel çalışan teknik doküman asistanı.** Malzeme sınırlarını, muayene prosedürlerini ve iş talimatlarını Türkçe veya İngilizce sorgulayın. FabrikaRAG her iki dilde arama yapar, sayfa ya da bölüm atfı verir ve yeterli kanıt bulamadığında yanıt vermekten kaçınır. Doküman işleme, indeksleme, gömme ve yanıt üretimi yerelde çalışır; harici bir model API'si gerekmez.

`EPX-420` ve `ISO 2859-1` gibi ürün kodları ve standart numaraları tam eşleşme gerektirir. Farklı sözcüklerle ya da kaynak dokümandan farklı bir dilde sorulan sorular için anlamsal arama gerekir. Arayüz iki yöntemi ve Hibrit RRF yaklaşımını aynı sorguda karşılaştırır.

![FabrikaRAG canlı demo: atıflı yanıt, yanıtlamama, arama karşılaştırması, dokümanlar ve değerlendirme](docs/assets/demo.gif)

## Ekran Görüntüleri

| Asistan | Mod Kıyasla | Benchmark |
| --- | --- | --- |
| [![Atıflı yanıt ve açık kanıt kartı](docs/assets/ask-citations.png)](docs/assets/ask-citations.png) | [![Anahtar kelime, vektör ve hibrit sıralamaları](docs/assets/compare-modes.png)](docs/assets/compare-modes.png) | [![Benchmark metrikleri, kategori grafikleri ve soru sonuçları](docs/assets/benchmark-dashboard.png)](docs/assets/benchmark-dashboard.png) |

## Mimari

```mermaid
flowchart TD
    A["PDF / DOCX / Markdown"] --> B["Yapı duyarlı parçalama + bağlamsal önek"]
    B --> C["PostgreSQL · pgvector HNSW · GIN FTS · pg_trgm"]
    C --> D["Hibrit RRF + diller arası gürültü filtresi"]
    D --> E["Üretim öncesi: kod ve kanıt kontrolü"]
    E --> F["Ollama · kanıta dayalı üretim"]
    F --> G["Üretim sonrası: yetersiz kanıt ve atıf kontrolü"]
    E -->|Yetersiz kanıt| H["FastAPI"]
    G --> H
    G --> J["CLI"]
    E -->|Yetersiz kanıt| J
    H --> I["React UI"]
```

İndeksleme sayfa ve bölüm sınırlarını korur, parçalara doküman meta verilerinden oluşan bir önek ekler. PostgreSQL tam metin, trigram ve kosinüs benzerliğiyle arama yapar. Hibrit RRF tam kod eşleşmelerini korur, yalnızca bulanık eşleşenleri dışarıda bırakır ve tam metin sonuçlarını anlamsal skorlar birbirine yakın olduğunda kullanır. Üretim öncesinde kanıt ve açıkça belirtilen kodlar kontrol edilir; üretim sonrasında ise modelin yetersiz kanıt işareti ve atıf numaralarının erişilen parçalarla eşleşmesi denetlenir. Geçerli bir atıf numarası, parçanın iddiayı desteklediğini **kanıtlamaz**.

## Değerlendirme

Önceki **temel test (smoke) seti**, sekiz orijinal dokümanı kullanır ve 32 Türkçe/İngilizce soru içerir. Aşağıdaki sonuçlar, CPU üzerinde ilk beş parça için `bge-m3` gömmeleri ve `qwen2.5:3b` yanıt üretimiyle ölçüldü. [Veri seti](eval/dataset.json), [tam rapor](eval/results/report.md) ve [soru bazında JSON](eval/results/latest.json).

### Genel sonuçlar

| Metrik | keyword | vector | hybrid |
| --- | ---: | ---: | ---: |
| Soru sayısı | 32 | 32 | 32 |
| Hit@1 | 0.708 | 1.000 | 1.000 |
| Hit@3 | 0.750 | 1.000 | 1.000 |
| Hit@5 | 0.750 | 1.000 | 1.000 |
| MRR | 0.722 | 1.000 | 1.000 |
| Konum Hit@3 | 0.708 | 1.000 | 1.000 |
| Parçada bilgi geri çağırma@3 | 0.708 | 1.000 | 1.000 |
| Yanıtlamama doğruluğu | 0.750 | 0.938 | 0.938 |
| Yanıtlanamaz sorularda ret oranı | 0.875 | 0.875 | 0.875 |
| Yanlış ret oranı | 0.292 | 0.042 | 0.042 |
| Atıf doğruluğu | 0.583 | 0.792 | 0.771 |
| Yanıtta bilgi geri çağırma | 0.583 | 0.750 | 0.764 |
| Geçerli atıf numarası oranı | 0.667 | 0.875 | 0.875 |
| Erişim ortalama (ms) | 16.61 | 182.43 | 191.38 |
| Erişim P50 (ms) | 16.86 | 180.15 | 189.82 |
| Erişim P95 (ms) | 22.78 | 197.46 | 229.22 |
| Üretim ortalama (ms) | 5018.31 | 5540.72 | 3768.16 |
| Üretim P50 (ms) | 4555.00 | 5300.16 | 3693.35 |
| Üretim P95 (ms) | 7569.51 | 8423.29 | 9013.90 |
| Toplam ortalama (ms) | 4251.23 | 5030.97 | 3488.94 |
| Toplam P50 (ms) | 4274.26 | 5249.20 | 3397.00 |
| Toplam P95 (ms) | 7235.65 | 8095.07 | 8402.32 |

### İddia düzeyinde atıf desteği

Konum doğruluğu, alıntı ilgili bilgiyi içermese bile doğru sayfaya yapılan bir atfa tam puan verebilir. Değerlendirici, [veri setindeki](eval/dataset.json) elle etiketlenmiş bilgileri yanıt ve atıflarıyla karşılaştırır. Eşleşen bir bilginin desteklenmiş sayılması için kendi ifadesine bağlı bir atıf işareti bulunmalı ve doğru konumdaki kaynak parçası etiketlenen bilgiyi içermelidir. Puanlama, kısaltılmış atıf önizlemesi yerine parçanın tamamını kullanır.

- **İddia düzeyinde atıf desteği:** yanıtta geçen referans bilgilerin destekli olanlarının oranı. Ortalama, en az bir referans bilgiyi içeren yanıtlar üzerinden alınır.
- **Destekli bilgi geri çağırma:** hem yanıtta geçen hem de atıfla desteklenen referans bilgilerin tüm referans bilgilere oranı. Ortalama, yanıtlanabilir tüm sorular üzerinden alınır; eksik bilgiler ve yanlış retler puanı düşürür.

Soru bazındaki JSON, her bilgi için `supported`, `unsupported` veya `not_found` durumunu, ilgili atıf numaralarını ve bunlardan destek sağlayanları kaydeder. Bu ölçüm, Türkçe ve İngilizce için elle tanımlanmış eşdeğer yanıt ifadeleriyle yapılan bir metin eşleştirmesidir; mantıksal çıkarımı veya etiketlenmemiş iddiaları denetlemez.
Puanlayıcı, atıf işaretlerini iddialara bağlamak için cümleleri ve yan cümleleri sezgisel kurallarla ayırır.

Orijinal 32 soru ve sekiz dokümanla, aynı modeller kullanılarak CPU üzerinde ilk beş parça için ayrı bir ölçüm yapıldı. [Tam rapor](eval/results/citation-support/report.md) ve [soru bazında JSON](eval/results/citation-support/latest.json).

| Metrik | keyword | vector | hybrid |
| --- | ---: | ---: | ---: |
| Konuma dayalı atıf doğruluğu | 0.583 | 0.792 | 0.771 |
| İddia düzeyinde atıf desteği | 0.885 | 0.850 | 0.810 |
| Destekli bilgi geri çağırma | 0.479 | 0.625 | 0.618 |

Anahtar kelime modu, yanıtta belirttiği bilgilerde en yüksek destek oranına sahipti, ancak destekli bilgi geri çağırma oranı en düşüktü. Panel raporunu değiştirmeden ölçümü tekrarlamak için `fabrikarag eval --with-llm --output-dir eval/local-results/citation-support` komutunu çalıştırın.

### Kategori bazında

| Kategori | Mod | Hit@1 | Hit@3 | Konum Hit@3 | Atıf doğruluğu | Yanıtlamama doğruluğu |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Tam kod/standart | keyword | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| Tam kod/standart | vector | 1.000 | 1.000 | 1.000 | 0.875 | 1.000 |
| Tam kod/standart | hybrid | 1.000 | 1.000 | 1.000 | 0.875 | 1.000 |
| Anlamsal yeniden ifade | keyword | 1.000 | 1.000 | 0.875 | 0.500 | 0.750 |
| Anlamsal yeniden ifade | vector | 1.000 | 1.000 | 1.000 | 0.750 | 1.000 |
| Anlamsal yeniden ifade | hybrid | 1.000 | 1.000 | 1.000 | 0.688 | 1.000 |
| Diller arası | keyword | 0.125 | 0.250 | 0.250 | 0.250 | 0.375 |
| Diller arası | vector | 1.000 | 1.000 | 1.000 | 0.750 | 0.875 |
| Diller arası | hybrid | 1.000 | 1.000 | 1.000 | 0.750 | 0.875 |
| Yanıtlanamaz | keyword | — | — | — | — | 0.875 |
| Yanıtlanamaz | vector | — | — | — | — | 0.875 |
| Yanıtlanamaz | hybrid | — | — | — | — | 0.875 |

- **Birleştirme sıralamayı bozabilir:** diller arası sorularda anahtar kelime Hit@1 skoru `0.125` oldu. Ortak sözcükler ilgisiz parçaları doğru kaynağın önüne geçirebilir; trigram benzerliği çeviri yapmaz. Gürültülü anahtar kelime katkısı filtrelendiğinde genel Hibrit Hit@1 önceki `0.792` değerinden `1.000` değerine çıktı. Vektör yöntemi de `1.000` aldı; bu derlemde filtreleme vektör sonucunu geçmedi, aynı seviyeye getirdi.
- **Doğru kaynağı bulmak, doğru atıf yapmak değildir:** Hibrit Konum Hit@3 skoru `1.000`, atıf doğruluğu ise `0.771`. Doğru parça bulunmuş olsa bile model farklı bir sayfaya atıf verebilir veya bir bilgiyi atlayabilir. Kritik üretim spesifikasyonlarını kaynak dokümandan doğrulayın.
- **Yanıtlamama mekanizması kusursuz değil:** tüm modların yanıtlanamaz sorulardaki ret oranı `0.875`. Her modda model gerekli işareti üretmediği için bir yanıtlamama ölçüme yansımadı. Üretim süresi yalnızca modele ulaşan çağrıları kapsar; toplam süre üretim öncesinde reddedilen sorguları da kapsar. Bu küçük sentetik test bir regresyon ölçümüdür, üretim ortamı garantisi değildir.

### Zor soru seti

[Zor soru seti](eval/dataset-hard.json), Türkçe ve İngilizceye ve aynı dört kategoriye eşit dağıtılmış 16 yeni soru içerir. Dört [sentetik doküman](data/documents/hard), aynı iki ürün kodu için farklı test koşullarını ele alır. Yanıltıcı doküman, ürün kodu, ölçü birimi veya soru diliyle eşleşse bile yanlış değeri verebilir. Yanıtlanamayan dört sorunun tümü, indekslenmiş ürünler için dokümanlarda belirtilmeyen ayarları veya sınırları sorar.

Başlangıç ölçümü: 12 indeksli doküman, ilk beş parça, CPU, `bge-m3` gömmeleri ve `qwen2.5:3b` yanıt üretimi. [Tam rapor](eval/results/hard/report.md) ve [soru bazında JSON](eval/results/hard/latest.json).

| Metrik | vector | hybrid |
| --- | ---: | ---: |
| Hit@1 | 0.500 | 0.500 |
| MRR | 0.736 | 0.708 |
| Konum Hit@3 | 1.000 | 1.000 |
| Atıf doğruluğu | 0.792 | 0.875 |
| Yanıtta bilgi geri çağırma | 0.750 | 0.833 |
| Yanıtlanamaz sorularda ret oranı | 0.500 | 0.500 |

İki mod da yanıtlanabilir 12 sorunun tamamında doğru bölümü ilk üç parçada buldu, ancak yanıtlanamayan dört sorunun yalnızca ikisini reddetti. Bu ölçümde hibrit mod, ilk sıradaki doküman isabetini artırmadan atıf doğruluğunu ve yanıtta bilgi geri çağırmayı iyileştirdi. Bu farkı genellemek için örneklem çok küçük.

Temiz bir yerel indekste önce orijinal dokümanları, ardından zor soru setinin dokümanlarını indeksleyin:

```sh
fabrikarag ingest
fabrikarag ingest --path data/documents/hard
fabrikarag eval --split hard --mode vector --mode hybrid --with-llm
```

Compose kullanıyorsanız her komutun başına `docker compose exec backend` ekleyin. Zor soru setinin varsayılan çıktı dizini `eval/results/hard/` olur. Depodaki sonuçları değiştirmeden yeniden ölçmek için `--output-dir eval/local-results/hard` ekleyin. Set seçimi yalnızca soruları değiştirir, indeksteki dokümanları değiştirmez. Orijinal temel testi yeniden üretmek için yalnızca ilk sekiz dokümanı indeksleyin.

### İsteğe bağlı çok dilli yeniden sıralama

Hibrit arama, RRF listesindeki ilk 12 adayı CPU üzerinde çalışan çok dilli [BAAI/bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3) çapraz kodlayıcıyla yeniden sıralayabilir. Model, dizindeki parça bağlamını da kullanarak her soru–parça çiftini puanlar. Eşitlikte ve aday havuzu dışında RRF sırası korunur. Dönen puanlar ilk arama aşamasına aittir; yeniden sıralama, kanıt eşiklerini değil sıralamayı değiştirir. Anahtar kelime ve vektör modları değişmez.

Yerel Python ortamında `pip install -e '.[rerank]'` komutuyla kurun ve `.env` dosyasında ya da süreç ortamında `HYBRID_RERANK=true` ayarlayın. İsteğe bağlı olarak `HYBRID_RERANK_CANDIDATES` değerini ayarlayabilirsiniz (1–50; varsayılan 12). İlk etkin hibrit sorgu yaklaşık 2,3 GB model ağırlığı indirir ve modeli süreç başına bir kez yükler. Standart Compose imajı dahil varsayılan kurulumda bu ayarı boş bırakın.

Zor soru setindeki [temel](eval/results/reranker/baseline/report.md) ve [yeniden sıralamalı](eval/results/reranker/reranked/report.md) ölçümlerden önce iki model de ısıtıldı. Ölçümler 16 soru, 12 indeksli doküman, top-k 5 ve `bge-m3` gömmeleriyle CPU üzerinde, yanıt üretimi kapalıyken yapıldı:

| Metrik | Vektör | RRF | RRF + yeniden sıralama |
| --- | ---: | ---: | ---: |
| Hit@1 | 0.500 | 0.500 | 0.583 |
| MRR | 0.736 | 0.708 | 0.792 |
| Konum Hit@3 | 1.000 | 1.000 | 1.000 |
| Erişim P95 | 416 ms | 346 ms | 2.025 ms |

Yeniden sıralama, RRF'ye göre bir soruda daha doğru dokümanı ilk sıraya taşıdı (7/12'ye karşı 6/12); ilk üç sıradaki doğru konum oranı değişmedi. Bu ölçümde P95 yaklaşık 5,9 katına çıktığı için özellik varsayılan olarak kapalı. Bu küçük soru seti bir regresyon ölçümüdür; üretim ortamındaki kaliteyi tahmin etmez.

Zor soru setindeki 12 dokümanı dizine ekledikten sonra iki yapılandırmayı karşılaştırmak için (POSIX kabuğunda):

```sh
HYBRID_RERANK=false fabrikarag eval --split hard --mode vector --mode hybrid --output-dir eval/local-results/reranker/baseline
HYBRID_RERANK=true fabrikarag eval --split hard --mode hybrid --output-dir eval/local-results/reranker/reranked
```

Yeniden sıralama komutu tek başına çalıştırıldığında ilk sorgunun süresine modelin yüklenmesi de dahildir. Windows'ta CPU üzerinde çalışan PyTorch, güncel Microsoft Visual C++ Redistributable paketini gerektirebilir.

### Tam parça kodlarında yanıtlamama

Soru tam parça kodları içeriyorsa her kod, seçilen arama modunun puan eşiğini geçen bir parçanın metninde veya bölüm başlığında bulunmalıdır. Belge başlığı da belgenin dizine eklenmiş tek parça kodunu açıkça içeriyorsa kanıt sayılır. Yalnızca üst verinin veya bir standardın eşleşmesi ya da ilgisiz bir parçanın yüksek puan alması yeterli değildir. Yalnızca standart içeren soruların davranışı değişmez. Tam kod eşleşmesi gereklidir, ancak bulunan parçanın soruyu yanıtladığını kanıtlamaz.

Parça kodları ile yanıcılık sınıfları, sorguda ve kaynak metinde yakınlarındaki sözcüklere göre ayırt edilir; açık bağlam yoksa `V-2` gibi belirsiz kodlar yanlış sınıflandırılabilir.

[Odaklı değerlendirme](eval/dataset-part-id-gate.json) ilk sekiz dokümanı ve 16 soruyu kullanır (8 Türkçe, 8 İngilizce; 8 yanıtlanabilir, 8 yanıtlanamaz). Benzer kodları, istenen kodlardan yalnızca birinin belgelerde bulunduğu karşılaştırmaları ve bilinen parçaların belgelenmemiş özelliklerini kapsar. [Değişiklik öncesi](eval/results/part-id-gate/before/report.md) ve [sonrası](eval/results/part-id-gate/after/report.md) ölçümlerde aynı dokümanlar, top-k 5, CPU üzerinde `bge-m3` ve `qwen2.5:3b` kullanıldı.

| Mod | Yanıtlanamaz sorularda ret (önce → sonra) | Yanıtlanabilir sorularda yanlış ret (önce → sonra) |
| --- | ---: | ---: |
| Anahtar kelime | %62,5 → %100 | %0 → %0 |
| Vektör | %62,5 → %100 | %0 → %0 |
| Hibrit | %50 → %100 | %12,5 → %0 |

Yanıt üretimi kapalıyken üç modda da yanıtlanamaz sorulardaki ret sayısı 1/8'den 6/8'e çıktı; yanlış ret 0/8'de kaldı. Önceki temel ölçümde Hibrit modun tek yanlış reddi modelden kaynaklandı. Bu küçük örneklem bir regresyon kontrolüdür; üretim ortamındaki doğruluğu tahmin etmez.

Gösterge panelindeki önceki sonuçları korumak için ayrı çalıştırın:

```sh
fabrikarag eval --with-llm --dataset eval/dataset-part-id-gate.json --output-dir eval/local-results/part-id-gate
```

## Hızlı başlangıç

### Docker Compose

```sh
docker compose up -d --build
docker compose exec ollama ollama pull bge-m3
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec backend fabrikarag ingest --force
```

[Web arayüzünü](http://localhost:5173) veya [FastAPI dokümantasyonunu](http://localhost:8000/docs) açın. Compose arayüzü Nginx üzerinden sunar; API başlatılırken şema hazırlanır.

Yüklenen kaynak dosyaları `backend_uploads` adlı birimde saklanır; backend imajı yeniden derlendiğinde veya kapsayıcı yeniden oluşturulduğunda dosyalar yeniden indekslenebilir. `docker compose down` birimi korur; `docker compose down -v` ise siler. Eski bir kurulumu yükseltirken kapsayıcıyı yeniden oluşturmadan önce eski kapsayıcının `/app/data/uploads` dizinindeki dosyaları dışarı kopyalayın, ardından yeni kapsayıcıda aynı dizine geri yükleyin.

Servisler çalışırken, gömme modeli indirilmiş ve yerel Python bağımlılıkları kurulmuşken `python scripts/check_upload_persistence.py` komutunu çalıştırın. Bu kontrol geçici bir belge yükler, backend kapsayıcısını yeniden oluşturur, dosyanın değişmediğini doğrular ve belgeyi silmeden önce yeniden indeksleme uç noktasının belgeyi işlediğini kontrol eder. Backend'i yeniden başlattığı ve arşivi yeniden indekslediği için yalnızca yerel geliştirme ortamında çalıştırın.

### Yerel geliştirme

Python 3.11+, Node 22.12+ ve Docker Compose kullanın. Komutları depo kökünde çalıştırın. Geliştirme sunucularıyla Compose içindeki backend ve frontend'i birlikte çalıştırmayın; aynı portları kullanırlar.

```sh
docker compose up -d postgres ollama
docker compose exec ollama ollama pull bge-m3
docker compose exec ollama ollama pull qwen2.5:3b
python -m venv .venv
source .venv/bin/activate
cp .env.example .env
python -m pip install -e '.[dev]'
fabrikarag init-db
fabrikarag ingest --path data/documents --force
fabrikarag serve
```

PowerShell'de ortamı `.venv\Scripts\Activate.ps1` ile etkinleştirip yapılandırmayı `Copy-Item .env.example .env` ile kopyalayın. İkinci bir terminalde Vite'ı başlatın:

```sh
cd frontend
npm ci
npm run dev
```

### Taranmış PDF'ler için isteğe bağlı OCR

OCR varsayılan olarak kapalıdır. `PDF_OCR=true` ile indeksleme, yalnızca çıkarılabilir metin içermeyen PDF sayfalarında yerel Tesseract'ı (`tur+eng`) kullanır. Boş sayfalar atlansa da OCR parçaları, PDF'deki 1'den başlayan özgün sayfa numaralarını korur. Metin katmanı olan sayfalar yeniden işlenmez; OCR başlık veya tablo yapısını yeniden oluşturmaz.

Belge başına varsayılan OCR sınırı, boş sayfalar dahil, 8 sayfadır. Bu sınırı `PDF_OCR_MAX_PAGES` ile değiştirebilirsiniz. Sınırı aşan yüklemeler reddedilir; toplu yeniden indeksleme ise ilgili dosya adlarını bildirir ve bu dosyaları kısmen indekslemeden devam eder. Daha büyük taramaları bölün veya sınırı artırın.

- **Docker Compose:** `.env` dosyasında `PDF_OCR=true` ayarlayıp `docker compose up -d --build backend` çalıştırın. Böylece Tesseract ve iki dil paketi imaja da kurulur.
- **Yerel Python:** Tesseract'ı Türkçe (`tur`) ve İngilizce (`eng`) dil verileriyle birlikte kurup `PATH` üzerinden erişilebilir yapın. `python -m pip install -e '.[ocr]'` çalıştırın ve `.env` dosyasında `PDF_OCR=true` ayarlayın. Debian/Ubuntu paketleri: `tesseract-ocr tesseract-ocr-tur tesseract-ocr-eng`.

OCR'ı etkinleştirdikten sonra mevcut belgeleri yeniden indeksleyin (örnek belge kümesi için `fabrikarag ingest --force`, yüklenen belgeler için API'nin yeniden indeksleme uç noktası). İki dilli taranmış örnekle gerçek OCR'ı doğrulamak için OCR ve geliştirme ek bağımlılıklarının kurulu olduğu bir ortamda `RUN_PDF_OCR_TEST=1` ayarlayıp `python -m pytest tests/test_ingestion.py -k real_tesseract` çalıştırın. Normal testler Tesseract gerektirmez.

### Komut satırı

```sh
fabrikarag ask "EPX-420 hangi sıcaklık aralığında kullanılabilir?" --mode hybrid
fabrikarag compare "What tensile strength is listed for the reinforced polyamide?"
fabrikarag eval --output-dir eval/local-results/retrieval
fabrikarag eval --with-llm --output-dir eval/local-results/with-llm
```

Yukarıdaki çıktı dizinleri yeni sonuçları depodaki ölçümden ayrı tutar. Set belirtilmediğinde `fabrikarag eval --with-llm` temel test setini çalıştırır ve Benchmark sekmesinde gösterilen raporu yeniler. Panel üç modu da bekler; temel testte yalnızca bazı modları ölçmek için ayrı bir `--output-dir` kullanın.

## API

OpenAPI: [localhost:8000/docs](http://localhost:8000/docs).

| Yöntem | Uç nokta | İşlev |
| --- | --- | --- |
| GET | `/api/health` | Veritabanı, pgvector, modeller ve indeks sayıları |
| POST | `/api/query` | Mod ve filtreyle sorgu; yanıt, kaynaklar ve süreler |
| POST | `/api/compare` | Erişim modlarının sıraladığı parçaları karşılaştırma |
| GET | `/api/documents` | İndeksli dokümanlar ve meta verileri |
| POST | `/api/documents/upload` | PDF, DOCX veya Markdown yükleme ve indeksleme |
| POST | `/api/documents/reindex` | Derlemi ve yüklenen dosyaları yeniden indeksleme |
| DELETE | `/api/documents/{document_id}` | Dokümanı indeksten kaldırma |
| GET | `/api/eval/latest` | Son değerlendirme raporunu okuma |

## Depo yapısı

- `backend/app/` — FastAPI, CLI, indeksleme, erişim ve üretim
- `frontend/` — iki dilli React arayüzü, Vite ve Nginx yapılandırması
- `data/documents/` — sentetik üretim dokümanları; yerel yüklemeler sürüm kontrolü dışındadır
- `eval/` — veri seti, değerlendirme kodu ve ölçüm raporları
- `scripts/` — doküman derlemi oluşturucusu
- `tests/`, `frontend/tests/`, `.github/workflows/` — testler ve CI
