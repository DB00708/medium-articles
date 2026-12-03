"""Merge FLORES selection + hand-written Hinglish + 10 everyday questions into data/sentences.jsonl.
Run after select_sentences.py:  python3 -I build_dataset.py"""
import json
H = {}
exec(open("data/hinglish_flores.py", encoding="utf8").read(), H)
# 10 everyday questions (en/hi/hinglish) written by an AI (Claude), NOT from a corpus.
Q = [
("Hello, how are you doing today?", "नमस्ते, आज आप कैसे हैं?", "Namaste, aaj aap kaise hain?"),
("Why is my electricity bill so high this month?", "इस महीने मेरा बिजली का बिल इतना ज़्यादा क्यों आया है?", "Is mahine mera bijli ka bill itna zyaada kyun aaya hai?"),
("I want a refund for the shoes I ordered last week.", "मुझे पिछले हफ़्ते मँगवाए गए जूतों का रिफ़ंड चाहिए।", "Mujhe pichhle hafte mangwaye gaye jooton ka refund chahiye."),
("How do I reset my phone password?", "मैं अपने फ़ोन का पासवर्ड कैसे रीसेट करूँ?", "Main apne phone ka password kaise reset karun?"),
("What should I eat if I have a mild fever?", "हल्का बुखार होने पर मुझे क्या खाना चाहिए?", "Halka bukhaar hone par mujhe kya khana chahiye?"),
("Which is the cheapest way to travel from Delhi to Jaipur?", "दिल्ली से जयपुर जाने का सबसे सस्ता तरीका कौन सा है?", "Delhi se Jaipur jaane ka sabse sasta tareeka kaun sa hai?"),
("Can I change my flight to a later date without paying extra?", "क्या मैं बिना अतिरिक्त पैसे दिए अपनी फ़्लाइट की तारीख़ आगे बढ़ा सकता हूँ?", "Kya main bina atirikt paise diye apni flight ki taareekh aage badha sakta hoon?"),
("How many hours of sleep does an adult need every night?", "एक वयस्क को हर रात कितने घंटे की नींद चाहिए?", "Ek vayask ko har raat kitne ghante ki neend chahiye?"),
("What documents do I need to open a bank account?", "बैंक खाता खोलने के लिए मुझे कौन से दस्तावेज़ चाहिए?", "Bank khata kholne ke liye mujhe kaun se dastavez chahiye?"),
("How can I save money on my monthly grocery shopping?", "मैं अपनी मासिक किराने की खरीदारी में पैसे कैसे बचा सकता हूँ?", "Main apni maasik kirane ki khareedaari mein paise kaise bacha sakta hoon?"),
]
rows = []
for j, line in enumerate(open("data/flores_selected.jsonl", encoding="utf8")):
    r = json.loads(line)
    t = {}
    for k in ["en","hi","ta","te","bn","mr","ar","ja","es","de"]:
        t[k] = {"text": r[k], "ai_translated": False, "source": "FLORES-200 devtest (human translation)"}
    t["hinglish"] = {"text": H["H"][j], "ai_translated": True, "status": "NEEDS_DIVYANSH", "source": "AI romanisation of the FLORES Hindi line"}
    rows.append({"id": r["id"], "set": "flores", "domain": r["domain"], "flores_devtest_line": r["flores_devtest_line"], "texts": t})
for j, (en, hi, hg) in enumerate(Q, 1):
    rows.append({"id": f"Q{j:02d}", "set": "everyday", "domain": "everyday_question", "flores_devtest_line": None, "texts": {
        "en": {"text": en, "ai_translated": False, "source": "written by AI (source sentence)"},
        "hi": {"text": hi, "ai_translated": True, "status": "NEEDS_DIVYANSH", "source": "AI translation"},
        "hinglish": {"text": hg, "ai_translated": True, "status": "NEEDS_DIVYANSH", "source": "AI translation"}}})
with open("data/sentences.jsonl", "w", encoding="utf8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(rows))
