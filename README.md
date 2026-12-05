# Toolkit models

Converted AI models that the Digital Accessibility Toolkit (GetBraille.com) downloads the first time you use them.
This repository holds only the model files, the list of models and the script that converts them. It has none of
the program's code.

## Where the files are

The files are in the release **engine-models** of this repository. You never need to download them by hand: the
toolkit downloads the one it needs, checks it and unpacks it. A file bigger than 2 GB is published in numbered parts
(`name.zip.001`, `name.zip.002` and so on). The toolkit joins the parts and checks the SHA-256 of the whole zip.

## The models

All of them are 4-bit (int4) conversions of Qwen3 and Qwen3-VL models from huihui-ai. huihui-ai "abliterated" these
models, which means it removed their refusals. **They have no content filter**, so they will answer requests that
other models refuse. Use them responsibly.

| Key | Model | Engine | Converted from |
| --- | --- | --- | --- |
| ort-qwen3-4b-abliterated | Qwen3 4B, text | ONNX Runtime GenAI (DirectML graphics card, or processor) | [huihui-ai/Huihui-Qwen3-4B-Instruct-2507-abliterated](https://huggingface.co/huihui-ai/Huihui-Qwen3-4B-Instruct-2507-abliterated) |
| ort-qwen3-8b-abliterated | Qwen3 8B, text | ONNX Runtime GenAI (DirectML graphics card, or processor) | [huihui-ai/Huihui-Qwen3-8B-abliterated-v2](https://huggingface.co/huihui-ai/Huihui-Qwen3-8B-abliterated-v2) |
| ov-qwen3-4b-abliterated | Qwen3 4B, text | OpenVINO (Intel graphics, processor, NPU) | [huihui-ai/Huihui-Qwen3-4B-Instruct-2507-abliterated](https://huggingface.co/huihui-ai/Huihui-Qwen3-4B-Instruct-2507-abliterated) |
| ov-qwen3-8b-abliterated | Qwen3 8B, text | OpenVINO (Intel graphics, processor, NPU) | [huihui-ai/Huihui-Qwen3-8B-abliterated-v2](https://huggingface.co/huihui-ai/Huihui-Qwen3-8B-abliterated-v2) |
| ov-qwen3vl-4b-abliterated | Qwen3-VL 4B, pictures and text | OpenVINO (Intel graphics, processor) | [huihui-ai/Huihui-Qwen3-VL-4B-Instruct-abliterated](https://huggingface.co/huihui-ai/Huihui-Qwen3-VL-4B-Instruct-abliterated) |
| ov-qwen3vl-8b-abliterated | Qwen3-VL 8B, pictures and text | OpenVINO (Intel graphics, processor) | [huihui-ai/Huihui-Qwen3-VL-8B-Instruct-abliterated](https://huggingface.co/huihui-ai/Huihui-Qwen3-VL-8B-Instruct-abliterated) |

The exact source commit of each model is in `plan.json`.

### Translation models

79 translation models for the toolkit's offline translation, converted to CTranslate2 with 8-bit (int8) weights:

- 77 OPUS-MT models (keys `opus-mt-...`) by Helsinki-NLP, University of Helsinki
  ([huggingface.co/Helsinki-NLP](https://huggingface.co/Helsinki-NLP)), each for one pair of languages or one
  family of languages, into or out of English;
- MADLAD-400 3B and 7B (keys `madlad400-3b`, `madlad400-7b`) by Google
  ([google/madlad400-3b-mt](https://huggingface.co/google/madlad400-3b-mt),
  [google/madlad400-7b-mt](https://huggingface.co/google/madlad400-7b-mt)), about 400 languages in any direction.

Each zip also holds the original model's `README.md`, which names its authors, and the original SentencePiece files.

## Licence

The Qwen3 and Qwen3-VL models are under the **Apache License 2.0**, the licence of Qwen3 and Qwen3-VL (Alibaba
Cloud) and of huihui-ai's versions. MADLAD-400 is under the Apache License 2.0. Each OPUS-MT model keeps its own
licence: Apache License 2.0, or **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/; the authors are
Helsinki-NLP, University of Helsinki, OPUS-MT). The licence of each is in the toolkit's licence list and in the
original model's page. The full text is in [LICENSE](LICENSE). See [NOTICE](NOTICE) for what was changed. The
conversion script `convert_models.py` is also under the Apache License 2.0.

## How the models are made

The workflow `.github/workflows/convert.yml` converts each model and uploads it:

1. download the original model at its pinned commit;
2. convert it with `onnxruntime_genai.models.builder` or `optimum-cli export openvino`, with 4-bit weights, or, for
   a translation model, with CTranslate2's `ct2-transformers-converter`, with 8-bit weights;
3. zip it, then record its size and SHA-256.

The workflow runs when someone starts it from the Actions page, or when `convert-request.txt` changes on main.
That file lists model keys separated by commas, or `all`.

`plan.json` and `convert_models.py` are copied here from the toolkit by `python tools/convert_models.py --export`.
Change them there, not here.

## Picture Model Training Kit

`training-kit/` teaches the picture model (Qwen3-VL abliterated) to describe pictures the way a blind reader needs,
on your own NVIDIA graphics card. It trains a small add-on (a LoRA adapter) on DOCCI and VizWiz Captions (both CC BY
4.0) and tests the model before and after. Download it from the release **training-kit**, unpack it, and read
`READ ME FIRST.txt`. A trained add-on is published here only if its test shows it describes better.

**Training on an AMD graphics card (new, being tested).** Without an NVIDIA card, the kit now tries AMD graphics as a
second choice: `kit/gpu_backend.py` reads the card's name from Windows and, for a chip that AMD's PyTorch for Windows
(ROCm 7.2.1) supports (Radeon RX 7000 and 9000, Radeon PRO W7000, Ryzen AI 300 and Ryzen AI Max), `kit/amd_setup.cmd`
installs `kit/requirements-amd.txt` (AMD's own wheels, each pinned with its SHA-256) instead of the NVIDIA list. On AMD
the model is trained in 16 bits with ordinary AdamW (bitsandbytes is NVIDIA-only), and the log says which card and
backend were used and why. Nothing changes on an NVIDIA computer. See "Training on an AMD graphics card" and the AMD
tester's checklist in `READ ME FIRST.txt`.

## Open textbooks

The release **textbooks** holds open textbooks and reference works as ZIM files (the offline library format of
Kiwix), one file per book, and `textbooks.json`, the list the Digital Accessibility Toolkit reads (Offline libraries,
Get more, collection "Textbooks"). Each entry has the book's id, title, subject, level (school, college or
reference), publisher and credit, country, licence (non-commercial ones are marked "not for commercial use"),
language, size, SHA-256, number of pages, date (when the file was made), `published` (when the publisher published or
last revised the work: `YYYY-MM-DD`, `YYYY-MM` or `YYYY`, empty when the source does not say; the toolkit ranks newer
works higher), `region` (the state or province a law or guide applies to), and the official address of the
publisher's original PDF (and EPUB) when there is one, and `originals`, every original file and page with its
licence and whether it may be downloaded (see "Originals" below). `groups` maps each group key to the collection
name. The original PDFs are never copied here; the toolkit downloads them from the publisher.

Where the files are (since 28 November 2026). A GitHub release holds at most 1,000 files, and "textbooks" reached
that limit, so the books are now spread over several releases, "shelves" (`textbooks/shelves.py`):

- `textbooks` keeps `textbooks.json` (the address the Toolkit and Program Downloader read, unchanged) and the books
  put there before; it takes no new book, so it never fills.
- New books go to `textbooks-2`, `textbooks-3` ... (the first with room); any other release (`publications-voa`,
  `medicines` ...) is used until it holds 990 files, then `<release>-shelf-2`, `-shelf-3` ...
- Every book's entry in `textbooks.json` has its own `release` and full download address `url`; programs download
  each book from its `url`, never from a release name they work out themselves.
- `textbooks-manifests` holds the build manifests waiting for the next catalogue merge.
- `textbooks-catalogue` holds a backup copy of `textbooks.json` and the one before it (`textbooks-previous.json`).
- The merge stops with an error, publishing nothing, when the old catalogue cannot be read (it never starts from
  "0 books"), refuses a catalogue shorter than the published one, uploads the new one under a temporary name before
  it replaces the old one, and the clean-up deletes only an older copy of a book the catalogue lists.

The repair of 28 November 2026 (Actions > **Repair textbooks catalogue** > Run workflow; `tools/repair_textbooks.py`).
Before these rules, the full release made `textbooks.json` disappear and the merges that followed deleted older books
their short catalogue did not list; "Build textbooks" and "Textbooks hourly backfill" were switched off to stop it.
The repair moves the manifests waiting in `textbooks` to `textbooks-manifests` (each copy checked before the original
is deleted), deletes half-uploaded files, puts `textbooks.json` back together (`tools/recover_textbooks_catalogue.py`:
the last saved catalogue in `tools/recovery-2026-11-28/`, every book file that still exists, the waiting manifests,
and books no catalogue knew read from their own ZIM files and marked `recovered`), checks and publishes it, and can
switch the two build workflows back on. Leave "Dry run" ticked first to see what it would do; untick it to repair.
Its summary page lists the keys to build again, in batches to paste into Build textbooks > keys.

The files are ordinary ZIM files, so the free Kiwix apps (Windows, Android, iOS, kiwix-serve) open them too.

What is built (`textbooks/sources.py` lists every source, the licence lines that were checked, and what was left out
and why):

- **OpenStax** (Rice University) textbooks, from the openstax/osbooks-* repositories on GitHub (with git; openstax.org's
  robots.txt keeps programs out of its book files). OpenStax changed most of its books from CC BY 4.0 to
  CC BY-NC-SA 4.0 in March and April 2026: those books are built from the last version before the change, which
  OpenStax published under CC BY 4.0 (the commit and the reason are in textbooks/sources.py, OSBOOKS_PINS, and in
  each book's catalogue entry). Each book's licence is read from that version's collection and LICENSE files every
  time it is built; a book whose version is CC BY-NC-SA is shown as "not for commercial use, personal use only".
  Retired editions are left out.
- **Siyavula** (South Africa) mathematics, physical sciences and natural sciences school textbooks, CC BY 4.0, from
  Siyavula's online reader (allowed by its robots.txt); the books are named by subject and grade, crediting
  Siyavula Education (its "Everything Maths" and "Everything Science" names are its trademarks and are not used).
- **Reference works** of international bodies (the WHO's Model List of Essential Medicines, the World Bank's World
  Development Report 2024, FAO's State of Food and Agriculture 2024), from their open repositories, with the licence
  of each record (CC BY 3.0 IGO, or CC BY-NC-SA 3.0 IGO). These DSpace repositories' robots.txt shuts programs out
  of their programming interface (/server/api/...) except file contents, so since 4 December 2026 the record is read
  from the item's own web page (/handle/<handle>) and the PDF from /server/api/core/bitstreams/<id>/content
  (`build_textbooks.dspace_record`), at their Crawl-delay of 10 seconds.
- **Reference, non-profits** (group `nonprofit`): openly licensed guides of non-profit organisations, from their
  web pages: the Electronic Frontier Foundation's Surveillance Self-Defense (CC BY 4.0), People's Law School's
  plain-language legal information for British Columbia (CC BY-NC-SA 4.0, text only) and the W3C Web Accessibility
  Initiative's Curricula on Web Accessibility (CC BY 4.0). Each guide's licence page is checked at every build, and a
  page without the guide's licence line is left out.
- **Reference, field manuals** (group `fieldmanual`): US military manuals on survival, first aid, map reading,
  rigging, field sanitation, cold weather and mountaineering, US government works (public domain), judged by the
  release rule for military publications (`military_release.py`, the same file in packs, textbooks, manuals and the
  training kit; the owner's decision of 22 November 2026): a copy from the Internet Archive, a government (.gov,
  .mil) or a museum site comes in with or without Distribution Statement A, and its notice says truthfully which; a
  copy printing a restricted marking (Distribution B to F, FOUO, CUI, NOFORN, export control) is published only when
  the government itself publishes it openly, else it is personal use only (the owner fetches it himself); an old
  classification marking only when declassified and released, never from a leak site; a third-party site's copy
  still needs the statement. Chapters about weapons or tactics are left out. Copies from the Internet Archive
  (armypubs.army.mil's robots.txt shuts out automated readers). Also two UK documents under the Open Government
  Licence v3.0 from gov.uk: the Maritime and Coastguard Agency's Survival at Sea notice (MSN 1560) and the Ministry
  of Defence's first-aid chapter of JSP 375. Since November 2026 also two Army field hygiene manuals (FM 21-10, TC
  4-02.3), and since 22 November 2026, under the new rule, FM 4-25.10, FM 21-76 (1992), FM 31-70, FM 10-23, FM 3-4,
  FM 24-18 (1965) and AFR 64-4 (`textbooks/reference_more.py`).
- **Courses** (group `course`): US Navy nonresident training courses (the same release rule): sixteen modules
  of the Navy Electricity and Electronics Training Series (NEETS), Basic Machines, Culinary Specialist and Hospital
  Corpsman (US government works), and six more Navy rate training manuals (Military Requirements for Petty Officer
  Third Class, Quartermaster, Construction Mechanic, Equipment Operator, Alternating Current and Transformers,
  Opticalman), and since 22 November 2026 the 1970s rate training manuals for Construction Electrician,
  Utilitiesman, Engineman, Electrician's Mate and Fireman. PDFs that are scans without words are refused.
- **Reference, governments** (group `government`): Government of Alberta publications under the Open Government
  Licence - Alberta (the Driver's Guide, seniors' safety guides, power-outage preparedness), the newest official PDF;
  the FAA's aviation handbooks (Pilot's Handbook of Aeronautical Knowledge, Airplane Flying, Instrument Flying,
  Aviation Weather, the three Aviation Maintenance Technician handbooks and more) and NIST Handbooks 44, 130 and 133
  (US government works).
- **Reference, laws and rights** (group `law`), one book per law so only the wanted ones are downloaded: US Code
  chapters (ADA, Rehabilitation Act, IDEA, Fair Housing Act, Consumer Credit Protection Act, Social Security Titles II
  and XVI) and Code of Federal Regulations parts (air travel 14 CFR 382, ADA rules 28 CFR 35 and 36 and 29 CFR 1630,
  fair housing 24 CFR 100, transportation 49 CFR 37, telecommunications accessibility 47 CFR 6, 7, 14 and 64 subpart
  F, Section 508 standards 36 CFR 1194, IDEA rules 34 CFR 300, food labeling 21 CFR 101) from govinfo.gov's newest
  annual editions (public domain; key `laws-more` adds larger ones such as Regulation Z and the SSA rules), the FTC's
  consumer rules (Funeral Rule, warranties, care labels, Cooling-Off Rule, Telemarketing Sales Rule), and with
  `laws-more` drug labelling (21 CFR 201), Medicare Parts B and D (42 CFR 410, 423) and the FMCSA driver rules (49 CFR
  390-396); the Social Security Act's Titles II, XVI, XVIII and XIX as amended (govinfo statute compilations); Canada's
  Accessible Canada Act and Regulations, Canadian Human Rights Act, Employment Equity Act and accessible
  transportation regulations from Justice Laws (Reproduction of Federal Law Order; marked "not the official
  version"); and the UK's Equality Act 2010, Consumer Rights Act 2015, Care Act 2014 and Landlord and Tenant Act 1985
  from legislation.gov.uk (Open Government Licence v3.0). One page per section (or part), listed under its subpart,
  part or chapter; editorial notes left out.
- **Reference, consumer and money** (`consumer`), **health and safety** (`health`), **disability and
  accessibility** (`disability`) and **science and nature** (`science`): US government guides in the public domain
  (Ask CFPB, Section508.gov, ADA.gov, NIDDK health information, FDA Consumer Updates, the National Cancer Institute's
  "About cancer", USGS This Dynamic Earth) and PDFs (IRS Publications 17, 554 and 907, Medicare & You, the 2010 ADA
  Standards), and UK guides under the Open Government Licence (the NHS Health A to Z, GOV.UK's guides for disabled
  people and on benefits, the Highway Code). Each site's copyright policy is checked at every build.
- A "NoDerivatives" work only kept whole with its text unchanged (format conversion only, which CC licences allow):
  every page then says "Converted to an accessible format; the text is unchanged." (W3C WAI documents, the ICEB Rules
  of Unified English Braille, KFF Health News, The Conversation).
- **Publications** (`textbooks/periodicals.py`, keys `publications` and `pub:...`): government reports, open-access
  journal articles, open-licensed news, magazines, parliamentary debates and history, each source split into pieces
  (years, decades, topics, editions, volumes, or state and decade), every item with its date, in its own release
  (`publications-<source>`), listed in `textbooks.json` with `complete` (false while a piece is still being
  collected) and `pieces_done`. Added in November 2026 (`textbooks/publications_more.py`, asked for by key, not in
  the hourly backfill): Government of Canada publications under the Open Government Licence - Canada
  (`pub:canada_ogl`: health, transport, veterans, law; the PDF documents only, as the canada.ca web pages allow only
  non-commercial use), GAO reports by year (`pub:gao_reports:1989` to `2008`), the United States Government Manual
  (`pub:us_government_manual`), ERIC full texts whose own text states public domain or an open Creative Commons
  licence (`pub:eric_open`: vision, braille, assistive technology, deafblindness, adult education), GOV.UK guides
  (`pub:govuk_guides`: carers, pensions, housing, tax and debt, driving), UK drug, device and product safety alerts
  (`pub:uk_safety_alerts:drug-2026`) and USDA Farmers' Bulletins by decade (`pub:usda_farmers_bulletins:1940s`, with
  a notice that old advice can be unsafe). The UK National Archives' teaching resources are a guide
  (`guide:uk_national_archives_teaching_resources`).
- **Blogs and online magazines** (`textbooks/blogs.py`, added November 2026): general-interest blogs with open
  licences, one book per year (`pub:pluralistic:2025`; a month for a small build, `pub:pluralistic:2025-10`), every post
  whole with its date, author and address; the current year in the daily refresh, every earlier year in the hourly
  backfill back to the blog's first post: Cory Doctorow's Pluralistic (CC BY 4.0, serialized fiction left out), the
  Creative Commons blog (CC BY 4.0), Waging Nonviolence (CC BY 4.0), Wikimedia's Diff (CC BY-SA 4.0), EFF's Deeplinks
  blog (CC BY 4.0) and the UK Government Digital Service's accessibility blog (Open Government Licence, group
  "disability"). A site whose robots.txt shuts out AI readers or says `ai-train=no` is not read (Boing Boing,
  Techdirt, MetaFilter and others), nor one whose terms forbid taking stories wholesale or automatically
  (ProPublica, The 19th, Common Dreams); those and the copyrighted ones (Hackaday, Make:, Wired, Ars Technica ...) are
  in `periodicals.NOT_INCLUDED` with their feed address, for the Program Downloader (personal use only).
- **More WCAG and accessibility guides** (`textbooks/accessibility_guides.py`, group "disability", added November
  2026): from W3C, whole and unchanged, WCAG 2.1, Techniques for WCAG 2.2, the ARIA Authoring Practices Guide, How to
  Meet WCAG (Quick Reference), Easy Checks, Accessibility Fundamentals, Web Accessibility Laws & Policies, ATAG 2.0,
  UAAG 2.0, EPUB Accessibility 1.1 and WCAG2ICT (keys `nonprofit:w3c_...`); the US Access Board's Revised 508
  Standards, ADA and ABA Standards and Guide to the ADA Standards, the ICT Testing Baseline and the NLS reference
  guides (public domain); the GOV.UK Service Manual's accessibility pages (Open Government Licence); and the A11y
  Project (Apache License 2.0) (keys `guide:...`). Copyrighted guides (AAArdvark's "WCAG in Plain English", WebAIM,
  Deque, BANA, NFB, ACB ...) are in `sources.NOT_INCLUDED` with their index address.
- **Medicines** (`textbooks/medications.py`, keys `medicines` and `med:...`): the official US labels of medicines,
  read from DailyMed (National Library of Medicine) through its web services: 14 books of prescription medicines
  and 7 of over-the-counter medicines (by first letter), and two of animal medicines (pets and horses; farm
  animals). One page per medicine by its generic name, brand names (US, and Canadian from Health Canada's Drug
  Product Database) leading to it, and each label in the same plain order: what it is for, how to take it,
  warnings (the boxed warning first), side effects, interactions, storage, pregnancy and breastfeeding, the patient
  leaflet (Medication Guide), then the rest of the label, in the label's own words. Every page says "Information,
  not medical advice: ask a pharmacist or doctor" (animals: "ask a veterinarian"). In their own release
  (`medicines`), rebuilt each month after DailyMed's monthly release, old versions kept.
- **Construction plans and building resources** (a top-level heading since 28 November 2026;
  `textbooks/construction_plans.py`, group `construction_plans`, keys `cplan:...`, request word `construction-plans`,
  171 jobs): USDA, University of Tennessee and NDSU farm building and house plans, plan books published before 1931,
  FEMA safe rooms, NPS Preservation Briefs, Wood-Frame House Construction, the 1920s Department of Commerce building
  series, the Cyclopedia of Architecture, Carpentry and Building and more. Each plan keeps its ORIGINAL PDF inside the
  book; a scanned drawing without words gets a page read by Tesseract OCR (Apache-2.0, installed on the build machine
  for `cplan:` keys only), marked "Text read by machine from the drawing; check measurements." Its guide `cplan:index`
  also lists the building books the library already had, by key. Building codes are left out (the owner's decision).
- **Teaching and homeschooling** (a top-level section since 23 November 2026; group key `k12`, group "Teaching and
  homeschooling"; guide `teach:index`, request words `teach-section`, `homeschool`, `teach-us`): the school books
  below, the education books (`edu:`, `edumore:`), the levelled picture books for learning to read, the teachers'
  guides and special education guides, five federal homeschooling booklets (`teach:`), and the state-by-state
  homeschooling laws and open state curricula of all 50 states, DC and the territories (`textbooks/teach_states.py`,
  `tstate:index`, `tstate-laws`, `tstate-curriculum`, `tstate-<region>`): Washington's Since Time Immemorial
  curriculum and standards and the Utah Middle School Math Project (CC BY), Massachusetts' Investigating History (CC
  BY-NC, personal use).
- **School books, K-12** (key `k12`, in "Teaching and homeschooling"): Illustrative Mathematics' student books for
  grades 6 to 8, Algebra 1, Geometry and Algebra 2 and its K-5 family materials (CC BY 4.0), Open Up HS Math (CC
  BY-NC 4.0, personal use only), the Utah State Board of Education's science books for kindergarten to high school
  (CC BY-NC-SA 3.0, personal use only), Siyavula (more grades) and OpenStax's high school books (keys `k12:<name>`,
  `pdf:utah_science_<grade>`); every book shows its grade level.
- **Open courses and personal-use courses** (`textbooks/courses.py`, keys `opencourses`, `personaluse`,
  `course:<source>` and `course:<source>:<piece>`): every LibreTexts book with an allowed licence (from its full
  PDF, split back into its pages, each with its own licence line), BCcampus' open textbooks from its Kolibri Studio
  channel, and, marked "personal use only", Khan Academy, CK-12 and EngageNY from their Kolibri Studio channels
  (Khan Academy is never read from its website), every MIT OpenCourseWare course from its offline zip, and Core
  Knowledge's free materials. Big sources are split into pieces so no build job takes more than 4 hours; each
  source has its own release (`libretexts-<library>`, `courses-bccampus`, `personal-...`). What was looked at and
  not built (SkillsCommons, the BCcampus and eCampusOntario sites, Open Course Library, OER Commons, Saylor,
  TED-Ed, OpenLearn ...) is in `courses.NOT_INCLUDED`, with the reason.
- **Thin topics** (`textbooks/thin_topics.py`, keys `thin` and `thin:<topic>`): more open and public-domain books for
  the topics that had only one to three books and no Kiwix book of their own (birds, mammals, reptiles and
  amphibians, insects and spiders, maps and navigation, boating, sewing and needlework, taxes, braille).
- **Whole open catalogues** (`textbooks/open_catalogues.py`, keys `catalogues`, `cat:<source>` and
  `cat:<source>:<piece>`): every Open Book Publishers book (from Thoth, read from the Internet Archive copies it
  deposited; non-commercial ones personal use only), the Open Textbook Library's books whose own PDF its host lets us
  read (from the snapshot `textbooks/catalogues/otl.json`, made by `tools/snapshot_otl.py` at its two-minute pace),
  and the Internet Archive's openly licensed, pre-1931 and US government texts on each of the library's topics. Each
  book is deduplicated against the library and across editions. Pressbooks Directory, eCampusOntario, Saylor and the
  GPO bookstore could not be read (`open_catalogues.NOT_INCLUDED` says why).

- **The reference-directory repositories** (`textbooks/directory_sources.py`, keys `directory`, `directory-personal`,
  `dir:<name>`, and `textbooks/directory_pubs.py`, keys `pub:<source>:<piece>`), from the owner's inventory of every
  open-repository directory (21 November 2026): US agency guides in the public domain (National Eye Institute in
  English and Spanish, NIDCD, NCCIH, the Administration for Community Living, VA benefits and Blind Rehabilitation,
  US Courts' self-help guides, Energy Saver's remaining articles, Nutrition.gov, the National Agricultural Library,
  Military OneSource); twenty CC BY open-access journals on disability, assistive technology, eye health, ageing,
  rehabilitation, emergency medicine, public health and nutrition, each article whole, from Europe PMC; the Journal
  of Science Education for Students with Disabilities; the Federal Register's final rules and the Congressional
  Record by month, and hearings on disability and blindness by year (govinfo); Wikinews by year (CC BY 2.5, from the
  dump); Frontiers for Young Minds; StoryWeaver and Global Digital Library children's stories by language and
  reading level (from their Kolibri Studio channels); the Encyclopaedia Britannica's first to eighth editions (National
  Library of Scotland, marked old, with the non-US note); the OEIS; Lumen Learning's CC BY courses; Raspberry Pi
  Projects; and the Internet Archive's collections by subject (items before 1931, or US government works). Marked
  "personal use only": Open Yale Courses, Disability Studies Quarterly and four other non-commercial journals, and
  the Internet Archive collections the inventory judged personal use. What was looked at and not built (AHRQ and
  CareerOneStop shut out AI readers, Investor.gov and StudentAid.gov refuse programs, HUD's pages are empty for
  programs, GALILEO's and some university repositories' PDFs sit behind a bot check ...) and the 80 personal-use
  repositories, each with what was done, are in `directory_sources.NOT_INCLUDED` and `directory_sources.PERSONAL`.

- **Books from official data files and copies** (`textbooks/data_books.py`, request word `data-books`, keys
  `databook:...`, the owner's request of 2 December 2026): USDA's Complete Guide to Home Canning (2015 revision,
  split at its own Guides), the FDA Orange Book made from the FDA's monthly data files (one page per active
  ingredient; every trade name leads to it), the USDA NRCS PLANTS checklist (one page per genus, with synonyms and a
  common-name index) and "Emergency radio frequencies", written from the data file
  `textbooks/emergency_radio_frequencies.json` (47 CFR parts 80, 87, 95 and 97, NOAA Weather Radio, CISA's AUXFOG),
  whose every number is checked by `textbooks/test_data_books.py`. What was left out (the Lyons Press edible plants
  book, SARE's books) is in `data_books.NOT_INCLUDED`.

- **Farming, beekeeping and fish farming, openly licensed** (`textbooks/farm_open.py`, request words `farm-open-1` to
  `farm-open-5`, blocks of at most 200 jobs; keys `farm:...`; the owner's decision of 5 December
  2026): BeeAware, Plant Health Australia's honey bee pest, disease and biosecurity pages (CC BY 3.0 Australia,
  `farm:beeaware`); 663 manuals, training and extension guides of the CGIAR research centres from CGSpace
  (`farm:cgspace:<handle>`, WorldFish's among them) and 94 of the International Potato Center's (`farm:cip:<handle>`),
  only Open Access, English and CC BY or CC BY-SA, each record's licence read again at every build; 702 Government of
  Alberta agriculture publications for farmers under the Open Government Licence - Alberta (557 fact sheets in 14
  books, and 145 guides, reference and educational works, one book each); and the 1,000 most-read old vegetable and
  fruit seed and nursery catalogues (before 1931) of the USDA National Agricultural Library's Internet Archive
  collection, 50 to a book (`farm:seeds:<n>`, in the gardening group). The item lists are a snapshot,
  `textbooks/catalogues/farm_open.json`, made by `tools/snapshot_farm_open.py`. Left out, with the reasons, in
  `farm_open.NOT_INCLUDED`: Farm Radio International's scripts (all rights reserved), Virginia Cooperative Extension
  (changes not allowed in so many words), WorldFish's own archive (it shuts out AI readers), Poultry Hub (no licence),
  and every NonCommercial or NoDerivatives item.

How the books are made accessible: one page per chapter and section with headings; an index page listing every unit,
chapter and section; every figure's number, the publisher's description of the picture and its caption as text
(pictures themselves only when the request asks for them); formulas as readable text; tables with captions;
teacher-only notes left out; and on every page the credit and licence.

The ZIM files are written by `textbooks/zimwrite.py`, our own writer made from the openZIM format description: no GPL
library (libzim) is used, not even in the build.

The workflow `.github/workflows/textbooks.yml` builds the books when someone starts it from the Actions page, or when
`textbooks/request.txt` changes on main (keys separated by commas, or `all`; also `nonprofit`, `fieldmanuals`,
`government`, `courses`, `guides`, `laws`, `laws-more`, `group:<group>` such as `group:health`, or one book such as
`law:us_code_ada`; `sources.expand_keys` lists them). `python -m pytest textbooks` tests the builder with a made-up book and a made-up website.

Each book keeps its own licence; the credit and licence are on its welcome page and in `textbooks.json`.

### Originals: the files each book and manual was made from (for the Program Downloader)

Every book in `textbooks.json` and every entry of every manual collection index has a field `originals`: the
publisher's own files and pages the book or entry was made from, with what may be done with each. The owner's
Program Downloader reads the two catalogues from the GitHub releases and downloads every original whose
`may_download` is `true` into `B:\Original sources`; the others are links the owner opens in a browser.

Where the catalogues are (release assets; the addresses always give the newest copy):

| What | Release | Asset name | Address |
| --- | --- | --- | --- |
| Books catalogue | `textbooks` | `textbooks.json` | https://github.com/mark-getbraille/toolkit-models/releases/download/textbooks/textbooks.json |
| Manuals catalogue | `manuals` | `manuals.json` | https://github.com/mark-getbraille/toolkit-models/releases/download/manuals/manuals.json |
| One manual collection's index | `manuals` | `manuals-<key>.<YYYY-MM-DD>.json.gz` (gzipped JSON) | the `url` of the newest entry of `manuals.json` `collections.<key>.versions` (or `RELEASE/` + `collections.<key>.file`) |

`textbooks.json` lists every book, including those whose ZIM file is in another release (`medicines`,
`libretexts-*`, `courses-*`, `personal-*`, `publications-*`): the book's `originals` are in its entry in
`textbooks.json` (`books[]`). `manuals.json` lists the collections (`collections.<key>`, with `original_count` and
`downloadable_count`); the manual records, each with its `originals`, are the `entries[]` of the collection's index
file.

Every format a publisher offers is listed (the owner's decision of 28 November 2026), in his order: a Word or other
editable copy (`docx`, `doc`, `odt`, `rtf`) FIRST, then the PDF, then EPUB and the other book formats (braille-ready
BRF, Kindle, DAISY, plain text), then other files (zip packages, data) and web pages last. A book is built from its
Word copy when its publisher offers one. The shared helper is `textbooks/formats_kit.py`: it adds the formats known
from a publisher's address patterns to every book (an Internet Archive item's file list: its uploaded files, Text PDF,
EPUB, DAISY and OCR text; Project Gutenberg's EPUB, text and zipped HTML; a govinfo.gov package's ZIP and HTML), and
the drivers add what their sources list (DSpace records, LibreTexts, OpenStax, the Open Textbook Library, Open Book
Publishers, open.canada.ca, publication pages that link a Word copy). No conversions of our own are listed.

Each item of `originals`:

| Field | Meaning |
| --- | --- |
| `url` | the original's own address at the publisher (never a copy in this repository) |
| `kind` | `docx`, `doc`, `odt`, `rtf`, `pdf`, `epub`, `brf` (braille-ready), `mobi`, `azw3`, `daisy`, `txt`, `zip`, `imscc`, `html` (a web page), `csv`, `xml`, `json`, `mp3`, `sqlite`, `jpg`, `png` ... |
| `size` | bytes, `0` when not known |
| `sha256` | the file's SHA-256 when the builder downloaded it, else `""` (a web page changes, so it has none) |
| `licence` | the licence or rights as shown to the owner ("CC BY 4.0", "CC BY-NC-SA 4.0, not for commercial use, personal use only", "a US government work (public domain)", "belongs to its maker ...") |
| `may_download` | `true` only when the licence allows copying AND the host's robots.txt (checked when the catalogue was built) and terms allow automated download; otherwise `false` |
| `why` | the reason in plain words, for both answers (for `false`: open the link in a browser) |

Notes for a downloader: personal-use originals (`licence` ending "personal use only") may be downloaded for the
owner's own use only. Books built before this field existed get it when the catalogue is merged; their robots.txt
answer may be "not checked" (so `may_download` is `false`) until the book is built again. The older fields
`original_pdf` and `original_epub` (`{url, size, sha256}`) stay for compatibility; they are also in `originals`.
Download one file at a time, with a pause between requests to the same site, and keep the `url` as given.

### Automatic updates, and where old versions are

The workflows also run on their own, on GitHub's schedule (times in UTC):

- **Daily news, 10:23**: the current pieces of the news sources are built again (Voice of America's recent stories
  and this year, VOA Learning English, Global Voices, NASA, KFF Health News, The Conversation, CRS reports, UK Hansard,
  Oireachtas debates, GOV.UK speeches, and this year of each blog). A news book keeps one file per month.
- **Backfill, every hour at :17**: the next older piece of any source, small and quick sources first (VOA radio
  scripts, Learning English, Milestones, FRUS, CRS, Amber Waves, KFF Health News, Global Voices, ...), then the big
  ones (VOA years, NASA, The Conversation, Hansard, historic newspapers), newest to oldest, one piece at a time.
  A piece too large for one run is published as far as it got with `"complete": false` and continued by the next
  run; VOA's are read by one job at a time.
- **Weekly update check, Sundays 09:41**: every other book's source is asked cheaply whether it changed (a
  repository's newest commit, an edition date, a PDF's checksum or server date, a sitemap's dates); only changed
  books are built again (`textbooks/updates.py`).
- **Manual collections, Wednesdays 09:53** (`.github/workflows/manuals.yml`): every collection is built again.

**Stop switches**: `textbooks/schedule.txt` (`daily`, `backfill`, `weekly`) and `manuals/schedule.txt` (`weekly`):
change `on` to `off` and commit to main; change it back to start again.

**Old versions are kept.** A book or manual collection that changed is published under a new name
(`<name>.<YYYY-MM-DD>.zim`, `manuals-<key>.<YYYY-MM-DD>.json.gz`) and the old file stays. `textbooks.json` and
`manuals.json` list, for each book or collection, `versions` (file, url, size, sha256, published, built,
change_note), newest first; the newest is also in the entry's own fields. A rebuild with the same text adds no
version. When a release nears GitHub's limit of 1,000 files, its oldest versions move to yearly archive releases
(`textbooks-archive-2026`, `publications-voa-archive-2026`, ...) and their addresses in the list follow.

## Your whole library: the master guide, the size plan and the health check

Three tools let you see the whole library in one place. They read only the code and the public releases.

- **The master guide** (`textbooks/library_guide.py`, request word `library-guide`, key `libguide:my_library`) is one
  book in the reference library ("Reference, my library guide"). It is made from the code every time it is built, so
  it never goes out of date. It has a Start here page with links to every page, and one page each for: the reference
  book groups (and a page per group listing every book with what it covers, its size and its licence class: open,
  share-alike, personal use or link-only), the books checked and not built, the manual collections by heading, the
  training kit's topic add-ons (each collection's licence class and whether picture-making may learn from it), the
  picture packs, the Writing Kit's sources, Program Downloader's folders on B:, where each thing lands on B:, the
  size plan and the build health check.
- **The size plan** (`python3 tools/size_plan.py --out build/library-reports`) adds up everything: the data releases
  of this repository and place-packs (every version kept, and newest only), the Kiwix libraries (from the official
  mirror ftp.fau.de, because download.kiwix.org's robots.txt turns programs away; English by default,
  `--all-languages` for every language), the original AI models on Hugging Face that `plan.json` converts, and the
  Writing Kit's big corpora (the newspapers, the court opinions). It says what drives to buy.
- **The health check** (`python3 tools/health_check.py --out build/library-reports`) lists every picture pack, book
  and manual collection that failed, is still building, came out nearly empty (under 10 pictures, under 3 pages,
  under 10 entries) or is not built yet, grouped by cause (too many requests 429, refused 403, robots.txt, ...).

To refresh both reports, run **Actions > Library reports > Run workflow** (`.github/workflows/library-health.yml`).
It attaches `size-plan.txt`, `health-check.txt` and their JSON to the release **library-reports**, where the master
guide reads them the next time it is built.
