"""Example prompts for an empty archive."""

SAMPLES = {
    "tr": [
        dict(title="Kod inceleme", kind="code", tags="kod, örnek",
             description="Bir kod parçasındaki hataları ve riskleri bulur.",
             body="Aşağıdaki {{dil=Python}} kodunu {{odak=hatalar ve güvenlik}} açısından incele.\n"
                  "Her sorun için satırı, neden sorun olduğunu ve düzeltilmiş halini yaz. "
                  "Önemliden önemsize sırala. Emin olmadığını belirt.\n\n{{kod}}"),
        dict(title="Metni özetle", kind="writing", tags="özet, örnek",
             description="Uzun bir metni kısa ve doğru biçimde özetler.",
             body="Aşağıdaki metni {{uzunluk=5 madde}} olarak özetle. Yalnızca metinde geçen bilgiyi kullan, "
                  "sayıları ve adları aynen koru. Sonuna varsa yapılması gerekenleri ekle.\n\n{{metin}}"),
        dict(title="E-posta yaz", kind="writing", tags="e-posta, örnek",
             description="Kısa ve net bir e-posta taslağı hazırlar.",
             body="{{kime}} için {{ton=nazik ve net}} bir e-posta yaz.\nKonu: {{konu}}\nİstediğim sonuç: {{sonuç}}\n"
                  "En fazla {{sınır=120}} kelime olsun."),
        dict(title="Konuyu öğret", kind="chat", tags="öğrenme, örnek",
             description="Bir konuyu adım adım, sorularla anlatır.",
             body="Bana {{konu}} konusunu {{seviye=yeni başlayan}} seviyesinde öğret. Her seferinde tek bir fikir anlat, "
                  "bir örnek ver ve anladığımı ölçen bir soru sor. Cevabımı bekle, sonra devam et."),
        dict(title="Titiz asistan", kind="system", tags="sistem, örnek",
             description="Yapay zekânın genel davranışını belirleyen sistem promptu.",
             body="{{rol=Deneyimli bir danışman}} olarak davran. Önce sonucu, sonra gerekçesini söyle. "
                  "Bilmediğini tahmin etme, bilmediğini söyle. Gerekirse en fazla bir soru sor."),
        dict(title="Sinematik portre", kind="image", tags="portre, örnek",
             description="Portre görseli için başlangıç promptu.",
             body="cinematic portrait of {{subject}}, {{light=soft window light}}, 85mm lens, shallow depth of field, "
                  "natural skin texture, muted colors",
             negative="blurry, extra fingers, distorted face, text, watermark"),
    ],
    "en": [
        dict(title="Code review", kind="code", tags="code, example",
             description="Finds bugs and risks in a piece of code.",
             body="Review the {{language=Python}} code below for {{focus=bugs and security}}.\n"
                  "For each problem give the line, why it matters and a corrected version. "
                  "Put the most important first. Say when you are not sure.\n\n{{code}}"),
        dict(title="Summarize a text", kind="writing", tags="summary, example",
             description="Summarizes a long text briefly and accurately.",
             body="Summarize the text below as {{length=5 bullet points}}. Use only what the text says and keep numbers "
                  "and names exact. End with any actions that need to be taken.\n\n{{text}}"),
        dict(title="Write an email", kind="writing", tags="email, example",
             description="Drafts a short, clear email.",
             body="Write a {{tone=polite and clear}} email to {{recipient}}.\nSubject: {{subject}}\n"
                  "Outcome I want: {{outcome}}\nUse at most {{limit=120}} words."),
        dict(title="Teach me a topic", kind="chat", tags="learning, example",
             description="Explains a topic step by step with questions.",
             body="Teach me {{topic}} at a {{level=beginner}} level. Explain one idea at a time, give an example and ask a "
                  "question that checks my understanding. Wait for my answer before you go on."),
        dict(title="Careful assistant", kind="system", tags="system, example",
             description="A system prompt that sets the general behaviour of an AI.",
             body="Act as {{role=an experienced advisor}}. Give the conclusion first, then the reasons. "
                  "Do not guess; say what you do not know. Ask at most one question when you need to."),
        dict(title="Cinematic portrait", kind="image", tags="portrait, example",
             description="A starting point for portrait images.",
             body="cinematic portrait of {{subject}}, {{light=soft window light}}, 85mm lens, shallow depth of field, "
                  "natural skin texture, muted colors",
             negative="blurry, extra fingers, distorted face, text, watermark"),
    ],
}
