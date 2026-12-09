# TC-610 — Sıcaklık kaydedici, nemli kabin düzeneği

**Durum:** Sentetik benchmark dokümanı; üretim spesifikasyonu değildir.

## Kabul kontrolleri

Nemli kabindeki TC-610 ekranını referans sensörle karşılaştırın. İzin verilen
en büyük gösterge hatası **0,7 °C** değerindedir. Değeri okumadan önce kaydediciyi
düzenekte **25 dakika** bekletin.

## Dışa aktarma ve toparlanma

Kabin deneyi boyunca **40 saniyede bir** örnek alın. Referans sensörün gücü
kesilirse son geçerli kaydı işaretleyip deney dosyasını kapatın. Deney sonunda
bir **JSON dosyası** dışa aktarın.
