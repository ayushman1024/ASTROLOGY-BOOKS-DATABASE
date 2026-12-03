"""Source registry: bibliographic facts for the books used to build rules.

Every value here was read from the book's own front matter / title page in
the extracted text (see knowledge-base/data/inventory). Where the file does
not state something (e.g. translator), the field says so instead of guessing.
`app` = True marks texts whose verse-level passages are imported as rules
into the MyFuture knowledge base; all other documents go to the searchable
reference library only.
"""

NOT_STATED = "not stated in the file"

REGISTRY = {
    "Classics books/BPHS 1.HTM": dict(
        key="BPHS-ALT", grantha="Brihat Parashara Hora Shastra (BPHS 1.HTM edition)", deva="बृहत्पराशरहोराशास्त्र",
        author="Maharshi Parashara (attributed)", translator=NOT_STATED, kind="classic", app=True,
        edition="HTML edition in repo 'Classics books/BPHS 1.HTM' (chapter list: Ch. 1 The Creation ... ); a different "
                "English rendering from the Santhanam edition already in the app.",
        note="Kept as a separate source. Chapter/verse numbering is this file's own and may differ from Santhanam."),
    "Classics books/Mantreswara_Phaladeeplka.pdf": dict(
        key="PHALADEEPIKA", grantha="Phaladeepika", deva="फलदीपिका", author="Mantreswara",
        translator="Dr. G. S. Kapoor", kind="classic", app=True,
        edition="Mantreswara's Phala Deepika, English translation, commentary and annotation by Dr. G. S. Kapoor (PDF in repo)"),
    "Classics books/Kalyana Varmas Saravali.pdf": dict(
        key="SARAVALI", grantha="Saravali", deva="सारावली", author="Kalyana Varma", translator=NOT_STATED,
        kind="classic", app=True, edition="Kalyana Varma's Saravali, English translation (PDF made from 'Kalyana Varmas Saravali.doc')"),
    "Classics books/Jataka-Parijata-Vol-1.pdf": dict(
        key="JATAKA-PARIJATA-1", grantha="Jataka Parijata (Vol. 1)", deva="जातकपारिजात", author="Vaidyanatha Dikshita",
        translator="V. Subramanya Sastri", kind="classic", app=True,
        edition="Jataka Parijata with English translation and notes by V. Subramanya Sastri, Ranjan Publications, 2nd ed., Vol. I"),
    "Classics books/Jataka-Parijata-Vol-2.pdf": dict(
        key="JATAKA-PARIJATA-2", grantha="Jataka Parijata (Vol. 2)", deva="जातकपारिजात", author="Vaidyanatha Dikshita",
        translator="V. Subramanya Sastri", kind="classic", app=True,
        edition="Jataka Parijata, tr. V. Subramanya Sastri, Ranjan Publications, Vol. II"),
    "Classics books/Jataka-Parijata-Vol-3.pdf": dict(
        key="JATAKA-PARIJATA-3", grantha="Jataka Parijata (Vol. 3)", deva="जातकपारिजात", author="Vaidyanatha Dikshita",
        translator="V. Subramanya Sastri", kind="classic", app=True,
        edition="Jataka Parijata, tr. V. Subramanya Sastri, Ranjan Publications, Vol. III"),
    "Classics books/Uttara-kalamrita-kalidas.pdf": dict(
        key="UTTARA-KALAMRITA", grantha="Uttara Kalamrita", deva="उत्तरकालामृत", author="Kalidasa (attributed)",
        translator="S. S. Sareen", kind="classic", app=True,
        edition="Uttarakalamrita of Kalidasa, translated by S. S. Sareen, Sagar Publications, New Delhi"),
    "Classics books/brihat Jataka.doc": dict(
        key="BRIHAT-JATAKA", grantha="Brihat Jataka", deva="बृहज्जातक", author="Varahamihira", translator=NOT_STATED,
        kind="classic", app=True, edition="Word document 'brihat Jataka.doc' in repo (English stanzas, 'Stanza N:' numbering)"),
    "Classics books/Sarvartha-Chintamani-JN-Bhasin_compressed.pdf": dict(
        key="SARVARTHA-CHINTAMANI", grantha="Sarvartha Chintamani", deva="सर्वार्थचिन्तामणि", author="Venkatesa Sarma (Vyankatesh Sharma)",
        translator="J. N. Bhasin", kind="classic", app=True,
        edition="Sarvarth Chintamani of Vyankatesh Sharma, translated into English by J. N. Bhasin, Ranjan Publications",
        note="A second copy ('Books by Authors/b Suryanarayan rao/Sarvartha-Cintamani.pdf') has identical front matter; treated as duplicate."),
    "Classics books/PRASNA MARGA.doc": dict(
        key="PRASNA-MARGA", grantha="Prasna Marga (Part I)", deva="प्रश्नमार्ग", author=NOT_STATED + " (traditional Kerala work)",
        translator="B. V. Raman", kind="classic", app=True,
        edition="Prasna Marga, English translation with original text and notes by Bangalore Venkata Raman, Part I, Chapters I-XVI"),
    "Classics books/Sanketanidhi.doc": dict(
        key="SANKETANIDHI", grantha="Sanketanidhi", deva="संकेतनिधि", author="Rama Dayalu", translator=NOT_STATED,
        kind="classic", app=True, edition="Word document 'Sanketanidhi.doc' (9 Sanketas)"),
    "Classics books/STRIJATAKA.pdf": dict(
        key="STRI-JATAKA", grantha="Stri Jataka (Female Horoscopy)", deva="स्त्रीजातक", author=NOT_STATED, translator=NOT_STATED,
        kind="classic", app=True, edition="PDF made from 'STRI JATAKA.doc'"),
    "Classics books/Satya Jataka.pdf": dict(
        key="SATYA-JATAKA", grantha="Satya Jataka", deva="सत्यजातक", author="Satyacharya", translator=NOT_STATED,
        kind="classic", app=True, edition="PDF made from 'Satya Jataka.doc'"),
    "Books by Authors/BV Raman/300 Important Combinations.pdf": dict(
        key="RAMAN-300", grantha="Three Hundred Important Combinations", deva="", author="B. V. Raman",
        translator="—", kind="modern", app=True, edition="B. V. Raman, Three Hundred Important Combinations, Motilal Banarsidass"),
    "Classics books/Doctrines of Suka Nadi(1).pdf": dict(
        key="SUKA-NADI", grantha="Doctrines of Suka Nadi (retold)", deva="शुकनाडी", author="R. Santhanam (retold)",
        translator="—", kind="modern", app=False, edition="Ranjan Publications"),
    "Nadi jyotish/Satyajatakam Dhruva Nadi.pdf": dict(
        key="SATYAJATAKAM", grantha="Satyajatakam (basis of Dhruva Nadi)", deva="", author="Satyacharya",
        translator=NOT_STATED, kind="classic", app=False, edition="Ranjan Publications"),
    "Classics books/Book. Encyclopedia of vedic astro - dasha systems.pdf": dict(
        key="ADAWAL-DASA", grantha="Encyclopedia of Vedic Astrology: Dasa Systems", deva="", author="Shanker Adawal",
        translator="—", kind="modern", app=False, edition="PDF in repo"),
}

DUPLICATES = {
    "Books by Authors/b Suryanarayan rao/Sarvartha-Cintamani.pdf": "Classics books/Sarvartha-Chintamani-JN-Bhasin_compressed.pdf",
    "#Articles/Sanketanidhi.pdf": "Classics books/Sanketanidhi.doc",
}


def meta_for(path: str, inv_row: dict | None = None) -> dict:
    if path in REGISTRY:
        d = dict(REGISTRY[path])
    else:
        from pathlib import Path
        title = (inv_row or {}).get("pdf_title") or Path(path).stem
        d = dict(key=None, grantha=Path(path).stem, deva="", author=(inv_row or {}).get("pdf_author") or NOT_STATED,
                 translator=NOT_STATED, kind="article" if path.startswith("#Articles") else "book", app=False,
                 edition=f"File in repo: {path}", pdf_title=title)
    d["path"] = path
    d["duplicate_of"] = DUPLICATES.get(path)
    return d
