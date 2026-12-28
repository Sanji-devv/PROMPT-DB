# PROMPT DB

Yerel olarak çalışan, her tür yapay zekâ promptunu saklayan ve yerel yapay zekâ araçlarının (Claude Code, Claude Desktop, Cursor) **salt okunur** şekilde doğrudan arayabildiği açık kaynak masaüstü uygulaması.

## Özellikler

- **Her tür prompt:** Görsel, video, müzik/ses, sohbet, sistem, kod, yazı ve diğer.
- **Üç bölmeli modern arayüz:** Türler ve etiketler / arama ve sıralama / detay ve kopyalama.
- **Açık ve koyu tema, Türkçe ve İngilizce:** Ayarlar anında uygulanır ve kaydedilir.
- **Türkçe duyarsız arama:** Başlık, metin, açıklama ve etiketlerde `İ/ı/I` ve aksan duyarsız arama.
- **`{{değişken}}` şablonları:** Değişkenler renkle vurgulanır, kopyalamadan önce doldurulabilir. `{{dil=Türkçe}}` yazımı varsayılan değer verir.
- **Çoklu etiket:** Seçilen etiketlerin hepsini taşıyan promptlar listelenir.
- **Toplu işlem:** Ctrl veya Shift ile seçilen promptları birlikte etiketleme, tür değiştirme, dışa aktarma ve silme.
- **Sürüm karşılaştırma:** Eski sürümle şimdiki arasındaki farklar kelime kelime gösterilir.
- **Sürükle-bırak ve önizleme:** Pencereye `.json`/`.db`, düzenleyiciye kapak görseli bırakılabilir; içe aktarmadan önce ne ekleneceği gösterilir.
- **Güvenli negatif prompt:** Yalnızca görsel ve video türünde görünür; tür değişse bile metin silinmez.
- **Veri güvenliği:** Silme onayı, sürüm geçmişi ve geri yükleme, otomatik günlük yedekler.
- **Kayıpsız geçiş:** Eski `prompts_data.json` yalnızca okunur ve ilk açılışta tek seferlik SQLite'a taşınır.
- **Salt okunur yapay zekâ erişimi (MCP):** Uygulama kapalıyken bile yerel AI araçları arşivi arayabilir ve okuyabilir; hiçbir kaydı silemez veya değiştiremez.

## Kurulum ve Çalıştırma

Tek harici bağımlılık `PyQt6`'dır:

```powershell
python -m pip install -r requirements.txt
python main.py
```

## Yapay Zekâya Bağlama (MCP)

Uygulama içinde **Yapay zekâya bağla** (EN: *Connect an AI*) butonuna tıklayarak:
- **Claude Code** için hazır terminal komutunu,
- **Claude Desktop** ve **Cursor** için hazır JSON ayarını

kopyalayabilirsiniz. Bağlantı `prompt_db_mcp.py` üzerinden salt okunur (`mode=ro`) çalışır ve üç araç sunar:
- `search_prompts`
- `get_prompt`
- `list_categories`

### Diğer MCP uyumlu agent'lar

PROMPT DB, Claude dışındaki MCP uyumlu istemcilerle de kullanılabilir. İstemcinin MCP ayar dosyasındaki `mcpServers` nesnesine **Yapay zekâya bağla → Diğer MCP istemcileri** sekmesindeki `prompt-db` girdisini ekleyin. İstemci `PROMPTDB_HOME` kullanıyorsa, aynı değişkeni sunucu tanımının `env` alanına ekleyin. Sunucu stdio üzerinden çalışır; bağlantı için ağ portu açılmaz.

Agent yönergesi: Kullanıcı kayıtlı promptlarından söz ettiğinde önce `search_prompts` aracını çağır, uygun sonucu `get_prompt` ile tam al. Birden fazla aynı başlıklı kayıt varsa kimlik (`id`) ile iste. `missing_variables` boş değilse değerleri kullanıcıdan al veya konuşmadan çıkar. `defaults_used` varsayılan değerle doldurulan boşlukları gösterir. Arşiv salt okunurdur; MCP araçları kayıt oluşturamaz, değiştiremez ya da silemez.

## Veri Konumu

Kullanıcı verileri depo dışında, `%APPDATA%\PromptDB` klasöründe tutulur (`prompts.db`, `backups\`, `settings.json`). `PROMPTDB_HOME` ortam değişkeniyle farklı bir klasör seçilebilir.
