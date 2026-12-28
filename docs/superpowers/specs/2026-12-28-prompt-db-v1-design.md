# PROMPT DB: tasarım

**Amaç:** Her tür promptu saklamak ve yerel yapay zekâ araçlarının (Claude Code, Claude Desktop, Cursor) arşivi doğrudan okuyabilmesi. "Kopyala-yapıştır yapmadan arşivi kullanmak" gerekçesi bizim yorumumuz; kullanıcı tasarımı onayladı.

## Hedefler
- Üç bölmeli yeni arayüz (türler / liste / detay), koyu ve açık tema, Türkçe ve İngilizce.
- Tür, etiket, favori, açıklama; başlık + metin + etiket + açıklamada arama; sıralama.
- `{{değişken}}` doldurup kopyalama. Negatif prompt yalnızca görsel ve video türünde görünür.
- Silme onayı, sürüm geçmişi ve geri dönme, otomatik yedek.
- Mevcut `prompts_data.json` kayıpsız taşınır; özgün dosyaya dokunulmaz.
- Salt okunur yapay zekâ erişimi: arama, listeleme, okuma. Uygulama kapalıyken de çalışır.
- "Yapay zekâya bağla" ekranı hazır ayarı verir.

## Hedef dışı
- EXE üretmek, bulut/internet yayını, hesaplar, uygulama içinden yapay zekâ çağırmak.

## Kaçınılacaklar
- Veri kaybı. Yapay zekânın arşivi değiştirebilmesi.

## Yaklaşımlar
1. **Seçilen: mevcut Python/PyQt6 uygulaması + SQLite + yerel MCP sunucusu (stdio).** Veri bilgisayarda kalır, uygulama kapalıyken çalışır. Tarayıcıdaki sohbet araçları erişemez; onlar için kopyalama var.
2. İnternete açık servis: tarayıcı araçları da erişir, ama gizlilik ve barındırma yükü getirir.
3. Sadece dosya dışa aktarma: basit, ama yapay zekâ güncel veriyi arayamaz.

## Yapımcının kararları
- MCP protokolü standart kütüphaneyle yazılır; tek bağımlılık PyQt6 kalır.
- MCP sunucusu veritabanını SQLite salt okunur kipinde açar.
- Eski EXE ve build dosyalarına dokunulmaz.
