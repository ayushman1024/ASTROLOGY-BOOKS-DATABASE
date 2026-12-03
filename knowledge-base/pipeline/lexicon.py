"""Multilingual Jyotish terminology lexicon.

This is a *vocabulary*, not a source of astrological rules: it maps the many
ways one concept is written (Devanagari Sanskrit/Hindi/Marathi, IAST, common
English spellings, abbreviations) onto one entity id. It drives
  * tagging of extracted passages (which graha / rashi / yoga a passage is about)
  * query expansion in the in-app multilingual search.

Indices follow the existing MyFuture tables so records can be joined to the
calculation engine directly:
  graha 0..8 = Sun Moon Mars Mercury Jupiter Venus Saturn Rahu Ketu
  rashi 0..11 = Aries .. Pisces
  nakshatra 0..26 = Ashwini .. Revati   (Abhijit is a separate entity, not index 27)
"""
from __future__ import annotations

E = []  # list of entity dicts


def ent(id, type, en, deva, iast, aliases=(), hi=None, mr=None, index=None, **extra):
    d = {"id": id, "type": type, "en": en, "sa": deva, "iast": iast,
         "hi": hi or deva, "mr": mr or deva, "aliases": list(aliases)}
    if index is not None:
        d["index"] = index
    d.update(extra)
    E.append(d)
    return d


# ------------------------------------------------------------------ grahas
G = [
    ("sun", "Sun", "सूर्य", "Sūrya", ["Surya", "Soorya", "Ravi", "Rav", "Aditya", "Bhanu", "Arka", "Dinakara", "Su", "रवि", "भानु", "आदित्य", "अर्क", "दिनकर", "सूरज"], "सूर्य", "रवि"),
    ("moon", "Moon", "चन्द्र", "Candra", ["Chandra", "Chandrama", "Soma", "Indu", "Shashi", "Sasi", "Mo", "चंद्र", "चंद्रमा", "चन्द्रमा", "सोम", "इन्दु", "शशि"], "चंद्रमा", "चंद्र"),
    ("mars", "Mars", "मङ्गल", "Maṅgala", ["Mangal", "Mangala", "Kuja", "Bhauma", "Angaraka", "Angarak", "Ma", "मंगल", "मंगळ", "कुज", "भौम", "अंगारक"], "मंगल", "मंगळ"),
    ("mercury", "Mercury", "बुध", "Budha", ["Budh", "Saumya", "Me", "सौम्य"], None, None),
    ("jupiter", "Jupiter", "बृहस्पति", "Bṛhaspati", ["Guru", "Brihaspati", "Brahaspati", "Jeeva", "Jiva", "Deva Guru", "Ju", "गुरु", "गुरू", "जीव", "देवगुरु"], "बृहस्पति", "गुरु"),
    ("venus", "Venus", "शुक्र", "Śukra", ["Shukra", "Sukra", "Bhrigu", "Daityaguru", "Ve", "भृगु", "शुक्राचार्य"], None, None),
    ("saturn", "Saturn", "शनि", "Śani", ["Shani", "Sani", "Shanaishchara", "Manda", "Sauri", "Sa", "शनैश्चर", "मन्द", "सौरि", "शनी"], "शनि", "शनी"),
    ("rahu", "Rahu", "राहु", "Rāhu", ["Rahu", "North Node", "Dragon's Head", "Ascending Node", "Ra", "स्वर्भानु"], None, None),
    ("ketu", "Ketu", "केतु", "Ketu", ["South Node", "Dragon's Tail", "Descending Node", "Ke", "शिखी"], None, None),
]
for i, (id, en, deva, iast, al, hi, mr) in enumerate(G):
    ent(f"graha:{id}", "graha", en, deva, iast, al, hi=hi, mr=mr, index=i)

# ------------------------------------------------------------------ rashis
R = [
    ("Aries", "मेष", "Meṣa", ["Mesha", "Mesh", "Ram"]),
    ("Taurus", "वृषभ", "Vṛṣabha", ["Vrishabha", "Vrishabh", "Vrisha", "Vrish", "Vrushabh", "Bull", "वृष"]),
    ("Gemini", "मिथुन", "Mithuna", ["Mithun", "Twins"]),
    ("Cancer", "कर्क", "Karka", ["Karkata", "Karkataka", "Kark", "Crab", "कर्कट"]),
    ("Leo", "सिंह", "Siṃha", ["Simha", "Simh", "Singh", "Lion"]),
    ("Virgo", "कन्या", "Kanyā", ["Kanya", "Virgin"]),
    ("Libra", "तुला", "Tulā", ["Tula", "Thula", "Balance"]),
    ("Scorpio", "वृश्चिक", "Vṛścika", ["Vrischika", "Vrishchika", "Vrishchik", "Vruschik", "Scorpion"]),
    ("Sagittarius", "धनु", "Dhanu", ["Dhanus", "Dhanush", "Dhanur", "Archer", "धनुष"]),
    ("Capricorn", "मकर", "Makara", ["Makar", "Crocodile"]),
    ("Aquarius", "कुम्भ", "Kumbha", ["Kumbh", "Water-bearer", "कुंभ"]),
    ("Pisces", "मीन", "Mīna", ["Meena", "Meen", "Mina", "Fish"]),
]
for i, (en, deva, iast, al) in enumerate(R):
    ent(f"rashi:{en.lower()}", "rashi", en, deva, iast, al, index=i)

# --------------------------------------------------------------- nakshatras
N = [
    ("Ashwini", "अश्विनी", "Aśvinī", ["Aswini", "Asvini", "Ashvini", "Ashwini"]),
    ("Bharani", "भरणी", "Bharaṇī", ["Bharni"]),
    ("Krittika", "कृत्तिका", "Kṛttikā", ["Kritika", "Karthika", "Kartika", "Krithika"]),
    ("Rohini", "रोहिणी", "Rohiṇī", ["Rohani"]),
    ("Mrigashira", "मृगशिरा", "Mṛgaśirā", ["Mrigasira", "Mrigashirsha", "Mrigasirsha", "Mrugashira", "मृगशीर्ष"]),
    ("Ardra", "आर्द्रा", "Ārdrā", ["Arudra", "Aridra", "Thiruvathira"]),
    ("Punarvasu", "पुनर्वसु", "Punarvasu", ["Punarvas"]),
    ("Pushya", "पुष्य", "Puṣya", ["Pushyami", "Pooya", "Tishya", "Pusya"]),
    ("Ashlesha", "आश्लेषा", "Āśleṣā", ["Aslesha", "Ashlesa", "Ayilyam", "अश्लेषा"]),
    ("Magha", "मघा", "Maghā", ["Makha"]),
    ("Purva Phalguni", "पूर्वा फाल्गुनी", "Pūrvā Phalgunī", ["Purvaphalguni", "Pubba", "Poorva Phalguni", "P.Phalguni", "पूर्वाफाल्गुनी"]),
    ("Uttara Phalguni", "उत्तरा फाल्गुनी", "Uttarā Phalgunī", ["Uttaraphalguni", "Uttara", "U.Phalguni", "उत्तराफाल्गुनी"]),
    ("Hasta", "हस्त", "Hasta", ["Hast", "Hastha"]),
    ("Chitra", "चित्रा", "Citrā", ["Chithra", "Chitta"]),
    ("Swati", "स्वाती", "Svātī", ["Svati", "Swathi", "स्वाति"]),
    ("Vishakha", "विशाखा", "Viśākhā", ["Visakha", "Vishaka"]),
    ("Anuradha", "अनुराधा", "Anurādhā", ["Anusham", "Anuradh"]),
    ("Jyeshtha", "ज्येष्ठा", "Jyeṣṭhā", ["Jyeshta", "Jyestha", "Kettai"]),
    ("Mula", "मूल", "Mūla", ["Moola", "Mool", "Moolam"]),
    ("Purva Ashadha", "पूर्वाषाढ़ा", "Pūrvāṣāḍhā", ["Purvashada", "Purvashadha", "Pooradam", "P.Ashadha", "पूर्वाषाढा"]),
    ("Uttara Ashadha", "उत्तराषाढ़ा", "Uttarāṣāḍhā", ["Uttarashada", "Uttarashadha", "U.Ashadha", "उत्तराषाढा"]),
    ("Shravana", "श्रवण", "Śravaṇa", ["Sravana", "Shravan", "Thiruvonam"]),
    ("Dhanishta", "धनिष्ठा", "Dhaniṣṭhā", ["Dhanishtha", "Shravishtha", "Sravishtha", "Avittam"]),
    ("Shatabhisha", "शतभिषा", "Śatabhiṣā", ["Satabhisha", "Shatabhishak", "Shatataraka", "Sadayam", "शततारका"]),
    ("Purva Bhadrapada", "पूर्वा भाद्रपदा", "Pūrvā Bhādrapadā", ["Purvabhadra", "Purva Bhadra", "Poorattathi", "P.Bhadrapada", "पूर्वाभाद्रपदा"]),
    ("Uttara Bhadrapada", "उत्तरा भाद्रपदा", "Uttarā Bhādrapadā", ["Uttarabhadra", "Uttara Bhadra", "Uthrattathi", "U.Bhadrapada", "उत्तराभाद्रपदा"]),
    ("Revati", "रेवती", "Revatī", ["Revathi"]),
]
for i, (en, deva, iast, al) in enumerate(N):
    ent(f"nakshatra:{i + 1:02d}", "nakshatra", en, deva, iast, al, index=i)
# Abhijit is NOT part of the 27-fold sequence. Kept as its own entity so that
# texts that discuss it (muhurta, the 28-nakshatra scheme) are tagged without
# shifting the standard indices.
ent("nakshatra:abhijit", "nakshatra-extra", "Abhijit", "अभिजित्", "Abhijit", ["Abhijeet", "Abhijita", "अभिजित", "अभिजीत"], scheme="28-nakshatra / muhurta only")

# ------------------------------------------------------------------ bhavas
B = [
    ("1st house", "तनु भाव", "Tanu Bhāva", ["Lagna", "Ascendant", "Tanu", "first house", "1st bhava", "लग्न", "प्रथम भाव", "तनुभाव", "पहला भाव"]),
    ("2nd house", "धन भाव", "Dhana Bhāva", ["Dhana bhava", "second house", "2nd bhava", "द्वितीय भाव", "धनभाव", "कुटुम्ब भाव"]),
    ("3rd house", "सहज भाव", "Sahaja Bhāva", ["Sahaja", "Parakrama", "Bhratru", "third house", "3rd bhava", "तृतीय भाव", "पराक्रम भाव"]),
    ("4th house", "सुख भाव", "Sukha Bhāva", ["Sukha", "Bandhu", "Matru bhava", "fourth house", "4th bhava", "चतुर्थ भाव", "बन्धु भाव"]),
    ("5th house", "पुत्र भाव", "Putra Bhāva", ["Putra", "Suta", "Vidya bhava", "fifth house", "5th bhava", "पञ्चम भाव", "पंचम भाव", "सुत भाव"]),
    ("6th house", "रिपु भाव", "Ripu Bhāva", ["Ripu", "Shatru", "Ari", "Roga bhava", "sixth house", "6th bhava", "षष्ठ भाव", "शत्रु भाव"]),
    ("7th house", "कलत्र भाव", "Kalatra Bhāva", ["Kalatra", "Jaya", "Yuvati", "seventh house", "7th bhava", "सप्तम भाव", "जाया भाव"]),
    ("8th house", "आयु भाव", "Āyu Bhāva", ["Ayur bhava", "Randhra", "Mrityu bhava", "eighth house", "8th bhava", "अष्टम भाव", "रन्ध्र भाव", "मृत्यु भाव"]),
    ("9th house", "धर्म भाव", "Dharma Bhāva", ["Dharma", "Bhagya", "Pitru bhava", "ninth house", "9th bhava", "नवम भाव", "भाग्य भाव"]),
    ("10th house", "कर्म भाव", "Karma Bhāva", ["Karma", "Rajya", "Dashama", "tenth house", "10th bhava", "दशम भाव", "राज्य भाव"]),
    ("11th house", "लाभ भाव", "Lābha Bhāva", ["Labha", "Aya", "eleventh house", "11th bhava", "एकादश भाव", "आय भाव"]),
    ("12th house", "व्यय भाव", "Vyaya Bhāva", ["Vyaya", "Moksha bhava", "twelfth house", "12th bhava", "द्वादश भाव", "मोक्ष भाव"]),
]
for i, (en, deva, iast, al) in enumerate(B):
    ent(f"bhava:{i + 1:02d}", "bhava", en, deva, iast, al, index=i)

# ------------------------------------------------------------------- yogas
Y = [
    ("gajakesari", "Gajakesari Yoga", "गजकेसरी योग", "Gajakesarī Yoga", ["Gaja Kesari", "Gaja-Kesari", "Gajakesri", "Gaj Kesari", "गजकेशरी"]),
    ("ruchaka", "Ruchaka Yoga", "रुचक योग", "Rucaka Yoga", ["Ruchak", "Rucaka"]),
    ("bhadra", "Bhadra Yoga", "भद्र योग", "Bhadra Yoga", ["Bhadra"]),
    ("hamsa", "Hamsa Yoga", "हंस योग", "Haṃsa Yoga", ["Hansa", "Hamsa", "Hans"]),
    ("malavya", "Malavya Yoga", "मालव्य योग", "Mālavya Yoga", ["Malavya", "Malavia"]),
    ("shasha", "Shasha Yoga", "शश योग", "Śaśa Yoga", ["Sasa", "Shasa", "Sasha"]),
    ("pancha-mahapurusha", "Pancha Mahapurusha Yoga", "पञ्च महापुरुष योग", "Pañca Mahāpuruṣa Yoga", ["Panch Mahapurush", "Mahapurusha", "पंच महापुरुष", "पंचमहापुरुष"]),
    ("budhaditya", "Budhaditya Yoga", "बुधादित्य योग", "Budhāditya Yoga", ["Budha-Aditya", "Budh Aditya", "Nipuna"]),
    ("chandra-mangala", "Chandra-Mangala Yoga", "चन्द्र मङ्गल योग", "Candra-Maṅgala Yoga", ["Chandra Mangal", "Chandramangala", "Chandra-Kuja", "चंद्र मंगल योग", "चंद्रमंगल"]),
    ("kemadruma", "Kemadruma Yoga", "केमद्रुम योग", "Kemadruma Yoga", ["Kemdrum", "Kemadrum", "Kemadruma", "केमद्रुम"]),
    ("sunapha", "Sunapha Yoga", "सुनफा योग", "Sunaphā Yoga", ["Sunafa", "Sunapha"]),
    ("anapha", "Anapha Yoga", "अनफा योग", "Anaphā Yoga", ["Anafa", "Anapha"]),
    ("durudhara", "Durudhara Yoga", "दुरुधरा योग", "Durudharā Yoga", ["Dhurdhura", "Durdhara", "Dhurudhura"]),
    ("vesi", "Vesi Yoga", "वेशि योग", "Veśi Yoga", ["Veshi", "Vasi"]),
    ("vosi", "Vosi Yoga", "वोशि योग", "Vośi Yoga", ["Voshi", "Vasi yoga"]),
    ("ubhayachari", "Ubhayachari Yoga", "उभयचरी योग", "Ubhayacarī Yoga", ["Ubhayachari"]),
    ("adhi", "Adhi Yoga", "अधि योग", "Adhi Yoga", ["Adhiyoga", "Chandradhi", "Lagnadhi"]),
    ("amala", "Amala Yoga", "अमल योग", "Amala Yoga", ["Amal"]),
    ("parvata", "Parvata Yoga", "पर्वत योग", "Parvata Yoga", ["Parvat"]),
    ("kahala", "Kahala Yoga", "काहल योग", "Kāhala Yoga", ["Kahal"]),
    ("lakshmi", "Lakshmi Yoga", "लक्ष्मी योग", "Lakṣmī Yoga", ["Laxmi", "Lakshmi"]),
    ("saraswati", "Saraswati Yoga", "सरस्वती योग", "Sarasvatī Yoga", ["Sarasvati"]),
    ("vasumati", "Vasumati Yoga", "वसुमती योग", "Vasumatī Yoga", ["Vasumathi"]),
    ("neechabhanga", "Neechabhanga Raja Yoga", "नीचभङ्ग राजयोग", "Nīcabhaṅga Rājayoga", ["Neecha Bhanga", "Nichabhanga", "Neechbhang", "Neecha-bhanga", "नीचभंग", "नीचभंग राजयोग"]),
    ("vipareeta-raja", "Vipareeta Raja Yoga", "विपरीत राजयोग", "Viparīta Rājayoga", ["Viparita Raja", "Vipreet Raj", "Vipareet", "विपरीत राज योग"]),
    ("harsha", "Harsha Yoga", "हर्ष योग", "Harṣa Yoga", ["Harsh"]),
    ("sarala", "Sarala Yoga", "सरल योग", "Sarala Yoga", ["Saral"]),
    ("vimala", "Vimala Yoga", "विमल योग", "Vimala Yoga", ["Vimal"]),
    ("dharma-karmadhipati", "Dharma-Karmadhipati Yoga", "धर्म कर्माधिपति योग", "Dharma-Karmādhipati Yoga", ["Dharmakarmadhipati", "Dharma Karma Adhipati", "धर्मकर्माधिपति"]),
    ("parivartana", "Parivartana Yoga", "परिवर्तन योग", "Parivartana Yoga", ["Parivartan", "Exchange yoga", "Mutual exchange", "Maha Parivartana", "Dainya", "Khala"]),
    ("raja", "Raja Yoga", "राजयोग", "Rājayoga", ["Raj Yoga", "Rajayoga", "Raja-yoga", "राज योग"]),
    ("dhana", "Dhana Yoga", "धन योग", "Dhana Yoga", ["Dhan Yoga", "Dhanayoga", "Wealth yoga", "धनयोग"]),
    ("daridra", "Daridra Yoga", "दरिद्र योग", "Daridra Yoga", ["Daridrya", "Poverty yoga", "दारिद्र्य योग"]),
    ("arishta", "Arishta Yoga", "अरिष्ट योग", "Ariṣṭa Yoga", ["Arishta", "Balarishta", "बालारिष्ट"]),
    ("shakata", "Shakata Yoga", "शकट योग", "Śakaṭa Yoga", ["Sakata", "Shakat"]),
    ("chamara", "Chamara Yoga", "चामर योग", "Cāmara Yoga", ["Chamar"]),
    ("shankha", "Shankha Yoga", "शङ्ख योग", "Śaṅkha Yoga", ["Sankha", "Shankh", "शंख योग"]),
    ("bheri", "Bheri Yoga", "भेरी योग", "Bherī Yoga", ["Bheri"]),
    ("mridanga", "Mridanga Yoga", "मृदङ्ग योग", "Mṛdaṅga Yoga", ["Mridang", "मृदंग"]),
    ("shrinatha", "Shrinatha Yoga", "श्रीनाथ योग", "Śrīnātha Yoga", ["Srinatha", "Sreenatha"]),
    ("kalasarpa", "Kala Sarpa Yoga", "कालसर्प योग", "Kālasarpa Yoga", ["Kalsarp", "Kaal Sarp", "Kalasarpa Dosha", "कालसर्प दोष"]),
    ("guru-chandala", "Guru-Chandala Yoga", "गुरु चाण्डाल योग", "Guru-Cāṇḍāla Yoga", ["Guru Chandal", "गुरु चांडाल"]),
    ("grahana", "Grahana Yoga", "ग्रहण योग", "Grahaṇa Yoga", ["Grahan"]),
    ("papakartari", "Papakartari Yoga", "पापकर्तरी योग", "Pāpakartarī Yoga", ["Papa Kartari", "Paap Kartari"]),
    ("shubhakartari", "Shubhakartari Yoga", "शुभकर्तरी योग", "Śubhakartarī Yoga", ["Shubha Kartari", "Subhakartari"]),
    ("mahabhagya", "Mahabhagya Yoga", "महाभाग्य योग", "Mahābhāgya Yoga", ["Maha Bhagya"]),
    ("pushkala", "Pushkala Yoga", "पुष्कल योग", "Puṣkala Yoga", ["Pushkal"]),
    ("gauri", "Gauri Yoga", "गौरी योग", "Gaurī Yoga", []),
    ("kusuma", "Kusuma Yoga", "कुसुम योग", "Kusuma Yoga", ["Kusum"]),
    ("matsya", "Matsya Yoga", "मत्स्य योग", "Matsya Yoga", []),
    ("kurma", "Kurma Yoga", "कूर्म योग", "Kūrma Yoga", ["Koorma"]),
    ("khadga", "Khadga Yoga", "खड्ग योग", "Khaḍga Yoga", []),
    ("kalanidhi", "Kalanidhi Yoga", "कलानिधि योग", "Kalānidhi Yoga", []),
    ("chatussagara", "Chatussagara Yoga", "चतुःसागर योग", "Catuḥsāgara Yoga", ["Chatusagara", "Chatur Sagara"]),
    ("sreekantha", "Shrikantha Yoga", "श्रीकण्ठ योग", "Śrīkaṇṭha Yoga", ["Srikantha"]),
    ("nabhasa", "Nabhasa Yoga", "नाभस योग", "Nābhasa Yoga", ["Nabhas", "Nabhasa yogas"]),
    ("rajju", "Rajju Yoga", "रज्जु योग", "Rajju Yoga", []),
    ("musala", "Musala Yoga", "मुसल योग", "Musala Yoga", ["Musal"]),
    ("nala", "Nala Yoga", "नल योग", "Nala Yoga", []),
    ("mala", "Mala Yoga", "माला योग", "Mālā Yoga", ["Srik"]),
    ("sarpa", "Sarpa Yoga", "सर्प योग", "Sarpa Yoga", []),
    ("gada", "Gada Yoga", "गदा योग", "Gadā Yoga", []),
    ("vihaga", "Vihaga Yoga", "विहग योग", "Vihaga Yoga", []),
    ("shringataka", "Shringataka Yoga", "शृङ्गाटक योग", "Śṛṅgāṭaka Yoga", ["Sringataka"]),
    ("hala", "Hala Yoga", "हल योग", "Hala Yoga", []),
    ("vajra", "Vajra Yoga", "वज्र योग", "Vajra Yoga", []),
    ("yava", "Yava Yoga", "यव योग", "Yava Yoga", []),
    ("kamala", "Kamala Yoga", "कमल योग", "Kamala Yoga", ["Padma yoga"]),
    ("vapi", "Vapi Yoga", "वापी योग", "Vāpī Yoga", []),
    ("yupa", "Yupa Yoga", "यूप योग", "Yūpa Yoga", []),
    ("shara", "Shara Yoga", "शर योग", "Śara Yoga", ["Ishu"]),
    ("shakti", "Shakti Yoga", "शक्ति योग", "Śakti Yoga", []),
    ("danda", "Danda Yoga", "दण्ड योग", "Daṇḍa Yoga", []),
    ("nauka", "Nauka Yoga", "नौका योग", "Naukā Yoga", []),
    ("kuta", "Kuta Yoga", "कूट योग", "Kūṭa Yoga", []),
    ("chhatra", "Chhatra Yoga", "छत्र योग", "Chatra Yoga", ["Chatra"]),
    ("chapa", "Chapa Yoga", "चाप योग", "Cāpa Yoga", ["Dhanus yoga"]),
    ("ardhachandra", "Ardhachandra Yoga", "अर्धचन्द्र योग", "Ardhacandra Yoga", ["Ardha Chandra"]),
    ("chakra", "Chakra Yoga", "चक्र योग", "Cakra Yoga", []),
    ("samudra", "Samudra Yoga", "समुद्र योग", "Samudra Yoga", []),
    ("veena", "Veena Yoga", "वीणा योग", "Vīṇā Yoga", ["Vallaki"]),
    ("damini", "Damini Yoga", "दामिनी योग", "Dāminī Yoga", ["Dama"]),
    ("pasha", "Pasha Yoga", "पाश योग", "Pāśa Yoga", ["Pasa"]),
    ("kedara", "Kedara Yoga", "केदार योग", "Kedāra Yoga", []),
    ("shoola", "Shoola Yoga", "शूल योग", "Śūla Yoga", ["Sula"]),
    ("yuga", "Yuga Yoga", "युग योग", "Yuga Yoga", []),
    ("gola", "Gola Yoga", "गोल योग", "Gola Yoga", []),
    ("sakata-moon", "Shakata (Moon-Jupiter) Yoga", "शकट योग", "Śakaṭa Yoga", []),
    ("manglik", "Kuja Dosha", "कुज दोष", "Kuja Doṣa", ["Manglik", "Mangal Dosha", "Mangalik", "Bhauma dosha", "मांगलिक", "मंगल दोष", "मंगळ दोष"]),
    ("sade-sati", "Sade Sati", "साढ़े साती", "Sāḍhe Sātī", ["Sadesati", "Sade-sati", "Saade Saati", "साडेसाती", "साढेसाती"]),
]
for id, en, deva, iast, al in Y:
    ent(f"yoga:{id}", "yoga", en, deva, iast, al)

# ------------------------------------------------------------------ dashas
D = [
    ("vimshottari", "Vimshottari Dasha", "विंशोत्तरी दशा", "Viṃśottarī Daśā", ["Vimsottari", "Vimshottari", "Vimshotri", "Udu dasa", "विंशोत्तरी", "120 year dasha"]),
    ("ashtottari", "Ashtottari Dasha", "अष्टोत्तरी दशा", "Aṣṭottarī Daśā", ["Astottari", "Ashtottari", "अष्टोत्तरी"]),
    ("yogini", "Yogini Dasha", "योगिनी दशा", "Yoginī Daśā", ["Yogini", "योगिनी"]),
    ("kalachakra", "Kalachakra Dasha", "कालचक्र दशा", "Kālacakra Daśā", ["Kalchakra", "Kala Chakra", "कालचक्र"]),
    ("chara", "Chara Dasha", "चर दशा", "Cara Daśā", ["Char Dasha", "Jaimini Chara Dasa", "Chara dasa", "चर दशा"]),
    ("narayana", "Narayana Dasha", "नारायण दशा", "Nārāyaṇa Daśā", ["Narayan dasa"]),
    ("sthira", "Sthira Dasha", "स्थिर दशा", "Sthira Daśā", []),
    ("shoola-dasha", "Shoola Dasha", "शूल दशा", "Śūla Daśā", ["Niryana Shoola", "Sula dasa"]),
    ("mandooka", "Mandooka Dasha", "मण्डूक दशा", "Maṇḍūka Daśā", ["Manduka"]),
    ("dwisaptati", "Dwisaptati Sama Dasha", "द्विसप्तति सम दशा", "Dvisaptati Sama Daśā", ["Dwisaptati"]),
    ("shatabdika", "Shatabdika Dasha", "शताब्दिका दशा", "Śatābdikā Daśā", []),
    ("chaturashiti", "Chaturashiti Sama Dasha", "चतुराशीति सम दशा", "Caturāśīti Sama Daśā", []),
    ("dwadashottari", "Dwadashottari Dasha", "द्वादशोत्तरी दशा", "Dvādaśottarī Daśā", ["Dwadasottari"]),
    ("panchottari", "Panchottari Dasha", "पञ्चोत्तरी दशा", "Pañcottarī Daśā", []),
    ("shodashottari", "Shodashottari Dasha", "षोडशोत्तरी दशा", "Ṣoḍaśottarī Daśā", ["Shodasottari"]),
    ("shashtihayani", "Shashtihayani Dasha", "षष्टिहायनी दशा", "Ṣaṣṭihāyanī Daśā", ["Shastihayani"]),
    ("moola-dasha", "Moola Dasha", "मूल दशा", "Mūla Daśā", []),
    ("kendradi", "Kendradi Dasha", "केन्द्रादि दशा", "Kendrādi Daśā", []),
    ("drig", "Drig Dasha", "दृग् दशा", "Dṛg Daśā", ["Drik dasa"]),
    ("trikona-dasha", "Trikona Dasha", "त्रिकोण दशा", "Trikoṇa Daśā", []),
    ("tara-dasha", "Tara Dasha", "तारा दशा", "Tārā Daśā", []),
    ("sudasa", "Sudasa", "सुदशा", "Sudaśā", ["Sudarsa"]),
    ("patyayini", "Patyayini Dasha", "पात्यायिनी दशा", "Pātyāyinī Daśā", ["Patyamsa"]),
    ("mudda", "Mudda Dasha", "मुद्दा दशा", "Muddā Daśā", ["Mudda"]),
    ("antardasha", "Antardasha", "अन्तर्दशा", "Antardaśā", ["Antar dasha", "Bhukti", "Sub-period", "अंतर्दशा", "भुक्ति"]),
    ("pratyantardasha", "Pratyantardasha", "प्रत्यन्तर्दशा", "Pratyantardaśā", ["Pratyantar", "Antara", "प्रत्यंतर्दशा"]),
    ("mahadasha", "Mahadasha", "महादशा", "Mahādaśā", ["Maha dasha", "Dasa", "Dasha", "दशा"]),
]
for id, en, deva, iast, al in D:
    ent(f"dasha:{id}", "dasha", en, deva, iast, al)

# ------------------------------------------------------------------ vargas
V = [
    (1, "Rashi", "राशि", "Rāśi", ["D1", "D-1", "Rasi chart", "Birth chart", "Janma kundali", "जन्म कुंडली"]),
    (2, "Hora", "होरा", "Horā", ["D2", "D-2"]),
    (3, "Drekkana", "द्रेष्काण", "Dreṣkāṇa", ["D3", "D-3", "Drekkana", "Drekana", "Dreshkana", "Decanate", "द्रेक्काण"]),
    (4, "Chaturthamsha", "चतुर्थांश", "Caturthāṃśa", ["D4", "D-4", "Turyamsa", "Chaturthamsa", "तुर्यांश"]),
    (5, "Panchamsha", "पञ्चमांश", "Pañcamāṃśa", ["D5", "D-5", "Panchamsa"]),
    (6, "Shashthamsha", "षष्ठांश", "Ṣaṣṭhāṃśa", ["D6", "D-6", "Shashtamsa"]),
    (7, "Saptamsha", "सप्तमांश", "Saptāṃśa", ["D7", "D-7", "Saptamsa", "Saptamsha"]),
    (8, "Ashtamsha", "अष्टमांश", "Aṣṭamāṃśa", ["D8", "D-8", "Ashtamsa"]),
    (9, "Navamsha", "नवांश", "Navāṃśa", ["D9", "D-9", "Navamsa", "Navamsha", "Navansh", "नवमांश"]),
    (10, "Dashamsha", "दशमांश", "Daśāṃśa", ["D10", "D-10", "Dasamsa", "Dashamsa", "Dasamsha"]),
    (11, "Rudramsha", "रुद्रांश", "Rudrāṃśa", ["D11", "D-11", "Ekadasamsa", "Labhamsa"]),
    (12, "Dwadashamsha", "द्वादशांश", "Dvādaśāṃśa", ["D12", "D-12", "Dwadasamsa", "Dvadasamsa"]),
    (16, "Shodashamsha", "षोडशांश", "Ṣoḍaśāṃśa", ["D16", "D-16", "Kalamsa", "Shodasamsa", "कलांश"]),
    (20, "Vimshamsha", "विंशांश", "Viṃśāṃśa", ["D20", "D-20", "Vimsamsa", "Vimshamsa"]),
    (24, "Chaturvimshamsha", "चतुर्विंशांश", "Caturviṃśāṃśa", ["D24", "D-24", "Siddhamsa", "Chaturvimsamsa", "सिद्धांश"]),
    (27, "Bhamsha", "भांश", "Bhāṃśa", ["D27", "D-27", "Saptavimsamsa", "Nakshatramsa", "Bhamsa", "सप्तविंशांश"]),
    (30, "Trimshamsha", "त्रिंशांश", "Triṃśāṃśa", ["D30", "D-30", "Trimsamsa", "Trimshamsa"]),
    (40, "Khavedamsha", "खवेदांश", "Khavedāṃśa", ["D40", "D-40", "Khavedamsa", "Chatvarimsamsa"]),
    (45, "Akshavedamsha", "अक्षवेदांश", "Akṣavedāṃśa", ["D45", "D-45", "Akshavedamsa"]),
    (60, "Shashtiamsha", "षष्ट्यंश", "Ṣaṣṭyaṃśa", ["D60", "D-60", "Shashtiamsa", "Shastiamsa", "Shashtyamsa", "Shastyamsa"]),
]
for n, en, deva, iast, al in V:
    ent(f"varga:D{n}", "varga", f"D{n} {en}", deva, iast, al, division=n)

# ------------------------------------------------------------------ topics
T = [
    ("ashtakavarga", "Ashtakavarga", "अष्टकवर्ग", "Aṣṭakavarga", ["Ashtak varga", "Astakavarga", "AV", "Bindu", "Bindus", "अष्टकवर्ग"]),
    ("bhinna-ashtakavarga", "Bhinna Ashtakavarga", "भिन्नाष्टकवर्ग", "Bhinnāṣṭakavarga", ["BAV", "Bhinnashtakavarga", "Prastara"]),
    ("sarva-ashtakavarga", "Sarva Ashtakavarga", "सर्वाष्टकवर्ग", "Sarvāṣṭakavarga", ["SAV", "Sarvashtakavarga", "Samudaya"]),
    ("trikona-shodhana", "Trikona Shodhana", "त्रिकोण शोधन", "Trikoṇa Śodhana", ["Trikona sodhana", "Trine reduction"]),
    ("ekadhipatya-shodhana", "Ekadhipatya Shodhana", "एकाधिपत्य शोधन", "Ekādhipatya Śodhana", ["Ekadhipatya sodhana"]),
    ("pinda", "Shodhya Pinda", "शोध्य पिण्ड", "Śodhya Piṇḍa", ["Pinda", "Rasi pinda", "Graha pinda"]),
    ("shadbala", "Shadbala", "षड्बल", "Ṣaḍbala", ["Shad bala", "Six-fold strength", "Sthana bala", "Dig bala", "Kala bala", "Cheshta bala", "Naisargika bala", "Drik bala", "षड्बल"]),
    ("bhavabala", "Bhava Bala", "भावबल", "Bhāvabala", ["Bhavabala", "House strength"]),
    ("ishta-kashta", "Ishta and Kashta Phala", "इष्ट कष्ट फल", "Iṣṭa Kaṣṭa Phala", ["Ishta phala", "Kashta phala"]),
    ("avastha", "Avastha", "अवस्था", "Avasthā", ["Avasthas", "Baladi", "Jagradadi", "Deeptadi", "Lajjitadi", "Shayanadi", "Planetary states"]),
    ("upagraha", "Upagraha", "उपग्रह", "Upagraha", ["Gulika", "Mandi", "Dhuma", "Vyatipata", "Parivesha", "Indrachapa", "Upaketu", "Yamakantaka", "गुलिक", "मान्दि"]),
    ("arudha", "Arudha Lagna", "आरूढ लग्न", "Ārūḍha Lagna", ["Arudha", "Pada", "AL", "Arudha pada", "आरूढ"]),
    ("upapada", "Upapada Lagna", "उपपद लग्न", "Upapada Lagna", ["Upapada", "UL", "उपपद"]),
    ("special-lagna", "Special Lagnas", "विशेष लग्न", "Viśeṣa Lagna", ["Hora lagna", "Ghati lagna", "Bhava lagna", "Varnada", "Sree lagna", "Indu lagna", "Pranapada"]),
    ("pushkara", "Pushkara Navamsha / Bhaga", "पुष्कर", "Puṣkara", ["Pushkara navamsa", "Pushkara bhaga", "Pushkar", "पुष्कर नवांश", "पुष्कर भाग"]),
    ("graha-yuddha", "Graha Yuddha", "ग्रहयुद्ध", "Grahayuddha", ["Planetary war", "Graha yudh", "ग्रह युद्ध"]),
    ("graha-drishti", "Graha Drishti", "ग्रह दृष्टि", "Graha Dṛṣṭi", ["Planetary aspect", "Aspect", "Drishti", "Drsti", "दृष्टि"]),
    ("rashi-drishti", "Rashi Drishti", "राशि दृष्टि", "Rāśi Dṛṣṭi", ["Sign aspect", "Jaimini aspect"]),
    ("gochara", "Gochara (Transit)", "गोचर", "Gocara", ["Transit", "Transits", "Gochar", "गोचर फल"]),
    ("varshaphala", "Varshaphala (Annual chart)", "वर्षफल", "Varṣaphala", ["Tajika", "Tajaka", "Solar return", "Annual horoscope", "Muntha", "ताजिक"]),
    ("muhurta", "Muhurta", "मुहूर्त", "Muhūrta", ["Muhurtha", "Electional", "Auspicious time", "मुहुर्त"]),
    ("prashna", "Prashna (Horary)", "प्रश्न", "Praśna", ["Prasna", "Horary", "Prashna kundali", "प्रश्न कुंडली", "Arudha prashna"]),
    ("remedy", "Remedies", "उपाय", "Upāya", ["Remedial", "Upaya", "Gemstone", "Ratna", "Mantra", "Daana", "Charity", "Shanti", "रत्न", "दान", "मंत्र", "शांति", "उपाय"]),
    ("vastu", "Vastu", "वास्तु", "Vāstu", ["Vastu shastra", "Vaastu", "वास्तु शास्त्र"]),
    ("combustion", "Combustion (Asta)", "अस्त", "Asta", ["Combust", "Asta", "Moudhya", "अस्त ग्रह"]),
    ("retrograde", "Retrogression (Vakri)", "वक्री", "Vakrī", ["Retrograde", "Vakra", "Vakri", "वक्र"]),
    ("exaltation", "Exaltation (Uccha)", "उच्च", "Ucca", ["Exalted", "Uchcha", "Uccha", "Exaltation", "उच्च राशि"]),
    ("debilitation", "Debilitation (Neecha)", "नीच", "Nīca", ["Debilitated", "Neecha", "Nicha", "Fall", "नीच राशि"]),
    ("moolatrikona", "Moolatrikona", "मूलत्रिकोण", "Mūlatrikoṇa", ["Mulatrikona", "Moola trikona"]),
    ("own-sign", "Own sign (Svakshetra)", "स्वक्षेत्र", "Svakṣetra", ["Swakshetra", "Own house", "Swa rashi", "स्वराशि"]),
    ("friendship", "Planetary friendship", "ग्रह मैत्री", "Graha Maitrī", ["Naisargika maitri", "Friends", "Enemies", "Neutral", "Tatkalika", "Panchadha maitri", "मित्र", "शत्रु", "सम"]),
    ("karakatva", "Karakatva (Significations)", "कारकत्व", "Kārakatva", ["Karaka", "Significator", "Karakas", "कारक"]),
    ("chara-karaka", "Chara Karakas", "चर कारक", "Cara Kāraka", ["Atmakaraka", "Amatyakaraka", "Darakaraka", "AK", "AmK", "DK", "आत्मकारक", "Karakamsa"]),
    ("gandanta", "Gandanta", "गण्डान्त", "Gaṇḍānta", ["Gandant", "गंडांत"]),
    ("panchanga", "Panchanga", "पञ्चाङ्ग", "Pañcāṅga", ["Panchang", "Tithi", "Vara", "Karana", "पंचांग", "तिथि", "करण"]),
    ("kuta", "Kuta / Ashtakoota matching", "कूट मिलान", "Kūṭa", ["Ashtakoota", "Guna milan", "Kundli milan", "Porutham", "गुण मिलान", "कुंडली मिलान"]),
    ("longevity", "Longevity (Ayurdaya)", "आयुर्दाय", "Āyurdāya", ["Ayurdaya", "Ayu", "Longevity", "Pindayu", "Amsayu", "Nisargayu", "आयु"]),
    ("maraka", "Maraka", "मारक", "Māraka", ["Killer planet", "Marakesh"]),
    ("badhaka", "Badhaka", "बाधक", "Bādhaka", ["Badhakesh", "Obstructor"]),
    ("argala", "Argala", "अर्गला", "Argalā", ["Virodhargala", "Intervention"]),
    ("bhavat-bhavam", "Bhavat Bhavam", "भावात् भावम्", "Bhāvāt Bhāvam", ["Bhavath bhavam", "House from house", "भावात भावम"]),
    ("kendra", "Kendra", "केन्द्र", "Kendra", ["Quadrant", "Angle", "Kendras", "केंद्र"]),
    ("trikona", "Trikona", "त्रिकोण", "Trikoṇa", ["Trine", "Kona", "Trines"]),
    ("dusthana", "Dusthana", "दुःस्थान", "Duḥsthāna", ["Trik", "Trika", "6-8-12", "त्रिक भाव"]),
    ("upachaya", "Upachaya", "उपचय", "Upacaya", ["Upachaya houses", "3-6-10-11"]),
    ("kp", "Krishnamurti Paddhati", "कृष्णमूर्ति पद्धति", "Kṛṣṇamūrti Paddhati", ["KP", "K.P.", "Sub lord", "Star lord", "Cuspal sub lord", "Ruling planets"]),
    ("nadi", "Nadi astrology", "नाडी ज्योतिष", "Nāḍī Jyotiṣa", ["Naadi", "Bhrigu Nandi Nadi", "Nadi jyotish", "नाड़ी ज्योतिष"]),
    ("lal-kitab", "Lal Kitab", "लाल किताब", "Lāl Kitāb", ["Lalkitab", "Lal kitaab"]),
    ("jaimini", "Jaimini system", "जैमिनी", "Jaiminī", ["Jaimini sutras", "Upadesa sutras", "जैमिनी सूत्र"]),
    ("female-horoscopy", "Stri Jataka", "स्त्री जातक", "Strī Jātaka", ["Female horoscopy", "Strijataka", "Women's horoscopy"]),
    ("medical", "Medical astrology", "रोग विचार", "Roga Vicāra", ["Disease", "Roga", "Health", "रोग"]),
    ("mundane", "Mundane astrology (Samhita)", "संहिता", "Saṃhitā", ["Mundane", "Samhita", "Brihat Samhita", "Earthquakes"]),
    ("birth-time-rectification", "Birth time rectification", "जन्म समय शोधन", "Janma Samaya Śodhana", ["Rectification", "BTR"]),
    ("career", "Career / profession", "आजीविका", "Ājīvikā", ["Profession", "Career", "Livelihood", "Karma", "व्यवसाय", "नौकरी"]),
    ("marriage", "Marriage", "विवाह", "Vivāha", ["Marriage", "Spouse", "Wedding", "शादी", "लग्न (विवाह)"]),
    ("children", "Children (Santana)", "सन्तान", "Santāna", ["Progeny", "Putra", "Children", "संतान"]),
    ("education", "Education (Vidya)", "विद्या", "Vidyā", ["Education", "Learning", "शिक्षा"]),
    ("foreign-travel", "Foreign travel", "विदेश यात्रा", "Videśa Yātrā", ["Foreign", "Abroad", "Travel", "विदेश"]),
    ("wealth", "Wealth", "धन", "Dhana", ["Riches", "Money", "Finance", "संपत्ति"]),
    ("spirituality", "Spirituality / Moksha", "मोक्ष", "Mokṣa", ["Sanyasa", "Pravrajya", "Renunciation", "Moksha", "संन्यास"]),
]
for id, en, deva, iast, al in T:
    ent(f"topic:{id}", "topic", en, deva, iast, al)


def entities():
    return E


def by_type(t):
    return [e for e in E if e["type"] == t]


if __name__ == "__main__":
    from collections import Counter
    print(Counter(e["type"] for e in E), len(E))
