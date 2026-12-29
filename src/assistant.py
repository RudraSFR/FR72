from typing import Literal

Lang = Literal["english", "hindi", "hinglish"]


def normalize_lang(lang: str | None) -> Lang:
    l = (lang or "english").strip().lower()
    if l in ("hi", "hindi", "हिंदी"):
        return "hindi"
    if l in ("hinglish", "hi-en", "mix"):
        return "hinglish"
    return "english"


RESPONSES = {
    "ransomware": {
        "english": (
            "*adjusts SOC headset and checks the live feed*\n"
            "ATTACK DETECTED PROTOCOL: Ransomware is malware that rapidly encrypts or locks your files and demands payment for decryption.\n\n"
            "How FR72 helps:\n"
            "- Monitors folders in real time for create/modify/rename/delete bursts.\n"
            "- Uses a sliding window (`WINDOW_SECONDS`, `EVENT_THRESHOLD`) to catch suspicious activity early.\n"
            "- Keeps SHA-256 verified backups so you can restore clean files without paying anyone."
        ),
        "hindi": (
            "*लॉग्स चेक करते हुए और अलर्ट पैनल देखते हुए*\n"
            "रैंसमवेयर एक ऐसा मैलवेयर है जो आपकी फ़ाइलों को तेज़ी से एन्क्रिप्ट या लॉक कर देता है और फिर उन्हें खोलने के लिए पैसे माँगता है।\n\n"
            "FR72 आपकी मदद कैसे करता है:\n"
            "- मॉनिटर किए गए फ़ोल्डरों में फ़ाइल बदलने/हटाने/नाम बदलने के अचानक तेज़ पैटर्न को रियल-टाइम में पकड़ता है।\n"
            "- स्लाइडिंग विंडो (`WINDOW_SECONDS`, `EVENT_THRESHOLD`) से संदिग्ध बस्ट का पता लगाता है।\n"
            "- SHA-256 वेरिफ़ाइड बैकअप रखता है ताकि आप बिना पैसे दिए साफ़ फ़ाइलें रीस्टोर कर सकें।"
        ),
        "hinglish": (
            "*logs check karte hue aur radar scan on karte hue*\n"
            "Ransomware ek malware hai jo tumhari files ko super-fast encrypt ya lock kar deta hai aur unlock karne ke liye paisa maangta hai.\n\n"
            "FR72 kaise bachata hai:\n"
            "- Monitored folders mein file create/modify/rename/delete ke sudden bursts ko real-time mein pakadta hai.\n"
            "- Sliding window (`WINDOW_SECONDS`, `EVENT_THRESHOLD`) se early warning deta hai.\n"
            "- SHA-256 verified backups rakhta hai taaki tum clean files restore kar sako—bina kisi ko paisa diye."
        ),
    },
    "backup": {
        "english": (
            "*opens the SHA-256 Vault*\n"
            "Your backup vault stores timestamped snapshots along with their SHA-256 hashes.\n"
            "When you restore a file, FR72 recalculates its hash and marks it `Verified` (exact match) or `Mismatch` (altered/corrupted)."
        ),
        "hindi": (
            "*SHA-256 वॉल्ट खोलते हुए*\n"
            "आपका बैकअप वॉल्ट टाइमस्टैम्प वाले स्नैपशॉट और उनके SHA-256 हैश सेव रखता है।\n"
            "फ़ाइल रीस्टोर करते समय FR72 दोबारा हैश मिलाकर दिखाता है कि फ़ाइल `Verified` (बिल्कुल सही) है या `Mismatch` (बदली हुई)।"
        ),
        "hinglish": (
            "*SHA-256 Vault open karte hue*\n"
            "Backup Vault mein timestamped snapshots aur unke SHA-256 hashes save rehte hain.\n"
            "Restore karte time FR72 dobara hash match karke batata hai ki file `Verified` (100% safe) hai ya `Mismatch` (kuch change hua hai)."
        ),
    },
    "alert": {
        "english": (
            "*glances at the alert queue*\n"
            "Alerts are grouped into `INFO`, `WARNING`, and `CRITICAL`.\n"
            "If you see a `CRITICAL` alert: 1) Check the affected folder, 2) Stop the suspicious process if unknown, and 3) Restore from the latest `Verified` snapshot in the Vault."
        ),
        "hindi": (
            "*अलर्ट क्यू देखते हुए*\n"
            "अलर्ट्स को `INFO`, `WARNING`, और `CRITICAL` स्तरों में बाँटा गया है।\n"
            "अगर `CRITICAL` अलर्ट दिखे: 1) प्रभावित फ़ोल्डर देखें, 2) अनजान प्रोसेस को रोकें, और 3) वॉल्ट से ताज़ा `Verified` स्नैपशॉट रीस्टोर करें।"
        ),
        "hinglish": (
            "*alert queue scan karte hue*\n"
            "Alerts 3 levels mein aate hain: `INFO`, `WARNING`, aur `CRITICAL`.\n"
            "Agar `CRITICAL` aaye: 1) Affected folder check karo, 2) Unknown process ko band karo, aur 3) Vault se latest `Verified` snapshot restore kar lo."
        ),
    },
    "greeting": {
        "english": (
            "*waves from the command center*\n"
            "Hey! I am the FR72 Assistant. Ask me about ransomware, alerts, SHA-256 backups, auto-start, or just chat casually!"
        ),
        "hindi": (
            "*कमांड सेंटर से हाथ हिलाते हुए*\n"
            "नमस्ते! मैं FR72 असिस्टेंट हूँ। मुझसे रैंसमवेयर, अलर्ट्स, SHA-256 बैकअप, ऑटो-स्टार्ट या कुछ भी कैज़ुअल पूछ सकते हैं!"
        ),
        "hinglish": (
            "*command center se wave karte hue*\n"
            "Hey! Main FR72 Assistant hoon. Ransomware, alerts, SHA-256 backup, auto-start—ya kuch bhi casual pooch sakte ho!"
        ),
    },
    "fallback": {
        "english": (
            "*thinks for a second and checks notes*\n"
            "I got your question! Right now I am best at FR72 monitoring, alerts, SHA-256 backups, ransomware basics, and incident response steps. Try asking about one of those, or switch my language anytime!"
        ),
        "hindi": (
            "*एक पल सोचकर नोट्स देखते हुए*\n"
            "आपका सवाल मिल गया! मैं अभी FR72 मॉनिटरिंग, अलर्ट्स, SHA-256 बैकअप, रैंसमवेयर और रिकवरी स्टेप्स के लिए सबसे अच्छा काम करता हूँ। इनमें से कोई सवाल पूछकर देखिए!"
        ),
        "hinglish": (
            "*thoda sochte hue notes check kar raha hoon*\n"
            "Sawaal samajh aa gaya! Main sabse best FR72 monitoring, alerts, SHA-256 backup, ransomware basics aur recovery steps mein help kar sakta hoon. Koi bhi try karke dekho!"
        ),
    },
}


def reply_to_user(query: str, lang: str = "english") -> str:
    chosen = normalize_lang(lang)
    q = (query or "").strip().lower()

    if any(w in q for w in ("hi", "hello", "hey", "namaste", "hlo", "kaise ho")):
        return RESPONSES["greeting"][chosen]
    if any(w in q for w in ("ransom", "encrypt", "malware", "virus", "attack", "kya hai")):
        return RESPONSES["ransomware"][chosen]
    if any(w in q for w in ("backup", "restore", "vault", "sha", "hash", "snapshot", "recover")):
        return RESPONSES["backup"][chosen]
    if any(w in q for w in ("alert", "warning", "critical", "burst", "threshold", "window")):
        return RESPONSES["alert"][chosen]
    return RESPONSES["fallback"][chosen]

def generate_assistant_reply(message: str, monitoring_active: bool = True, lang: str = "english") -> str:
    """Backward-compatible wrapper for existing test suites and callers."""
    status_note = "" if monitoring_active else "\n[Note: Monitoring is currently paused.]"
    return f"{reply_to_user(message, lang)}{status_note}"
