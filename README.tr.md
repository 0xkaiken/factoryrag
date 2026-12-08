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

**32 Türkçe/İngilizce soru, top-k 5 parça**. Ölçümler CPU üzerinde `bge-m3` gömmeleri ve `qwen2.5:3b` yanıt üretimiyle yapıldı. [Veri seti](eval/dataset.json), [tam rapor](eval/results/report.md) ve [soru bazında JSON](eval/results/latest.json).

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

## Hızlı başlangıç

### Docker Compose

```sh
docker compose up -d --build
docker compose exec ollama ollama pull bge-m3
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec backend fabrikarag ingest --force
```

[Web arayüzünü](http://localhost:5173) veya [FastAPI dokümantasyonunu](http://localhost:8000/docs) açın. Compose arayüzü Nginx üzerinden sunar; API başlatılırken şema hazırlanır.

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

### Komut satırı

```sh
fabrikarag ask "EPX-420 hangi sıcaklık aralığında kullanılabilir?" --mode hybrid
fabrikarag compare "What tensile strength is listed for the reinforced polyamide?"
fabrikarag eval --output-dir eval/local-results/retrieval
fabrikarag eval --with-llm --output-dir eval/local-results/with-llm
```

Yukarıdaki çıktı dizinleri yeni sonuçları depodaki ölçümden ayrı tutar. Benchmark sekmesinde gösterilen raporu yenilemek için `fabrikarag eval --with-llm` komutunu çıktı dizini belirtmeden çalıştırın.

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
