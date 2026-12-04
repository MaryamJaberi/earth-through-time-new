# -*- coding: utf-8 -*-
"""
Adds 4 final Abrahamic & Iran-linked comparative dossiers (MYTH-0040 through MYTH-0043):
  MYTH-0040: Luqman the Wise <-> Ahiqar of Assyria & Aesop's Fables
  MYTH-0041: Esther & Mordecai in Achaemenid Susa (Iran)
  MYTH-0042: Jacob Wrestling the Angel & Limping Hero
  MYTH-0043: Stopping the Sun (Joshua at Gibeon <-> Maui Slowing the Sun in Polynesia)
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "myth_atlas.db"


def add_bonus_4():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")

    sources = [
        ("SRC-62", "اندرزنامه احیقار (پاپیروس الفانتین، سده ۵ پ.م.)، حکایات ازوپ و سوره لقمان", "سنت آرامی / یونانی / اسلامی", "پاپیروس و متن دینی", "آرامی / یونانی / عربی", "سده ۵ پ.م. تا سده ۷ م."),
        ("SRC-63", "کتاب استر (عهد عتیق — شوش هخامنشی) و کتاب یوشع باب ۱۰", "عهد عتیق", "متن دینی", "عبری", "سده ۵–۴ پ.م."),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO sources (source_id, title, author, source_type, original_language, composition_date) VALUES (?,?,?,?,?,?)",
        sources,
    )

    stories = [
        ("MYTH-0040", "لقمان حکیم، احیقار آرامی و ازوپ (حکمت و تمثیل حیوانات)", "Luqman ↔ Ahiqar & Aesop", "I. داستان‌های اخلاقی و اجتماعی",
         "حکیم فرزانه و غیرشاهی که پندهایش به فرزند و تمثیل‌های حیواناتش در سراسر خاورنزدیک و یونان گسترده شد.", "سده ۵ پ.م. (پاپیروس الفانتین)", "در حال تحلیل"),
        ("MYTH-0041", "استر و مردخای در کاخ شوش ایران (دوران هخامنشی)", "Esther & Mordecai in Achaemenid Susa", "J. شاهان، تمدن‌ها و ملت‌ها",
         "ملکه یهودی در دربار خشایارشا در شوش ایران که با هوشمندی توطئه هامان را خنثی و جان قومش را نجات می‌دهد.", "سده ۴ پ.م. (کتاب استر)", "در حال تحلیل"),
        ("MYTH-0042", "یعقوب و کشتی با فرشته در شب (تغییر نام و لنگیدن)", "Jacob Wrestling the Angel at Peniel", "B. خدایان و موجودات فراطبیعی",
         "کشتی گرفتن شبانه انسان با فرشته تا سپیده‌دم، دریافت نام تازه و برکت، و آسیب دیدن ران به عنوان یادگار نبرد.", "سده ۶ پ.م. (سفر پیدایش ۳۲)", "در حال تحلیل"),
        ("MYTH-0043", "ایستادن خورشید در آسمان (یوشع ↔ مائویی پلینزی)", "Stopping the Sun (Joshua & Maui)", "H. طبیعت و کیهان",
         "توقف یا کند کردن حرکت خورشید در آسمان برای به پایان رساندن کار بزرگ یا نبرد — نمونه مقایسه انتقال و پیدایش مستقل.", "سده ۶ پ.م. (یوشع) / سنت شفاهی پلینزی", "در حال تحلیل"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO stories (story_id, canonical_title, en_title, thematic_category, short_description, earliest_known_attestation, research_status) VALUES (?,?,?,?,?,?,?)",
        stories,
    )

    variants = [
        ("VAR-4001", "MYTH-0040", "Story of Ahiqar / Luqman / Aesop", "آرامی / عربی / یونانی", "احیقار آرامی (سده ۵ پ.م.)، لقمان حکیم و ازوپ یونانی",
         "CUL-ABR", "TRD-ABR", "LOC-ASR", "LNG-HEB", "SRC-62", "پاپیروس الفانتین و سوره لقمان", -450, "سده ۵ پ.م. (احیقار) / سده ۷ م. (لقمان)",
         "کهن‌ترین نسخه اندرزنامه حکیم به پسرخوانده‌اش در مصر هخامنشی (جزیره الفانتین، به زبان آرامی رسمی هخامنشیان!) یافت شده است",
         "احیقار / لقمان حکیم / ازوپ", "پندهای اخلاقی در برابر ناسپاسی", "تمثیل‌های هوشمندانه حیوانات و اندرزهای کوتاه", "ماندگاری حکمت در سراسر خاورنزدیک، ایران و یونان",
         "پاپیروس آرامی سده ۵ پ.م. داستان احیقار (وزیر حکیم دربار آشور) و اندرزهایش به پسرخوانده‌اش را نقل می‌کند؛ بسیاری از همین اندرزها و تمثیل‌ها در سیره ازوپ یونانی و ادبیات منسوب به لقمان حکیم تکرار شده‌اند.",
         "نمونه مستند گردش «ادبیات حکمت و تمثیل» در پهنه شاهنشاهی هخامنشی (آرامی میان‌رودان ← مصر ← یونان ← عربستان).",
         "انتقال فرهنگی مستند در حوزه ادبیات حکمت خاورنزدیک و مدیترانه (درجه A).", "A"),

        ("VAR-4101", "MYTH-0041", "Book of Esther in Susa", "عبری", "استر و مردخای در کاخ شوش (ایران هخامنشی)",
         "CUL-IRN", "TRD-ABR", "LOC-IRN-KHU", "LNG-HEB", "SRC-63", "کتاب استر (عهد عتیق)", -400, "سده ۵–۴ پ.م.",
         "آرامگاه منسوب به استر و مردخای در شهر همدان ایران قرار دارد و داستان در پایتخت شوش می‌گذرد",
         "استر و مردخای", "هامان (وزیر توطئه‌گر)", "هوشمندی، شجاعت و ضیافت در دربار خشایارشا", "خنثی شدن توطئه و بنیان‌گذاری جشن پوریم",
         "در کاخ شوش پایتخت هخامنشیان، ملکه استر با راهنمایی مردخای توطئه هامان علیه یهودیان امپراتوری را افشا می‌کند و جان آن‌ها را نجات می‌دهد.",
         "برخی پژوهشگران ریشه‌شناسی نام‌های استر (ایشتار/ستاره) و مردخای (مردوک) را بازتاب حضور فرهنگی بابلی-ایرانی در عصر هخامنشی می‌دانند.",
         "پیوند تاریخی-فرهنگی مستقیم میان جامعه یهودی و ایران هخامنشی (درجه A).", "A"),

        ("VAR-4201", "MYTH-0042", "Jacob Wrestling the Angel", "عبری", "کشتی شبانه یعقوب با فرشته در گذرگاه یبوق",
         "CUL-ABR", "TRD-ABR", "LOC-LEV", "LNG-HEB", "SRC-14", "سفر پیدایش باب ۳۲", -550, "سده ۶ پ.م.",
         "نبرد در آستانه گذار (کنار رودخانه در تاریکی شب)، دریافت نام تازه (اسرائیل) و آسیب ران",
         "حضرت یعقوب (ع)", "فرشته/مرد ناشناس شبانه", "پایداری تا سپیده‌دم برای گرفتن برکت", "تغییر نام و تبدیل به نیای دوازده سبط",
         "یعقوب در شب کنار رود یبوق تا سپیده‌دم با مردی ناشناس کشتی می‌گیرد، از او برکت و نام تازه می‌گیرد و به یادگار آن نبرد در راه رفتن می‌لنگد.",
         "الگوی کهن «آزمون گذار قهرمان کنار رودخانه در تاریکی شب برای دریافت هویت تازه» (Motif H1561).",
         "نماد آیینی-معنوی دگرگونی هویت در سنت ابراهیمی (درجه A).", "A"),

        ("VAR-4301", "MYTH-0043", "Joshua Stops the Sun / Maui Slows the Sun", "عبری / مائوری", "ایستادن خورشید به فرمان یوشع (شام) و به دام انداختن خورشید توسط مائویی (پلینزی)",
         "CUL-ABR", "TRD-ABR", "LOC-LEV", "LNG-HEB", "SRC-63", "کتاب یوشع ۱۰ و سنت شفاهی مائوری", -550, "سده ۶ پ.م. (یوشع) / سده ۱۹ م. (مائویی)",
         "نمونه روشن پیدایش مستقل: مهار خورشید در شام (با دعا در نبرد) در برابر پلینزی (با طناب توسط مائویی برای بلندتر کردن روز!)",
         "یوشع بن نون / مائویی (پلینزی)", "کوتاهی روز و غروب زودهنگام خورشید", "دعا برای توقف خورشید بر فراز جبعون (یوشع) / به دام انداختن خورشید با طناب (مائویی)", "طولانی شدن روز برای تکمیل کار",
         "در کتاب یوشع، یوشع از خداوند می‌خواهد خورشید بر جبعون بایستد تا نبرد تمام شود. در سوی دیگر کره زمین (پلینزی)، مائویی و برادرانش خورشید را با طناب می‌گیرند تا آهسته‌تر حرکت کند و انسان‌ها زمان کافی برای کار روزانه داشته باشند.",
         "مقایسه بسیار آموزنده برای اصل علمی پروژه: دو فرهنگ کاملاً بی‌ارتباط (شام و نیوزیلند) هر دو آرزوی انسانی «متوقف کردن گذر زمان/خورشید» را در قالب دو روایت کاملاً مستقل بیان کرده‌اند.",
         "پیدایش مستقل قطعی (درجه A).", "A"),
    ]

    for v in variants:
        conn.execute(
            """INSERT OR IGNORE INTO story_variants (
                variant_id, story_id, original_title, original_language, translated_title,
                culture_id, tradition_id, location_id, language_id, source_id,
                narrator_or_author, estimated_composition_year, estimated_composition_date, oral_tradition_note,
                hero_role, antagonist_role, weapon_or_method, outcome_summary,
                documented_level_1, interpretation_level_2, hypothesis_level_3, confidence_level
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            v,
        )

    conns = [
        ("CON-4001", "MYTH-0040", "VAR-4001", "VAR-2301", "diffusion", "پیوستگی سنت ادبیات حکمت میان‌رودان (احیقار آرامی) تا ازوپ یونانی و لقمان حکیم", "A"),
        ("CON-4101", "MYTH-0041", "VAR-4101", "VAR-3401", "diffusion", "دو روایت هم‌عصر از جامعه یهودی در پایتخت شوش هخامنشی (استر و دانیال)", "A"),
        ("CON-4301", "MYTH-0043", "VAR-4301", "VAR-0703", "independent", "پیدایش مستقل آرزوی مهار/کند کردن خورشید در یوشع (شام) و چرخه مائویی (پلینزی)", "A"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO connections (connection_id, story_id, source_variant_id, target_variant_id, relationship_type, connection_description, confidence_level) VALUES (?,?,?,?,?,?,?)",
        conns,
    )

    conn.commit()
    print("Added 4 bonus dossiers! Final Totals:", {
        "stories": conn.execute("SELECT COUNT(*) FROM stories").fetchone()[0],
        "variants": conn.execute("SELECT COUNT(*) FROM story_variants").fetchone()[0],
        "iran_variants": conn.execute("SELECT COUNT(*) FROM story_variants WHERE culture_id='CUL-IRN'").fetchone()[0],
        "connections": conn.execute("SELECT COUNT(*) FROM connections").fetchone()[0],
    })
    conn.close()


if __name__ == "__main__":
    add_bonus_4()
