"""Construction plans and building resources: a top-level heading of the reference library (the owner's request of 28
November 2026), its own group "Construction plans and building resources". Keys: cplan:<name>, cplan:<set>:<piece>;
request words construction-plans (every key of this module) and the themes cplan-farm-plans, cplan-house-plans,
cplan-plan-books, cplan-storms, cplan-old-buildings and cplan-manuals.

The owner's decisions, in plain words:
  - Plans are kept as the ORIGINAL PDF: every book of this heading carries the publisher's PDF inside it (a link "The
    original PDF" on each plan's page opens it), next to the text pages. A PDF over ATTACH_LIMIT, or one that would
    make a book bigger than BOOK_BUDGET, is linked instead of carried (said on its page).
  - A scanned drawing with no text layer gets a page of text read by machine (OCR, with Tesseract, Apache-2.0, which
    the build machine installs: .github/workflows/textbooks.yml), marked OCR_MARK: "Text read by machine from the
    drawing; check measurements." For a scanned book on the Internet Archive its own OCR text is used instead.
  - Word files are preferable to PDFs (28 November 2026): every format a publisher offers is listed in the book's
    "originals" (Program Downloader's "Download original sources" reads them), a Word copy (DOCX, DOC, ODT, RTF)
    FIRST, then the PDF, then the rest (EPUB, the Internet Archive's OCR text); a book or plan with a .docx copy is
    built from it. Most of these publishers offer only PDFs (checked 2026-11-28).
  - Building codes are left out (NOT_INCLUDED says why); the 1920s Department of Commerce recommendations are kept as
    history, marked as not a code in force.
  - Only clearly redistributable sources (the research notes' group A): US government works, works published before
    1931, Canadian federal works published before 1929, Alberta's open licence, the University of Tennessee's own
    public-domain statement, CC BY-SA Wikibooks and WikiHouse. Everything else is a link or a row of NOT_INCLUDED.

What this module builds (the research notes' numbers in brackets):
  - cplan:index, the guide to the heading (the toolkit's own facts and links, CC0, nothing downloaded): the new books
    AND what the library already had on building, by key (Army carpentry and masonry, the Seabee rate manuals, the
    Army correspondence courses, the trade books, earth building, the ADA standards, Wikibooks carpentry, ...), so
    nothing is downloaded twice;
  - plan sets, each a book of many plans, every plan with its original PDF:
      cplan:usda_plans:<theme>  the USDA Cooperative Farm Building Plan Exchange leaflets and other USDA plan
                                publications on the Internet Archive (A1), by theme; "houses" is the cabins and the
                                Forest Products Laboratory's low-cost houses (A33);
      cplan:ut_plans:<1-6>      the University of Tennessee Extension Plan File (A8), from its WordPress media list;
      cplan:ndsu_plans:<group>  NDSU's copies of the USDA plan-exchange plans (4-digit numbers only, A9) that the
                                Tennessee file does not have;
      cplan:bthl:<01-70>        house-plan and farm-building catalogues published before 1931 in the Building
                                Technology Heritage Library on the Internet Archive (A24);
      cplan:nps_preservation_briefs, cplan:nps_tech_notes (A13, A14), cplan:habs:<log-houses|barns> (A30, the
                                Library of Congress's data pages), cplan:fs_facilities (A29), cplan:scs_engineering
                                (A16);
  - single books, each with its PDF: USDA plan catalogues and farmhouse plan booklets (A3, A4), Wood-Frame House
    Construction (A5), the prefabricated-house manual (A6), the deck guide (A7), FEMA safe rooms and coastal
    construction (A10-A12), the Department of Commerce building and housing series (A15), DOE's Standard Work
    Specifications (A17), Army print reading and carpentry (A19, A20, judged by the release rule military_release.py),
    the Cyclopedia of Architecture, Carpentry and Building (A21), old cabin, barn, greenhouse and steel-square books
    (A22, A23), The Boy Mechanic and Shop Notes (A25), Distinguished Small Houses (A26), Alberta's farm-structure
    guides (A31), Canadian farm buildings before 1929 (A32) and two Unified Facilities Criteria (A34);
  - Wikibooks Straw Bale Construction, Plumbing and Do-It-Yourself (A27, share-alike) and WikiHouse Skylark's guide
    (A28, share-alike).
The USDA Farmers' Bulletins on buildings (A2) are already in the library, by decade (pub:usda_farmers_bulletins), so
they are listed by reference; only Farmhouse Plans (Farmers' Bulletin 1738) is built here, for its drawings.

Every request obeys robots.txt and its Crawl-delay (build_textbooks.fetch), one request at a time; a site that shuts
out AI companies' readers is not read (refs_kit.Collection checks it). Nothing here logs in or passes a check.

Run from the repository's folder:
  python3 textbooks/construction_plans.py cplan:index --out build/textbooks
  python3 textbooks/construction_plans.py cplan:usda_plans:houses --out build/textbooks --limit 3
  python3 textbooks/construction_plans.py --list construction-plans
"""

import hashlib
import html
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import practical_index as X  # noqa: E402
import refs_kit as K  # noqa: E402
from electronics_books import wikibook  # noqa: E402
from old_ia_books import OLD_LICENCE, OLD_URL, old_book  # noqa: E402

GROUP = "construction_plans"
GROUPS = {GROUP: "Construction plans and building resources"}
PREFIX = "cplan"
# What a request to a site may raise when the network or the site fails (a cut-off answer is http.client's).
NET_ERRORS = (urllib.error.URLError, OSError, ValueError, http.client.HTTPException)

# ====================================================================== the owner's rules, as numbers and words

ATTACH_LIMIT = 300 * 1000 * 1000      # a PDF bigger than this is linked, not carried in the book
BOOK_BUDGET = 1500 * 1000 * 1000      # the most PDF bytes one book carries (a GitHub release file must stay < 2 GB)
TIME_BUDGET = 3 * 3600 + 1800         # seconds one plan set may take (the build job stops at four hours)
OCR_MARK = "Text read by machine from the drawing; check measurements."
OCR_MAX_PAGES = 40                    # longer scans without words are carried as the PDF only (said on the page)
OCR_DPI = 300
OCR_MAX_PIXELS = 6000                 # the long side of a rendered page, so a big drawing sheet fits in memory
OCR_MIN_CONF = 70                     # Tesseract's confidence (0-100) a word needs to be kept
OCR_ENOUGH = 15                       # words that make one turn of the page good enough (no other turn is tried)

SAFETY_NOTE = ("Safety: these plans and methods are for planning and learning. Before you build, check them with your "
               "local building department (permits and today's codes) and, for anything structural, an engineer or "
               "builder. Old plans and books use sizes, wiring, lead paint and asbestos materials that are unsafe or "
               "not allowed today.")
OLD_NOTE = ("Published in {year}: an old book whose methods, materials (lead paint, asbestos), wiring and plumbing "
            "are out of date and often unsafe today.")
OCR_NOTICE = (" Where a drawing had no words in its PDF, its page has text read by machine (OCR): labels and notes "
              "only, with mistakes; the original PDF is in the book.")

# ====================================================================== licences

US_GOV = K.US_GOV
US_GOV_URL = K.US_GOV_URL
UT_PD = "Public domain (University of Tennessee Extension's statement)"
UT_PAGE = "https://bess.tennessee.edu/ut-extension-plan-file/"
UT_TEXT = r"Although these plans are in the public domain, you are requested to not alter or sell them"
PLAN_EXCHANGE = "Public domain (USDA Cooperative Farm Building Plan Exchange plan, printed without a copyright notice)"
NO_NOTICE_URL = "https://www.copyright.gov/title17/92chap4.html#405"
CC_BY_SA = "CC BY-SA 4.0"
CC_BY_SA_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
ALLOWED = {UT_PD: "open", PLAN_EXCHANGE: "open"}

DOE_POLICY = "https://www.energy.gov/web-policies"
DOE_TEXT = r"Government information at DOE websites is in the public domain"
ICC_NOTICE = ("Portions of this publication reproduce excerpts from the 2020 ICC/NSSA Standard for the Design and "
              "Construction of Storm Shelters (ICC 500), International Code Council, Inc., Washington, D.C. Reproduced "
              "with permission. All rights reserved. Those excerpts remain the International Code Council's copyright; "
              "the rest is a work of FEMA (public domain).")
USDA_NOTICE = ("A work of the US Department of Agriculture (public domain), read from the National Agricultural "
               "Library's scan on the Internet Archive: the machine-read text has the scanner's mistakes. ")
FEMA_NOTICE = ("A work of the Federal Emergency Management Agency (public domain), from a copy on the Internet "
               "Archive (fema.gov refuses programs). ")
COMMERCE_NOTICE = ("A work of the US Department of Commerce (Bureau of Standards, Building and Housing series; public "
                   "domain), from the NIST Research Library's scan on the Internet Archive. It is history: the first "
                   "national recommendations, not a building code in force. ")
CANADA_NOTICE = ("Published by the Canadian Department of Agriculture before 1929: its Crown copyright (50 years from "
                 "publication) has ended in Canada, and as a work published before 1931 it is in the US public "
                 "domain. Read from the University of Toronto's scan on the Internet Archive. ")
ALBERTA_NOTICE = "Contains information licensed under the Open Government Licence - Alberta. "
UT_NOTICE = ("Plans of the University of Tennessee Extension Plan File. The University says: \"Although these plans "
             "are in the public domain, you are requested to not alter or sell them. If you use them in a "
             "publication, credit to The University of Tennessee Extension would be appreciated.\" Credit: The "
             "University of Tennessee Extension. Each plan is kept unchanged as its original PDF (it is not sold on "
             "its own); the plans are supplied \"where is, as is\" with no warranty of their structural integrity "
             "and design. ")
PLAN_EXCHANGE_NOTICE = ("Plans of the USDA Cooperative Farm Building Plan Exchange (their 4-digit numbers), from North "
                        "Dakota State University's copies. They were drawn by the land-grant colleges with the USDA "
                        "and distributed by the USDA without a copyright notice; the University of Tennessee "
                        "Extension, which holds the same series, states that its plans are in the public domain. NDSU "
                        "calls them \"conceptual information\". ")
BTHL_NOTICE = ("Catalogues published before 1931 (US public domain; each item's year is checked at every build), "
               "from the Building Technology Heritage Library of the Association for Preservation Technology on the "
               "Internet Archive. Their prices, makers and methods are history. ")
NPS_NOTICE = "A work of the National Park Service (public domain), read from nps.gov. "
HABS_NOTICE = ("Historic American Buildings Survey data pages (National Park Service), from the Library of Congress, "
               "which says: \"No known restrictions on images made by the U.S. Government; images copied from other "
               "sources may be restricted.\" Only the survey's own written data pages are used. ")
FS_NOTICE = ("Works of the US Forest Service's National Technology and Development Program (public domain), from "
             "fs.usda.gov/t-d. ")

# ====================================================================== single books (each with its PDF)

FPL = "Forest Products Laboratory, US Forest Service (USDA)"
FEMA = "Federal Emergency Management Agency (FEMA)"
NBS = "US Department of Commerce, Bureau of Standards"
ARMY = "Headquarters, Department of the Army"


def usda(name, title, subject, archive, year, number, description, publisher="US Department of Agriculture"):
    """One USDA publication from the National Agricultural Library's scan on the Internet Archive (a US government
    work)."""
    return K.us_pdf(GROUP, name=name, title=title, subject=subject, archive=archive, published=str(year),
                    publisher=f"{publisher} ({number})" if number else publisher,
                    version=f"{year} edition ({number + '; ' if number else ''}Internet Archive item {archive})",
                    description=description, notice=USDA_NOTICE + SAFETY_NOTE)


def fema(name, title, subject, archive, year, version, description, notice=""):
    """One FEMA publication from a copy on the Internet Archive (a US government work)."""
    return K.us_pdf(GROUP, name=name, title=title, subject=subject, archive=archive, published=str(year),
                    publisher=FEMA, version=f"{version} (Internet Archive item {archive})", description=description,
                    notice=(notice or FEMA_NOTICE) + SAFETY_NOTE)


def commerce(name, title, archive, year, number, description, subject="Building and housing (history)",
             authors=""):
    """One Building and Housing publication of the Department of Commerce (1922-1932), NIST's scan."""
    return K.us_pdf(GROUP, name=name, title=title, subject=subject, archive=archive, published=str(year),
                    publisher=NBS + (f" ({authors})" if authors else ""),
                    version=f"{number}, {year} (Internet Archive item {archive})", description=description,
                    notice=COMMERCE_NOTICE + SAFETY_NOTE)


def military(name, title, subject, archive, published, description, cut=True):
    """A US military publication from the Internet Archive, judged by the release rule (military_release.py) on its
    own front matter at every build: distribution_a for a field or technical manual (its explosives parts cut, as
    every manual), military for a design criteria document."""
    flag = {"distribution_a": True} if cut else {"military": True}
    return K.us_pdf(GROUP, name=name, title=title, subject=subject, publisher=ARMY if cut else
                    "US Department of Defense (Unified Facilities Criteria), Defense Technical Information Center's "
                    "copy", archive=archive, published=published, version=f"{published} edition (Internet Archive "
                    f"item {archive})", description=description, notice=SAFETY_NOTE, **flag)


def old(name, title, subject, publisher, archive, year, description, country="United States", notice="", **more):
    """One old public-domain book of the Internet Archive (old_ia_books.old_book: published before 1931, checked
    at every build), with this heading's safety note."""
    entry = old_book(GROUP, name, title, subject, publisher, archive, year, description, note=OLD_NOTE,
                     notice=(notice + " " if notice else "") + SAFETY_NOTE, country=country)
    entry.update(more)
    return entry


def alberta(name, title, subject, slug, description):
    """One Alberta government publication under the Open Government Licence - Alberta (its page states the licence,
    checked at every build; the newest PDF on the page is read)."""
    page = f"https://open.alberta.ca/publications/{slug}"
    return dict(group=GROUP, name=name, title=title, subject=subject, country="Canada", licence="OGL-Alberta",
                licence_url="https://open.alberta.ca/licence", publisher="Government of Alberta (Agriculture)",
                licence_page=page, licence_text=r"Licence\s+Open Government Licence - Alberta", page=page,
                pdf_pattern=rf"{re.escape(slug)}[^/]*\.pdf$", level="reference", version=f"as published on {page}",
                description=description, notice=ALBERTA_NOTICE + SAFETY_NOTE)


PLAN_BOOKS = [
    usda("usda_farm_building_plans_1939", "Farm Building Plans (US Department of Agriculture, 1939)",
         "Farm building plans (catalogue)", "CAT31072637", 1939, "",
         "The USDA's 1939 catalogue of farm building plans: houses, barns, poultry and hog houses, storage and "
         "equipment, each with its plan number and a short description, the key to the plan-exchange plans."),
    usda("usda_farm_building_plans_1940", "Farm Building Plans (Farm Security Administration, 1940)",
         "Farm building plans (catalogue)", "CAT31072596", 1940, "",
         "The 1940 farm building plans of the Farm Security Administration: low-cost farmhouses and farm buildings "
         "with plans and descriptions.", publisher="US Department of Agriculture, Farm Security Administration"),
    usda("usda_list_farm_building_plans_1940", "List of Farm Building Plans Used in the Regional Plan Services at "
         "the State Agricultural Colleges (USDA, 1940)", "Farm building plans (catalogue)", "CAT31009703", 1940, "",
         "The USDA's list of the plans the state agricultural colleges' plan services offered in 1940, by number "
         "and subject.", publisher="US Department of Agriculture, Bureau of Agricultural Chemistry and Engineering"),
    usda("usda_plan_exchange_selection_1933", "Tentative Selection of Farm Building Plans for the Plan Exchange "
         "Service (USDA, 1933)", "Farm building plans (catalogue)", "CAT10680737", 1933, "",
         "The first selection of farm building plans for the federal-state plan exchange, by number and subject.",
         publisher="US Department of Agriculture, Bureau of Agricultural Engineering"),
    usda("usda_farmhouse_plans_northeast_1948", "Farmhouse Plans for Northeastern States (USDA Miscellaneous "
         "Publication 658, 1948)", "Farmhouse plans", "farmhouseplansfo658unit", 1948, "Miscellaneous Publication 658",
         "Farmhouse plans for the Northeast: floor plans with their rooms, sizes and work areas, and how each house "
         "can grow."),
    usda("usda_farmhouse_plans_minimum_budgets_1950", "Farmhouse Plans for Minimum Budgets (USDA Leaflet 287, 1950)",
         "Farmhouse plans", "farmhouseplansfo287unit", 1950, "Leaflet 287",
         "Small farmhouses that are low in cost, convenient and can be enlarged later, with their floor plans."),
    usda("usda_farmhouse_plans_fb1738_1935", "Farmhouse Plans (USDA Farmers' Bulletin 1738, 1935)",
         "Farmhouse plans", "CAT85826150", 1935, "Farmers' Bulletin 1738",
         "The USDA's Farmers' Bulletin of farmhouse plans by Wallace Ashby: house plans for different regions and "
         "family needs, with rooms, sizes and building notes. (Its text is also in the Farmers' Bulletins by "
         "decade; this book carries the drawings as the original PDF.)"),
    usda("usda_wartime_dairy_barn_1943", "A Wartime Dairy Barn (USDA Leaflet 232, 1943)", "Dairy barn plan",
         "wartimedairybarn232edic", 1943, "Leaflet 232",
         "A dairy barn plan by George L. Edick that saves scarce materials: its layout, framing and materials."),
]

HOW_TO = [
    K.us_pdf(GROUP, name="fpl_wood_frame_house_construction_1955", title="Wood-Frame House Construction (Agriculture "
             "Handbook 73, Forest Products Laboratory, 1955)", subject="House framing", publisher=FPL + " (L. O. "
             "Anderson and others)", archive="WoodFrameHouseConstruction", published="1955",
             version="1955 edition (Internet Archive item WoodFrameHouseConstruction)",
             description="The classic step-by-step house-building manual: footings and foundations, floor framing, "
                         "walls, ceilings and roof, sheathing and roofing, windows and doors, insulation, stairs, "
                         "interior finish and painting, with its drawings.",
             notice="A work of the US Forest Service (public domain; the Internet Archive item carries the Public "
                    "Domain Mark). " + SAFETY_NOTE),
    K.us_pdf(GROUP, name="fpl_prefabricated_houses_1948", title="Manual on Wood Construction for Prefabricated Houses "
             "(Forest Products Laboratory, 1948)", subject="Prefabricated houses", publisher=FPL,
             archive="CAT10507451", published="1948", version="1948 edition (Internet Archive item CAT10507451)",
             description="The Forest Products Laboratory's manual for prefabricated wood houses: wood and plywood, "
                         "panel design, joints and fastenings, floors, walls and roofs, and moisture and decay.",
             notice=USDA_NOTICE + SAFETY_NOTE),
    K.us_pdf(GROUP, name="usfs_exposed_wood_decks_1971", title="Construction Guides for Exposed Wood Decks "
             "(Agriculture Handbook 432, 1971)", subject="Decks, porches and ramps", publisher=FPL + " (L. O. "
             "Anderson and others)", archive="CAT72351181", published="1971",
             version="1971 edition (Internet Archive item CAT72351181)",
             description="How to build wood decks that last: wood and fasteners, posts and footings, beams and "
                         "joists with span tables, decking, railings, stairs and ramps, and finishes.",
             notice=USDA_NOTICE + SAFETY_NOTE),
    K.us_pdf(GROUP, name="doe_standard_work_specifications_single_family_2013", title="Standard Work Specifications "
             "for Single-Family Home Energy Upgrades (US Department of Energy, 2013)", subject="Weatherization",
             publisher="US Department of Energy (Weatherization Assistance Program) and the National Renewable "
                       "Energy Laboratory",
             pdf="https://www.energy.gov/sites/prod/files/2014/01/f7/sws_singlefamily.pdf",
             page="https://www.energy.gov/sites/prod/files/2014/01/f7/sws_singlefamily.pdf",
             licence_page=DOE_POLICY, licence_text=DOE_TEXT, published="2013-03", version="March 2013 edition",
             description="The national work specifications for home energy upgrades: health and safety, air "
                         "sealing, insulation, heating and cooling, ventilation and baseload, each with what the "
                         "finished work must achieve.",
             notice="From the US Department of Energy: \"Government information at DOE websites is in the public "
                    "domain\" (credit: US Department of Energy). " + SAFETY_NOTE),
]

STORMS = [
    fema("fema_p361_safe_rooms_2021", "Safe Rooms for Tornadoes and Hurricanes (FEMA P-361, 4th edition, 2021)",
         "Safe rooms", "fema_safe-rooms-for-tornadoes-and-hurricanes_p-361", 2021, "4th edition, April 2021",
         "FEMA's guide to designing and building community and residential safe rooms for tornadoes and hurricanes: "
         "wind and debris loads, siting, structure, doors and openings, and emergency planning.",
         notice=FEMA_NOTICE + ICC_NOTICE + " "),
    fema("fema_p320_taking_shelter_1998", "Taking Shelter from the Storm: Building a Safe Room Inside Your House "
         "(FEMA P-320, 1998)", "Safe rooms", "taking-shelter-from-the-storm-building-a-safe-room-inside-your-house",
         1998, "October 1998 edition, with construction plans and cost estimates",
         "How to build a tornado and hurricane safe room inside a house, with construction plans and costs. An old "
         "edition: check the current FEMA P-320 and ICC 500 before building."),
    fema("fema_p55_coastal_construction_2011", "Coastal Construction Manual (FEMA P-55, 2011)",
         "Coastal construction", "coastal-construction-manual-fema-p-55", 2011, "2011 edition",
         "FEMA's manual for building homes on the coast: hazards, siting, foundations, wind and flood loads, the "
         "building envelope and maintenance.",
         notice=FEMA_NOTICE + "Figures credited to others keep their owners' rights. "),
    fema("fema_453_shelters_safe_rooms_2006", "Design Guidance for Shelters and Safe Rooms (FEMA 453, 2006)",
         "Shelters and safe rooms", "fema-453-design-guidance-for-shelters-and-safe-rooms-2006", 2006, "May 2006",
         "FEMA's design guidance for shelters and safe rooms that protect people from explosions and chemical, "
         "biological and radiological hazards, in new and existing buildings."),
]

COMMERCE = [
    commerce("nbs_small_dwelling_construction_1922", "Recommended Minimum Requirements for Small Dwelling "
             "Construction (Building and Housing 1, 1922)", "recommendedminim01wool", 1922, "BH1",
             "The Department of Commerce building code committee's first recommendations for small houses: "
             "foundations, walls, chimneys, framing, fire safety and loads."),
    commerce("nbs_small_dwelling_construction_1932", "Recommended Minimum Requirements for Small Dwelling "
             "Construction (Building and Housing 18, 1932)", "recommendedminim18hatt", 1932, "BH18",
             "The revised recommendations for small houses: foundations, masonry and frame walls, floors and roofs, "
             "chimneys and fireplaces, and fire protection."),
    commerce("nbs_plumbing_dwellings_1923", "Recommended Minimum Requirements for Plumbing in Dwellings and Similar "
             "Buildings (Building and Housing 2, 1923)", "recommendedminim02whip", 1923, "BH2",
             "The subcommittee on plumbing's final report (the \"Hoover code\"): pipes, traps, vents, drains and "
             "fixtures, with the tests behind them.", subject="Plumbing (history)"),
    commerce("nbs_plumbing_1928", "Recommended Minimum Requirements for Plumbing (Building and Housing 13, revised "
             "1928)", "recommendedminim13whip", 1928, "BH13",
             "The revised national plumbing recommendations: materials, joints, traps and venting, drainage, fixtures "
             "and water supply.", subject="Plumbing (history)"),
    commerce("nbs_masonry_wall_construction_1924", "Recommended Minimum Requirements for Masonry Wall Construction "
             "(Building and Housing 6, 1924)", "recommendedminim06wool", 1924, "BH6",
             "Recommendations for brick, block, stone and hollow-tile walls: thickness, mortar, bonding and "
             "strength."),
    commerce("nbs_minimum_live_loads_1925", "Minimum Live Loads Allowable for Use in Design of Buildings (Building "
             "and Housing 7, 1925)", "minimumliveloads07wool", 1925, "BH7",
             "The loads floors and roofs of houses and other buildings should be designed for, and why."),
    commerce("nbs_working_stresses_1926", "Recommended Building Code Requirements for Working Stresses in Building "
             "Materials (Building and Housing 9, 1926)", "recommendedbuild09wool", 1926, "BH9",
             "Safe working stresses for wood, steel, concrete and masonry in building design."),
    commerce("nbs_fire_resistance_1931", "Recommended Minimum Requirements for Fire Resistance in Buildings "
             "(Building and Housing 14, 1931)", "recommendedminim14hatt", 1931, "BH14",
             "How walls, floors, roofs and openings resist fire, and the recommended protection for each kind of "
             "building.", subject="Fire safety in buildings (history)"),
    commerce("nbs_care_and_repair_of_the_house_1931", "Care and Repair of the House (Building and Housing 15, 1931)",
             "carerepairofhous15phel", 1931, "BH15",
             "Vincent B. Phelan's home repair book: foundations, walls, roofs, gutters, windows and doors, floors, "
             "plumbing, heating, painting, insects and minor improvements.", subject="Home repair",
             authors="Vincent B. Phelan"),
    commerce("nbs_how_to_own_your_home_1923", "How to Own Your Home: A Handbook for Prospective Home Owners "
             "(Building and Housing 4)", "howtoownyourhome04grie", 1923, "BH4",
             "John M. Gries and James S. Taylor's handbook for buying or building a home: choosing the site and the "
             "house, building it, financing and the contract.", subject="Buying and building a home",
             authors="John M. Gries and James S. Taylor"),
    commerce("nbs_how_to_own_your_home_1931", "How to Own Your Home: A Handbook for Prospective Home Owners (Building "
             "and Housing 17, 2nd edition, 1931)", "howtoownyourhome17grie", 1931, "BH17",
             "The second edition (August 1931) of the handbook for buying or building a home.",
             subject="Buying and building a home", authors="John M. Gries and James S. Taylor"),
]

PRINT_READING = [
    military("army_tm_5_704_construction_print_reading_1969", "Construction Print Reading in the Field (TM 5-704, "
             "1969)", "Reading construction drawings", "TM5-704", "1969",
             "The Army's course on reading construction prints: lines, views, scales, symbols, dimensions, and "
             "foundation, framing, plumbing and electrical plans and details."),
    military("army_en0113_construction_print_reading", "Construction Print Reading (Army subcourse EN0113, edition "
             "6)", "Reading construction drawings", "en-0113-construction-print-reading-edition-6", "1990s",
             "The Army correspondence course on construction print reading: drawings, views, sections and details, "
             "symbols and specifications, with lessons and exercises."),
    military("army_tm_5_460_carpentry_building_construction_1960", "Carpentry and Building Construction (TM 5-460, "
             "1960)", "Carpentry and framing", "armytechnicalman003487mbp", "1960",
             "The Army's 1960 carpentry and building manual: tools, lumber, framing floors, walls and roofs, "
             "sheathing, roofing, doors and windows, stairs and finish, and building construction."),
]

CYCLOPEDIA_IDS = ["cyclopediaofarch01amer"] + [f"cyclopediaofarch{n:02d}amer_0" for n in range(2, 11)]
CYCLOPEDIA = [
    old(f"cyclopedia_architecture_carpentry_building_1912_vol{n:02d}", f"Cyclopedia of Architecture, Carpentry and "
        f"Building, volume {n} (American Technical Society, 1912)", "Architecture, carpentry and building",
        "American School of Correspondence (American Technical Society)", ident, 1912,
        f"Volume {n} of the ten-volume 1912 reference work on building: drawing and plans, carpentry and framing, "
        "stair building, masonry and concrete, roofing, heating, plumbing, wiring, estimating and contracts (the "
        "volume's contents page lists its subjects).")
    for n, ident in enumerate(CYCLOPEDIA_IDS, 1)
]

OLD_BOOKS = [
    old("wicks_log_cabins_cottages_1908", "Log Cabins and Cottages: How to Build and Furnish Them (William S. Wicks, "
        "1908)", "Log cabins", "William S. Wicks (Forest and Stream)", "logcabinscottage00wick", 1908,
        "How to build log cabins and cottages: sites, logs, foundations, walls, roofs, chimneys and fireplaces, "
        "with plans, and how to furnish them."),
    old("halsted_barn_plans_outbuildings_1886", "Barn Plans and Outbuildings (Byron D. Halsted, 1886)",
        "Barn and outbuilding plans", "Byron D. Halsted (Orange Judd)", "barnplansoutbuil00halsrich", 1886,
        "Plans and descriptions of barns, stables, sheds, corn cribs, granaries, ice houses, poultry and hog "
        "houses and other farm outbuildings."),
    old("sanders_farm_buildings_1905", "Farm Buildings: A Compilation of Plans for General Farm Barns, Cattle Barns, "
        "Horse Barns and Other Buildings (Breeder's Gazette, 1905)", "Barn and farm building plans",
        "Sanders Publishing Company (Breeder's Gazette)", "cu31924014506186", 1905,
        "Plans of general farm barns, cattle, horse, sheep and hog barns, silos, corn cribs and other farm "
        "buildings, with their descriptions."),
    old("hunter_practical_farm_buildings_1905", "Practical Farm Buildings: Plans and Suggestions (A. F. Hunter, "
        "1905)", "Farm building plans", "A. F. Hunter", "practicalfarmbui00huntrich", 1905,
        "Plans and suggestions for practical farm buildings."),
    old("hopkins_modern_farm_buildings_1920", "Modern Farm Buildings (Alfred Hopkins, 1920)", "Farm buildings",
        "Alfred Hopkins (McBride)", "modernfarmbuild00hopk", 1920,
        "An architect's book on designing cow barns, horse stables, piggeries, poultry houses, silos and other farm "
        "buildings, with plans."),
    old("roberts_farmer_his_own_builder_1918", "The Farmer His Own Builder (H. Armstrong Roberts, 1918)",
        "Farm building", "H. Armstrong Roberts (David McKay)", "farmerhisownbuil00robe", 1918,
        "A guide for farmers building their own dwellings, barns, outbuildings, silos, fences and concrete work."),
    old("sloan_concrete_house_construction_1912", "The Concrete House and Its Construction (Maurice M. Sloan, 1912)",
        "Concrete houses", "Maurice M. Sloan (Association of American Portland Cement Manufacturers)",
        "concretehousean00sloagoog", 1912,
        "How concrete houses are built: forms, walls, floors, roofs and stucco, with examples and plans."),
    old("taft_greenhouse_construction_1894", "Greenhouse Construction (L. R. Taft, 1894)", "Greenhouses",
        "L. R. Taft (Orange Judd)", "greenhouseconstr01taft", 1894,
        "A complete manual on building, heating, ventilating and arranging greenhouses."),
    old("ravenscroft_greenhouse_construction_heating_1901", "Greenhouse Construction and Heating (B. C. "
        "Ravenscroft, 1901)", "Greenhouses", "B. C. Ravenscroft", "cu31924002817058", 1901,
        "Descriptions of the kinds of greenhouses, how to build them and how to heat them by hot water and "
        "steam."),
    old("hodgson_steel_square_1903", "A Practical Treatise on the Steel Square and Its Application to Everyday Use "
        "(Fred T. Hodgson, 1903)", "Roof framing and the steel square", "Fred T. Hodgson (Frederick J. Drake)",
        "apracticaltreat00hodggoog", 1903,
        "How carpenters use the framing (steel) square: rafters, hips and valleys, stairs, braces and many other "
        "cuts."),
    old("boy_mechanic_vol1_1913", "The Boy Mechanic, volume 1: 700 Things for Boys to Do (Popular Mechanics, 1913)",
        "Home workshop projects", "Popular Mechanics Company", "boymechanicthing01unse", 1913,
        "Hundreds of short projects: benches, sheds, boats, sleds, kites, tools, furniture and household "
        "devices."),
    old("popular_mechanics_shop_notes_1905", "Popular Mechanics Shop Notes (1905)", "Workshop methods",
        "Popular Mechanics Company", "popularmechanic02unkngoog", 1905,
        "Short workshop notes from Popular Mechanics: shop methods, tools and devices, and repairs."),
    old("ashsb_distinguished_small_houses_1930", "Distinguished Small Houses (Architects' Small House Service "
        "Bureau, 1930)", "House plans", "Architects' Small House Service Bureau", "distinguishedsma00arch", 1930,
        "Small homes of architectural distinction designed by the bureau, with pictures, floor plans and short "
        "descriptions."),
]

CANADA_OLD = [
    old(name, title, subject, "Canada, Department of Agriculture (Dairy and Cold Storage Branch)", ident, year,
        description, country="Canada", notice=CANADA_NOTICE.strip(), **more)
    for name, title, subject, ident, year, description, more in [
        ("canada_small_cold_storages_1913", "Small Cold Storages (Canada, Department of Agriculture, 1913)",
         "Cold storage buildings", "smallcoldstorage35rudd", 1913,
         "How to build small cold storages for farms and creameries, with plans.", {}),
        ("canada_small_cold_storages_dairy_buildings_1917", "Small Cold Storages and Dairy Buildings (Canada, "
         "Department of Agriculture, 1917)", "Cold storage and dairy buildings", "smallcoldstorage49rudd", 1917,
         "Plans and building notes for small cold storages, milk houses and dairy buildings.", {}),
        ("canada_small_cold_storages_dairy_buildings_1923", "Small Cold Storages and Dairy Buildings (Canada, "
         "Department of Agriculture, 1923)", "Cold storage and dairy buildings", "smallcoldstorage16rudd", 1923,
         "The 1923 edition of the plans and building notes for small cold storages and dairy buildings.", {}),
        ("canada_cold_storage_creameries_1913", "Cold Storage for Creameries, with Plan and Specifications (Canada, "
         "1913)", "Cold storage buildings", "coldstorageforcr36rudd", 1913,
         "A creamery cold storage room: plan, specifications and insulation.", {}),
        ("canada_creamery_cold_storage_1906", "Creamery Cold Storage (Canada, Department of Agriculture, 1906)",
         "Cold storage buildings", "creamerycoldstor10cana", 1906,
         "How to build and insulate a creamery's cold storage.", {}),
        ("canada_cheese_factory_creamery_plans_1914", "Cheese Factory and Creamery Plans with Specifications (Canada, "
         "1914)", "Dairy building plans", "cheesefactorycre41barr", 1914,
         "Plans and specifications for cheese factories and creameries.", {}),
        ("canada_cold_storage_food_products_1915", "Cold Storage of Food Products, with Notes on Insulation and "
         "Warehouse Management (Canada, 1915)", "Cold storage and insulation", "coldstorageoffoo44rudd", 1915,
         "Cold storage of food, with notes on building insulation and running a warehouse.", {}),
        ("canada_storage_of_ice_1920", "Simple Methods for the Storage of Ice (Canada, Department of Agriculture, "
         "1920)", "Ice houses", "simplemethodsfor57rudd", 1920,
         "How to build simple ice houses and store ice on the farm.", {}),
        ("canada_chambres_froides_beurreries_1926", "Chambres froides de beurreries avec plans et devis (Canada, "
         "ministère de l'Agriculture, 1926)", "Cold storage buildings (in French)", "chambresfroidesd61rudd", 1926,
         "Creamery cold rooms with plans and specifications, in French.", {"language": "fra"}),
        ("canada_plans_fromageries_beurrerie_1926", "Plans de fromageries et de beurrerie avec devis (Canada, "
         "ministère de l'Agriculture, 1926)", "Dairy building plans (in French)", "plansdefromageri47cana", 1926,
         "Plans and specifications for cheese factories and a creamery, in French.", {"language": "fra"}),
    ]
]

ALBERTA_BOOKS = [
    alberta("alberta_horse_handling_facilities", "Horse Handling Facilities (Alberta Agriculture)",
            "Horse barns and handling facilities", "horse-handling-facilities",
            "Designing and building horse handling facilities: site planning, building types, floors, stables, box "
            "and tie stalls, and handling areas."),
    alberta("alberta_horse_housing_facilities", "Horse Housing Facilities (Alberta Agriculture)", "Horse housing",
            "horse-housing-facilities",
            "Planning, building and managing horse housing: site planning, stable designs, floors and "
            "construction."),
    alberta("alberta_wintering_sites_livestock_corrals", "Wintering Sites and Livestock Corrals (Alberta)",
            "Livestock corrals", "wintering-sites-and-livestock-corrals",
            "Guidance on wintering sites and livestock corrals under Alberta's Agricultural Operation Practices Act: "
            "manure management, setback distances and runoff."),
]

UFC = [
    military("ufc_fire_protection_engineering_facilities_2003", "Unified Facilities Criteria: Fire Protection "
             "Engineering for Facilities (UFC, 2003)", "Fire protection in buildings", "DTIC_ADA442216", "2003",
             "The Department of Defense's design criteria for fire protection in its buildings: construction, "
             "exits, sprinklers, alarms and special hazards.", cut=False),
    military("ufc_army_reserve_facilities_design_guide_2010", "Unified Facilities Criteria Design Guide: Army Reserve "
             "Facilities (UFC, 2010)", "Building design criteria", "DTIC_ADA530875", "2010",
             "The Department of Defense's design guide for Army Reserve centers: site, building layout, "
             "construction, accessibility, systems and finishes.", cut=False),
]

PDFS = PLAN_BOOKS + HOW_TO + STORMS + COMMERCE + PRINT_READING + CYCLOPEDIA + OLD_BOOKS + CANADA_OLD + \
    ALBERTA_BOOKS + UFC

# ====================================================================== web books (share-alike)

GUIDES = [
    wikibook(GROUP, "wikibooks_straw_bale_construction", "Straw_Bale_Construction", "Straw Bale Construction "
             "(Wikibooks)", "Straw bale building", "Wikibooks' open book on building with straw bales: bales, "
             "foundations, load-bearing and infill walls, roofs, plaster and moisture.", SAFETY_NOTE),
    wikibook(GROUP, "wikibooks_plumbing", "Plumbing", "Plumbing (Wikibooks)", "Plumbing",
             "Wikibooks' open book on plumbing: pipes and fittings, water supply, drains, traps and vents, fixtures "
             "and repairs.", SAFETY_NOTE),
    wikibook(GROUP, "wikibooks_do_it_yourself", "Do-It-Yourself", "Do-It-Yourself (Wikibooks)", "Home repair and "
             "improvement", "Wikibooks' open book of home repair and improvement projects, every page.",
             SAFETY_NOTE),
]

# ====================================================================== OCR (Tesseract) and text from a PDF

WORD = re.compile(r"[A-Za-z][A-Za-z'.&-]{2,}|\d+(?:['\"]|\s?(?:ft|in)\.?)?(?:-\d+(?:['\"])?)?|\d+/\d+|\d+'-\d+\"?")


def tsv_lines(tsv):
    """The lines of words worth keeping from Tesseract's TSV output: words with a confidence of OCR_MIN_CONF or more
    that look like words, numbers or measurements (a drawing's lines and hatching read as letters are dropped), in
    reading order, one string per line of the drawing."""
    lines = {}
    for row in tsv.splitlines()[1:]:
        f = row.split("\t")
        if len(f) < 12 or not f[11].strip():
            continue
        try:
            conf, top = float(f[10]), int(f[7])
        except ValueError:
            continue
        word = f[11].strip()
        if conf < OCR_MIN_CONF or not WORD.fullmatch(word):
            continue
        key = (int(f[2]), int(f[3]), int(f[4]))           # block, paragraph, line
        lines.setdefault(key, [top, []])[1].append(word)
    return [" ".join(words) for _top, words in sorted(lines.values(), key=lambda x: x[0])]


def _ocr_image(exe, page, scale, rotation):
    """The kept lines (tsv_lines) of one page turned by rotation degrees, rendered in grey (pypdfium2) and read by
    Tesseract with sparse-text page segmentation (labels scattered over a drawing)."""
    bitmap = page.render(scale=scale, grayscale=True, rotation=rotation)
    width, height, stride = bitmap.width, bitmap.height, bitmap.stride
    buf = bytes(bitmap.buffer)
    pixels = b"".join(buf[r * stride: r * stride + width] for r in range(height))
    with tempfile.TemporaryDirectory() as folder:
        image = os.path.join(folder, "page.pgm")              # a plain grey image Tesseract reads directly
        with open(image, "wb") as f:
            f.write(b"P5 %d %d 255\n" % (width, height) + pixels)
        out = subprocess.run([exe, image, "stdout", "--psm", "11", "tsv"], capture_output=True, text=True,
                             timeout=600)
    return tsv_lines(out.stdout)


def ocr_pdf(path, pages=OCR_MAX_PAGES):
    """[(page number, [lines])] of a scanned PDF read by Tesseract, or None when Tesseract is not installed. Each page
    is tried upright, then turned (plans are often drawn sideways), and the turn with the most kept words wins."""
    exe = shutil.which("tesseract")
    if not exe:
        return None
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(path)
    out = []
    for n in range(min(len(doc), pages)):
        page = doc[n]
        w, h = page.get_size()
        scale = min(OCR_DPI / 72, OCR_MAX_PIXELS / max(w, h, 1))
        best = []
        for rotation in (0, 90, 270, 180):
            try:
                lines = _ocr_image(exe, page, scale, rotation)
            except (subprocess.SubprocessError, OSError, ValueError):
                continue
            if sum(len(x.split()) for x in lines) > sum(len(x.split()) for x in best):
                best = lines
            if sum(len(x.split()) for x in best) >= OCR_ENOUGH:
                break
        out.append((n + 1, best))
    return out


def ocr_html(pages):
    """HTML of OCR results: the OCR_MARK first, then each page's lines with a "[Page n]" mark."""
    import build_textbooks as B
    parts = [f"<p><strong>{B.esc(OCR_MARK)}</strong></p>"]
    for number, lines in pages:
        parts.append(f'<p class="pagenum" id="page-{number}">[Page {number}]</p>')
        parts.append("".join(f"<p>{B.esc(x)}</p>" for x in lines) if lines else
                     "<p>(No words could be read on this sheet: it is a drawing. Open the original PDF.)</p>")
    return "\n".join(parts)


def has_words(path):
    """True when most pages of a PDF have a text layer (the same test as build_textbooks.pdfdoc_book)."""
    import build_textbooks as B
    text = B.PdfText(path)
    sample = range(0, text.count, max(1, text.count // 40))
    with_words = sum(1 for n in sample if len(" ".join(text.lines(n))) > 80)
    return text.count > 0 and with_words >= 0.5 * len(sample)


def page_count(path):
    """The number of pages of a PDF (0 when it cannot be opened)."""
    import build_textbooks as B
    try:
        return B.PdfText(path).count
    except Exception:  # noqa: BLE001 - a damaged file
        return 0


def ia_ocr_text(archive, cache=None):
    """The Internet Archive's own OCR text of an item ("" when it has none)."""
    import build_textbooks as B
    try:
        meta = json.loads(B.fetch(f"https://archive.org/metadata/{archive}", cache))
    except NET_ERRORS:
        return ""
    name = next((f["name"] for f in meta.get("files", []) if str(f.get("name", "")).endswith("_djvu.txt")), "")
    if not name:
        return ""
    try:
        return B.fetch(f"https://archive.org/download/{archive}/{urllib.parse.quote(name)}", cache)
    except (urllib.error.URLError, OSError, http.client.HTTPException):
        return ""


def chunks(text, size=40000):
    """Plain text cut into pieces of about size characters at paragraph ends."""
    paras = [p for p in re.split(r"\n\s*\n", text.replace("\r", "")) if p.strip()]
    out, cur = [], ""
    for p in paras:
        if cur and len(cur) + len(p) > size:
            out.append(cur)
            cur = ""
        cur += p + "\n\n"
    if cur.strip():
        out.append(cur)
    return out


def text_parts(local, archive="", cache=None):
    """[(label, HTML)] of one PDF's words: its text layer (one part per chapter or ten pages), else the Internet
    Archive's own OCR text of the item, else Tesseract's reading of a short scan (marked OCR_MARK). [] when there is
    no way to read it (the PDF alone is kept); ("", note) parts are said on the page."""
    import build_textbooks as B
    if has_words(local):
        return [(title, body) for title, body, _first, _last in B.pdf_pages_html(local)]
    if archive:
        text = ia_ocr_text(archive, cache)
        if len(text.split()) > 50:
            pieces = chunks(text)
            return [(f"Part {i}" if len(pieces) > 1 else "Text", "<p>The Internet Archive's machine-read text of the "
                     "scan (with its mistakes).</p>" + K.text_html(p)) for i, p in enumerate(pieces, 1)]
    count = page_count(local)
    if 0 < count <= OCR_MAX_PAGES:
        pages = ocr_pdf(local)
        if pages is not None:
            return [("Text read by machine", ocr_html(pages))]
        return [("", "<p>This drawing has no words in its PDF, and this build had no OCR program to read it; open "
                     "the original PDF.</p>")]
    return [("", f"<p>This scan of {count} pages has no words in its PDF; open the original PDF.</p>")]


# ====================================================================== every format offered, Word first

# The owner's decision of 28 November 2026: Word files are preferable to PDFs. Every format a publisher offers is
# listed in the book's "originals" (Program Downloader's "Download original sources" reads them), an editable Word
# copy FIRST, then the PDF, then the rest; a book is built from its Word copy when there is one (.docx).
WORD_KINDS = ("docx", "doc", "odt", "rtf")
FORMAT_KINDS = {".docx": "docx", ".doc": "doc", ".odt": "odt", ".rtf": "rtf", ".pdf": "pdf", ".epub": "epub",
                "_djvu.txt": "txt"}


def kind_of(name):
    """The kind of an original file from its name ("docx", "pdf", "epub", "txt" for an OCR text...), "" for other
    files (pictures, scans' raw images, the archive's own records)."""
    low = name.lower()
    return next((k for ext, k in FORMAT_KINDS.items() if low.endswith(ext)), "")


def ordered(formats):
    """The formats in the owner's order: Word copies first, then PDFs, then the rest (each once)."""
    rank = {k: i for i, k in enumerate(WORD_KINDS + ("pdf",))}
    seen, out = set(), []
    for f in sorted(formats, key=lambda f: rank.get(f["kind"], len(rank))):
        if f["url"] not in seen:
            seen.add(f["url"])
            out.append(f)
    return out


def ia_formats(archive, cache=None):
    """[{url, kind, size}] of every useful format of an Internet Archive item (its file list), in the owner's order."""
    import build_textbooks as B
    try:
        meta = json.loads(B.fetch(f"https://archive.org/metadata/{archive}", cache))
    except NET_ERRORS:
        return []
    out = []
    for f in meta.get("files", []):
        name = str(f.get("name") or "")
        if kind_of(name):
            out.append({"url": f"https://archive.org/download/{archive}/{urllib.parse.quote(name)}",
                        "kind": kind_of(name), "size": int(f.get("size") or 0)})
    return ordered(out)


def page_formats(page_html, base):
    """[{url, kind}] of every downloadable format linked from a publication page (Word, PDF, EPUB), owner's order."""
    out = []
    for href in re.findall(r'href="([^"]+)"', page_html):
        url = urllib.parse.urljoin(base, html.unescape(href))
        if kind_of(urllib.parse.urlsplit(url).path) in WORD_KINDS + ("pdf", "epub"):
            out.append({"url": url, "kind": kind_of(urllib.parse.urlsplit(url).path)})
    return ordered(out)


def word_parts(data):
    """[(chapter title, HTML)] of a Word (.docx) file: its text split at its Heading 1 paragraphs (the survival
    module's reader of Word files, survival.py)."""
    import survival as SV
    paragraphs, _words = SV.docx_paragraphs(data)
    return [(title, SV.paragraphs_html(paras)) for title, paras in SV.split_chapters(paragraphs)]


def apply_formats(book, formats, cache=None):
    """List every format in book.originals in the owner's order. When a Word copy is offered it comes first, the PDF
    moves after it (book.original_pdf is emptied, since textbooks.json lists original_pdf before everything), and a
    .docx is read for the book's words: returns its parts ([] when no .docx could be read)."""
    import build_textbooks as B
    formats = [dict(f) for f in formats]
    words = [f for f in formats if f["kind"] in WORD_KINDS]
    if not words:
        book.originals = ordered(formats + list(book.originals))
        return []
    pdf = [dict(book.original_pdf, kind="pdf")] if book.original_pdf.get("url") else []
    book.originals = ordered(words + pdf + formats + list(book.originals))
    book.original_pdf = {}
    docx = next((f for f in words if f["kind"] == "docx"), None)
    if not docx:
        return []
    try:
        data = B.fetch(docx["url"], cache, binary=True)
        docx["sha256"] = hashlib.sha256(data).hexdigest()
        docx["size"] = len(data)
        return word_parts(data)
    except NET_ERRORS + (KeyError, zipfile.BadZipFile):
        return []


# ====================================================================== the original PDF inside the book

def attach(book, local, label, url, used):
    """Carry the PDF at local inside the book as media/<label>.pdf when it fits (ATTACH_LIMIT and what is left of
    BOOK_BUDGET, used[0] counting the bytes carried so far); returns the HTML of the link to it (or to the publisher's
    address when it is not carried)."""
    import build_textbooks as B
    size = os.path.getsize(local) if local and os.path.exists(local) else 0
    path = f"media/{re.sub(r'[^A-Za-z0-9_.-]+', '_', label)[:100]}.pdf"
    if size and size <= ATTACH_LIMIT and used[0] + size <= BOOK_BUDGET:
        with open(local, "rb") as f:
            book.resources[path] = (f.read(), "application/pdf")
        used[0] += size
        return (f'<p><a href="{B.esc(path)}">The original PDF</a> ({B.human_size(size)}, carried in this book: the '
                "drawings and pages as printed).</p>")
    why = "too big to carry in this book" if size else "not downloaded"
    return f'<p>The original PDF ({why}): <a href="{B.esc(url)}">{B.esc(url)}</a>.</p>'


def download(url, work, label, cache=None):
    """The local path of one PDF, downloaded into the work folder (one request at a time, the site's pause kept).
    Raises when it cannot be read or is not a PDF."""
    import build_textbooks as B
    os.makedirs(work, exist_ok=True)
    local = os.path.join(work, re.sub(r"[^A-Za-z0-9_.-]+", "_", label)[:100] + ".pdf")
    if not os.path.exists(local):
        data = B.fetch(url, None, binary=True)
        if not data.startswith(b"%PDF"):
            raise ValueError("the address did not give a PDF")
        with open(local, "wb") as f:
            f.write(data)
    return local


# ====================================================================== single books: their text and the PDF

class PlanCollection(K.Collection):
    """A refs_kit.Collection whose PDF books also carry their original PDF, and whose scanned books without words are
    read from the Internet Archive's OCR text or by Tesseract instead of being refused."""

    def book_for(self, key, work, cache=None, left_out=None, limit=None):
        """The Book of one key (see the class)."""
        import build_textbooks as B
        left_out = left_out if left_out is not None else []
        name = key.split(":", 1)[1]
        entry = self.pdfs.get(name)
        if entry is None:
            return super().book_for(key, work, cache, left_out, limit)
        mine = []
        book = super().book_for(key, work, cache, mine, limit)
        local = os.path.join(work, f"{entry['name']}.pdf")
        if book is None and mine and "no text layer" in mine[-1].get("reason", "") and os.path.exists(local) and \
                not (entry.get("military") or entry.get("distribution_a")):
            mine.pop()
            book = scanned_book(entry, local, cache)
            if limit:
                book.pages = book.pages[:limit]
            for field in ("version", "published", "language"):
                if entry.get(field):
                    setattr(book, field, entry[field])
        left_out += mine
        if book is None:
            return None
        url = book.original_pdf.get("url") or entry.get("pdf") or book.source
        if entry.get("archive"):
            formats = ia_formats(entry["archive"], cache)
        elif entry.get("page") and not entry.get("pdf"):
            formats = page_formats(B.fetch(entry["page"], cache), entry["page"])
        else:
            formats = []
        from_word = apply_formats(book, formats, cache)
        if from_word:                                   # built from the publisher's Word copy
            book.pages = [B.Page(f"part-{i}-{B.slug(t, 40)}", t, body, i, "") for i, (t, body) in
                          enumerate(from_word[:limit] if limit else from_word, 1)]
            book.changes = "its Word (.docx) text made into web pages, one per chapter; the original PDF carried"
        link = attach(book, local, entry["name"], url, [0])
        book.pages.insert(0, B.Page("original-pdf", "The original PDF", link + "<p>The pages after this one are "
                                    "its text.</p>", 0, ""))
        return book


def scanned_book(entry, local, cache=None):
    """The Book of a single PDF without a text layer: its words from the Internet Archive's OCR text or Tesseract
    (text_parts). The licence and the year were already checked by build_textbooks.pdfdoc_book."""
    import build_textbooks as B
    book = K.new_book(f"{PREFIX}_{entry['name']}", entry["title"], entry["subject"], GROUP, entry["publisher"],
                      entry["licence"], entry["licence_url"],
                      f"https://archive.org/details/{entry['archive']}" if entry.get("archive") else
                      entry.get("page") or entry.get("pdf", ""), entry["description"],
                      entry.get("notice", "") + OCR_NOTICE, country=entry.get("country", "United States"),
                      changes="the Internet Archive's machine-read text, or text read by machine (OCR) from the "
                              "drawings, made into web pages; the original PDF carried unchanged")
    if entry.get("archive"):
        book.original_pdf = {"url": B.archive_pdf(entry["archive"], cache)[0], "size": os.path.getsize(local),
                             "sha256": B.file_sha256(local)}
    for i, (label, body) in enumerate(text_parts(local, entry.get("archive", ""), cache), 1):
        book.pages.append(B.Page(f"part-{i}-{B.slug(label or 'note', 40)}", label or "About this scan", body, i, ""))
    return book


# ====================================================================== plan sets: many plans in one book

def bundle_book(name, spec, items, work, cache=None, left_out=None, limit=None):
    """One book of many plans (items: dicts with title, url, page, and optional archive, year, about): a page per
    plan with its original PDF and its words (text_parts), in the order given. A plan that cannot be read is said in
    left_out; the time is watched (TIME_BUDGET)."""
    import build_textbooks as B
    left_out = left_out if left_out is not None else []
    book = K.new_book(f"{PREFIX}_{name.replace(':', '_').replace('-', '_')}", spec["title"], spec["subject"], GROUP,
                      spec["publisher"], spec["licence"], spec["licence_url"], spec["source"], spec["description"],
                      spec["notice"] + SAFETY_NOTE + OCR_NOTICE, country=spec.get("country", "United States"),
                      changes="each plan's original PDF carried unchanged, with its words (the PDF's text, the "
                              "Internet Archive's OCR text, or text read by machine from the drawing) as a web page")
    used, start, n = [0], time.monotonic(), 0
    for item in items[:limit] if limit else items:
        if time.monotonic() - start > TIME_BUDGET:
            left_out.append({"title": item["title"], "reason": "The time for one build ran out; built next time."})
            continue
        url = item.get("url") or (_safe_archive_pdf(item["archive"], cache) if item.get("archive") else "")
        if not url:
            left_out.append({"title": item["title"], "reason": "No PDF was found for it."})
            continue
        if not B.allowed_by_robots(url, cache):
            left_out.append({"title": item["title"], "reason": "The site's robots.txt does not allow reading its PDF."})
            continue
        n += 1
        label = f"{n:03d}-{B.slug(item['title'], 50)}"
        formats = ia_formats(item["archive"], cache) if item.get("archive") else [{"url": url, "kind": "pdf"}]
        try:
            local = download(url, work, label, cache)
            parts = item_word_parts(formats, cache) or text_parts(local, item.get("archive", ""), cache)
        except (urllib.error.URLError, OSError, ValueError, RuntimeError, http.client.HTTPException) as e:
            left_out.append({"title": item["title"], "reason": f"Its PDF could not be read ({B.hide_keys(e)})."})
            continue
        head = "".join(f"<p>{B.esc(x)}</p>" for x in (item.get("about"), item.get("year") and
                                                       f"Year: {item['year']}") if x)
        head += f'<p>Source: <a href="{B.esc(item["page"])}">{B.esc(item["page"])}</a></p>'
        head += attach(book, local, label, url, used)
        for j, (part, body) in enumerate(parts or [("", "<p>Open the original PDF.</p>")], 1):
            title = item["title"] if j == 1 or not part else f"{item['title']}: {part}"
            book.pages.append(B.Page(f"plan-{n:03d}-{j}-{B.slug(item['title'], 40)}", title,
                                     (head if j == 1 else "") + body, n, item.get("unit", "")))
        book.originals += ordered([f for f in formats if f["kind"] in WORD_KINDS] + [{"url": url, "kind": "pdf"}] +
                                  formats)
        try:
            os.remove(local)                                    # keep the build machine's disk free
        except OSError:
            pass
    book.published = ""
    return book


def item_word_parts(formats, cache=None):
    """The words of one plan from its Word (.docx) copy when its publisher offers one ([] otherwise)."""
    import build_textbooks as B
    docx = next((f for f in formats if f["kind"] == "docx"), None)
    if not docx:
        return []
    try:
        return word_parts(B.fetch(docx["url"], cache, binary=True))
    except NET_ERRORS + (KeyError, zipfile.BadZipFile):
        return []


def _first(value):
    """The first of a metadata value that may be a list."""
    return str(value[0] if isinstance(value, list) and value else value or "")


def ia_docs(query, cache=None):
    """The Internet Archive items of an advanced search (identifier, title, date), sorted by identifier, every page
    of results."""
    import build_textbooks as B
    out, page = [], 1
    while True:
        q = urllib.parse.urlencode([("q", query), ("rows", 500), ("page", page), ("output", "json"),
                                    ("sort[]", "identifier asc")] +
                                   [("fl[]", f) for f in ("identifier", "title", "date", "creator")])
        docs = (json.loads(B.fetch(f"https://archive.org/advancedsearch.php?{q}", None)).get("response")
                or {}).get("docs") or []
        out += docs
        if len(docs) < 500 or page >= 20:
            return out
        page += 1


def ia_item(doc, about=""):
    """An item dict of one Internet Archive search result. Its PDF address is found from the item's file list only
    when the book is built (bundle_book), so listing a set (and its weekly sign) asks one search, not every item."""
    ident = doc["identifier"]
    year = re.search(r"(1[5-9]\d\d|20\d\d)", _first(doc.get("date")))
    return dict(title=" ".join(_first(doc.get("title")).split()) or ident, url="", archive=ident,
                page=f"https://archive.org/details/{ident}", year=year.group(1) if year else "", about=about)


def bucket(text, n):
    """A stable piece number (1 .. n) of a name, so an item stays in the same piece when others are added."""
    return zlib.crc32(text.encode("utf-8")) % max(1, n) + 1


# ---------------------------------------------------------------- USDA plan leaflets (A1, A33)

USDA_QUERY = ("collection:usda-miscellaneouspublication AND (house OR houses OR building OR buildings OR barn OR "
              "plans)")
USDA_EXCLUDE = re.compile(r"dietary|improvement plans|management plans|road-building|open space|credit to finance|"
                          r"bibliography|better health|program for the great plains", re.I)
USDA_THEMES = [
    ("rooms", "Kitchens, rooms, storage and home equipment",
     r"kitchen|bathroom|laundry|closet|dining|workroom|heating|wiring|lighting|sunlight|healthy house|curtain wall|"
     r"cabinet|furniture|work cent|living room|bedrooms and|storage in kitchens|storage for cleaning|home freezer"),
    ("houses", "Houses, cabins and cottages (with the Forest Products Laboratory's low-cost houses)",
     r"cabins?\b|cottage|dwelling|farmhouse|ranchhouse|solar house|duplex|apartment|bedroom|vacation house|"
     r"house-framing|low-cost house|low-income house|tenant house|masonry house|frame ?house|\bhomes?\b|"
     r"house for the handicapped|^house\b"),
    ("livestock", "Barns and livestock and poultry buildings",
     r"barn|cattle|calf|calves|becerro|dairy|milk|hog|swine|sows?\b|farrow|pig|poultry|hens?\b|broiler|layer|"
     r"laying|pullet|turkey|sheep|lamb|wool|goat|horse|rodeo|kennel|dogs?\b|rabbit|feeder|feed bunk|feeding floor|"
     r"chute|corral|headgate|stall|pens?\b|livestock|beef|bull|manure|footbath|stanchion|brooder|egg|chicken|duck|"
     r"mink"),
    ("storage", "Storage buildings, sheds, shops, greenhouses and markets",
     r"storage|shed|shop|machinery|grain|silo|crib|potato|greenhouse|market|garage|\bbins?\b|hay|fruit|vegetable|"
     r"cold|cellar|tobacco|peanut|cotton|seed|curing|dryer|drying|hotbed|propagat|lath house|roadside|display"),
    ("other", "Framing, trusses, shelters and other farm structures", r""),
]


def usda_theme(title):
    """The theme key of a USDA plan publication's title (the first of USDA_THEMES whose words it has)."""
    return next((key for key, _n, words in USDA_THEMES if words and re.search(words, title, re.I)), "other")


def single_archives():
    """The Internet Archive items this module builds as single books (left out of the plan sets)."""
    return {e["archive"] for e in PDFS if e.get("archive")}


def usda_items(theme, cache=None):
    """The items of one USDA theme: the search's publications, without the off-topic ones and those built alone."""
    singles = single_archives()
    out = []
    for doc in ia_docs(USDA_QUERY, cache):
        title = _first(doc.get("title"))
        if doc["identifier"] in singles or USDA_EXCLUDE.search(title) or usda_theme(title) != theme:
            continue
        out.append(doc)
    return [ia_item(d) for d in out]


# ---------------------------------------------------------------- Building Technology Heritage Library (A24)

BTHL_PIECES = 70
BTHL_QUERY = ("collection:buildingtechnologyheritagelibrary AND date:[1800-01-01 TO 1930-12-31] AND (plans OR homes "
              "OR houses OR bungalows OR barns) AND -access-restricted-item:true")


def bthl_items(piece, cache=None):
    """The catalogues of one piece (a stable share of the search by identifier), each dated before 1931."""
    singles = single_archives()
    out = []
    for doc in ia_docs(BTHL_QUERY, cache):
        year = re.search(r"(1[5-9]\d\d|20\d\d)", _first(doc.get("date")))
        if doc["identifier"] in singles or bucket(doc["identifier"], BTHL_PIECES) != int(piece):
            continue
        if not year or int(year.group(1)) >= 1931:
            continue
        creator = _first(doc.get("creator"))
        out.append(ia_item(doc, about=f"Published by {creator}." if creator else ""))
    return out


# ---------------------------------------------------------------- the University of Tennessee Extension Plan File (A8)

UT_PIECES = 6
UT_MEDIA = ("https://bess.tennessee.edu/wp-json/wp/v2/media?mime_type=application/pdf&after=2020-01-01T00:00:00"
            "&before=2020-02-01T00:00:00&per_page=100&_fields=id,source_url,title&page={page}")


def ut_media(cache=None):
    """[(plan number, PDF address)] of the University of Tennessee's plan file: the PDFs its WordPress media list
    (the site's own public API, which robots.txt allows) holds from the plan file's upload of January 2020."""
    import build_textbooks as B
    out, page = [], 1
    while page <= 10:
        url = UT_MEDIA.format(page=page)
        if not B.allowed_by_robots(url, cache):
            break
        try:
            rows = json.loads(B.fetch(url, None))
        except urllib.error.HTTPError as e:
            if e.code == 400:                                   # WordPress: past the last page
                break
            raise
        if not isinstance(rows, list) or not rows:
            break
        for r in rows:
            src = str(r.get("source_url") or "")
            if src.lower().endswith(".pdf"):
                out.append((src.rsplit("/", 1)[-1][:-4], src))
        if len(rows) < 100:
            break
        page += 1
    return sorted(set(out))


def ut_items(piece, cache=None):
    """The plans of one piece of the Tennessee file, titled from NDSU's list where the number is the same."""
    titles = {}
    try:
        for cat in NDSU_CATEGORIES:
            for row in ndsu_rows(cat, cache):
                titles.setdefault(row["number"], row)
    except NET_ERRORS:
        titles = {}
    out = []
    for number, url in ut_media(cache):
        if bucket(number, UT_PIECES) != int(piece):
            continue
        row = titles.get(number.split("-")[0])
        title = f"Plan {number}" + (f": {row['title']}" if row else "")
        out.append(dict(title=title, url=url, page=UT_PAGE, year=row["year"] if row else "",
                        about=f"University of Tennessee Extension plan {number}" +
                        (f", {row['pages']} sheets." if row and row.get("pages") else ".")))
    return out


# ---------------------------------------------------------------- NDSU's copies of the plan-exchange plans (A9)

NDSU_BASE = "https://www.ndsu.edu/agriculture/ag-hub/ag-topics/ag-buildings/building-plans/"
NDSU_CATEGORIES = ["beef", "construction", "crops", "dairy", "horse", "housing", "machinery", "miscellaneous",
                   "poultry", "sheep", "swine"]


def ndsu_year(text):
    """A year as NDSU's table writes it ("'49", "'87R" for revised) in full ("1949", "1987, revised")."""
    m = re.fullmatch(r"'?(\d\d)(R?)", text.strip())
    return f"19{m.group(1)}" + (", revised" if m.group(2) else "") if m else text


def parse_ndsu(page_html):
    """[{title, number, year, pages, url}] of an NDSU plan table: one row per plan, its number linked to the PDF."""
    rows = []
    for tr in re.findall(r"<tr\b.*?</tr>", page_html, re.S):
        cells = [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split())
                 for c in re.findall(r"<td\b.*?</td>", tr, re.S)]
        link = re.search(r'href="([^"]+\.pdf)"', tr)
        if not link or len(cells) < 2:
            continue
        url = urllib.parse.urljoin(NDSU_BASE, html.unescape(link.group(1))).replace("http://", "https://", 1)
        number = url.rsplit("/", 1)[-1][:-4]
        rows.append(dict(title=cells[0], number=number, year=ndsu_year(cells[2] if len(cells) > 2 else ""),
                         pages=cells[3] if len(cells) > 3 else "", url=url))
    return rows


def ndsu_rows(category, cache=None):
    """The plan rows of one NDSU category page (robots.txt checked)."""
    import build_textbooks as B
    url = f"{NDSU_BASE}{category}-building-plans"
    if not B.allowed_by_robots(url, cache):
        return []
    return parse_ndsu(B.fetch(url, cache))


def ndsu_items(category, cache=None):
    """The USDA plan-exchange plans (4-digit numbers) of one NDSU category that the Tennessee file does not have
    (the other numbers are the Midwest Plan Service's and NDSU's own, not built: NOT_INCLUDED)."""
    try:
        ut = {n.split("-")[0] for n, _u in ut_media(cache)}
    except NET_ERRORS:
        ut = set()
    out, seen = [], set()
    for row in ndsu_rows(category, cache):
        if not re.fullmatch(r"\d{4}", row["number"]) or row["number"] in ut or row["number"] in seen:
            continue
        seen.add(row["number"])
        out.append(dict(title=f"Plan {row['number']}: {row['title']}", url=row["url"], page=f"{NDSU_BASE}{category}-"
                        "building-plans", year=row["year"],
                        about=f"USDA Cooperative Farm Building Plan Exchange plan {row['number']}" +
                        (f", {row['pages']} sheets." if row["pages"] else ".")))
    return out


# ---------------------------------------------------------------- NPS Preservation Briefs and Tech Notes (A13, A14)

NPS_BRIEFS = "https://www.nps.gov/orgs/1739/preservation-briefs.htm"


def parse_nps(page_html):
    """[(title, PDF address)] of the briefs listed on the NPS page (each one's PDF under /orgs/1739/upload/)."""
    out = []
    for href, text in re.findall(r'<a[^>]+href="([^"]+\.pdf)"[^>]*>(.*?)</a>', page_html, re.S):
        if not re.search(r"preservation-brief|-PB-\d", href, re.I):
            continue
        title = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split()).rstrip(".")
        number = re.search(r"brief-(\d+)|PB-(\d+)", href, re.I)
        num = int(next(g for g in number.groups() if g)) if number else 0
        out.append((f"Preservation Brief {num}: {title}" if num else title, urllib.parse.urljoin(NPS_BRIEFS, href)))
    return list(dict.fromkeys(out))


def nps_items(_piece=None, cache=None):
    """The Preservation Briefs of the NPS page."""
    import build_textbooks as B
    if not B.allowed_by_robots(NPS_BRIEFS, cache):
        return []
    return [dict(title=t, url=u, page=NPS_BRIEFS) for t, u in parse_nps(B.fetch(NPS_BRIEFS, cache))]


TECH_NOTES = ["micro_IA41152634_0276", "micro_IA41152638_0523", "micro_IA41152806_0838", "micro_IA41152806_0840",
              "preservation-tech-notes-windows-number-22"]


def tech_note_items(_piece=None, cache=None):
    """The NPS Preservation Tech Notes on the Internet Archive."""
    import build_textbooks as B
    out = []
    for ident in TECH_NOTES:
        meta = json.loads(B.fetch(f"https://archive.org/metadata/{ident}", cache)).get("metadata", {})
        out.append(ia_item(dict(identifier=ident, title=meta.get("title"), date=meta.get("date"))))
    return out


# ---------------------------------------------------------------- Forest Service facilities and trail structures (A29)

FS_TD = "https://www.fs.usda.gov/t-d/"
FS_JSON = FS_TD + "data/td-pubs-combined.json"
FS_WORDS = re.compile(r"\b(cabins?|toilets?|bridges?|buildings?|shelters?|gates?|log|mothball\w*|structures?|"
                      r"construction|fences?|ramps?|accessib\w*|roofs?|roofing|foundations?|facilit\w*|privy|privies|"
                      r"corrals?|boardwalks?|stairs?|outhouses?|latrines?|timber|concrete)\b", re.I)
FS_ALREADY = {"pdfpubs/pdf77712508/pdf77712508dpi300.pdf", "pdfpubs/pdf04232822/pdf04232822dpi300.pdf"}


def fs_pick(records):
    """The building, facility, bridge, toilet and accessibility publications of the T&D catalogue that have a PDF
    (fire, aviation, forest health and fish-barrier titles left out; the two crosscut saw books are in knot:)."""
    out = []
    for r in records:
        link = str(r.get("plinktopub") or "").replace("\\", "/")
        area = str(r.get("parea") or "")
        name = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", str(r.get("pname") or ""))).split())
        if not re.match(r"pdf(pubs|image)?/", link) or link in FS_ALREADY:
            continue
        if re.search(r"Fire|Aviation|Reforest|Forest Health|Wildlife", area):
            continue
        if "Facilit" in area or FS_WORDS.search(name):
            out.append(dict(title=f"{name} ({str(r.get('pnumber') or '').strip()}, {r.get('pyear') or ''})",
                            url=FS_TD + "pubs/" + link, page=FS_TD + "products.php", year=str(r.get("pyear") or ""),
                            about=re.sub(r"<[^>]+>", " ", html.unescape(str(r.get("pabstract") or "")))[:600]))
    return out


def fs_items(_piece=None, cache=None):
    """The Forest Service publications this heading takes (fs_pick on the T&D catalogue's own JSON list)."""
    import build_textbooks as B
    if not B.allowed_by_robots(FS_JSON, cache):
        return []
    return fs_pick(json.loads(B.fetch(FS_JSON, cache)))


# ---------------------------------------------------------------- HABS data pages (A30)

HABS_COLLECTION = "https://www.loc.gov/collections/historic-american-buildings-landscapes-and-engineering-records/"
HABS_QUERIES = {"log-houses": "log house", "barns": "barn"}
HABS_MAX = 150
HABS_LIST_SECONDS = 1800                # listing stops after this, keeping what it found (a slow site)


def habs_items(piece, cache=None):
    """The written data pages of up to HABS_MAX surveys of one kind (log houses or barns), from the Library of
    Congress's own JSON (its collection pages; /search is not used, as its robots.txt asks)."""
    import build_textbooks as B
    out, page, start = [], 1, time.monotonic()
    while len(out) < HABS_MAX and page <= 10 and time.monotonic() - start < HABS_LIST_SECONDS:
        url = (HABS_COLLECTION + "?" + urllib.parse.urlencode({"q": HABS_QUERIES[piece], "fo": "json", "c": 50,
                                                                "sp": page, "fa": "online-format:pdf"}))
        if not B.allowed_by_robots(url, cache):
            break
        try:
            results = json.loads(B.fetch(url, cache)).get("results") or []
        except NET_ERRORS:                                  # a cut-off answer: keep what was found so far
            break
        for r in results:
            item_url = str(r.get("id") or r.get("url") or "").replace("http://", "https://", 1)
            if "/item/" not in item_url or len(out) >= HABS_MAX or time.monotonic() - start > HABS_LIST_SECONDS:
                continue
            try:
                item = json.loads(B.fetch(item_url.rstrip("/") + "/?fo=json", cache))
            except NET_ERRORS:
                continue
            pdf = ""
            for res in item.get("resources") or []:
                if "data pages" not in str(res.get("caption") or "").lower():
                    continue
                for group in res.get("files") or []:
                    for f in group if isinstance(group, list) else [group]:
                        if "pdf" in str(f.get("mimetype") or ""):
                            pdf = pdf or str(f.get("url") or "")
            if pdf:
                out.append(dict(title=" ".join(str(r.get("title") or "").split()), url=pdf, page=item_url))
        if len(results) < 50:
            break
        page += 1
    return out


# ---------------------------------------------------------------- SCS National Engineering Handbook (A16)

SCS_SECTIONS = [("CAT71334647001", "Section 2, Engineering Practice Standards", 1971),
                ("CAT71334647002", "Section 3, Sedimentation", 1971), ("CAT71334647003", "Section 4, Hydrology", 1985),
                ("CAT71334647004", "Section 5, Hydraulics", ""), ("CAT71334647005", "Section 6, Structural Design",
                                                                  1968),
                ("CAT71334647006", "Section 8, Engineering Geology", 1968),
                ("CAT71334647007", "Section 8, Engineering Geology", 1963),
                ("CAT71334647008", "Section 11, Drop Spillways", 1968)] + \
               [(f"CAT713346470{n}", "Section 15, Irrigation", y) for n, y in
                zip(range(9, 17), (1961, 1962, 1964, 1967, 1968, 1969, 1970, 1974))] + \
               [("CAT71334647017", "Section 16, Drainage of Agricultural Land", 1971),
                ("CAT71334647018", "Section 18", 1969), ("CAT71334647019", "Section 19, Construction Inspection", 1965),
                ("CAT71334647020", "Section 20", 1971), ("CAT71334647021", "Section 22", 1972)]


def scs_items(_piece=None, cache=None):
    """The 21 scanned sections of the SCS National Engineering Handbook on the Internet Archive."""
    return [dict(title=f"SCS National Engineering Handbook, {label}" + (f" ({year} issue)" if year else ""),
                 url="", archive=ident, page=f"https://archive.org/details/{ident}", year=str(year))
            for ident, label, year in SCS_SECTIONS]


def _safe_archive_pdf(ident, cache=None):
    """The PDF address of an Internet Archive item, "" when it cannot be found."""
    import build_textbooks as B
    try:
        return B.archive_pdf(ident, cache)[0]
    except NET_ERRORS:
        return ""


# ---------------------------------------------------------------- the plan sets' records

US_PD = dict(licence=US_GOV, licence_url=US_GOV_URL)
SETS = {
    "usda_plans": dict(
        pieces=[k for k, _n, _w in USDA_THEMES], items=usda_items, **US_PD,
        title=lambda p: "USDA farm building and house plans: " + dict((k, n) for k, n, _w in USDA_THEMES)[p].lower(),
        subject="Farm building and house plans", publisher="US Department of Agriculture with the state extension "
        "services (Cooperative Farm Building Plan Exchange)", source="https://archive.org/details/"
        "usda-miscellaneouspublication",
        description=lambda p: "The USDA's plan leaflets and plan publications of the Cooperative Farm Building Plan "
                              "Exchange and the Forest Products Laboratory: " +
                              dict((k, n) for k, n, _w in USDA_THEMES)[p].lower() + ". Each plan's page has its "
                              "description, words and materials notes, and the original PDF with the drawings.",
        notice=USDA_NOTICE),
    "ut_plans": dict(
        pieces=[str(i) for i in range(1, UT_PIECES + 1)], items=ut_items, licence=UT_PD, licence_url=UT_PAGE,
        licence_page=UT_PAGE, licence_text=UT_TEXT,
        title=lambda p: f"University of Tennessee Extension Plan File, part {p} of {UT_PIECES}",
        subject="Farm building and house plans", publisher="The University of Tennessee Extension (Biosystems "
        "Engineering and Soil Science)", source=UT_PAGE,
        description=lambda p: f"Part {p} of the University of Tennessee Extension's file of over 300 building and "
                              "equipment plans (barns, sheds, houses, greenhouses, poultry, horse and recreation "
                              "buildings, trusses, water and waste): each plan's original PDF, with text read by "
                              "machine from its drawings.",
        notice=UT_NOTICE),
    "ndsu_plans": dict(
        pieces=NDSU_CATEGORIES, items=ndsu_items, licence=PLAN_EXCHANGE, licence_url=NO_NOTICE_URL,
        title=lambda p: f"USDA plan-exchange plans from NDSU: {p} buildings",
        subject="Farm building plans", publisher="USDA Cooperative Farm Building Plan Exchange (North Dakota State "
        "University's copies)", source=NDSU_BASE.rstrip("/"),
        description=lambda p: f"The USDA Cooperative Farm Building Plan Exchange plans on NDSU's {p} page that the "
                              "University of Tennessee file does not have: each plan's title, year and sheets, its "
                              "original PDF and text read by machine from its drawings.",
        notice=PLAN_EXCHANGE_NOTICE),
    "bthl": dict(
        pieces=[f"{i:02d}" for i in range(1, BTHL_PIECES + 1)], items=bthl_items, licence=OLD_LICENCE,
        licence_url=OLD_URL,
        title=lambda p: f"House plan and farm building catalogues before 1931, part {int(p)} of {BTHL_PIECES}",
        subject="House plans and plan books (history)", publisher="Various publishers (Building Technology Heritage "
        "Library, Association for Preservation Technology)",
        source="https://archive.org/details/buildingtechnologyheritagelibrary",
        description=lambda p: f"Part {int(p)} of the house-plan books, home and kit-house catalogues and barn plan "
                              "books published before 1931 in the Building Technology Heritage Library (Sears, "
                              "Aladdin, the Architects' Small House Service Bureau, Louden and many more): each "
                              "catalogue's words with its floor-plan captions, and its original PDF.",
        notice=BTHL_NOTICE),
}
ONE_BOOK_SETS = {
    "nps_preservation_briefs": dict(
        items=nps_items, **US_PD, title=lambda p: "Preservation Briefs (National Park Service)",
        subject="Repairing old buildings", publisher="National Park Service, Technical Preservation Services",
        source=NPS_BRIEFS, notice=NPS_NOTICE,
        description=lambda p: "The National Park Service's Preservation Briefs, every one: cleaning and repointing "
                              "masonry, roofs, wood and steel windows, adobe, porches, barns, log buildings, stucco "
                              "and plaster, paint, energy efficiency, making historic properties accessible, "
                              "moisture, mothballing and more, each with its original PDF."),
    "nps_tech_notes": dict(
        items=tech_note_items, **US_PD, title=lambda p: "Preservation Tech Notes (National Park Service)",
        subject="Repairing old buildings", publisher="National Park Service, Technical Preservation Services",
        source="https://archive.org/search?query=%22preservation+tech+notes%22",
        notice="Works of the National Park Service (public domain), from copies on the Internet Archive. ",
        description=lambda p: "National Park Service Preservation Tech Notes: interior storm windows, insulating "
                              "glass in old sash, protecting stairways during work, storage in a historic building, "
                              "and windows, each with its original PDF."),
    "fs_facilities": dict(
        items=fs_items, **US_PD, title=lambda p: "Forest Service facilities, trail bridges, toilets and accessible "
                                                 "outdoor building",
        subject="Outdoor structures and accessibility", publisher="US Forest Service, National Technology and "
        "Development Program", source=FS_TD + "products.php", notice=FS_NOTICE,
        description=lambda p: "The Forest Service's technology and development reports on trail bridges, vault "
                              "toilets, log cabin preservation, historic roofs, accessible gates and trails, and the "
                              "Forest Service accessibility guidelines, each with its original PDF."),
    "scs_engineering": dict(
        items=scs_items, **US_PD, title=lambda p: "SCS National Engineering Handbook (Soil Conservation Service, "
                                                  "1961 to 1985)",
        subject="Ponds, small dams, drainage and irrigation", publisher="US Department of Agriculture, Soil "
        "Conservation Service", source="https://archive.org/search?query=CAT71334647", notice=USDA_NOTICE,
        description=lambda p: "The Soil Conservation Service's engineering handbook, every scanned section: "
                              "engineering practice standards, sedimentation, hydrology, hydraulics, structural "
                              "design, engineering geology, drop spillways, irrigation, drainage and construction "
                              "inspection, each with its original PDF. Old issues: check today's NRCS handbooks."),
}
HABS_SET = dict(
    pieces=list(HABS_QUERIES), items=habs_items, **US_PD,
    title=lambda p: "Historic American Buildings Survey: " + {"log-houses": "log houses",
                                                              "barns": "barns"}[p] + " (data pages)",
    subject="Historic buildings", publisher="National Park Service, Historic American Buildings Survey (Library of "
    "Congress copies)", source=HABS_COLLECTION, notice=HABS_NOTICE,
    description=lambda p: "The Historic American Buildings Survey's written data pages for up to "
                          f"{HABS_MAX} surveyed " + {"log-houses": "log houses",
                                                    "barns": "barns"}[p] + ": how each was built, its "
                          "materials, plan and history, each with its original PDF (the measured drawings and "
                          "photographs are at the Library of Congress).")
SETS["habs"] = HABS_SET


def set_maker(base, spec):
    """(book function, sign function) of one plan set (pieced or one book)."""

    def book_fn(name, work, cache=None, left_out=None, limit=None):
        """The book of one piece of the set (bundle_book of its items)."""
        import build_textbooks as B
        left_out = left_out if left_out is not None else []
        piece = name.split(":", 1)[1] if ":" in name else ""
        if spec.get("licence_page"):                         # a statement checked on its page at every build
            if not B.allowed_by_robots(spec["licence_page"], cache):
                left_out.append({"title": name, "reason": "The site's robots.txt does not allow reading its page."})
                return None
            words = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", B.fetch(spec["licence_page"], cache))).split())
            if not re.search(spec["licence_text"], words):
                left_out.append({"title": name, "reason": f"Its page ({spec['licence_page']}) no longer states "
                                 "the licence that was checked."})
                return None
        items = spec["items"](piece, cache) if piece else spec["items"](None, cache)
        if not items:
            left_out.append({"title": name, "reason": "No plans were found for this piece."})
            return None
        one = dict(spec, title=spec["title"](piece), description=spec["description"](piece))
        return bundle_book(name, one, items, os.path.join(work, PREFIX, B.slug(name, 40)), cache, left_out, limit)

    def sign_fn(name):
        """The weekly sign of a set: the addresses of its plans."""
        piece = name.split(":", 1)[1] if ":" in name else None
        return K.sha(sorted(i.get("url") or i["page"] for i in spec["items"](piece, None)))

    return book_fn, sign_fn


# ====================================================================== WikiHouse Skylark (A28)

SKYLARK_README = "https://raw.githubusercontent.com/wikihouseproject/Skylark/master/README.md"
SKYLARK_REPO = "https://github.com/wikihouseproject/Skylark"
SKYLARK_TEXT = r"Creative Commons Attribution-ShareAlike 4\.0 International License"


def skylark_book(name, work, cache=None, left_out=None, limit=None):
    """WikiHouse Skylark's guide (its README, CC BY-SA 4.0, the licence line checked at every build). Its block files
    are CAD and CNC cutting files, not plans a reader can use offline: they are linked."""
    import build_textbooks as B
    left_out = left_out if left_out is not None else []
    if not B.allowed_by_robots(SKYLARK_README, cache):
        left_out.append({"title": "WikiHouse Skylark", "reason": "robots.txt does not allow reading it."})
        return None
    text = B.fetch(SKYLARK_README, None)
    if not re.search(SKYLARK_TEXT, text):
        left_out.append({"title": "WikiHouse Skylark", "reason": "Its README no longer states CC BY-SA 4.0."})
        return None
    book = K.new_book(f"{PREFIX}_wikihouse_skylark", "WikiHouse Skylark: the block building system", "Timber "
                      "building systems", GROUP, "WikiHouse team, Open Systems Lab", CC_BY_SA, CC_BY_SA_URL,
                      SKYLARK_REPO, "WikiHouse Skylark, a block-based modular timber building system for one- to "
                      "three-storey buildings: its guide and release notes. The block files (CAD and CNC cutting "
                      "files) are at its GitHub repository.",
                      "Skylark by the WikiHouse team at Open Systems Lab (https://www.opensystemslab.io), licensed "
                      "under the Creative Commons Attribution-ShareAlike 4.0 International License. Share-alike: "
                      "copies and changes must keep this licence. " + SAFETY_NOTE, country="International",
                      changes="its README's Markdown made into a web page")
    plain = re.sub(r"\]\((https?://[^)]+)\)", r" (\1)", text).replace("[", "")
    book.pages.append(B.Page("guide", "WikiHouse Skylark", K.text_html(re.sub(r"(?m)^#+\s*", "", plain)), 1, ""))
    book.originals.append({"url": SKYLARK_REPO, "kind": "page"})
    return book


def skylark_sign(name):
    """The weekly sign of the Skylark guide: its README's words."""
    import build_textbooks as B
    return K.sha(B.fetch(SKYLARK_README, None))


# ====================================================================== the index: new books and what the library had

def _keys(entries):
    """("key", "cplan:<name>", title) entries of a list of PDF entries."""
    return [("key", f"{PREFIX}:{e['name']}", e["title"]) for e in entries]


def _pieces(base):
    """("key", "cplan:<set>:<piece>", title) entries of every piece of a set."""
    spec = SETS[base]
    return [("key", f"{PREFIX}:{base}:{p}", spec["title"](p)) for p in spec["pieces"]]


def sections():
    """The index's parts: (part title, intro, entries), as practical_index.index_maker reads them."""
    usda = {k: ("key", f"{PREFIX}:usda_plans:{k}", SETS["usda_plans"]["title"](k)) for k, _n, _w in USDA_THEMES}
    return [
        ("How to use this heading", "Plans are kept as the original PDF inside each book (a link \"The original PDF\" "
         "on each plan's page). Where a drawing has no words, its page has text read by machine: labels and notes "
         "only, with mistakes, so check every measurement against the drawing or with a sighted helper. Old plans do "
         "not meet today's codes: check with your local building department before you build.", [
             ("word", "construction-plans", "Every book of this heading (request word)"),
             ("word", "cplan-house-plans", "House, cabin and cottage plans"),
             ("word", "cplan-farm-plans", "Farm building plans: barns, sheds, storage and equipment"),
             ("word", "cplan-plan-books", "Old plan books and house catalogues"),
             ("word", "cplan-manuals", "How-to manuals and references")]),
        ("House, cabin and cottage plans", "Small houses, cabins, cottages and duplexes, with floor plans and "
         "building notes; the USDA's houses include a three-bedroom house for the handicapped.", [
             usda["houses"], usda["rooms"],
             ("key", f"{PREFIX}:ndsu_plans:housing", SETS["ndsu_plans"]["title"]("housing"))] +
         _keys([e for e in PLAN_BOOKS if "farmhouse" in e["name"]]) +
         _keys([e for e in OLD_BOOKS if e["name"] in ("wicks_log_cabins_cottages_1908",
                                                      "ashsb_distinguished_small_houses_1930",
                                                      "sloan_concrete_house_construction_1912")]) + [
             ("word", "cplan-plan-books", "House plan books and kit-house catalogues before 1931"),
             ("key", "bush:beard_shelters_shacks_shanties_1914", "Shelters, Shacks and Shanties (Beard, 1914)")]),
        ("Farm buildings, barns and sheds", "Barns, livestock and poultry buildings, storage, sheds, shops and "
         "greenhouses.", [usda["livestock"], usda["storage"], usda["other"]] + _pieces("ut_plans") +
         [x for x in _pieces("ndsu_plans") if not x[1].endswith(":housing")] +
         _keys([e for e in PLAN_BOOKS if "farmhouse" not in e["name"]]) +
         _keys([e for e in OLD_BOOKS if e["name"] in ("halsted_barn_plans_outbuildings_1886",
                                                      "sanders_farm_buildings_1905",
                                                      "hunter_practical_farm_buildings_1905",
                                                      "hopkins_modern_farm_buildings_1920",
                                                      "roberts_farmer_his_own_builder_1918",
                                                      "taft_greenhouse_construction_1894",
                                                      "ravenscroft_greenhouse_construction_heating_1901")]) +
         _keys(ALBERTA_BOOKS + CANADA_OLD) + [
             ("word", "pub:usda_farmers_bulletins", "USDA Farmers' Bulletins by decade, with the bulletins on farm "
                                                   "buildings, roofing, poultry houses, greenhouses and farmstead "
                                                   "planning (already in the library)"),
             ("key", "apt:usda_concrete_livestock_farm_1912", "Concrete Construction on the Livestock Farm (USDA)"),
             ("manuals", "farm_equipment", "Farm equipment makers' manuals")]),
        ("Building how-to manuals", "Framing, carpentry, masonry and concrete, decks and roofs, step by step.",
         _keys(HOW_TO[:3] + PRINT_READING[2:] + CYCLOPEDIA) +
         _keys([e for e in OLD_BOOKS if e["name"] in ("hodgson_steel_square_1903", "boy_mechanic_vol1_1913",
                                                      "popular_mechanics_shop_notes_1905")]) + [
             ("key", "build:army_fm_5_426_carpentry", "Carpentry (Army FM 5-426, 1995)"),
             ("key", "build:army_fm_5_428_concrete_masonry", "Concrete and Masonry (Army FM 5-428, 1998)"),
             ("key", "build:army_tm_9_243_hand_tools", "Use and Care of Hand Tools and Measuring Tools (TM 9-243)"),
             ("key", "build:navy_builder_3_2_1981", "Builder 3 & 2 (US Navy, 1981)"),
             ("key", "build:fpl_wood_handbook", "Wood Handbook (Forest Products Laboratory, 2010)"),
             ("key", "build:wikibooks_carpentry", "Carpentry (Wikibooks)"),
             ("key", "build:wikibooks_woodworking", "Woodworking (Wikibooks)"),
             ("key", f"{PREFIX}:wikibooks_do_it_yourself", "Do-It-Yourself (Wikibooks)"),
             ("key", "rate:navy_builder_3_2_1954", "Builder 3 & 2 (US Navy, 1954)"),
             ("key", "rate:navy_builder_1_c_1969", "Builder 1 & C (US Navy, 1969)"),
             ("key", "rate:navy_builder_1_c_1973", "Builder 1 & C (US Navy, 1973)"),
             ("key", "rate:navy_steelworker_vol1_1996", "Steelworker, volume 1 (US Navy, 1996)"),
             ("key", "rate:navy_steelworker_vol2_1996", "Steelworker, volume 2 (US Navy, 1996)"),
             ("key", "rate:navy_constructionman_1953", "Constructionman (US Navy, 1953)"),
             ("key", "skill:accp_en5155_carpentry_i", "Carpentry 1 (Army subcourse EN5155)"),
             ("key", "skill:accp_en5156_carpentry_ii", "Carpentry 2 (Army subcourse EN5156)"),
             ("key", "skill:accp_en0053_carpentry_iii", "Carpentry 3 (Army subcourse EN0053)"),
             ("key", "skill:accp_en0069_frame_structures", "Frame Structures (Army subcourse EN0069)"),
             ("key", "skill:accp_en5157_masonry", "Masonry (Army subcourse EN5157)"),
             ("key", "skill:accp_en5466_concrete_engineering", "Concrete Engineering (Army subcourse EN5466)"),
             ("key", "skill:accp_en5151_design_forms_for_a_concrete_wall", "Design Forms for a Concrete Wall"),
             ("key", "skill:accp_en0562_painting_i", "Painting 1 (Army subcourse EN0562)"),
             ("key", "skill:army_tm_5_617_maintenance_repair_of_roofs_1974", "Maintenance and Repair of Roofs "
                                                                             "(TM 5-617, 1974)"),
             ("key", "trade:hasluck_cassells_carpentry_joinery_1907", "Cassell's Carpentry and Joinery (1907)"),
             ("key", "trade:hodgson_cyclopedia_bricklaying_1920", "Cyclopedia of Bricklaying (Hodgson, 1920)"),
             ("key", "trade:purchase_practical_masonry_1904", "Practical Masonry (Purchase, 1904)"),
             ("key", "trade:ics_building_trades_pocketbook_1905", "The Building Trades Pocketbook (ICS, 1905)"),
             ("key", "trade:ics_concrete_engineers_handbook_1912", "The Concrete Engineer's Handbook (ICS, 1912)"),
             ("key", "trade:broemel_sheet_metal_workers_manual_1918", "Sheet Metal Workers' Manual (1918)"),
             ("key", "apt:seaton_concrete_rural_communities_1916", "Concrete Construction for Rural Communities"),
             ("word", "building", "The building and light construction books"),
             ("word", "service-skills-construction", "The Army correspondence courses on construction"),
             ("word", "navy-rates-seabees", "The Seabee rate training manuals"),
             ("word", "trade-construction", "The construction trade books"),
             ("manuals", "home_construction", "Building material and tool makers' manuals")]),
        ("Reading plans and drawings", "How to read construction drawings: lines, views, scales, symbols and "
         "dimensions.", _keys(PRINT_READING[:2]) + [
             ("key", "build:navy_blueprint_reading", "Blueprint Reading and Sketching (US Navy, NAVEDTRA 14040)"),
             ("key", "rate:navy_blueprint_reading_and_sketching_1956", "Blueprint Reading and Sketching (Navy, 1956)"),
             ("key", "rate:navy_blueprint_reading_1957", "Blueprint Reading (US Navy, 1957)"),
             ("key", "rate:navy_use_of_blueprints_1944", "Use of Blueprints (US Navy, 1944)"),
             ("key", "rate:navy_engineering_aid_3_2_vol1_1980", "Engineering Aid 3 & 2, volume 1 (drafting)"),
             ("key", "rate:navy_engineering_aid_3_2_vol2_1982", "Engineering Aid 3 & 2, volume 2"),
             ("key", "skill:accp_od1641_principles_of_drafting_and_shop_drawings", "Principles of Drafting and Shop "
                                                                                    "Drawings (Army OD1641)")]),
        ("Safe rooms, storms and coastal building", "Tornado and hurricane safe rooms, shelters and building on the "
                                                    "coast.", _keys(STORMS)),
        ("Old and historic buildings", "Repairing and caring for old buildings: masonry, roofs, windows, porches, "
         "log buildings and barns, and the surveys of historic houses.", [
             ("key", f"{PREFIX}:nps_preservation_briefs", "Preservation Briefs (National Park Service)"),
             ("key", f"{PREFIX}:nps_tech_notes", "Preservation Tech Notes (National Park Service)")] +
         _pieces("habs") + [
             ("key", "olife:usda_subterranean_termites_1969", "Subterranean Termites: prevention in buildings"),
             ("key", "olife:usfs_protecting_shade_trees_1971", "Protecting Shade Trees During Home Construction")]),
        ("Plumbing, wiring and heating", "Water supply and drains, electrical work and heating.",
         [("key", f"{PREFIX}:wikibooks_plumbing", "Plumbing (Wikibooks)")] + [
             ("key", "trade:starbuck_standard_practical_plumbing_1910", "Standard Practical Plumbing (1910)"),
             ("key", "trade:audel_plumbers_steam_fitters_guide_1925", "Audels Plumbers and Steam Fitters Guide"),
             ("key", "trade:king_steam_hot_water_heating_1908", "Practical Steam and Hot Water Heating (1908)"),
             ("key", "trade:croft_american_electricians_handbook_1913", "American Electricians' Handbook (1913)"),
             ("key", "skill:army_fm_3_34_471_plumbing_pipe_fitting_sewerage_2001", "Plumbing, Pipe Fitting, and "
                                                                                   "Sewerage (FM 3-34.471)"),
             ("key", "skill:accp_en5110_prepare_a_plumbing_takeoff_list_plumbing_i", "Plumbing 1 (Army EN5110)"),
             ("key", "skill:accp_en5111_water_supply_plumbing_ii", "Plumbing 2: water supply (Army EN5111)"),
             ("key", "skill:accp_en5112_waste_systems_plumbing_iii", "Plumbing 3: waste systems (Army EN5112)"),
             ("key", "skill:army_tm_5_683_electrical_interior_facilities_1995", "Electrical Interior Facilities "
                                                                                "(TM 5-683)"),
             ("key", "skill:army_tm_5_642_small_heating_systems_1990", "Small Heating Systems (TM 5-642)"),
             ("key", "rate:navy_utilitiesman_3_1990", "Utilitiesman 3 (US Navy, 1990)"),
             ("key", "rate:navy_construction_electrician_basic_1998", "Construction Electrician Basic (Navy, 1998)"),
             ("key", "power:osha_controlling_electrical_hazards_1997", "Controlling Electrical Hazards (OSHA 3075)"),
             ("key", "apt:usda_water_supply_plumbing_sewage_country_homes_1914", "Water Supply, Plumbing and Sewage "
                                                                                 "for Country Homes (USDA, 1914)"),
             ("key", "apt:hutton_country_plumbing_1914", "Country Plumbing Practice (Hutton, 1914)")]),
        ("Energy and weatherization", "Air sealing, insulation, ventilation and heating, and solar power.",
         _keys(HOW_TO[3:]) + [
             ("key", "power:doe_homeowners_guide_solar", "Homeowner's guide to going solar (DOE)"),
             ("key", "craft:epa_burn_wise", "Burn Wise: wood stoves, fireplaces and firewood (EPA)"),
             ("key", "craft:usfa_home_heating_fire_safety", "Heating and home fire safety (US Fire Administration)"),
             ("word", "solar", "The solar power books")]),
        ("Earth, straw, bamboo and natural building", "Rammed earth, adobe, bamboo, straw bales and log building.",
         [("key", f"{PREFIX}:wikibooks_straw_bale_construction", "Straw Bale Construction (Wikibooks)"),
          ("key", f"{PREFIX}:wikihouse_skylark", "WikiHouse Skylark: a timber block building system"),
          ("key", "apt:pc_handbook_building_homes_of_earth_1981", "Handbook for Building Homes of Earth"),
          ("key", "apt:usda_rammed_earth_walls_1926", "Rammed Earth Walls for Buildings (USDA, 1926)"),
          ("key", "apt:usda_adobe_sun_dried_brick_1934", "Adobe or Sun-Dried Brick for Farm Buildings (USDA)"),
          ("key", "apt:pc_bamboo_building_material_1981", "Bamboo as a Building Material"),
          ("key", "apt:dobson_bricks_and_tiles_1850", "The Manufacture of Bricks and Tiles (1850)"),
          ("word", "apt-building", "The appropriate technology building books"),
          ("link", "Appropedia (natural building, straw bale, earthbag), a whole ZIM in the Kiwix library",
           "https://library.kiwix.org/#lang=eng&q=appropedia", "Already a Kiwix library book; not built again")]),
        ("Accessible building", "Ramps, entrances, doors, bathrooms and the rules for accessible buildings and "
         "homes.", [
             ("key", "pdf:ada_2010_standards_accessible_design", "2010 ADA Standards for Accessible Design"),
             ("key", "guide:access_board_ada_guide", "Guide to the ADA Accessibility Standards (Access Board), with "
                                                     "its chapter on ramps and curb ramps"),
             ("key", "guide:access_board_ada_aba_standards", "ADA and ABA Accessibility Standards (Access Board)"),
             ("key", "civic:hud_doj_reasonable_modifications", "Reasonable Modifications under the Fair Housing Act "
                                                               "(HUD and DOJ)"),
             ("key", "civic:doj_fair_housing", "The Fair Housing Act (Department of Justice)"),
             ("key", f"{PREFIX}:fs_facilities", "Forest Service accessible gates, trails and outdoor recreation "
                                                "accessibility guidelines"),
             usda["houses"]]),
        ("Safety on the building site", "Falls, scaffolds, ladders, power tools, silica and asbestos.", [
             ("key", "build:osha_3150_scaffold_use", "A Guide to Scaffold Use in the Construction Industry (OSHA)"),
             ("key", "build:osha_3146_fall_protection", "Fall Protection in Construction (OSHA 3146)"),
             ("key", "trade:cfr_29_1926_construction", "Safety and Health Regulations for Construction (29 CFR "
                                                       "1926)"),
             ("key", "trade:osha_2202_construction_industry_digest", "Construction Industry Digest (OSHA 2202)"),
             ("key", "trade:osha_3106_concrete_masonry", "Concrete and Masonry Construction (OSHA 3106)"),
             ("key", "trade:osha_3096_asbestos_construction", "Asbestos Standard for Construction (OSHA 3096)"),
             ("key", "trade:niosh_2011_202_nail_gun_safety", "Nail Gun Safety (NIOSH and OSHA)"),
             ("key", "trade:index", "Trades, apprenticeship and workplace safety: a guide")]),
        ("Trails, bridges, outdoor structures and engineering", "Trail bridges, toilets, ponds, small dams and "
         "drainage, and military facility design.",
         [("key", f"{PREFIX}:fs_facilities", "Forest Service facilities, trail bridges and toilets"),
          ("key", f"{PREFIX}:scs_engineering", "SCS National Engineering Handbook")] + _keys(UFC) + [
             ("key", "knot:usfs_crosscut_saw_manual", "Crosscut Saw Manual (Forest Service)"),
             ("key", "skill:army_fm_5_488_logging_and_sawmill_operations_1993", "Logging and Sawmill Operations "
                                                                                 "(FM 5-488)")]),
        ("Building codes", "Today's building codes are not in the library (the owner's decision): the model codes "
         "are the International Code Council's copyright, free only to read online. The 1920s Department of "
         "Commerce recommendations below are history, the roots of today's codes, not a code in force.",
         _keys(COMMERCE) + [
             ("link", "International Code Council codes (free to read online)", "https://codes.iccsafe.org/",
              "Copyright; view only"),
             ("link", "Your state's adopted building code", "https://codes.iccsafe.org/codes/united-states",
              "Copyright; view only")]),
        ("Questions and answers, and more to read", "Answers from other people, and links.", [
             ("key", "se:index", "Stack Exchange in the Kiwix library, with Home Improvement (diy.stackexchange.com: "
                                 "wiring, plumbing, building), for reading only"),
             ("link", "Building America Solution Center (US Department of Energy)", "https://basc.pnnl.gov/",
              "Public domain, but its site refuses programs; open it in a browser"),
             ("link", "Canada Plan Service archive (CSBE)", "https://csbe-scgab.ca/publications/canada-plan-service-"
              "archive", "No licence stated; waiting for permission"),
             ("link", "Keeping the Heat In (Natural Resources Canada)",
              "https://publications.gc.ca/collections/Collection/M92-1-2002E.pdf",
              "Crown copyright, non-commercial use only; the toolkit is sold, so permission is needed"),
             ("link", "Midwest Plan Service (Iowa State University)", "https://shop.iastate.edu/extension/",
              "Copyright of Iowa State University")]),
    ]


SECTIONS = sections()
INDEX = X.index_maker(PREFIX, GROUP, "Construction plans and building resources: a guide to the library",
                      "Construction plans and building resources",
                      "A guide to the library's construction plans and building books: house, cabin and farm "
                      "building plans with their original PDFs, how-to manuals, reading plans, safe rooms, old "
                      "buildings, plumbing and wiring, energy, natural building, accessible building and site safety, "
                      "with the books the library already had on building.", SECTIONS)

MAKERS = {"index": INDEX, "wikihouse_skylark": (skylark_book, skylark_sign)}
PIECES = {}
for _base, _spec in SETS.items():
    MAKERS[_base] = set_maker(_base, _spec)
    PIECES[_base] = (lambda pieces=_spec["pieces"]: list(pieces))
for _base, _spec in ONE_BOOK_SETS.items():
    MAKERS[_base] = set_maker(_base, _spec)


def _names(entries):
    """The cplan: keys of a list of PDF or guide entries."""
    return [f"{PREFIX}:{e['name']}" for e in entries]


def _set_keys(base):
    """Every key of one pieced set."""
    return [f"{PREFIX}:{base}:{p}" for p in SETS[base]["pieces"]]


THEMES = {
    "cplan-house-plans": lambda: [f"{PREFIX}:usda_plans:houses", f"{PREFIX}:usda_plans:rooms",
                                  f"{PREFIX}:ndsu_plans:housing"] + _names(PLAN_BOOKS[4:7]),
    "cplan-farm-plans": lambda: [f"{PREFIX}:usda_plans:{k}" for k in ("livestock", "storage", "other")] +
    _set_keys("ut_plans") + [k for k in _set_keys("ndsu_plans") if not k.endswith(":housing")] +
    _names(PLAN_BOOKS[:4] + PLAN_BOOKS[7:] + ALBERTA_BOOKS + CANADA_OLD),
    "cplan-plan-books": lambda: _set_keys("bthl") + _names(OLD_BOOKS[:5] + OLD_BOOKS[-1:]),
    "cplan-storms": lambda: _names(STORMS),
    "cplan-old-buildings": lambda: [f"{PREFIX}:nps_preservation_briefs", f"{PREFIX}:nps_tech_notes"] +
    _set_keys("habs") + _names(COMMERCE),
    "cplan-manuals": lambda: _names(HOW_TO + PRINT_READING + CYCLOPEDIA + OLD_BOOKS[5:-1] + UFC + GUIDES) +
    [f"{PREFIX}:wikihouse_skylark", f"{PREFIX}:fs_facilities", f"{PREFIX}:scs_engineering"],
}


def every_key():
    """cplan:index and every key of this module (the request word construction-plans)."""
    keys = [f"{PREFIX}:index"]
    for word in THEMES.values():
        keys += word()
    return list(dict.fromkeys(keys))


WORDS = dict(THEMES, **{"construction-plans": every_key})
COLLECTION = PlanCollection(PREFIX, GROUP, guides=GUIDES, pdfs=PDFS, makers=MAKERS, pieces=PIECES, words=WORDS)

LICENCE_LINES = {
    "cplan_us_gov": "USDA, Forest Service, FEMA, Department of Commerce, NPS, DOE and Army publications: works of the "
                    "US government (17 U.S.C. 105). Internet Archive copies (archive.org's robots.txt has no AI rules; "
                    "checked 2026-11-28); nps.gov, fs.usda.gov/t-d (its own JSON list) and energy.gov read directly "
                    "(DOE's web policy, \"Government information at DOE websites is in the public domain\", is "
                    "checked at every build); military manuals judged by the release rule (military_release.py).",
    "cplan_plans": "The University of Tennessee Extension Plan File: \"Although these plans are in the public domain, "
                   "you are requested to not alter or sell them\" (checked on its page at every build; the plans are "
                   "kept unchanged as their PDFs, credited, and not sold on their own); its list read from the "
                   "site's own WordPress media API (robots.txt allows it; Crawl-delay 30 kept). NDSU's copies of the "
                   "USDA Cooperative Farm Building Plan Exchange plans (4-digit numbers only): distributed by the "
                   "USDA without a copyright notice. HABS data pages: the Library of Congress's \"No known "
                   "restrictions\" (its collection JSON; /search not used, as robots.txt asks).",
    "cplan_old": "Books and catalogues published before 1931 (the Internet Archive record's year checked at every "
                 "build); Canadian Department of Agriculture publications before 1929 (Crown copyright ended).",
    "cplan_open": "Alberta's Open Government Licence (stated on each publication page, checked at every build); "
                  "Wikibooks (CC BY-SA 4.0) and WikiHouse Skylark (CC BY-SA 4.0, its README's licence line checked at "
                  "every build): share-alike.",
    "cplan_ocr": "Text read by machine from drawings without a text layer: Tesseract OCR (Apache-2.0), installed on "
                 "the build machine only for cplan: keys (.github/workflows/textbooks.yml); nothing of it is "
                 "copied into the repository or the books. Each such page says \"" + OCR_MARK + "\"",
    "cplan_originals": "Every format each publisher offers is listed in \"originals\", Word copies first, then the "
                       "PDF, then EPUB and OCR text (the owner's decision of 2026-11-28); a .docx copy is built from.",
    "cplan_index": "The index (cplan:index) is the toolkit's own facts and links, CC0.",
}

NOT_INCLUDED = [
    ("Building codes: the International Residential Code and other ICC model codes, state codes posted by "
     "Public.Resource.Org on the Internet Archive, UpCodes, the NRC Canada model codes, the BC Building Code and "
     "Alberta's STANDATA code interpretations", "Left out by the owner's decision of 28 November 2026: the ICC codes "
     "are copyright and view-only online; the Public.Resource.Org copies are a legal grey area and its own sites shut "
     "out AI readers; UpCodes and NRC shut out AI readers; the BC licence forbids sharing; STANDATA quotes the NRC "
     "code. The 1920s Department of Commerce recommendations are built as history. Index: https://codes.iccsafe.org/"),
    ("USDA Farmers' Bulletins on buildings (about 190: poultry houses, roofing, greenhouses, farmstead planning, "
     "fire-resistant construction)", "Already in the library by decade (pub:usda_farmers_bulletins), so not "
     "downloaded twice; listed in the index. Only Farmhouse Plans (Farmers' Bulletin 1738) is built here, for its "
     "drawings. Index: https://archive.org/details/usda-farmersbulletin"),
    ("Internet Archive copies of the Preservation Briefs (preservation-briefs-*)", "The same briefs are read from "
     "nps.gov (cplan:nps_preservation_briefs); only the Tech Notes are taken from the Internet Archive. Index: "
     "https://archive.org/search?query=identifier%3Apreservation-briefs*"),
    ("Building America Solution Center (basc.pnnl.gov: guides and 168 construction detail drawings)", "Public "
     "domain under DOE's policy, but the site answered \"Request Rejected\" (a firewall block) to this machine on "
     "2026-11-28, robots.txt included; a block is never worked around. Link-only. Index: https://basc.pnnl.gov/"),
    ("Unified Facilities Criteria on wbdg.org (such as UFC 4-711-01 Family Housing)", "Approved for public release, "
     "but the PDFs answer \"403\" from their storage; the two UFCs with Defense Technical Information Center copies "
     "on the Internet Archive are built. Index: https://www.wbdg.org/dod/ufc"),
    ("NDSU plans with 5-digit (Midwest Plan Service) and NDSU numbers, and the Midwest Plan Service's own plans",
     "University copyright, no licence stated (the research notes' group C): a permission letter is needed. Only "
     "the 4-digit USDA plan-exchange plans are built. Index: https://www.ndsu.edu/agriculture/ag-hub/ag-topics/"
     "ag-buildings/building-plans"),
    ("Historic American Buildings Survey measured drawings and photographs", "Public domain, but they are pictures "
     "(TIFF and JPEG) with no words to read; only the written data pages of log houses and barns are built. Index: "
     "https://www.loc.gov/collections/historic-american-buildings-landscapes-and-engineering-records/"),
    ("WikiHouse Skylark block files (CAD and CNC cutting files)", "CC BY-SA 4.0, but they are machine files, not "
     "plans a reader can use offline; the guide is built and the files linked. Index: "
     "https://github.com/wikihouseproject/Skylark"),
    ("DOE Standard Work Specifications summary flyer (hep_sws.pdf)", "A two-page summary of the full specifications, "
     "which are built. Index: https://www.energy.gov/sites/prod/files/2014/01/f7/hep_sws.pdf"),
    ("Non-commercial or personal-use sources: Keeping the Heat In and other NRCan and AAFC publications, the "
     "Canadian Farm Buildings Handbook (1988), state weatherization field guides (CC BY-NC-SA), the University of "
     "Idaho Extension archive, Build It with Bales", "Crown copyright for non-commercial use, CC BY-NC-SA, \"In "
     "Copyright - Educational Use Permitted\" or private use only: the toolkit is sold, so written permission is "
     "needed. Index: https://publications.gc.ca/collections/Collection/M92-1-2002E.pdf"),
    ("Sources needing a permission letter: the Canada Plan Service archive (CSBE), University of Arkansas plans, "
     "CMHC guides, the HUD Rehab Guide, the Fair Housing Act Design Manual, Canadian federal works of 1929 to 1975, "
     "ERIC's Construction Print Reading, NC State's universal design guides, the Canadian Wood Council",
     "No licence stated, contractor works, copyright with terms that need consent, or possibly restored US copyright "
     "(the research notes' group C). Index: https://csbe-scgab.ca/publications/canada-plan-service-archive"),
    ("Not allowed: Open Source Ecology, Oregon State Extension, NC State Libraries and CALS, the UNT Digital Library, "
     "Saskatchewan and Manitoba government sites, research.fs.usda.gov, the Biodiversity Heritage Library, "
     "strawbale.com, and Internet Archive lending-library copies", "Their robots.txt shuts out AI companies' readers "
     "or says ai-train=no, or the copies are borrow-only and in copyright. Index: https://www.opensourceecology.org/"),
    ("planservice.ca, cpsplans.com, sws.nrel.gov, huduser.gov, rd.usda.gov, extension.okstate.edu, cwc.ca",
     "Could not be read from the research machine on 2026-11-28 (no answer, an empty page or 403); not a licence "
     "judgment. Index: https://www.planservice.ca/"),
]


def main(argv=None):
    """The command line (see the module docstring)."""
    return K.main_for(COLLECTION, __doc__, argv)


if __name__ == "__main__":
    sys.exit(main())
