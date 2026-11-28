"""Survival and rebuilding: a new heading of the reference library (the owner's request of 28 November 2026), for
what a household and a community would need if services stopped for a long time. Its group is "survival", shown as
"Survival and rebuilding". Keys: surv:<name>. Request words: survival (every book here) and one word per theme:
surv-medicine, surv-water, surv-signals, surv-food, surv-blind, surv-lawful-arms and surv-power, plus surv-braille
(the braille emergency set). Each theme word starts with the guide, surv:index.

The candidates were checked by hand on 28 November 2026 (/home/user/notes/reference-candidates-survival.md, group A:
clearly free to copy and share; the Toolkit is sold, so only group A comes in). What this module builds, in plain
words:
  - medicine without hospitals (surv-medicine): the civil defence Family Guide: Emergency Health Care (1963, the rest
    of the Medical Self-Help course whose Emergency Childbirth lesson is already built) and the Center for Army
    Lessons Learned's Tactical Combat Casualty Care Handbook (2017: bleeding control, tourniquets, airway);
  - water and sanitation (surv-water): CAWST's household water treatment fact sheets, Biosand Filter Construction
    Manual and Latrine Construction Manual. CAWST now licenses its files openly (CC BY 3.0 or 4.0, or CC BY-SA 4.0,
    each file's own line is checked at every build). Their PDFs are on cdn.sanity.io, whose robots.txt shuts out
    every program from PDF files ("Disallow: /*.pdf"), so each book is read from CAWST's own Word (.docx) copy of
    the same document, which robots.txt allows; the PDF is named as the original. A file without a Creative
    Commons line, or with a non-commercial one, is left out;
  - calling for help (surv-signals): the International Code of Signals (Pub. 102, 1969) and the Army's Morse code
    course TM 11-459 (1957);
  - long-term food (surv-food): four Yearbooks of Agriculture not yet in the library (1939 Food and Life, 1959
    Food, 1966 Protecting Our Food, 1969 Food for Us All) and Stored-Grain Insects and Their Control (1962);
  - for a blind person (surv-blind): Daily Living Skills: A Manual for Educating Visually Impaired Students (Illinois,
    1974, published without a copyright notice before 1978, so public domain; its front pages are checked at every
    build for a copyright claim);
  - lawful civilian firearms and archery (surv-lawful-arms): marksmanship and safe handling only: the Marine Corps'
    Rifle Marksmanship (MCRP 3-01A), the Army's Rifle and Carbine (TC 3-22.9, 2016), Pistol (TC 3-23.35, 2017), the
    M1 rifle (FM 23-5, 1951) and Shotguns, All Types (TM 9-285, 1942), The Witchery of Archery (1878), the VA's safe
    storage pages and the Bureau of Land Management's target-shooting pages. Every one carries FIREARM_NOTE. Nothing
    on making, converting or suppressing firearms, making ammunition, explosives, incendiaries or improvised weapons
    is included (the owner's rule), and any part of these manuals whose title names explosives or grenades is cut
    (cut_explosives);
  - power (surv-power): the US Fire Administration's battery fire safety page;
  - surv:index, the guide: one page per area (medicine, water, food, making and fixing, power, navigation,
    communications, for a blind person, community rebuilding, lawful arms and hunting), listing by key what the
    library ALREADY has in other collections and what this module adds, and the link-only sources;
  - surv:braille_emergency_set, the braille emergency set (braille_set.py): about 70 braille pages of the most
    important public-domain and openly licensed pages, as a library book, with its embosser-ready files (UEB
    contracted BRF, 40 cells by 25 lines, with a contents page and page numbers; plain text; Word) published beside
    it in the same release (SurvivalCollection.build) and listed in its catalogue entry ("downloads").
Three Kiwix libraries are given labels (KIWIX_LABELS: Appropedia, energypedia and the Federation of American
Scientists' copy of US military medical manuals); they are downloaded by the owner's apps from the Kiwix catalogue,
not rebuilt here.

Military publications follow military_release.py (military=True: each is judged at every build by its own front
pages, and the builder writes the truthful release line).

Not built (NOT_INCLUDED, with the reason and an address): FM 21-60 Visual Signals (most of its pages are drawings
without words), the current Bowditch and sight reduction tables (msi.nga.mil does not answer), the IAU constellation
charts (moved), Hunting with the Bow and Arrow (no dated copy), INEE's Minimum Standards (an anti-bot check), the ATF
firearms guides (atf.gov refuses programs), WHO's 2025 medicines list (non-commercial licence) and some CAWST files.

Run from the repository's folder:
  python3 textbooks/survival.py surv:index --out build/textbooks
  python3 textbooks/survival.py --list survival
"""

import html
import io
import json
import os
import re
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import braille_set as BS  # noqa: E402 - the braille emergency set's text and files
import practical_index as X  # noqa: E402 - the index maker and the page-list guides
import refs_kit as K  # noqa: E402
from old_ia_books import old_book  # noqa: E402

PREFIX = "surv"
GROUP = "survival"
GROUPS = {GROUP: "Survival and rebuilding"}

# Words on every book of this heading.
SURVIVAL_NOTE = ("For when services stop for a long time. Call 911 (or your local emergency number) whenever you can; "
                 "these books are general information, not training, and old editions say what is out of date.")

# Words on every firearm and archery book (the owner's rule: lawful civilian use, safety first).
FIREARM_NOTE = ("For lawful, safe use only: follow the federal, state and local laws where you live, treat every gun "
                "as loaded, store guns unloaded and locked (the VA's safe storage pages: surv:va_lethal_means_safe_"
                "storage), and take a firearm safety or hunter education course. A military manual's combat and "
                "automatic-fire parts are for the armed forces. Nothing here is about making, converting or "
                "suppressing firearms. If you or someone you know is in crisis, call or text 988 (Veterans press 1).")


def dated(year, outdated):
    """The first words of a notice: the edition's year and what in it may be out of date."""
    return f"Edition of {year}: {outdated}"


# ====================================================================== medicine without hospitals (surv-medicine)

MEDICINE = [
    K.us_pdf(GROUP, name="family_guide_emergency_health_care_1963", title="Family Guide: Emergency Health Care "
             "(Medical Self-Help Training Course, 1963)", subject="Medical care without a doctor",
             publisher="US Department of Defense, Office of Civil Defense, and US Department of Health, Education, "
                       "and Welfare, Public Health Service", archive="familyguideemerg00unit", published="1963",
             version="1963 edition (Internet Archive item familyguideemerg00unit)",
             description="The civil defence household medical guide for when no doctor can come, the reference book "
                         "of the Medical Self-Help Training Course: wounds and bleeding, burns, fractures and "
                         "splints, shock, artificial respiration, nursing care of the sick and injured at home, "
                         "infant and child care, food and water in shelters, and radiation. (Its lesson on emergency "
                         "childbirth is the book firstaid:emergency_childbirth_self_help.)",
             notice=dated(1963, "its artificial respiration (mouth-to-mouth only, no chest compressions), its "
                                "medicines and doses, and its fallout-shelter advice are out of date; follow current "
                                "first aid and CPR guidance.") + " A work of the US government (public domain), "
                    "read from the Internet Archive's scan. " + SURVIVAL_NOTE),
    K.us_pdf(GROUP, name="call_tccc_handbook_2017", title="Tactical Combat Casualty Care Handbook, version 5 "
             "(Center for Army Lessons Learned, No. 17-13, 2017)", subject="Bleeding control and casualty care",
             publisher="Center for Army Lessons Learned (US Army)",
             archive="17-13-tactical-combat-casualty-care-handbook-ver-5-may-2017", published="2017-05",
             military=True, work="a work of the US Army", version="Version 5, May 2017 (Internet Archive item "
             "17-13-tactical-combat-casualty-care-handbook-ver-5-may-2017)",
             description="The Army's handbook of first care for the badly injured, written for soldiers who are not "
                         "medics: massive bleeding first (tourniquets step by step, wound packing with gauze), "
                         "airway, breathing, circulation, hypothermia prevention, head injury, pain, burns, "
                         "splinting, moving a casualty, the phases of care and the guidelines of the Committee on "
                         "TCCC as of 2015.",
             notice=dated(2017, "the TCCC guidelines are revised often and name military kit and drugs for "
                                "trained medics; follow current first aid guidance and get the casualty to care.")
                    + " " + SURVIVAL_NOTE),
]

# ====================================================================== water and sanitation (surv-water)

CAWST_SITE = "https://washresources.cawst.org"
CAWST_TERMS = "https://www.cawst.org/privacy-policy-and-terms"
CAWST_PUBLISHER = "CAWST, Centre for Affordable Water and Sanitation Technology (Calgary, Canada)"
CC_BY_SA_4 = "CC BY-SA 4.0"
CC_BY_3 = "CC BY 3.0"
CC_BY_4 = "CC BY 4.0"
CC_URLS = {CC_BY_SA_4: "https://creativecommons.org/licenses/by-sa/4.0/",
           CC_BY_3: "https://creativecommons.org/licenses/by/3.0/",
           CC_BY_4: "https://creativecommons.org/licenses/by/4.0/"}
# The licence lines each kind of CAWST file prints (in its footer or front pages), checked in every file read.
CC_TEXTS = {CC_BY_SA_4: r"licensed under a Creative Commons Attribution-ShareAlike 4\.0 International License",
            CC_BY_3: r"licensed under the Creative Commons Attribution Works 3\.0 Unported License",
            CC_BY_4: r"licensed under the Creative Commons Attribution Works 4\.0 International License"}
NOT_COMMERCIAL = r"(?i)non-?commercial|\bBY-NC\b"
CAWST_NOTE = ("Written for community health promoters and technicians in countries without safe piped water; the "
              "methods suit any household without a working supply. Read from CAWST's Word copy of the document "
              "(cdn.sanity.io, where CAWST keeps its files, does not let programs read PDF files). ")

# The fact sheets of the combined book: (resource address part, what it is about).
FACT_SHEETS = [("1fcf7b07/boiling-fact-sheet", "Boiling"),
               ("c0effeb0/chlorine-fact-sheet", "Chlorine (liquid)"),
               ("2c1dd73b/chlorine-nadcc-tablets-fact-sheet", "Chlorine tablets (NaDCC)"),
               ("83e8c833/sodis-fact-sheet", "Solar disinfection (SODIS)"),
               ("64858510/solar-distillation-fact-sheet", "Solar distillation"),
               ("4b49b8ba/ceramic-pot-filter-fact-sheet", "Ceramic pot filter"),
               ("65abdf6d/ceramic-candle-filter-fact-sheet", "Ceramic candle filter"),
               ("79dce9f4/biosand-filter-fact-sheet", "Biosand filter"),
               ("5b7995d4/straining-fact-sheet", "Straining")]

CAWST_BOOKS = {
    "cawst_water_treatment_fact_sheets": dict(
        title="Household water treatment fact sheets: boiling, chlorine, SODIS, filters (CAWST)",
        subject="Making water safe at home", licence=CC_BY_SA_4, resources=[r for r, _w in FACT_SHEETS],
        split=False, published="2018-02",
        description="CAWST's one-page fact sheets on each household way of making water safe to drink, each whole: "
                    "boiling, liquid chlorine, chlorine (NaDCC) tablets, solar disinfection (SODIS), solar "
                    "distillation, ceramic pot and ceramic candle filters, the biosand filter and straining through "
                    "cloth. Each says how it works, how well it removes bacteria, viruses, protozoa and worms, what "
                    "water it needs, how much it treats, how to use and care for it, and what it costs."),
    "cawst_biosand_filter_construction_manual": dict(
        title="Biosand Filter Construction Manual (CAWST)", subject="Building a household water filter",
        licence=CC_BY_3, resources=["b6be2637/biosand-filter-construction-manual"], split=True, published="2012-08",
        description="CAWST's manual for building the concrete biosand filter, a household slow sand filter that "
                    "removes most germs and dirt: what the filter is and how it works, then every stage of making "
                    "it: setting up a work site and construction safety, finding, sieving and washing sand and "
                    "gravel, casting the concrete container in a steel mould, making the diffuser and lid, "
                    "installing the filter, teaching the household to use and clean it, and following up."),
    "cawst_latrine_construction_manual": dict(
        title="Latrine Construction Manual (CAWST)", subject="Building latrines", licence=CC_BY_4,
        resources=["a9e409b8/latrine-construction-manual"], split=True, published="2014-12",
        description="CAWST's manual for building household latrines: choosing a safe site away from wells, "
                    "digging and lining the pit, making the slab, building the superstructure, and the safety "
                    "rules for digging pits."),
}


def nuxt_data(page):
    """The data of a page made with Nuxt (CAWST's resource pages): the JSON array in its __NUXT_DATA__ script, with
    each reference (a number standing for another item of the array) replaced by that item."""
    m = re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    if not m:
        raise ValueError("the page has no Nuxt data")
    items = json.loads(m.group(1))

    def value(i, depth=0):
        """Item i of the array, its references followed (to a safe depth)."""
        if not isinstance(i, int) or i < 0 or i >= len(items) or depth > 60:
            return None
        v = items[i]
        if isinstance(v, list):
            if len(v) == 2 and v[0] in ("ShallowReactive", "Reactive", "Ref", "ShallowRef"):
                return value(v[1], depth + 1)
            return [value(x, depth + 1) for x in v]
        if isinstance(v, dict):
            return {k: value(x, depth + 1) for k, x in v.items()}
        return v
    return value(0)


def cawst_resource(page):
    """(title, English Word file address, English PDF address) of one CAWST resource page ("" when it has none)."""
    data = nuxt_data(page).get("data", {})
    record = next((v.get("data") for k, v in data.items() if k.startswith("sanity-") and isinstance(v, dict)), None)
    if not record:
        raise ValueError("the page has no resource record")
    assets = [a for a in record.get("assets") or [] if isinstance(a, dict) and a.get("localeCode") == "en"]

    def first(ext):
        """The address of the first English file with this ending."""
        return next((a["url"] for a in assets if str(a.get("filename", "")).lower().endswith(ext) and a.get("url")),
                    "")
    return record.get("title") or "", first(".docx"), first(".pdf")


def docx_paragraphs(data):
    """(paragraphs [(style, text)], every word of the file) of a Word file: the paragraphs of its main text with their
    style names (Title, Heading1 ...), and all the text of the document, its headers and its footers (where CAWST
    prints its licence line)."""
    z = zipfile.ZipFile(io.BytesIO(data))
    every, paragraphs = [], []
    for name in z.namelist():
        if re.fullmatch(r"word/(document|header\d*|footer\d*)\.xml", name):
            xml = z.read(name).decode("utf-8", "replace")
            for p in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):   # runs of one paragraph join with no space
                every.append(html.unescape("".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", p))))
            if name == "word/document.xml":
                for p in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):
                    style = re.search(r'<w:pStyle w:val="([^"]+)"', p)
                    text = html.unescape("".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", p))).strip()
                    if text:
                        paragraphs.append((style.group(1) if style else "", text))
    return paragraphs, " ".join(" ".join(every).split())


def paragraphs_html(paragraphs):
    """The HTML of Word paragraphs: Heading1 as <h2>, Heading2 as <h3>, lower headings as <h4>, list paragraphs as
    list items, tables of contents left out, the rest as paragraphs."""
    out, in_list = [], False
    for style, text in paragraphs:
        if style.startswith("TOC"):
            continue
        is_item = style.startswith("List")
        if in_list and not is_item:
            out.append("</ul>")
            in_list = False
        words = html.escape(text)
        if style == "Heading1":
            out.append(f"<h2>{words}</h2>")
        elif style == "Heading2":
            out.append(f"<h3>{words}</h3>")
        elif re.fullmatch(r"Heading[3-9]", style):
            out.append(f"<h4>{words}</h4>")
        elif is_item:
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{words}</li>")
        else:
            out.append(f"<p>{words}</p>")
    if in_list:
        out.append("</ul>")
    return "".join(out)


def split_chapters(paragraphs, smallest=400):
    """[(title, paragraphs)] of a manual split at its Heading1 paragraphs (what comes before the first one is "Front
    matter"); a piece shorter than smallest characters is joined to the one before it."""
    pieces = [["Front matter", []]]
    for style, text in paragraphs:
        if style == "Heading1":
            pieces.append([text, []])
        pieces[-1][1].append((style, text))
    out = []
    for title, paras in pieces:
        size = sum(len(t) for _s, t in paras)
        if out and size < smallest:
            out[-1][1].extend(paras)
        elif paras:
            out.append([title, paras])
    return [(t, p) for t, p in out]


def cawst_book(name, work, cache=None, left_out=None, limit=None):
    """One CAWST book (CAWST_BOOKS): each resource page is read for its English Word file, whose licence line must be
    the one the entry names (and no non-commercial words); a fact sheet is one page, a manual one page per chapter.
    None when nothing could be read (the reasons in left_out)."""
    import build_textbooks as B
    left_out = left_out if left_out is not None else []
    spec = CAWST_BOOKS[name]
    licence = spec["licence"]
    book = K.new_book(f"{PREFIX}_{name}", spec["title"], spec["subject"], GROUP, CAWST_PUBLISHER, licence,
                      CC_URLS[licence], f"{CAWST_SITE}/en/resources/{spec['resources'][0]}", spec["description"],
                      f"© CAWST. {CAWST_NOTE}Licensed under {licence} ({CC_URLS[licence]}); credit: CAWST, "
                      f"www.cawst.org. {SURVIVAL_NOTE}", country="Canada", published=spec["published"],
                      changes="its Word file's text made into web pages (a fact sheet or a chapter per page), "
                              "headings and lists kept; drawings and photographs left out")
    originals = []
    for resource in spec["resources"]:
        page_url = f"{CAWST_SITE}/en/resources/{resource}"
        if limit and len(book.pages) >= limit:
            break
        if not K.readable(page_url, cache):
            left_out.append({"title": page_url, "reason": "The site's robots.txt does not allow reading this page."})
            continue
        try:
            title, docx_url, pdf_url = cawst_resource(B.fetch(page_url, cache))
        except (ValueError, KeyError, TypeError) as e:
            left_out.append({"title": page_url, "reason": f"Its page could not be read ({e})."})
            continue
        if not docx_url:
            left_out.append({"title": title or page_url, "reason": "CAWST offers no Word copy of it, and programs may "
                             "not read its PDF (cdn.sanity.io robots.txt)."})
            continue
        if not K.readable(docx_url, cache):
            left_out.append({"title": title, "reason": "The robots.txt of its file's site does not allow reading it."})
            continue
        paragraphs, words = docx_paragraphs(B.fetch(docx_url, cache, binary=True))
        if not re.search(CC_TEXTS[licence], words) or re.search(NOT_COMMERCIAL, words):
            left_out.append({"title": title, "reason": f"Its file does not print the {licence} licence line that was "
                             "checked (or it names a non-commercial licence)."})
            continue
        originals += [{"url": page_url}, {"url": docx_url}] + ([{"url": pdf_url}] if pdf_url else [])
        if spec["split"]:
            for chapter, paras in split_chapters(paragraphs):
                number = len(book.pages) + 1
                book.pages.append(B.Page(f"part-{number}-{B.slug(chapter, 40)}", chapter, paragraphs_html(paras),
                                         number, ""))
                if limit and len(book.pages) >= limit:
                    break
        else:
            number = len(book.pages) + 1
            body = paragraphs_html([(s, t) for s, t in paragraphs if s != "Title"])
            book.pages.append(B.Page(f"part-{number}-{B.slug(title, 40)}", title, body, number, ""))
    book.originals = originals
    return book if book.pages else None


def cawst_sign(name):
    """The weekly sign of a CAWST book: a fingerprint of the Word files its resource pages name now."""
    import build_textbooks as B
    found = []
    for resource in CAWST_BOOKS[name]["resources"]:
        found.append(cawst_resource(B.fetch(f"{CAWST_SITE}/en/resources/{resource}"))[1])
    return K.sha(found)


# ====================================================================== calling for help (surv-signals)

SIGNALS = [
    K.us_pdf(GROUP, name="pub_102_international_code_of_signals_1969", title="International Code of Signals (Pub. "
             "102, 1969 edition, US Naval Oceanographic Office)", subject="Distress signals and signalling",
             publisher="US Naval Oceanographic Office (now the National Geospatial-Intelligence Agency)",
             archive="pub-102", published="1969", military=True, work="a work of the US Navy",
             version="1969 edition, United States edition (Internet Archive item pub-102, its text copy)",
             description="The international book of signals for ships and for anyone signalling to ships or "
                         "aircraft: signalling by flags, flashing light, sound and radio, the Morse code and the "
                         "phonetic alphabet, the single-letter and two-letter signals, the medical signal code (for "
                         "getting medical advice at sea), and the distress and lifesaving signals, including the "
                         "signals survivors on the ground show to aircraft.",
             notice=dated(1969, "radiotelegraph distress watches and some procedures have changed (ships now use "
                                "satellite distress systems); the distress, lifesaving and Morse signals are "
                                "unchanged. The current edition is published by the National Geospatial-"
                                "Intelligence Agency.") + " " + SURVIVAL_NOTE),
    K.us_pdf(GROUP, name="army_tm_11_459_morse_code_1957", title="International Morse Code: Instruction (Army TM "
             "11-459, 1957)", subject="Learning Morse code", publisher="Department of the Army",
             archive="Tm11-4591957", published="1957-09-17", military=True,
             version="17 September 1957 (Internet Archive item Tm11-4591957, its text copy)",
             description="The Army's course for teaching International Morse code by sound: the code as dits and "
                         "dahs (never counted dots and dashes), the timing of characters and spaces, teaching "
                         "methods and practice schedules, checking a student's progress, and sending with a key.",
             notice=dated(1957, "its equipment is old, but the code and the way of learning it by sound are the "
                                "same today; Morse can be sent by sound, light or radio.") + " " + SURVIVAL_NOTE),
]

# ====================================================================== long-term food (surv-food)

YEARBOOK_NOTICE = ("A Yearbook of Agriculture of the US Department of Agriculture, a US government work (public "
                   "domain), read from the National Agricultural Library's scan on the Internet Archive (the "
                   "machine-read text has the scanner's mistakes). Published in {year}: the pesticides and other "
                   "chemicals it names may now be banned or restricted, and its prices, programmes and nutrition "
                   "advice are of its time; follow today's labels and the current Dietary Guidelines. ")


def yearbook(name, title, archive, year, description):
    """One Yearbook of Agriculture (the National Agricultural Library's scan, item yoa<year>)."""
    return K.us_pdf(GROUP, name=name, title=title, subject="Food and agriculture",
                    publisher="US Department of Agriculture", archive=archive, published=str(year),
                    version=f"{year} edition (Internet Archive item {archive})", description=description,
                    notice=YEARBOOK_NOTICE.format(year=year) + SURVIVAL_NOTE)


FOOD = [
    yearbook("usda_yearbook_1969_food_for_us_all", "Food for Us All: The Yearbook of Agriculture 1969", "yoa1969",
             1969, "The USDA's yearbook for families: growing food at home, buying it, storing it, preserving it "
                   "(canning, freezing and drying), cooking and nutrition, and feeding a family on little money."),
    yearbook("usda_yearbook_1966_protecting_our_food", "Protecting Our Food: The Yearbook of Agriculture 1966",
             "yoa1966", 1966, "How food is kept safe from farm to table: plant and animal diseases and pests, "
                              "storage pests, food spoilage, inspection, and food safety at home."),
    yearbook("usda_yearbook_1959_food", "Food: The Yearbook of Agriculture 1959", "yoa1959", 1959,
             "The USDA's yearbook on nutrition: what each nutrient does, the needs of children, adults and older "
             "people, diets, and food habits."),
    yearbook("usda_yearbook_1939_food_and_life", "Food and Life: The Yearbook of Agriculture 1939", "yoa1939", 1939,
             "The USDA's 1939 yearbook on human nutrition and animal feeding: the food needs of people, diets at "
             "low cost, and the nutrition of livestock."),
    K.us_pdf(GROUP, name="usda_stored_grain_insects_1962", title="Stored-Grain Insects and Their Control (USDA, "
             "1962)", subject="Keeping stored grain", publisher="US Department of Agriculture",
             archive="usda-stored-grain-insects-1962", published="1962-01",
             version="1962 edition (Internet Archive item usda-stored-grain-insects-1962, its text copy)",
             description="Recognising and controlling the weevils, moths and beetles that damage stored grain and "
                         "grain products: each insect, keeping bins clean, drying and cooling grain, and inspecting "
                         "it.",
             notice=dated(1962, "the fumigants and insecticides it names are now banned or restricted (some, such as "
                                "carbon tetrachloride, are poisons); use only products labelled for the use today, "
                                "and keep its clean-bin, drying and cooling methods.") + " A work of the US "
                    "government (public domain). " + SURVIVAL_NOTE),
]

# ====================================================================== for a blind person (surv-blind)

PRE_1978 = "Public domain (published in the US without a copyright notice before 1978)"
PRE_1978_PAGE = "https://www.copyright.gov/title17/92appa.html"
PRE_1978_TEXT = (r"does not provide copyright protection for any work that goes into the public domain before "
                 r"January 1, 1978")
# The front pages of the copy must name Illinois and must claim no copyright (checked at every build).
ERIC_FRONT = r"(?is)^(?!.*(?:copyright|copyrighted|©|\(c\)\s*19\d\d)).*illinois"
ALLOWED = {PRE_1978: "open"}
BLIND = [dict(
    K.us_pdf(GROUP, name="eric_daily_living_skills_visually_impaired_1974", title="Daily Living Skills: A Manual "
             "for Educating Visually Impaired Students (Illinois, 1974)", subject="Daily living skills for blind "
             "children", publisher="Illinois Office of the Superintendent of Public Instruction, Instructional "
             "Materials Center (federal grant of the Bureau of Education for the Handicapped)",
             archive="ERIC_ED098776", published="1974", version="1974 (Internet Archive item ERIC_ED098776, ERIC's "
             "scan)",
             description="A manual for teachers and parents on teaching blind and partially sighted children the "
                         "skills of daily life, with objectives by age: recreation and sports (with audible balls "
                         "and sighted guides), practical skills (household items and outdoor tools, pets, keeping a "
                         "room in order, preparing food, money and budgets), self-care (clothing care, dressing, "
                         "hygiene, eating, sewing) and social skills, with lists of materials and sample evaluation "
                         "forms.",
             notice=dated(1974, "its words for blindness, its addresses and its list of materials and suppliers "
                                "are of its time; the methods still teach well.") + " Published in the United "
                    "States in 1974 without a copyright notice, so in the public domain (works that went into the "
                    "public domain before 1978 stay there); read from ERIC's scan on the Internet Archive (the "
                    "machine-read text has the scanner's mistakes). " + SURVIVAL_NOTE),
    licence=PRE_1978, licence_url=PRE_1978_PAGE, licence_page=PRE_1978_PAGE, licence_text=PRE_1978_TEXT,
    pdf_licence_text=ERIC_FRONT)]

# ====================================================================== lawful civilian firearms and archery

ARMS = [
    K.us_pdf(GROUP, name="usmc_mcrp_3_01a_rifle_marksmanship", title="Rifle Marksmanship (Marine Corps MCRP 3-01A)",
             subject="Rifle marksmanship and safe handling", publisher="US Marine Corps",
             archive="rifle-marksmanship-mcrp-3-01-a_202510", military=True, work="a work of the US Marine Corps",
             version="Internet Archive item rifle-marksmanship-mcrp-3-01-a_202510", cut_explosives=True,
             description="The Marine Corps' marksmanship manual: the weapons safety rules, the rifle's parts, "
                         "loading and unloading, clearing stoppages, the fundamentals of marksmanship (positions, "
                         "aiming, breath and trigger control), zeroing, the effects of weather, and range "
                         "practice.",
             notice=FIREARM_NOTE + " " + SURVIVAL_NOTE),
    K.us_pdf(GROUP, name="army_tc_3_22_9_rifle_carbine_2016", title="Rifle and Carbine (Army TC 3-22.9, 2016)",
             subject="Rifle marksmanship and safe handling", publisher="Department of the Army",
             archive="tc-3-22.9-rifle-and-carbine-2016", published="2016-05", military=True, cut_explosives=True,
             version="May 2016 (Internet Archive item tc-3-22.9-rifle-and-carbine-2016)",
             description="The Army's marksmanship manual for the M4 carbine and M16 rifle: safe handling and "
                         "clearing, how the rifle works, aiming devices, the fundamentals of stability, aim, "
                         "control and movement, zeroing, ballistics, and drills. It is written for military rifles: "
                         "their burst and automatic fire and military optics and lasers are not part of a "
                         "civilian rifle; it teaches no modification of a firearm (its ammunition appendix only "
                         "names the Army's training-cartridge kit).",
             notice=FIREARM_NOTE + " " + SURVIVAL_NOTE),
    K.us_pdf(GROUP, name="army_tc_3_23_35_pistol_2017", title="Pistol (Army TC 3-23.35, 2017)",
             subject="Pistol marksmanship and safe handling", publisher="Department of the Army",
             archive="tc-3-23.35-pistol-2017", published="2017-05", military=True, cut_explosives=True,
             version="May 2017 (Internet Archive item tc-3-23.35-pistol-2017)",
             description="The Army's pistol manual: safe handling, how a service pistol works, holsters, the "
                         "fundamentals of stability, aim, control and movement, malfunctions and drills, "
                         "ammunition and ballistics, and qualification.",
             notice=FIREARM_NOTE + " " + SURVIVAL_NOTE),
    K.us_pdf(GROUP, name="army_fm_23_5_m1_rifle_1951", title="U.S. Rifle, Caliber .30, M1 (Army FM 23-5, 1951)",
             subject="The M1 rifle: care and marksmanship", publisher="Department of the Army",
             archive="fm-23.5-u.s.-rifle-caliber-.30-m1-1951", published="1951-10", military=True,
             cut_explosives=True, version="October 1951 (Internet Archive item fm-23.5-u.s.-rifle-caliber-.30-m1-1951)",
             description="The Army's manual of the M1 Garand rifle (sold to civilians through the Civilian "
                         "Marksmanship Program): taking it apart and putting it together for cleaning, care and "
                         "cleaning, how it works, stoppages, marksmanship training, range practice, advice to "
                         "instructors and safety precautions.",
             notice=dated(1951, "an old manual, kept for its care and marksmanship teaching.") + " " + FIREARM_NOTE
                    + " " + SURVIVAL_NOTE),
    K.us_pdf(GROUP, name="army_tm_9_285_shotguns_1942", title="Shotguns, All Types (War Department TM 9-285, 1942)",
             subject="Shotguns: operation and care", publisher="War Department", archive="TM9-285",
             published="1942-09-21", military=True, cut_explosives=True,
             version="21 September 1942 (Internet Archive item TM9-285)",
             description="The War Department's manual of the commercial shotguns of its day (single and double "
                         "barrel, pump and semi-automatic): how each works, operation, care and cleaning, and "
                         "fixing malfunctions.",
             notice=dated(1942, "an old manual of the shotguns of its day; follow your own gun's owner's manual.")
                    + " " + FIREARM_NOTE + " " + SURVIVAL_NOTE),
    old_book(GROUP, "thompson_witchery_of_archery_1878", "The Witchery of Archery (Maurice Thompson, 1878)",
             "Archery and bow hunting", "Maurice Thompson (Charles Scribner's Sons)", "witcheryofarcher00thomuoft",
             1878, "Maurice Thompson's book that revived archery in America: bows and arrows, shooting, and hunting "
                   "small game and birds with the bow, with the author's stories.",
             note="Published in {year}: hunting laws, seasons and ethics have changed (bowhunter education is now "
                  "required in many states, and many of the birds it hunts are protected).",
             notice=FIREARM_NOTE.replace("treat every gun as loaded, store guns unloaded and locked (the VA's safe "
                                         "storage pages: surv:va_lethal_means_safe_storage), and take a firearm "
                                         "safety or hunter education course. A military manual's combat and "
                                         "automatic-fire parts are for the armed forces. Nothing here is about "
                                         "making, converting or suppressing firearms.",
                                         "and take a bowhunter education course.")),
]
VA_REACH = "https://www.va.gov/reach/lethal-means/"
VA_PAGES = [VA_REACH, VA_REACH + "cable-gun-lock/", VA_REACH + "lock-box/", VA_REACH + "gun-safe/"]
BLM_SHOOTING = "https://www.blm.gov/programs/recreation/recreation-activities/recreational-shooting"
BLM_PAGES = [BLM_SHOOTING, BLM_SHOOTING + "/shooting-ranges"]
ARMS_GUIDES = [
    X.page_list_book(GROUP, "va_lethal_means_safe_storage", "Storing firearms safely: cable locks, lock boxes and "
                     "gun safes (US Department of Veterans Affairs)", "Safe firearm storage",
                     "US Department of Veterans Affairs", VA_PAGES,
                     r"^https://www\.va\.gov/reach/lethal-means/(cable-gun-lock/|lock-box/|gun-safe/)?$",
                     "The VA's lethal means safety pages, each whole: why storing a gun locked puts time and space "
                     "between a crisis and a permanent decision, how to fit a cable gun lock (free from any VA "
                     "facility, no paperwork), lock boxes and gun safes, and the Veterans Crisis Line.",
                     "A work of the US Department of Veterans Affairs (public domain). Edition: the pages as read on "
                     "the day in this book's version. " + FIREARM_NOTE,
                     units=[(r"lethal-means/$", "Secure your firearms"), (r".", "Storage options")]),
    X.page_list_book(GROUP, "blm_recreational_shooting", "Recreational target shooting on public lands (Bureau of "
                     "Land Management)", "Safe target shooting", "Bureau of Land Management (US Department of the "
                     "Interior)", BLM_PAGES,
                     r"^https://www\.blm\.gov/programs/recreation/recreation-activities/recreational-shooting"
                     r"(/shooting-ranges)?$",
                     "The BLM's pages on target shooting on public lands, each whole: where it is allowed, never "
                     "shooting from or over a road, a safe backstop, banned targets and rounds, fire danger, "
                     "carrying out targets and brass, and the BLM's shooting ranges.",
                     "A work of the Bureau of Land Management (public domain). Edition: the pages as read on the day "
                     "in this book's version; check the local BLM office for current restrictions. " + FIREARM_NOTE,
                     units=[(r"ranges", "Shooting ranges"), (r".", "Recreational shooting")]),
]

# ====================================================================== power (surv-power)

USFA_BATTERIES = "https://www.usfa.fema.gov/prevention/home-fires/prevent-fires/batteries/"
POWER_GUIDES = [X.page_list_book(
    GROUP, "usfa_battery_fire_safety", "Lithium-ion battery fire safety (US Fire Administration)",
    "Battery fire safety", "US Fire Administration (FEMA)", [USFA_BATTERIES],
    r"^https://www\.usfa\.fema\.gov/prevention/home-fires/prevent-fires/batteries/$",
    "The US Fire Administration's page on battery fire safety, whole: choosing certified products, safe charging "
    "and storing, the warning signs of a failing lithium-ion battery (odour, colour change, heat, swelling, leaks, "
    "noises), recycling, and getting out quickly. It applies to power banks, phones and braille notetakers.",
    "From the US Fire Administration (FEMA): a US government work (public domain). Edition: the page as read on the "
    "day in this book's version. In a fire, get out and call 911. " + SURVIVAL_NOTE,
    content=(r'<div class="col-12 col-lg-9( mb-5)?">', r'<footer id="footer">'))]

# ====================================================================== Kiwix libraries (labels only)

KIWIX = "https://library.kiwix.org/"
KIWIX_LABELS = {
    "appropedia_en_all": "CC BY-SA 4.0 (Appropedia Foundation)",
    "energypedia_en_all": "CC BY-SA 4.0 (energypedia)",
    "irp.fas.org_en_military-medicine": "public domain (US military manuals, the Federation of American Scientists' "
                                        "copy)",
}

# ====================================================================== the braille emergency set (surv-braille)

BRAILLE_KEY = f"{PREFIX}:braille_emergency_set"
BRAILLE_FORMATS = {BS.FILES[0]: "Braille Ready File: Unified English Braille, contracted (grade 2), 40 cells by 25 "
                                "lines, with a contents page and page numbers, ready to emboss",
                   BS.FILES[1]: "Plain text (UTF-8), the same pages in print",
                   BS.FILES[2]: "Word document, the same pages with headings"}


def braille_book(name, work, cache=None, left_out=None, limit=None):
    """The braille emergency set as a library book: one page per part of its text (braille_set.book_parts). Its
    embosser files are added to the release by SurvivalCollection.build. Nothing is downloaded."""
    import build_textbooks as B
    meta, blocks = BS.read_source()
    book = K.new_book(f"{PREFIX}_braille_emergency_set", "Braille emergency set: the most important pages, ready to "
                      "emboss", "Emergency pages in braille", GROUP, "Digital Accessibility Toolkit (a selection of "
                      "public-domain and openly licensed texts)", CC_BY_SA_4, CC_URLS[CC_BY_SA_4], X.TOOLKIT_REPO,
                      "About 70 braille pages to emboss and keep for when services stop: distress signals, signals "
                      "to aircraft, the Morse code and the phonetic alphabet, NOAA Weather Radio; first aid (CPR, "
                      "choking, severe bleeding with tourniquet and wound packing, burns, broken bones, "
                      "anaphylaxis, stroke, heat illness, hypothermia and frostbite, emergency childbirth); making "
                      "water safe (CDC and CAWST); food safety after a power cut and botulism; fire, shelter, "
                      "carbon monoxide and battery safety; coping after a disaster, safe firearm storage and help "
                      "lines. Every part names its source; the last part lists every source and licence. The "
                      "release has it as a braille file (BRF, UEB contracted, 40 by 25), plain text and Word.",
                      "A selection of public-domain works of the US government, NHS pages under the Open Government "
                      "Licence v3.0 and CAWST fact sheets under CC BY-SA 4.0 (so the set as a whole is shared under "
                      "CC BY-SA 4.0); the selection, notes and layout are CC0. Each source and its licence are named "
                      "at the end of its part and on the last page. " + SURVIVAL_NOTE,
                      changes="short parts of the sources gathered, some shortened, with transcriber's notes; laid "
                              "out for braille")
    for number, (title, body) in enumerate(BS.book_parts(meta, blocks), 1):
        if limit and len(book.pages) >= limit:
            break
        book.pages.append(B.Page(f"part-{number}-{B.slug(title, 40)}", title, body, number, ""))
    book.published = "2026-11"
    book.version = "edition of November 2026"
    return book


def braille_sign(name):
    """The weekly sign of the braille set: a fingerprint of its text and of its three files."""
    parts = [open(BS.SOURCE, encoding="utf-8").read()]
    for f in BS.FILES:
        path = os.path.join(BS.FOLDER, f)
        parts.append(K.sha(open(path, "rb").read().hex()) if os.path.exists(path) else "")
    return K.sha(parts)


# ====================================================================== the index

def keys_of(entries):
    """("key", key, title) index entries of this module's books."""
    return [("key", f"{PREFIX}:{e['name']}", e["title"]) for e in entries]


SECTIONS = [
    ("Start here", "This heading gathers what a household and a community would need if services stopped for a "
     "long time: medicine without hospitals, water, food, making and fixing, power, navigation, communications, "
     "living as a blind person, rebuilding a community, and lawful arms and hunting. Most of the books are in other "
     "collections of the library and are listed here by key; the books new in this heading are marked by their "
     "key surv:. Call for help first whenever you can, and take a first aid course.", [
         ("key", BRAILLE_KEY, "Braille emergency set: the most important pages, ready to emboss (BRF, text and "
                              "Word files in the release)"),
         ("word", "survival", "Every book of this heading (request word)"),
         ("word", "surv-braille", "The braille emergency set (request word)")]),
    ("1. Medicine without hospitals", "First aid, remote and long-term care, childbirth, teeth, medicines and the "
     "mind, for when professional care is hours or days away.", keys_of(MEDICINE) + [
         ("key", "firstaid:nhs_emergency_first_aid", "First aid for emergencies and injuries (NHS)"),
         ("key", "firstaid:cdc_heat_cold", "Heat and cold illness (CDC)"),
         ("key", "firstaid:cdc_bites_ticks", "Animal bites, rabies and ticks (CDC)"),
         ("key", "firstaid:cdc_yellow_book", "Travel health: the CDC Yellow Book"),
         ("key", "firstaid:army_st_31_91b_special_forces_medical", "Special Forces Medical Handbook (ST 31-91B)"),
         ("key", "pdf:army_fm_4_25_11_first_aid", "First Aid (Army FM 4-25.11)"),
         ("key", "pdf:navy_hospital_corpsman", "Hospital Corpsman (US Navy course)"),
         ("key", "rmed:index", "Remote and long-term care medicine: its own guide"),
         ("word", "remote-medicine", "Ship's medicine, prolonged care, psychological first aid, home nursing "
                                     "(request word)"),
         ("word", "wilderness-first-aid", "Wilderness first aid: TB MED 505, 507, 508 and park safety (request "
                                          "word)"),
         ("key", "firstaid:emergency_childbirth_self_help", "Emergency Childbirth (civil defence, 1960s)"),
         ("word", "midwifery", "Pregnancy, birth and after-birth care (request word)"),
         ("word", "dental-care", "Dental care (request word)"),
         ("word", "dspace", "The WHO Model List of Essential Medicines, 23rd list, 2023 (request word)"),
         ("word", "medicines", "The official labels of medicines (request word)"),
         ("word", "mental-health", "Mental health books (request word)"),
         ("key", "skill:accp_md0554_tactical_combat_casualty_care_and_wound_treatmen", "Tactical Combat Casualty "
                 "Care and Wound Treatment (Army correspondence course MD0554)"),
         ("link", "Military Medicine (Kiwix library irp.fas.org_en_military-medicine)", KIWIX,
          "US military medical manuals as the Federation of American Scientists published them; public domain; in "
          "the Toolkit's Kiwix list"),
         ("link", "Hesperian: Where There Is No Doctor and its other books", "https://hesperian.org/",
          "non-commercial terms, and a digital copy needs Hesperian's written permission; fetch it yourself")]),
    ("2. Water and sanitation", "Finding, treating and storing water, wells, latrines and hygiene.",
     keys_of([{"name": n, "title": s["title"]} for n, s in CAWST_BOOKS.items()]) + [
         ("key", "outcook:cdc_emergency_water", "Making water safe in an emergency (CDC)"),
         ("key", "outcook:ready_food_water_power", "Food, water and power outages (Ready.gov)"),
         ("key", "outcook:epa_emergency_water", "Emergency disinfection of drinking water (EPA, personal use only)"),
         ("key", "hfill:army_tm_5_700_field_water_supply_1961", "Field Water Supply (Army TM 5-700, 1961)"),
         ("key", "skill:army_tb_med_577_field_water_supplies_2010", "Field water supplies (Army TB MED 577)"),
         ("key", "skill:army_fm_5_484_well_drilling_operations_1994", "Well drilling operations (Army FM 5-484)"),
         ("key", "apt:pc_wells_construction_1982", "Wells Construction (Peace Corps)"),
         ("key", "apt:pc_water_purification_sewage_1979", "Water purification and sewage (Peace Corps)"),
         ("key", "apt:usda_sanitary_privy_1911", "The sanitary privy (USDA, 1911)"),
         ("key", "homestead:epa_private_wells_septic", "Private wells and septic systems (EPA)"),
         ("key", "outcook:army_tc_4_02_3_field_hygiene", "Field Hygiene and Sanitation (Army TC 4-02.3)"),
         ("word", "apt-water", "Water, wells and sanitation manuals of the appropriate technology collection "
                               "(request word)"),
         ("word", "water-purification", "Water purification books of the homestead fill-ins (request word)"),
         ("link", "CAWST: Introduction to Rainwater Harvesting manual and other files",
          "https://washresources.cawst.org/en", "files only in PDF, which programs may not read there; open them "
                                                "in a browser")]),
    ("3. Long-term food", "Growing, keeping, preserving and gathering food for months and years.", keys_of(FOOD) + [
         ("word", "seed-saving", "Seed saving (request word)"),
         ("word", "butchering", "Butchering and curing meat (request word)"),
         ("word", "pub:usda_farmers_bulletins", "USDA Farmers' Bulletins by decade (request word)"),
         ("word", "homestead", "Homesteading and small livestock (request word)"),
         ("word", "ctrade-bees", "Beekeeping (request word)"),
         ("key", "preserve:index", "Home food preserving: its own guide"),
         ("key", "preserve:cdc_botulism", "Botulism (CDC)"),
         ("key", "forage:index", "Foraging: its own guide"),
         ("key", "gamefish:index", "Game and fish: its own guide"),
         ("word", "pc-agriculture", "Peace Corps farming manuals (request word)"),
         ("key", "outcook:cdc_food_power_outage", "Food safety after a power outage (CDC)")]),
    ("4. Making and fixing", "Blacksmithing, machine work, welding, engines, trades and crafts.", [
         ("word", "blacksmithing", "Blacksmithing (request word)"),
         ("key", "apt:drew_farm_blacksmithing_1904", "Farm Blacksmithing (1904)"),
         ("key", "skill:army_tm_10_440_blacksmith_and_welder_1941", "Blacksmith and Welder (Army TM 10-440)"),
         ("key", "make:index", "Home manufacturing: its own guide"),
         ("key", "rate:index", "Navy rate training manuals: Steelworker, Builder, Construction Mechanic, Engineman"),
         ("key", "trade:index", "Trades and workplace safety: its own guide"),
         ("key", "craft:brannt_soap_candles_1888", "Soap and candles (1888)"),
         ("key", "craft:binns_potters_craft_1910", "The Potter's Craft (1910)"),
         ("word", "craft-trades", "Leather, tanning, glass and clothing (request word)"),
         ("word", "fibre-crafts", "Baskets, nets and fibre (request word)"),
         ("key", "build:fpl_wood_handbook", "Wood Handbook (Forest Products Laboratory)"),
         ("word", "approtech", "Appropriate technology and village skills (request word)"),
         ("link", "Appropedia (Kiwix library appropedia_en_all)", KIWIX,
          "appropriate technology wiki, CC BY-SA 4.0; in the Toolkit's Kiwix list")]),
    ("5. Power off the grid", "Small wind, water and solar power, generators, batteries and their safety.",
     keys_of(POWER_GUIDES) + [
         ("word", "backup-power", "Backup power and electrical books (request word)"),
         ("word", "solar", "Solar power guides (request word)"),
         ("key", "power:doe_small_wind", "Small wind electric systems (DOE)"),
         ("key", "power:doe_hydropower_basics", "Hydropower basics (DOE)"),
         ("key", "power:army_fm_5_424_electrical_systems_1997", "Theater of operations electrical systems (FM 5-424)"),
         ("key", "power:wikibooks_battery_power", "Battery Power (Wikibooks)"),
         ("key", "outcook:cdc_carbon_monoxide", "Carbon monoxide: generators and stoves outdoors only (CDC)"),
         ("link", "energypedia (Kiwix library energypedia_en_all)", KIWIX,
          "solar home systems, mini-grids, micro-hydro and cookstoves, CC BY-SA 4.0; in the Toolkit's Kiwix list")]),
    ("6. Navigation without GPS", "Maps, compass, the stars and the sea.", [
         ("key", "pdf:army_fm_3_25_26_map_reading", "Map Reading and Land Navigation (Army FM 3-25.26)"),
         ("key", "pdf:bowditch_american_practical_navigator_1914", "The American Practical Navigator (Bowditch, "
                                                                    "1914)"),
         ("key", "hfill:usaf_afm_51_40_air_navigation_1973", "Air Navigation (AFM 51-40)"),
         ("key", "hfill:army_tm_1_205_air_navigation_1940", "Air Navigation (Army TM 1-205)"),
         ("word", "star-navigation", "Star books and navigation (request word)"),
         ("key", "pdf:navy_quartermaster_1_c", "Quartermaster (US Navy course)"),
         ("link", "NGA: The American Practical Navigator (current edition) and Sight Reduction Tables Pub. 229 and "
                  "249", "https://msi.nga.mil/Publications/APN", "public domain, but the site did not answer on 28 "
                                                                   "November 2026; fetch it yourself")]),
    ("7. Communications", "Radio, Morse code, signals and weather alerts.", keys_of(SIGNALS) + [
         ("word", "radio", "Radio rules, question pools, emergency radio and military radio manuals (request word)"),
         ("key", "prep:nwr_stations", "NOAA Weather Radio stations and SAME codes"),
         ("key", "prep:nwr_guide", "NOAA Weather Radio guide"),
         ("key", "rate:navy_signalman_1_c_1984", "Signalman (US Navy rate training manual, 1984)"),
         ("link", "FM 21-60 Visual Signals (1987)", "https://archive.org/details/fm-21-60-visual-signals-1987",
          "most of its pages are drawings without words, so it is not built; open it in a browser")]),
    ("8. For a blind person", "Daily living, mobility and keeping devices charged and safe.", keys_of(BLIND) + [
         ("key", "vision:index", "Blind and low-vision living: its own guide"),
         ("word", "blind-daily-living", "Daily living books (request word)"),
         ("word", "blind-mobility", "Mobility books (request word)"),
         ("key", "blind:hew_head_start_children_visual_handicaps_1978", "Head Start guide for blind preschoolers "
                                                                        "(1978)"),
         ("key", f"{PREFIX}:usfa_battery_fire_safety", "Battery fire safety: power banks and notetakers"),
         ("key", "ready:aspr_at_risk_empower", "People who depend on electricity-powered medical devices (ASPR)")]),
    ("9. Community rebuilding", "Organising neighbours, mutual aid, teaching children, small business.", [
         ("key", "fema:index", "FEMA Independent Study courses: its own guide"),
         ("key", "gpo:fema_cert_basic_training_2019", "CERT Basic Training (FEMA)"),
         ("word", "fema-community", "FEMA community courses (request word)"),
         ("word", "pc-community", "Peace Corps community manuals (request word)"),
         ("word", "pc-business", "Bookkeeping for small businesses (request word)"),
         ("key", "teach:index", "Teaching and homeschooling: its own guide"),
         ("word", "pc-teaching", "Peace Corps teaching manuals (request word)"),
         ("link", "INEE Minimum Standards for Education: Preparedness, Response, Recovery (2024)",
          "https://inee.org/resources/inee-minimum-standards", "its site refuses programs with an anti-bot check; "
                                                               "open it in a browser")]),
    ("10. Lawful arms, hunting, trapping and fishing", "Safe storage, marksmanship and the care of lawfully owned "
     "guns and bows, hunting, trapping and fishing, and the laws. " + FIREARM_NOTE,
     keys_of(ARMS_GUIDES) + keys_of(ARMS) + [
         ("key", "gamefish:index", "Game and fish: field dressing, CWD, fish advisories"),
         ("key", "outdoors:fws_hunting_fishing", "Hunting and fishing (Fish and Wildlife Service)"),
         ("word", "trapping-tanning", "Old trapping and tanning books (request word)"),
         ("word", "us-code", "The US Code, with the federal firearm laws (18 U.S.C. chapter 44; 26 U.S.C. chapter "
                             "53) (request word)"),
         ("word", "state-laws", "State codes (request word)"),
         ("link", "ATF: Federal Firearms Regulations Reference Guide (P 5300.4) and State Laws and Published "
                  "Ordinances (P 5300.5)", "https://www.atf.gov/firearms/federal-firearms-regulations-reference-guide",
          "public domain, but atf.gov refuses programs; fetch it yourself"),
         ("link", "Hunting with the Bow and Arrow (Saxton Pope, 1923)", "https://www.gutenberg.org/ebooks/8084",
          "public domain; no dated copy could be checked, so it is not built; Project Gutenberg is in the Kiwix "
          "library")]),
]

INDEX = X.index_maker(PREFIX, GROUP, "Survival and rebuilding: a guide to the library", "Survival and rebuilding",
                      "A plain-words guide to everything in the library for when services stop for a long time: "
                      "medicine, water, food, making and fixing, power, navigation, communications, living as a "
                      "blind person, community rebuilding, and lawful arms and hunting, with the braille emergency "
                      "set.", SECTIONS)

MAKERS = {"index": INDEX, "braille_emergency_set": (braille_book, braille_sign)}
MAKERS.update({name: (cawst_book, cawst_sign) for name in CAWST_BOOKS})

PDFS = MEDICINE + SIGNALS + FOOD + BLIND + ARMS
GUIDES = ARMS_GUIDES + POWER_GUIDES
THEMES = {
    "surv-medicine": [f"{PREFIX}:{e['name']}" for e in MEDICINE],
    "surv-water": [f"{PREFIX}:{n}" for n in CAWST_BOOKS],
    "surv-signals": [f"{PREFIX}:{e['name']}" for e in SIGNALS],
    "surv-food": [f"{PREFIX}:{e['name']}" for e in FOOD],
    "surv-blind": [f"{PREFIX}:{e['name']}" for e in BLIND],
    "surv-lawful-arms": [f"{PREFIX}:{e['name']}" for e in ARMS_GUIDES + ARMS],
    "surv-power": [f"{PREFIX}:{e['name']}" for e in POWER_GUIDES],
    "surv-braille": [BRAILLE_KEY],
}


def _theme(word):
    """The keys of one theme word (the index first, so every theme carries the guide)."""
    return lambda: [f"{PREFIX}:index"] + THEMES[word]


WORDS = {word: _theme(word) for word in THEMES}
WORDS["survival"] = lambda: list(dict.fromkeys([f"{PREFIX}:index"] + [k for w in THEMES for k in THEMES[w]]))


class SurvivalCollection(K.Collection):
    """The collection of this heading: as every module's, and the braille emergency set's three embosser files are
    copied beside its book and listed in its manifest ("files", so the workflow uploads them to the release) and in
    its catalogue entry ("downloads")."""

    def build(self, keys, out_dir, cache=None, date=None, limit=None):
        """Build the keys (refs_kit.Collection.build), then add the braille set's files to its manifest."""
        import build_textbooks as B
        manifests = super().build(keys, out_dir, cache, date, limit)
        manifest = manifests.get(BRAILLE_KEY)
        if manifest and manifest.get("books") and not limit:
            downloads = []
            for name, words in BRAILLE_FORMATS.items():
                source = os.path.join(BS.FOLDER, name)
                if not os.path.exists(source):
                    manifest["left_out"].append({"title": name, "reason": "The file has not been made yet (python3 "
                                                 "textbooks/braille_set.py, with liblouis)."})
                    continue
                shutil.copy2(source, os.path.join(out_dir, name))
                manifest["files"].append(name)
                downloads.append({"file": name, "format": words, "url": f"{B.RELEASE}/{name}",
                                  "size": os.path.getsize(source), "sha256": B.file_sha256(source)})
            for entry in manifest["books"]:
                entry["downloads"] = downloads
            safe = re.sub(r"[^a-z0-9_-]+", "_", BRAILLE_KEY.lower())
            with open(os.path.join(out_dir, f"manifest-{safe}.json"), "w", encoding="utf-8") as f:
                json.dump(manifest, f, indent=1, ensure_ascii=False)
        return manifests


COLLECTION = SurvivalCollection(PREFIX, GROUP, guides=GUIDES, pdfs=PDFS, makers=MAKERS, words=WORDS)

LICENCE_LINES = {
    "surv_us_gov": "Works of the US government (17 U.S.C. 105; govinfo.gov's quotation checked at every build): the "
                   "Family Guide (1963), Pub. 102, the USDA yearbooks and grain bulletin, the VA, BLM and USFA pages; "
                   "archive.org, va.gov, blm.gov and usfa.fema.gov robots.txt allow them (checked 2026-11-28).",
    "surv_military": "TCCC Handbook (prints Distribution A in its text), TM 11-459, Pub. 102, MCRP 3-01A, TC 3-22.9, "
                     "TC 3-23.35 (Distribution Statement A), FM 23-5 and TM 9-285 (Internet Archive copies, most "
                     "marked Public Domain Mark): judged at every build by military_release.py.",
    "surv_cawst": "CAWST's terms (www.cawst.org/privacy-policy-and-terms): \"Part of the contents of this website, "
                  "including all downloadable or viewable material, are protected under Creative Commons licensing\" "
                  "(CC BY-SA 4.0). Each file prints its own line, checked in the Word file at every build: the 2018 "
                  "fact sheets \"licensed under a Creative Commons Attribution-ShareAlike 4.0 International License\", "
                  "the Biosand Filter Construction Manual \"Creative Commons Attribution Works 3.0 Unported "
                  "License\", the Latrine Construction Manual \"Creative Commons Attribution Works 4.0 International "
                  "License\". washresources.cawst.org's robots.txt allows the pages; cdn.sanity.io's forbids PDFs, so "
                  "the Word copies are read (checked 2026-11-28).",
    "surv_pre1978": "Daily Living Skills (Illinois, 1974): no copyright notice on its front pages (checked at every "
                    "build); a work published in the US without notice before 1978 went into the public domain, and "
                    "the 1976 Act \"does not provide copyright protection for any work that goes into the public "
                    "domain before January 1, 1978\" (Transitional and Supplementary Provisions, sec. 103, checked "
                    "on copyright.gov at every build).",
    "surv_old_books": "The Witchery of Archery (1878): published before 1931 (the Internet Archive's year checked at "
                      "every build).",
    "surv_braille": "The braille emergency set: public-domain US government texts, NHS pages under the Open "
                    "Government Licence v3.0 and CAWST fact sheets under CC BY-SA 4.0 (so the set is CC BY-SA 4.0); "
                    "the selection, notes and layout CC0. Each source is credited at the end of its part and on the "
                    "last page.",
    "surv_index": "The index (surv:index) is the toolkit's own facts and links, CC0.",
}

NOT_INCLUDED = [
    ("FM 21-60 Visual Signals (Department of the Army, 1987)", "Group A (Distribution A), but most of its pages are "
     "drawings of arm, flag and light signals without words, so the builder refuses it (it cannot be read aloud); "
     "the distress and ground-to-air signals are in Pub. 102 (built) and the braille emergency set. Link from the "
     "index. Index: https://archive.org/details/fm-21-60-visual-signals-1987"),
    ("The American Practical Navigator (Bowditch, Pub. 9, current edition) and Sight Reduction Tables Pub. 229 and "
     "Pub. 249 (NGA)", "Public domain, but msi.nga.mil answered 503 on 28 November 2026 (as it did before); the "
     "Internet Archive's later Bowditch copies are lending-library scans. The 1914 Bowditch is in the library. "
     "Retry later. Index: https://msi.nga.mil/Publications/APN"),
    ("IAU constellation charts (88 charts, IAU and Sky & Telescope)", "CC BY 4.0, but the chart page moved (the old "
     "address answers 404 and the archive copy 502), and they are pictures (of most use for tactile charts, a "
     "picture-pack task). Retry when the new page is found. Index: https://www.iau.org/"),
    ("Hunting with the Bow and Arrow (Saxton Pope, 1923)", "Public domain (published 1923), but the Internet "
     "Archive's copies carry no date the builder can check (one is a third-party repackage of the Project Gutenberg "
     "text with advertising links); Project Gutenberg (ebook 8084) is in the Kiwix library. Linked from the index. "
     "Index: https://www.gutenberg.org/ebooks/8084"),
    ("INEE Minimum Standards for Education: Preparedness, Response, Recovery (2024)", "Its licence line (CC BY-SA "
     "4.0) could not be confirmed in the file: inee.org answers programs with a Cloudflare check, which is not "
     "bypassed. The owner can fetch it by hand. Index: https://inee.org/resources/inee-minimum-standards"),
    ("ATF: Federal Firearms Regulations Reference Guide (P 5300.4) and State Laws and Published Ordinances, Firearms "
     "(P 5300.5)", "US government works, but atf.gov refuses programs (403, robots.txt too) and the Internet "
     "Archive's copies are lending scans: link-only for the owner. The firearm laws are in the US Code books (word "
     "us-code). Index: https://www.atf.gov/firearms/federal-firearms-regulations-reference-guide"),
    ("WHO Model List of Essential Medicines, 24th list, and Children's list (2025)", "Its IRIS record gives CC "
     "BY-NC-SA 3.0 IGO: non-commercial, so not group A and not for the sold Toolkit (the 23rd list of 2023 is "
     "already built, word dspace). Index: https://iris.who.int/handle/10665/382243"),
    ("CAWST files not built: Introduction to Rainwater Harvesting manual, Handwashing technical brief, Latrine fact "
     "sheets, Household Water Treatment in Emergencies technical brief, Chlorine Facts table, and documents by other "
     "organisations", "The rainwater manual is offered only as a PDF, which cdn.sanity.io's robots.txt forbids "
     "programs to read; the others name no Creative Commons licence in the file (only \"open content\" or nothing), "
     "and other organisations' documents keep their own terms. Index: https://washresources.cawst.org/en"),
    ("Appropedia, energypedia and Military Medicine Kiwix libraries (appropedia_en_all, energypedia_en_all, "
     "irp.fas.org_en_military-medicine)", "Not rebuilt: the owner's apps download them from the Kiwix catalogue. "
     "They get labels here (KIWIX_LABELS: CC BY-SA 4.0, CC BY-SA 4.0, public domain) and are listed in the index. "
     "Index: https://library.kiwix.org/"),
    ("Documents on making, converting or suppressing firearms, making ammunition, explosives, incendiaries and "
     "improvised weapons", "Left out by the owner's rule, even when public domain. The marksmanship manuals built "
     "here teach safe handling, care and shooting only; any part titled about explosives or grenades is cut. Index: "
     "https://www.atf.gov/"),
    ("NHS first aid pages on CPR, choking and severe bleeding", "nhs.uk now sends these addresses to St John "
     "Ambulance's site (copyright), so the braille set takes choking from the Army's First Aid (FM 4-25.11) and "
     "bleeding from the TCCC Handbook, and asks the reader to let the 911 dispatcher talk them through CPR. Index: "
     "https://www.nhs.uk/conditions/"),
    ("Ready.gov: Until Help Arrives", "www.ready.gov refuses programs (403, robots.txt too). Index: "
     "https://www.ready.gov/until-help-arrives"),
]


def main(argv=None):
    """The command line (see the module docstring)."""
    return K.main_for(COLLECTION, __doc__, argv)


if __name__ == "__main__":
    sys.exit(main())
