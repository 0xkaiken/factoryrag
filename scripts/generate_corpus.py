"""Generate the synthetic FabrikaRAG corpus (no production or vendor data)."""

import os
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "data" / "documents"
BLUE = colors.HexColor("#16354B")
GRAY = colors.HexColor("#4B5B65")
PALE = colors.HexColor("#EAF0F3")

EPX = (
    (
        "Product description and mixing",
        (
            "EPX-420 is a two-part, heat-resistant structural epoxy adhesive for "
            "bonding metal stiffeners, brackets, and prepared composite inserts in industrial assemblies."
        ),
        (
            ("Product code", "EPX-420"),
            ("Mix ratio, Part A : Part B", "2:1 by weight"),
            ("Pot life", "45 min at 23 °C"),
            ("Cure schedule", "24 h at 23 °C or 2 h at 80 °C"),
        ),
        (
            "Weigh the components separately, then mix until uniformly colored, "
            "scraping the sides and bottom of the container. Record the mixing time "
            "and batch numbers. Use small batches; a large mass may heat up and shorten the working time."
        ),
    ),
    (
        "Thermal and mechanical properties",
        (
            "The values below represent typical results on fully cured specimens "
            "and are not design allowables. Qualify the finished joint for the intended load and duty cycle."
        ),
        (
            ("Continuous service temperature", "-40 °C to +180 °C"),
            ("Short-term peak", "+210 °C (up to 1 hour)"),
            ("Lap shear strength", "28.5 MPa (ASTM D1002)"),
            ("Glass transition temperature (Tg)", "165 °C"),
        ),
        (
            "Use the continuous range for normal operation; the short-term peak is "
            "an excursion limit, not a sustained rating. Check creep and retained "
            "strength separately for joints loaded near or above Tg."
        ),
    ),
    (
        "Surface preparation, storage and safety",
        (
            "Remove oil with a compatible cleaner. Abrade metal to remove weak "
            "surface layers, remove dust, and let the joint faces dry completely "
            "before applying mixed adhesive. Clamp uniformly until cured."
        ),
        (("Shelf life in unopened packaging", "12 months at 5 °C to 25 °C"),),
        (
            "Keep containers sealed in dry storage and use the oldest in-date lot "
            "first. Follow the safety data sheet; wear chemical-resistant gloves "
            "and eye protection, use adequate ventilation, and avoid skin contact with uncured material."
        ),
    ),
)

PA66 = (
    (
        "Ürün tanımı ve kullanım sınırları",
        (
            "PA66-GF30 Cam Elyaf Takviyeli Poliamid, boyutsal kararlılık ve "
            "rijitlik gerektiren enjeksiyon kalıplı braketler ve muhafazalar için geliştirilmiştir."
        ),
        (
            ("Ürün kodu", "PA66-GF30-BK"),
            ("Sürekli çalışma sıcaklığı", "-30 °C ile +140 °C"),
            ("Kısa süreli pik sıcaklık", "+200 °C"),
        ),
        (
            "Pik sıcaklık sürekli kullanım sınırı değildir. Isıl çevrim, yük ve "
            "nemin birlikte bulunduğu uygulamalarda nihai parça üzerinde doğrulama yapın."
        ),
    ),
    (
        "Mekanik özellikler ve alevlenebilirlik",
        (
            "Tablodaki tipik değerler standart deney numuneleri içindir. Cam "
            "elyaf yönlenmesi ve koşullandırma, gerçek parçanın dayanımını etkileyebilir."
        ),
        (
            ("Çekme dayanımı", "185 MPa (ISO 527-2)"),
            ("Eğilme modülü", "8500 MPa (ISO 178)"),
            ("Alevlenebilirlik", "UL 94 HB"),
        ),
        (
            "Kaynak çizgileri ve keskin köşeler kritik bölgelerde gerilimi artırabilir. "
            "Malzeme sınıfı, nihai parçanın yangın uygunluğunun yerine geçmez."
        ),
    ),
    (
        "İşleme koşulları ve depolama",
        (
            "Açılmış ambalajı kuru ve kapalı tutun. İşlem öncesi nemi ölçün; "
            "sınırı aşan granülü yeniden kurutun ve tekrar ölçmeden üretime vermeyin."
        ),
        (
            ("Ön kurutma", "80 °C sıcaklıkta 4 saat"),
            ("Maksimum nem", "< %0.20"),
            ("Eriyik sıcaklığı", "280–300 °C"),
            ("Kalıp sıcaklığı", "80–100 °C"),
        ),
        (
            "İlk parçada yüzeyde gümüşlenme, dolum eksikliği ve çarpılma kontrolü yapın. "
            "İş emrinde hammadde lotunu, kurutma kaydını ve gerçek proses sıcaklıklarını belirtin."
        ),
    ),
)

AL6061 = (
    (
        "Plate identification and mechanical properties",
        (
            "AL-6061-T6 is a heat-treated aluminum alloy plate for machined "
            "fixtures, frames and general structural components. Verify plate "
            "thickness and temper on the material certificate at receipt."
        ),
        (
            ("Product code", "AL-6061-T6"),
            ("Procurement reference standards", "AMS 4027; ASTM B209"),
            ("Yield strength", "276 MPa"),
            ("Tensile strength", "310 MPa"),
            ("Elongation", "12%"),
            ("Hardness", "95 HB"),
        ),
        (
            "Mechanical values are typical. Use the applicable specification, "
            "plate thickness and lot certificate when establishing acceptance criteria."
        ),
    ),
    (
        "Service, finishing and joining",
        (
            "Deburr machined edges and remove cutting fluids before surface "
            "treatment. Protect mating and electrically conductive surfaces as defined on the drawing."
        ),
        (
            ("Maximum continuous service temperature", "150 °C"),
            ("Hard anodizing specification", "MIL-A-8625 Type III"),
            ("TIG welding filler", "ER4043 or ER5356"),
        ),
        (
            "TIG welding reduces strength in the heat-affected zone (HAZ). Do "
            "not assume base-metal T6 strength in the HAZ; evaluate the as-welded "
            "joint with the applicable design criteria and qualified welding procedure."
        ),
    ),
)


def register_pdf_fonts() -> None:
    windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    dejavu = Path("/usr/share/fonts/truetype/dejavu")
    for regular, bold in (
        (windows / "arial.ttf", windows / "arialbd.ttf"),
        (dejavu / "DejaVuSans.ttf", dejavu / "DejaVuSans-Bold.ttf"),
        (windows / "DejaVuSans.ttf", windows / "DejaVuSans-Bold.ttf"),
        (
            Path("/Library/Fonts/Arial.ttf"),
            Path("/Library/Fonts/Arial Bold.ttf"),
        ),
    ):
        if regular.is_file() and bold.is_file():
            pdfmetrics.registerFont(
                TTFont("CorpusSans", str(regular), asciiReadable=True)
            )
            pdfmetrics.registerFont(
                TTFont("CorpusSansBold", str(bold), asciiReadable=True)
            )
            return
    raise RuntimeError(
        "Install Arial or DejaVu Sans (regular and bold) to generate the PDFs."
    )


def write_pdf(filename, title, pages, *, turkish=False):
    label, page_label = (
        ("FabrikaRAG | Sentetik teknik veri föyü", "Sayfa")
        if turkish
        else ("FabrikaRAG | Synthetic technical data sheet", "Page")
    )
    document = SimpleDocTemplate(
        str(OUTPUT_DIR / filename),
        pagesize=A4,
        topMargin=66,
        leftMargin=52,
        rightMargin=52,
        title=title,
        author="FabrikaRAG",
        invariant=True,
    )
    body = ParagraphStyle(
        "Body",
        fontName="CorpusSans",
        fontSize=11,
        leading=16,
        textColor=BLUE,
        alignment=TA_LEFT,
        spaceAfter=12,
    )
    title_style = ParagraphStyle(
        "Title",
        parent=body,
        fontName="CorpusSansBold",
        fontSize=22,
        leading=28,
    )
    heading = ParagraphStyle(
        "Heading",
        parent=body,
        fontName="CorpusSansBold",
        fontSize=14,
        leading=20,
    )
    cell = ParagraphStyle("Cell", parent=body, fontSize=10, leading=14)
    cell_label = ParagraphStyle("Label", parent=cell, fontName="CorpusSansBold")
    story = []
    for index, (section, intro, rows, notes) in enumerate(pages, start=1):
        if index > 1:
            story.append(PageBreak())
        story.extend(
            (
                Paragraph(escape(title), title_style),
                Paragraph(escape(f"{index:02d} | {section}"), heading),
                Paragraph(escape(intro), body),
                Table(
                    [
                        [
                            Paragraph(escape(key), cell_label),
                            Paragraph(escape(val), cell),
                        ]
                        for key, val in rows
                    ],
                    colWidths=[214, 238],
                    hAlign="LEFT",
                    style=[
                        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [PALE, colors.white]),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("TOPPADDING", (0, 0), (-1, -1), 9),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
                    ],
                ),
                Spacer(1, 14),
                Paragraph(escape(notes), body),
            )
        )

    def page_number(canvas, _doc):
        canvas.setFont("CorpusSans", 9)
        canvas.setFillColor(GRAY)
        canvas.drawString(58, A4[1] - 42, label)
        canvas.drawString(58, 38, Path(filename).stem)
        canvas.drawRightString(
            A4[0] - 58, 38, f"{page_label} {canvas.getPageNumber()} / {len(pages)}"
        )

    document.build(story, onFirstPage=page_number, onLaterPages=page_number)


def procedure(title, revision, references):
    document = Document()
    document.core_properties.author = "FabrikaRAG"
    document.core_properties.title = title
    document.add_heading(title, 0)
    document.add_paragraph(f"{revision} | FabrikaRAG sentetik örnek dokümanı")
    document.add_paragraph(f"Referanslar: {references}")
    return document


def add_table(document, headers, rows):
    table = document.add_table(rows=0, cols=len(headers))
    table.style = "Light Shading Accent 1"
    for values in (headers, *rows):
        for cell, value in zip(table.add_row().cells, values, strict=True):
            cell.text = value


def write_iqc():
    document = procedure(
        "QP-851 — Giriş Kalite Kontrol (IQC) ve Uygunsuz Ürün Yönetimi",
        "Rev 04",
        "ISO 9001:2015 Madde 8.7; IATF 16949:2016; ISO 2859-1",
    )
    document.add_heading("1. Kapsam ve sorumluluk", level=1)
    document.add_paragraph(
        "Bu prosedür satın alınan malzeme ve parçaların giriş kontrolünü, "
        "karantinasını ve tedarikçi düzeltici faaliyetini kapsar. Depo lotu "
        "teslim alır; giriş kalite personeli muayeneyi yapar ve serbest bırakma kararını kaydeder."
    )
    document.add_heading("2. Numune alma ve kabul", level=1)
    document.add_paragraph(
        "İrsaliye, ürün kodu, revizyon, lot ve malzeme sertifikasını karşılaştırın. "
        "ISO 2859-1 Seviye II planına göre lot büyüklüğünden numune kodunu belirleyin. "
        "Parçaları lotun farklı kaplarından rastgele seçin."
    )
    add_table(
        document,
        ("Kusur sınıfı", "Kabul kalite sınırı", "Örnek"),
        (
            ("Kritik", "AQL 0.0", "Güvenlik işlevini etkileyen çatlak"),
            ("Majör", "AQL 1.0", "Montajı engelleyen ölçü sapması"),
            ("Minör", "AQL 2.5", "İşlevi etkilemeyen yüzey izi"),
        ),
    )
    document.add_paragraph(
        "Kritik kusurda kabul sayısı sıfırdır. Uygun lot için kontrol kaydını "
        "tamamlayın; reddedilen lotu üretime vermeyin."
    )
    document.add_heading("3. Karantina ve NCR", level=1)
    document.add_paragraph(
        "Uygunsuz lotu kırmızı etiketle işaretleyin ve karantina alanına taşıyın. "
        "NCR formuna lot numarasını, miktarı, kusurun açıklamasını ve ölçüm "
        "kanıtını ekleyin. Stok sisteminde kullanım blokajı oluşturun. Kalite onayı "
        "olmadan lotu ayırma, iade veya yeniden işleme için serbest bırakmayın."
    )
    document.add_heading("4. Tedarikçi 8D takibi", level=1)
    add_table(
        document,
        ("Adım", "Beklenen çıktı", "Süre"),
        (
            ("D3", "Acil önlem ve şüpheli stok kontrolü", "24 saat"),
            ("D4-D5", "Kök neden ve kalıcı aksiyon", "10 iş günü"),
            ("D8", "Etkinlik kanıtı ve kapanış", "30 takvim günü"),
        ),
    )
    document.save(OUTPUT_DIR / "QP-851-TR.docx")


def write_fai():
    document = procedure(
        "WI-304 — CNC Torna Parça Ölçüm ve İlk Parça Onayı (FAI)",
        "Rev 02",
        "AS9102; PPAP",
    )
    document.add_heading("1. Hazırlık ve ölçüm cihazı kontrolü", level=1)
    document.add_paragraph(
        "İş emri, teknik resim revizyonu ve takım ofsetlerini doğrulayın. Ölçüm "
        "cihazının kalibrasyon etiketi üzerindeki geçerlilik tarihini ve cihaz "
        "kimliğini kontrol edin. Süresi geçmiş veya etiketsiz cihazı kullanmayın."
    )
    document.add_heading("2. İlk parça onayı ve seri üretim numunesi", level=1)
    add_table(
        document,
        ("Kontrol noktası", "Sıklık veya ölçüt", "Kayıt"),
        (
            ("Vardiya başı", "İlk 3 parçada %100 ölçüm", "İlk parça kontrol formu"),
            ("Seri üretim", "Her 25 parçada 1 örnekleme", "Seri kontrol çizelgesi"),
            (
                "Kritik boyut yeterliliği",
                "Cpk >= 1.33; Ppk >= 1.67",
                "Yeterlilik raporu",
            ),
        ),
    )
    document.add_paragraph(
        "Ölçülen değeri, ölçüm cihazı kimliğini ve resimdeki karakteristik "
        "numarasını kaydedin. Gerekli FAI onayı verilmeden seri üretime başlamayın. "
        "Müşteri tarafından istenirse FAI kaydını PPAP dosyasına ekleyin."
    )
    document.add_heading("3. Tolerans dışı ölçüm", level=1)
    document.add_paragraph(
        "Tolerans dışı ölçüm görülürse tezgahı anında durdurun ve vardiya "
        "amirine bildirin. Son uygun kontrolden bu yana üretilen parçaları "
        "ayırın. Düzeltme yapıldıktan sonra ilk parça onayını tekrarlayın."
    )
    document.save(OUTPUT_DIR / "WI-304-TR.docx")


MARKDOWN = {
    "SOP-CAL-102-EN.md": """# SOP-CAL-102 — Metrology & Calibration Control

**Revision:** Rev 03 · **Reference:** ISO/IEC 17025  
**Status:** Synthetic training document · **Owner:** Quality / Metrology

## 1. Scope and instrument control

This procedure applies to equipment used to accept product. Register each
instrument with a unique ID, location, range, interval, and next due date.
Check the instrument's label and physical condition before measuring. Do not
use overdue equipment or devices with an unreadable status label.

## 2. Calibration intervals

| Equipment | Maximum interval |
| --- | --- |
| Digital calipers and micrometers | 6 months |
| Coordinate measuring machine (CMM) | 12 months |
| Torque wrenches | 3 months or 5,000 cycles, whichever comes first |
| Pin and thread gauges | 12 months |

Record cycle counts for torque wrenches at the point of use. Keep certificates
linked to the instrument ID and retain as-found and as-left readings.

## 3. Laboratory conditions

Maintain **20 ± 1 °C** and **45 ± 10% RH**. Allow parts and instruments to
stabilize before measurement. Suspend acceptance measurements when conditions
are outside limits, and document the excursion.

## 4. Out-of-Tolerance (OOT) response

Quarantine the instrument and notify Quality. Complete a retrospective impact
assessment within **48 hours** of detecting an OOT condition. Trace affected
measurements back to the last known in-tolerance check, identify potentially
affected lots, and document the disposition and any needed reinspection.
""",
    "WI-WLD-209-TR.md": """# WI-WLD-209 — TIG Kaynak Parametreleri ve Görsel Muayene

**Revizyon:** Rev 01 · **Referans:** ISO 5817 Kalite Seviyesi B  
**Durum:** Sentetik eğitim dokümanı · **Sorumlu:** Kaynak ve Kalite

## 1. Kapsam ve hazırlık

Bu talimat **2–4 mm** kalınlığındaki **AISI 304L** paslanmaz çelik
birleşimleri için örnek parametreleri verir. Üretimde onaylı kaynak prosedürünün
yerine geçmez. Birleşim yüzeylerini temizleyin ve paslanmaz çelik için ayrılmış
temiz fırçalar kullanın. Gaz hattını ve kaynak ekipmanını önceden kontrol edin.

## 2. Proses parametreleri

| Parametre | Ayar |
| --- | --- |
| Koruyucu gaz | %99.99 saf Argon |
| Gaz debisi | 10–14 L/dk |
| Kaynak akımı / kutuplama | 90–130 A DCEN |
| Tungsten elektrot | WL15 2.4 mm |

İş emrinde malzeme kalınlığını, kaynakçı kimliğini ve kullanılan ayarları
kaydedin. Belirtilen aralık dışına çıkılması gerekiyorsa işlemi durdurun
ve onaylı kaynak prosedürünü kontrol edin.

## 3. Kaynak sonrası muayene

Dikiş soğuyup temizlendikten sonra görsel muayene yapın ve **ISO 5817 Kalite
Seviyesi B** kriterlerini uygulayın. Kaynak sonrası sıvı penetrant muayenesini
**ISO 3452-1** uyarınca yapın. Çatlak ve ergime noksanlığına sıfır tolerans
uygulanır. Reddedilen dikişi işaretleyin ve onarım öncesi kaliteye bildirin.
""",
    "TDS-SIL750-TR.md": """# SIL-750-RD — Yüksek Sıcaklık Silikon Conta Malzemesi

**Tür:** Teknik Veri Föyü · **Durum:** Sentetik eğitim dokümanı

## 1. Ürün tanımı ve termal sınırlar

SIL-750-RD, sıcak hava ile çalışan endüstriyel kapaklarda ve statik flanşlarda
kullanılmak üzere tasarlanmış kırmızı silikon conta malzemesidir.

| Özellik | Tipik değer |
| --- | --- |
| Sürekli çalışma sıcaklığı | -60 °C ile +260 °C |
| Kısa süreli pik sıcaklık | +300 °C (maks. 2 saat) |

Pik değer normal çalışma sıcaklığı değildir. Basınç, temas ortamı ve
termal çevrim koşullarını nihai conta düzeneğinde doğrulayın.

## 2. Fiziksel özellikler

| Özellik | Tipik değer | Deney yöntemi / koşul |
| --- | --- | --- |
| Shore A sertlik | 55 ± 5 | ASTM D2240 |
| Kopma uzaması | %320 | ISO 37 |
| Sıkıştırma kalıcı deformasyonu | <= %25 | 200 °C / 22 saat |

## 3. Gıda teması ve kimyasal uyumluluk

Gıda teması referansı **FDA 21 CFR 177.2600**'dür. Bu sentetik föy bir
uygunluk belgesi değildir; gerçek uygulamada tedarikçi beyanı ve kullanım
koşulları doğrulanmalıdır. Mineral yağlar ve yakıtlarda şişme görülebilir;
bu ortamlarda malzemeyi uyumluluk testi olmadan kullanmayın.
""",
}


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    register_pdf_fonts()
    write_pdf("TDS-EPX420-EN.pdf", "EPX-420 High-Temp Structural Epoxy Adhesive", EPX)
    write_pdf(
        "TDS-PA66GF30-TR.pdf",
        "PA66-GF30 Cam Elyaf Takviyeli Poliamid",
        PA66,
        turkish=True,
    )
    write_pdf("TDS-AL6061T6-EN.pdf", "AL-6061-T6 Aluminum Alloy Plate", AL6061)
    write_iqc()
    write_fai()
    for filename, content in MARKDOWN.items():
        (OUTPUT_DIR / filename).write_text(content, encoding="utf-8", newline="\n")
    print(f"Generated 8 synthetic documents in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
