"""Open textbooks, courses and training from the research note of 2026-11-28 (group A: clearly free to
redistribute, so they may go into the toolkit, which is sold), in the existing groups "Textbooks", "Courses" and
"Reference, history". Keys: otext:<name>. Request words (each at most 256 jobs):
  otext-science      Benjamin Crowell's nine physics and calculus books, Kuphaldt's Lessons in Industrial
                     Instrumentation and Socratic Electronics worksheets, the NIST/SEMATECH e-Handbook of Statistical
                     Methods, and MacTutor's History of Mathematics (one book per letter of its biographies)
  otext-computing    SICP, Dive into Deep Learning, The Architecture of Open Source Applications, The Turing Way, the
                     Carpentries' lessons (Software, Data and Library Carpentry), the OSSU curriculum, Free
                     Programming Books and the Exercism problem descriptions
  otext-open-books   African Minds' open books (five books of books), Open Washington's OER course and the New World
                     Encyclopedia (one book per letter)
  open-textbooks     every book of this module, with the index

What this module builds, in plain words, each IN FULL:
  - Benjamin Crowell (Light and Matter): Mechanics, Fields and Circuits, Modern Physics, Conceptual Physics, Problems
    in Introductory Physics, Fundamentals of Calculus, Relativity for Poets, Special Relativity and General
    Relativity, CC BY-SA 3.0 (the Internet Archive copies he links, or his own PDFs; the licence line checked on his
    site and in each PDF at every build). His "Light and Matter" series is already in the Open Textbook Library
    catalogue (cat:otl), so it is not repeated.
  - Tony R. Kuphaldt: Lessons in Industrial Instrumentation (CC BY 4.0, one very large PDF) and the Socratic
    Electronics worksheets (CC BY 3.0 US, every worksheet PDF of his archive), from ibiblio.org.
  - NIST/SEMATECH e-Handbook of Statistical Methods: its eight chapter PDFs, a US government work.
  - Structure and Interpretation of Computer Programs, 2nd edition (Abelson and Sussman, MIT Press), CC BY-SA 4.0.
  - Dive into Deep Learning (Zhang, Lipton, Li and Smola), the PyTorch edition's PDF, text under CC BY-SA 4.0.
  - The Architecture of Open Source Applications, its four volumes (I, II, The Performance of Open Source
    Applications, 500 Lines or Less), CC BY 3.0.
  - The Turing Way, the handbook of reproducible, ethical and collaborative data science, CC BY 4.0.
  - The Carpentries' lessons: Software Carpentry (the Unix shell, Git, Python, R, SQL), Data Carpentry (spreadsheets,
    OpenRefine, R, Python, SQL, genomics) and Library Carpentry (shell, Git, OpenRefine, data, spreadsheets), each
    lesson one book, CC BY 4.0 (each page's footer).
  - OSSU's Computer Science curriculum (MIT), the Free Programming Books lists (CC BY 4.0) and Exercism's problem
    descriptions (MIT), from their repositories.
  - MacTutor History of Mathematics (University of St Andrews): every biography and the history topics, CC BY-SA 4.0
    (its "Extras" pages, which it does not own, are left out).
  - African Minds' open books (South Africa): each book whose own front pages say CC BY 4.0 (a book under a
    non-commercial or no-derivatives licence is left out at build time).
  - Open Washington's OER course (Washington State Board for Community and Technical Colleges), CC BY 4.0.
  - The New World Encyclopedia, CC BY-SA 3.0: much of it edited from Wikipedia, so it is a second opinion, not a
    first source; one book per letter.
  - otext:index, the guide to these books (facts and links, CC0).

Not built (NOT_INCLUDED): the Teach Computing Curriculum (its lessons say "Log in to download"), WikiDoc (it did not
answer), the Commonwealth of Learning's OAsis and the Pressbooks networks (they now block programs).

Run from the repository's folder:
  python3 textbooks/open_textbooks.py otext:index --out build/textbooks
  python3 textbooks/open_textbooks.py otext:sicp --out build/textbooks --limit 3
  python3 textbooks/open_textbooks.py --list open-textbooks
"""

import os
import re
import string
import sys
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import open_refs_kit as G  # noqa: E402
import practical_index as X  # noqa: E402
import refs_kit as K  # noqa: E402

PREFIX = "otext"
GROUP = "textbooks"
COURSE = "course"
HISTORY = "history"
GROUPS = {}                     # the groups already exist

# ====================================================================== physics, maths and instrumentation

LM = "https://www.lightandmatter.com"
LM_TEXT = r"Benjamin Crowell, CC-BY-SA license"
LM_PDF_TEXT = r"(?i)Creative Commons|CC[- ]BY[- ]SA|Attribution[- ]ShareAlike"
CROWELL = dict(group=GROUP, publisher="Benjamin Crowell (Light and Matter)", country="United States",
               licence="CC BY-SA 3.0", licence_url="https://creativecommons.org/licenses/by-sa/3.0/us/",
               licence_page=f"{LM}/", licence_text=LM_TEXT, pdf_licence_text=LM_PDF_TEXT, level="college",
               notice="Copyright (c) Benjamin Crowell, licensed under the Creative Commons Attribution-ShareAlike "
                      "licence (CC BY-SA 3.0 US); copies and changes keep the same licence (share-alike).")


def crowell(name, title, subject, description, archive="", pdf=""):
    """One of Crowell's books: an Internet Archive item he links, or his own PDF."""
    where = dict(archive=archive) if archive else dict(pdf=pdf, page=pdf)
    return dict(CROWELL, name=name, title=title, subject=subject, description=description, **where)


PHYSICS_PDFS = [
    crowell("crowell_mechanics", "Mechanics (Benjamin Crowell)", "Physics", "A calculus-based first-year physics book: "
            "motion, forces, Newton's laws, conservation of energy and momentum, rotation, gravity and vibrations, "
            "with worked examples and problems.", archive="me_20220102"),
    crowell("crowell_fields_circuits", "Fields and Circuits (Benjamin Crowell)", "Physics", "Electricity and "
            "magnetism for first-year physics: charge, circuits, fields, electromagnetism and electromagnetic "
            "waves.", archive="fac_20220102"),
    crowell("crowell_modern_physics", "Modern Physics: with waves, thermodynamics and optics (Benjamin Crowell)",
            "Physics", "Waves, thermodynamics, optics, relativity and quantum physics for first-year students.",
            archive="mod_20220102"),
    crowell("crowell_conceptual_physics", "Conceptual Physics (Benjamin Crowell)", "Physics", "Physics without "
            "calculus for non-science students: motion, energy, light, electricity, relativity and the atom.",
            archive="cp_20220102"),
    crowell("crowell_problems_intro_physics", "Problems in Introductory Physics (Benjamin Crowell)", "Physics",
            "A large book of physics problems for first-year courses, many with answers and solutions.",
            pdf=f"{LM}/problems/problems.pdf"),
    crowell("crowell_fundamentals_calculus", "Fundamentals of Calculus (Benjamin Crowell, with Sigurd Angenent)",
            "Mathematics: calculus", "A first course in calculus: rates of change, derivatives, integrals and their "
            "uses, with problems.", archive="fund_20220102"),
    crowell("crowell_relativity_for_poets", "Relativity for Poets (Benjamin Crowell)", "Physics: relativity",
            "Einstein's special and general relativity explained for readers without advanced maths.",
            archive="poets_202201"),
    crowell("crowell_special_relativity", "Special Relativity (Benjamin Crowell)", "Physics: relativity",
            "A full course in special relativity: spacetime, the Lorentz transformation, dynamics and the geometry "
            "of spacetime.", archive="sr_20220102"),
    crowell("crowell_general_relativity", "General Relativity (Benjamin Crowell)", "Physics: relativity",
            "A graduate-level introduction to general relativity: curvature, Einstein's equations, black holes and "
            "cosmology.", pdf=f"{LM}/genrel/genrel.pdf"),
]

KUPHALDT = "https://www.ibiblio.org/kuphaldt/socratic"
INSTRUMENTATION_PDFS = [
    dict(group=GROUP, name="kuphaldt_lessons_industrial_instrumentation", title="Lessons in Industrial "
         "Instrumentation (Tony R. Kuphaldt)", subject="Industrial instrumentation and control",
         publisher="Tony R. Kuphaldt (Bellingham Technical College; hosted by ibiblio)", country="United States",
         licence="CC BY 4.0", licence_url=G.CC_BY_4, pdf=f"{KUPHALDT}/sinst/book/liii.pdf", page=f"{KUPHALDT}/sinst/",
         licence_page=f"{KUPHALDT}/sinst/", licence_text=r"Lessons In Industrial Instrumentation textbook, and files "
         r"on this site created by Tony Kuphaldt are licensed under the Creative Commons Attribution 4\.0",
         level="college",
         description="The complete trade textbook for instrument technicians: measurement of pressure, level, flow, "
                     "temperature and analysis, signals and instrument calibration, control valves, PID control and "
                     "loop tuning, PLCs and digital networks, process safety, and the physics, chemistry and maths "
                     "behind them. One very large PDF (about 3,000 pages).",
         notice="Copyright (c) Tony R. Kuphaldt, licensed under the Creative Commons Attribution 4.0 International "
                "Public License (https://creativecommons.org/licenses/by/4.0/)."),
]
SOCRATIC_SPEC = dict(name="kuphaldt_socratic_electronics", title="Socratic Electronics worksheets (Tony R. Kuphaldt)",
                     subject="Electronics (self-study questions with answers)", group=COURSE,
                     publisher="Tony R. Kuphaldt", country="United States", licence="CC BY 3.0",
                     licence_url=G.CC_BY_3_US, archive=f"{KUPHALDT}/work_pdf.tar.gz", licence_page=f"{KUPHALDT}/",
                     licence_text=r"These worksheets and all related files are licensed under the Creative Commons "
                                  r"Attribution 3\.0 United States License",
                     description="Kuphaldt's question-and-answer worksheets for learning electronics by working it "
                                 "out: DC and AC circuits, semiconductors, amplifiers, digital logic, motors and "
                                 "more, each worksheet with its questions and answers, from his archive of every "
                                 "worksheet PDF.",
                     notice="Copyright (c) 2003-2009 Tony R. Kuphaldt, licensed under the Creative Commons "
                            "Attribution 3.0 United States License (https://creativecommons.org/licenses/by/3.0/us/). "
                            "The worksheets' drawings are left out; questions that depend on a drawing say so.")
SOCRATIC_BOOK, SOCRATIC_SIGN = G.tar_pdf_maker(PREFIX, SOCRATIC_SPEC)

NIST_PFF = "https://www.itl.nist.gov/div898/handbook/toolaids/pff"
NIST_SPEC = dict(name="nist_sematech_ehandbook", title="NIST/SEMATECH e-Handbook of Statistical Methods",
                 subject="Statistics (practical)", group=GROUP, publisher="National Institute of Standards and "
                 "Technology (NIST) and SEMATECH", country="United States", licence=K.US_GOV,
                 licence_url=K.US_GOV_URL, source="https://www.itl.nist.gov/div898/handbook/",
                 licence_page=K.GOVINFO_POLICY, licence_text=K.GOVINFO_TEXT,
                 pdfs=[("1. Exploratory Data Analysis", f"{NIST_PFF}/eda.pdf"),
                       ("2. Measurement Process Characterization", f"{NIST_PFF}/mpc.pdf"),
                       ("3. Production Process Characterization", f"{NIST_PFF}/ppc.pdf"),
                       ("4. Process Modeling", f"{NIST_PFF}/pmd.pdf"),
                       ("5. Process Improvement", f"{NIST_PFF}/pri.pdf"),
                       ("6. Process or Product Monitoring and Control", f"{NIST_PFF}/pmc.pdf"),
                       ("7. Product and Process Comparisons", f"{NIST_PFF}/prc.pdf"),
                       ("8. Assessing Product Reliability", f"{NIST_PFF}/apr.pdf")],
                 description="The standard plain-language reference for practical statistics, by NIST: exploring "
                             "data, measurement, production processes, modelling, process improvement, quality "
                             "control charts, comparisons and reliability, with worked case studies.",
                 notice="A work of the National Institute of Standards and Technology (public domain in the United "
                        "States, 17 U.S.C. 105).")
NIST_BOOK, NIST_SIGN = G.pdf_set_maker(PREFIX, NIST_SPEC)

# MacTutor: every biography (one book per letter) and the history topics.
MACTUTOR = "https://mathshistory.st-andrews.ac.uk"
MACTUTOR_LICENCE = dict(licence="CC BY-SA 4.0", licence_url=G.CC_BY_SA_4,
                        licence_page=f"{MACTUTOR}/Miscellaneous/copyright/",
                        licence_text=r"the text of MacTutor by JOC / EFR is licensed under a Creative Commons "
                                     r"Attribution-ShareAlike 4\s*\.\s*0 International License",
                        notice="MacTutor History of Mathematics, by J J O'Connor, E F Robertson and others (School of "
                               "Mathematics and Statistics, University of St Andrews). Text licensed under the "
                               "Creative Commons Attribution-ShareAlike 4.0 International licence; pictures and the "
                               "Extras pages are not included.")
MACTUTOR_LETTERS = list(string.ascii_lowercase)
MACTUTOR_GUIDES = [
    G.web(HISTORY, f"mactutor_biographies_{c}", f"MacTutor History of Mathematics: biographies, {c.upper()}",
          "History of mathematics", "University of St Andrews (MacTutor)", "United Kingdom",
          MACTUTOR_LICENCE["licence"], MACTUTOR_LICENCE["licence_url"], MACTUTOR_LICENCE["licence_page"],
          MACTUTOR_LICENCE["licence_text"], f"{MACTUTOR}/Biographies/letter-{c}/",
          r"^https://mathshistory\.st-andrews\.ac\.uk/Biographies/(?!letter-)[A-Za-z0-9_]+/$",
          f"MacTutor's biographies of mathematicians whose names start with {c.upper()}: their lives, work and "
          "times, from ancient to modern.", MACTUTOR_LICENCE["notice"], depth=1, limit=600)
    for c in MACTUTOR_LETTERS
] + [
    G.web(HISTORY, "mactutor_history_topics", "MacTutor History of Mathematics: history topics",
          "History of mathematics", "University of St Andrews (MacTutor)", "United Kingdom",
          MACTUTOR_LICENCE["licence"], MACTUTOR_LICENCE["licence_url"], MACTUTOR_LICENCE["licence_page"],
          MACTUTOR_LICENCE["licence_text"], f"{MACTUTOR}/HistTopics/",
          r"^https://mathshistory\.st-andrews\.ac\.uk/HistTopics/[A-Za-z0-9_-]+/$",
          "MacTutor's essays on the history of mathematics: numbers and counting, algebra, geometry, calculus, "
          "mathematicians and their societies, and mathematics in many cultures.", MACTUTOR_LICENCE["notice"],
          depth=1, limit=600),
]

# ====================================================================== computing

SICP = "https://mitp-content-server.mit.edu/books/content/sectbyfn/books_pres_0/6515/sicp.zip"
D2L = "https://d2l.ai"
AOSA = "https://aosabook.org/en"
COMPUTING_GUIDES = [
    G.web(GROUP, "sicp", "Structure and Interpretation of Computer Programs, 2nd edition", "Computer science "
          "(programming)", "MIT Press (Harold Abelson and Gerald Jay Sussman with Julie Sussman)", "United States",
          "CC BY-SA 4.0", G.CC_BY_SA_4, f"{SICP}/index.html",
          r"licensed under a Creative Commons Attribution-ShareAlike 4\.0 International License",
          f"{SICP}/full-text/book/book.html", rf"^{re.escape(SICP)}/full-text/book/book-Z-H-\d+\.html$",
          "The classic programming textbook from MIT, in full: building abstractions with procedures and with data, "
          "modularity, objects and state, metalinguistic abstraction, and computing with register machines (in "
          "Scheme).", "Structure and Interpretation of Computer Programs by Harold Abelson and Gerald Jay Sussman "
          "with Julie Sussman is licensed under a Creative Commons Attribution-ShareAlike 4.0 International License "
          "by the MIT Press (share-alike).", depth=1, limit=60, content=G.BODY, level="college"),
    G.web(GROUP, "architecture_open_source_applications", "The Architecture of Open Source Applications (four "
          "volumes)", "Software design", "The AOSA editors (Amy Brown, Greg Wilson and others) and the chapters' "
          "authors", "International", "CC BY 3.0", G.CC_BY_3, f"{AOSA}/index.html",
          r"made available under the Creative Commons Attribution 3\.0 Unported license", f"{AOSA}/index.html",
          rf"^{re.escape(AOSA)}/(v1|v2|posa|500L)/[a-z0-9-]+\.html$",
          "How real programs are built, explained by the people who built them: Volume I and II (Asterisk, Bash, "
          "Git, LLVM, nginx, Mercurial and many more), The Performance of Open Source Applications, and 500 Lines "
          "or Less (small programs written to show how experts think).",
          "Licensed under the Creative Commons Attribution 3.0 Unported licence; each chapter by its named "
          "author(s).", depth=1, limit=200, content=G.BODY,
          units=[(r"/v1/", "Volume I"), (r"/v2/", "Volume II"), (r"/posa/", "The Performance of Open Source "
                 "Applications"), (r"/500L/", "500 Lines or Less")]),
]
TURING = "https://book.the-turing-way.org"
TURING_ENTRY = G.web(
    COURSE, "the_turing_way", "The Turing Way: a handbook for reproducible, ethical and collaborative data science",
    "Data science and research practice", "The Turing Way community (The Alan Turing Institute)", "United Kingdom",
    "CC BY 4.0", G.CC_BY_4, f"{TURING}/", r"Creative Commons Attribution 4\.0 International \(CC-BY-4\.0\)",
    f"{TURING}/", r"^https://book\.the-turing-way\.org/[a-z0-9-]+(/[a-z0-9-]+)*$",
    "The community handbook on doing research and data science well: reproducible research, project design, "
    "communication, collaboration and ethics, with checklists and case studies.",
    "The Turing Way Community. Content licensed under the Creative Commons Attribution 4.0 International licence "
    "(CC-BY-4.0); credit must be given to the creator.", depth=1, limit=900)
# Its pages are drawn by script, so they come from its sitemap, which names them at "localhost:3000" (the address
# its builder ran on): each is read at the site's own address.
TURING_BOOK, TURING_SIGN = G.listed_maker(PREFIX, TURING_ENTRY, f"{TURING}/sitemap.xml",
                                          address_of=lambda u: re.sub(r"^http://localhost:3000", TURING, u))

COMPUTING_PDFS = [
    dict(group=GROUP, name="dive_into_deep_learning", title="Dive into Deep Learning (PyTorch edition)",
         subject="Machine learning and AI", publisher="Aston Zhang, Zachary C. Lipton, Mu Li and Alexander J. Smola "
         "(d2l.ai)", country="International", licence="CC BY-SA 4.0", licence_url=G.CC_BY_SA_4,
         pdf=f"{D2L}/pdf/Dive-into-Deep-Learning-pytorch.pdf", page=f"{D2L}/", licence_page=f"{D2L}/",
         licence_text=r"The text is licensed under CC BY-SA 4\.0", level="college",
         description="A complete, modern textbook of deep learning: linear and multilayer networks, convolutional "
                     "and recurrent networks, attention and transformers, optimisation, computer vision, natural "
                     "language processing, recommender systems and the maths behind them, with code.",
         notice="Text licensed under the Creative Commons Attribution-ShareAlike 4.0 licence (share-alike); its "
                "sample and reference code under a modified MIT licence (d2l.ai)."),
]

# The Carpentries' lessons: (host, lesson, title, what it teaches).
CARPENTRIES = [
    ("swcarpentry", "shell-novice", "Software Carpentry: The Unix Shell", "using the command line: files, pipes, "
     "loops and scripts"),
    ("swcarpentry", "git-novice", "Software Carpentry: Version Control with Git", "keeping track of changes and "
     "working together with Git and GitHub"),
    ("swcarpentry", "python-novice-inflammation", "Software Carpentry: Programming with Python", "Python for "
     "analysing data: variables, lists, loops, functions and errors"),
    ("swcarpentry", "python-novice-gapminder", "Software Carpentry: Plotting and Programming in Python", "Python and "
     "pandas for working with tables of data"),
    ("swcarpentry", "r-novice-inflammation", "Software Carpentry: Programming with R", "R for analysing data"),
    ("swcarpentry", "r-novice-gapminder", "Software Carpentry: R for Reproducible Scientific Analysis", "R and its "
     "packages for data analysis and reports"),
    ("swcarpentry", "sql-novice-survey", "Software Carpentry: Databases and SQL", "asking questions of a database "
     "with SQL"),
    ("datacarpentry", "spreadsheet-ecology-lesson", "Data Carpentry: Data Organization in Spreadsheets", "keeping "
     "data tidy in spreadsheets"),
    ("datacarpentry", "OpenRefine-ecology-lesson", "Data Carpentry: Data Cleaning with OpenRefine", "cleaning "
     "messy data with OpenRefine"),
    ("datacarpentry", "R-ecology-lesson", "Data Carpentry: Data Analysis and Visualization in R", "R for "
     "ecologists"),
    ("datacarpentry", "python-ecology-lesson", "Data Carpentry: Data Analysis and Visualization in Python", "Python "
     "for ecologists"),
    ("datacarpentry", "sql-ecology-lesson", "Data Carpentry: Data Management with SQL", "SQL for ecologists"),
    ("datacarpentry", "shell-genomics", "Data Carpentry: Introduction to the Command Line for Genomics", "the shell "
     "for genomics data"),
    ("datacarpentry", "organization-genomics", "Data Carpentry: Project Organization and Management for Genomics",
     "organising genomics projects"),
    ("datacarpentry", "wrangling-genomics", "Data Carpentry: Data Wrangling and Processing for Genomics",
     "processing sequencing data"),
    ("librarycarpentry", "lc-shell", "Library Carpentry: The UNIX Shell", "the shell for library work"),
    ("librarycarpentry", "lc-git", "Library Carpentry: Introduction to Git", "Git for librarians"),
    ("librarycarpentry", "lc-open-refine", "Library Carpentry: OpenRefine", "cleaning library data with OpenRefine"),
    ("librarycarpentry", "lc-data-intro", "Library Carpentry: Introduction to Working with Data (Regular "
     "Expressions)", "jargon, data and regular expressions"),
    ("librarycarpentry", "lc-spreadsheets", "Library Carpentry: Tidy Data for Librarians", "spreadsheets for "
     "library data"),
]
CARPENTRY_TEXT = r"(?i)licensed under CC[- ]BY 4\.0"
CARPENTRY_GUIDES = [
    G.web(COURSE, f"carpentries_{lesson.lower().replace('-', '_')}", title, "Computing and data skills",
          "The Carpentries and the lesson's authors", "International", "CC BY 4.0", G.CC_BY_4,
          f"https://{host}.github.io/{lesson}/", CARPENTRY_TEXT, f"https://{host}.github.io/{lesson}/",
          rf"^https://{host}\.github\.io/{re.escape(lesson)}/(?!instructor/|aio\.html)[A-Za-z0-9_-]+\.html$",
          f"A short, tested beginner's lesson from The Carpentries on {what}, every episode with its exercises "
          "and solutions.", "Materials licensed under the Creative Commons Attribution 4.0 licence (CC BY 4.0) by "
          "the lesson's authors and The Carpentries.", depth=1, limit=80)
    for host, lesson, title, what in CARPENTRIES
]

MIT_TEXT = r"MIT License.*Permission is hereby granted, free of charge"
OSSU_SPEC = dict(name="ossu_computer_science", title="OSSU Computer Science: a free self-taught degree", subject=
                 "Computer science (self-study plan)", group=COURSE, publisher="Open Source Society University",
                 licence="MIT", licence_url=G.MIT_URL, repo="ossu/computer-science", branch="master",
                 folders=["README.md", "FAQ.md", "CURRICULAR_GUIDELINES.md", "extras"], licence_file="LICENSE",
                 licence_text=MIT_TEXT, part="Curriculum",
                 description="The Open Source Society University's complete plan for learning computer science from "
                             "free online courses: introductory, core and advanced programming, maths, systems, "
                             "theory, security and applications, with prerequisites, time estimates and extra "
                             "readings.",
                 notice="Copyright (c) 2015-2023 Open Source Society University, released under the MIT licence.")
FPB_SPEC = dict(name="free_programming_books", title="Free Programming Books (English lists)", subject="Programming "
                "(a finding list of free books)", group=COURSE, publisher="Free Ebook Foundation and contributors",
                licence="CC BY 4.0", licence_url=G.CC_BY_4, repo="EbookFoundation/free-programming-books",
                branch="main", folders=["books/free-programming-books-langs.md",
                                        "books/free-programming-books-subjects.md", "courses/free-courses-en.md",
                                        "more/free-programming-cheatsheets.md",
                                        "more/free-programming-interactive-tutorials-en.md",
                                        "more/problem-sets-competitive-programming.md"],
                licence_file="LICENSE", licence_text=r"Attribution 4\.0 International", part="Lists",
                description="The Free Ebook Foundation's lists of free programming books, courses, cheat sheets, "
                            "interactive tutorials and problem sets, by language and by subject. Each linked book has "
                            "its own licence: check it before copying the book.",
                notice="Free Programming Books by the Free Ebook Foundation and its contributors, licensed under the "
                       "Creative Commons Attribution 4.0 International licence. The books it links belong to their "
                       "own authors.")
EXERCISM_SPEC = dict(name="exercism_problem_descriptions", title="Exercism problem descriptions (programming "
                     "exercises)", subject="Programming exercises", group=COURSE, publisher="Exercism",
                     licence="MIT", licence_url=G.MIT_URL, repo="exercism/problem-specifications", branch="main",
                     folders=["exercises"], licence_file="LICENSE", licence_text=MIT_TEXT, part="Exercises",
                     skip=r"/(\.meta|canonical-data)", exts=(".md",),
                     description="Every programming exercise of Exercism's shared problem bank, in plain words: what "
                                 "to build, with examples (the same exercises are offered in every programming "
                                 "language).",
                     notice="Copyright (c) 2014, 2019, 2021 Exercism, released under the MIT licence.")
OSSU_BOOK, OSSU_SIGN = G.repo_maker(PREFIX, OSSU_SPEC)
FPB_BOOK, FPB_SIGN = G.repo_maker(PREFIX, FPB_SPEC)
EXERCISM_BOOK, EXERCISM_SIGN = G.repo_maker(PREFIX, EXERCISM_SPEC)

# ====================================================================== open books and the encyclopedia

OPEN_WA = G.web(COURSE, "open_washington_oer", "Open Washington: Open Educational Resources (OER 101)",
                "Open educational resources", "Washington State Board for Community and Technical Colleges",
                "United States", "CC BY 4.0", G.CC_BY_4, "https://www.openwa.org/",
                r"content on this site is licensed under CC BY 4\.0", "https://www.openwa.org/learn",
                r"^https://www\.openwa\.org/learn$",
                "A short course on finding, using, adapting and sharing open educational resources: copyright and "
                "Creative Commons licences, finding OER, accessibility and making your own.",
                "Unless otherwise noted, content on this site is licensed under CC BY 4.0 (Washington State Board for "
                "Community and Technical Colleges).", depth=1, limit=5)

AFRICAN_MINDS = "https://www.africanminds.co.za"
# Its books, from its WordPress sitemap, in six books of books by the first letter of their address.
AM_PIECES = {"0-c": r"^[0-9a-c]", "d-f": r"^[d-f]", "g-l": r"^[g-l]", "m-o": r"^[m-o]", "p-r": r"^[p-r]",
             "s-z": r"^[s-z]"}
AM_FRONT_OK = r"Creative Commons Attribution 4\.0"
AM_FRONT_NOT = r"(?i)Non-?Commercial|NoDerivatives|No Derivatives|BY-NC|BY-ND"
AM_NOT_BOOKS = {"books", "subscribe", "about", "news", "submission", "research", "contact", "feed", "wp-json",
                "terms-and-conditions", "privacy-policy"}


def am_books(piece, cache=None):
    """The pages of African Minds' WordPress sitemap that may be books (one-part addresses, its menu pages left out)
    whose address starts with the letters of piece; a page without a book PDF is skipped when the book is made."""
    out = []
    for u in G.sitemap_urls(f"{AFRICAN_MINDS}/wp-sitemap.xml", cache):
        m = re.match(r"^https://www\.africanminds\.co\.za/([a-z0-9_-]+)/$", u)
        if m and m.group(1) not in AM_NOT_BOOKS and re.search(AM_PIECES.get(piece, "$^"), m.group(1)):
            out.append(u)
    return sorted(dict.fromkeys(out))


def am_pdfs(links):
    """The PDFs of one book from the PDF links of its page: the chapters on books.africanminds.co.za that share the
    first PDF's DOI (intro, 1, 2 ...), or, for an older book, only its first PDF (the whole book; later links on such a
    page are reviews by others)."""
    if not links:
        return []
    first = links[0]
    m = re.match(r"^(https://books\.africanminds\.co\.za/.*/[0-9]+)_[^/]*\.pdf$", first)
    if m:
        return [u for u in links if u.startswith(m.group(1) + "_")]
    return [first]


def am_book(name, work, cache=None, left_out=None, limit=None):
    """otext:african_minds:<piece>: the books of one page of the list, each a part of the book; a book is kept only
    when the front pages of its first PDF say CC BY 4.0 and nothing non-commercial or no-derivatives."""
    import build_textbooks as B
    import publications_more as PM
    left_out = left_out if left_out is not None else []
    piece = name.split(":", 1)[1] if ":" in name else "0-c"
    if not G.licence_still_stated(f"{AFRICAN_MINDS}/books/", r"licensed under a Creative Commons Attribution 4\.0 "
                                  r"International License", cache):
        left_out.append({"title": "African Minds", "reason": "Its site no longer states CC BY 4.0."})
        return None
    book = K.new_book(f"{PREFIX}_african_minds_{piece.replace('-', '_')}", f"African Minds open books: "
                      f"{piece.upper()}", "Education, "
                      "science and society in Africa", GROUP, "African Minds (South Africa) and the books' authors",
                      "CC BY 4.0", G.CC_BY_4, f"{AFRICAN_MINDS}/books/", "Open books from African Minds, the "
                      "not-for-profit publisher in South Africa: education, science, cities, politics and history in "
                      "Africa, each book whole, chapter by chapter.", "Each book by its named authors, published by "
                      "African Minds under the Creative Commons Attribution 4.0 International licence, as its own "
                      "front pages say.", country="South Africa",
                      changes="each chapter's PDF made into a web page (pictures left out)")
    books = am_books(piece, cache)
    if limit:
        books = books[:limit]
    for number, page in enumerate(books, 1):
        pdfs = am_pdfs(G.pdf_links(page, r"^https?://(books|www)\.africanminds\.co\.za/.*\.pdf$", cache))
        if not pdfs:
            continue
        front = PM.pdf_front_words(pdfs[0], cache)[0]
        if not re.search(AM_FRONT_OK, front) or re.search(AM_FRONT_NOT, front):
            left_out.append({"title": page, "reason": "Its front pages do not say CC BY 4.0 (or say non-commercial "
                             "or no-derivatives), so it is left out."})
            continue
        try:
            title = B.first_heading(B.fetch(page, cache)) or page
        except (urllib.error.URLError, OSError):
            title = page
        for n, pdf in enumerate(pdfs, 1):
            body, _c = PM.pdf_item_body(pdf, cache, left_out, f"{title}, part {n}")
            if body:
                book.pages.append(B.Page(f"{number:02d}-{n:02d}-{B.slug(title, 40)}", f"{title}: part {n}",
                                         body, number, title))
                book.originals.append({"url": pdf, "kind": "pdf"})
    return book


def am_sign(name):
    """The weekly sign: the books listed on that page, and the month."""
    import directory_sources as D
    return K.sha(am_books(name.split(":", 1)[-1]), D.month_token())


NWE = "https://www.newworldencyclopedia.org"
NWE_ENTRY = dict(
    K.WEB, group="reference", name="new_world_encyclopedia", title="New World Encyclopedia",
    subject="General encyclopedia", publisher="New World Encyclopedia (Paragon House) and Wikipedia contributors",
    country="International", licence="CC BY-SA 3.0", licence_url=G.CC_BY_SA_3,
    licence_page=f"{NWE}/entry/New_World_Encyclopedia:Creative_Commons_CC-by-sa_3.0",
    licence_text=r"Creative Commons", page_mark=r"Creative Commons CC-by-sa 3\.0 License", source=f"{NWE}/", pages=r"^https://www\.newworldencyclopedia\.org/entry/"
    r"(?!Special:|Template:|File:|Category:|Help:|Info:|New_World_Encyclopedia:|Talk:|User:)[^/?#]+$",
    content=(r'<div id="mw-content-text"[^>]*>', r'<div class="printfooter"|<div id="catlinks"'), drop=G.DROP,
    description="The New World Encyclopedia: general articles on history, people, places, religion, philosophy, "
                "science and the arts, edited by its own editors (much of it starting from Wikipedia articles, so "
                "use it as a second opinion). One book per letter.",
    notice="New World Encyclopedia, licensed under the Creative Commons Attribution-ShareAlike 3.0 licence "
           "(share-alike); many articles are based on Wikipedia articles, credited on each article's history page.",
    piece_titles={c: f"articles {c.upper()}" for c in string.ascii_lowercase} | {"other": "other articles"})
NWE_PIECES = {c: rf"/entry/[{c.upper()}{c}]" for c in string.ascii_lowercase}
NWE_PIECES["other"] = r"/entry/[^A-Za-z]"
NWE_BOOK, NWE_SIGN = G.listed_maker(PREFIX, NWE_ENTRY, f"{NWE}/sitemap/sitemap-index-nwe.xml", pieces=NWE_PIECES)

# ====================================================================== keys and the index


def keys_of(entries):
    """The build keys of some entries of this module."""
    return [f"{PREFIX}:{e['name']}" for e in entries]


GUIDES = MACTUTOR_GUIDES + COMPUTING_GUIDES + CARPENTRY_GUIDES + [OPEN_WA]
PDFS = PHYSICS_PDFS + INSTRUMENTATION_PDFS + COMPUTING_PDFS
SCIENCE_KEYS = keys_of(PHYSICS_PDFS + INSTRUMENTATION_PDFS) + [f"{PREFIX}:kuphaldt_socratic_electronics",
                                                              f"{PREFIX}:nist_sematech_ehandbook"] + \
    keys_of(MACTUTOR_GUIDES)
COMPUTING_KEYS = keys_of(COMPUTING_GUIDES + COMPUTING_PDFS + CARPENTRY_GUIDES) + [f"{PREFIX}:the_turing_way"] + \
    [f"{PREFIX}:ossu_computer_science", f"{PREFIX}:free_programming_books", f"{PREFIX}:exercism_problem_descriptions"]
AM_KEYS = [f"{PREFIX}:african_minds:{p}" for p in AM_PIECES]
NWE_KEYS = [f"{PREFIX}:new_world_encyclopedia:{p}" for p in NWE_PIECES]
OPEN_BOOK_KEYS = AM_KEYS + keys_of([OPEN_WA]) + NWE_KEYS

INDEX_SECTIONS = [
    ("Science, maths and instrumentation", "Physics, calculus, statistics, instrumentation and the history of "
     "maths.",
     [("key", k, e["title"]) for k, e in zip(keys_of(PHYSICS_PDFS + INSTRUMENTATION_PDFS),
                                             PHYSICS_PDFS + INSTRUMENTATION_PDFS)] +
     [("key", f"{PREFIX}:kuphaldt_socratic_electronics", SOCRATIC_SPEC["title"]),
      ("key", f"{PREFIX}:nist_sematech_ehandbook", NIST_SPEC["title"])] +
     [("key", k, e["title"]) for k, e in zip(keys_of(MACTUTOR_GUIDES), MACTUTOR_GUIDES)] +
     [("word", "cat:otl", "the Open Textbook Library, with Crowell's Light and Matter series")]),
    ("Computing and data", "Programming, computer science, data science and AI.",
     [("key", k, e["title"]) for k, e in zip(keys_of(COMPUTING_GUIDES + COMPUTING_PDFS + CARPENTRY_GUIDES),
                                             COMPUTING_GUIDES + COMPUTING_PDFS + CARPENTRY_GUIDES)] +
     [("key", f"{PREFIX}:the_turing_way", TURING_ENTRY["title"]),
      ("key", f"{PREFIX}:ossu_computer_science", OSSU_SPEC["title"]),
      ("key", f"{PREFIX}:free_programming_books", FPB_SPEC["title"]),
      ("key", f"{PREFIX}:exercism_problem_descriptions", EXERCISM_SPEC["title"])]),
    ("Open books and encyclopedias", "African open books, a course on open resources and a general encyclopedia.",
     [("key", k, f"African Minds open books, {k.rsplit(':', 1)[1].upper()}") for k in AM_KEYS] +
     [("key", f"{PREFIX}:open_washington_oer", OPEN_WA["title"])] +
     [("key", k, f"New World Encyclopedia, {NWE_ENTRY['piece_titles'][k.rsplit(':', 1)[1]]}") for k in NWE_KEYS] +
     [("link", "Teach Computing Curriculum (England)", "https://teachcomputing.org/curriculum",
       "Open Government Licence, but its lessons say \"Log in to download\"; the library never logs in."),
      ("link", "WikiDoc", "https://www.wikidoc.org/", "CC BY-SA 3.0, but the site did not answer (28 November "
       "2026).")]),
]
INDEX_BOOK, INDEX_SIGN = X.index_maker(
    PREFIX, GROUP, "Open textbooks and courses: a guide", "Open textbooks and courses",
    "A guide to the open textbooks, courses and lessons added from the research of November 2026: physics, maths, "
    "instrumentation, statistics, computing and data, open books and encyclopedias, with the key of each book.",
    INDEX_SECTIONS, country="International")

MAKERS = {"index": (INDEX_BOOK, INDEX_SIGN), "kuphaldt_socratic_electronics": (SOCRATIC_BOOK, SOCRATIC_SIGN),
          "nist_sematech_ehandbook": (NIST_BOOK, NIST_SIGN), "ossu_computer_science": (OSSU_BOOK, OSSU_SIGN),
          "free_programming_books": (FPB_BOOK, FPB_SIGN),
          "exercism_problem_descriptions": (EXERCISM_BOOK, EXERCISM_SIGN), "african_minds": (am_book, am_sign),
          "new_world_encyclopedia": (NWE_BOOK, NWE_SIGN), "the_turing_way": (TURING_BOOK, TURING_SIGN)}
PIECES = {"african_minds": lambda: list(AM_PIECES), "new_world_encyclopedia": lambda: list(NWE_PIECES)}
WORDS = {
    "otext-science": lambda: SCIENCE_KEYS,
    "otext-computing": lambda: COMPUTING_KEYS,
    "otext-open-books": lambda: OPEN_BOOK_KEYS,
    "open-textbooks": lambda: [f"{PREFIX}:index"] + SCIENCE_KEYS + COMPUTING_KEYS + OPEN_BOOK_KEYS,
}
COLLECTION = K.Collection(PREFIX, GROUP, guides=GUIDES, pdfs=PDFS, makers=MAKERS, pieces=PIECES, words=WORDS)

LICENCE_LINES = {
    "otext_crowell": "www.lightandmatter.com: \"Web site and books (c) 1998-2019 Benjamin Crowell, CC-BY-SA license\" "
                     "(each book page links CC BY-SA 3.0 US); the licence line is checked again in each PDF's front "
                     "pages at every build.",
    "otext_kuphaldt": "ibiblio.org/kuphaldt/socratic/sinst/: \"These worksheets, the Lessons In Industrial "
                      "Instrumentation textbook, and files on this site created by Tony Kuphaldt are licensed under "
                      "the Creative Commons Attribution 4.0 International Public License\"; /socratic/: \"These "
                      "worksheets and all related files are licensed under the Creative Commons Attribution 3.0 "
                      "United States License\".",
    "otext_nist": "itl.nist.gov/div898/handbook: a work of NIST, a US government agency (17 U.S.C. 105, checked on "
                  "govinfo.gov's policies page at every build).",
    "otext_mactutor": "mathshistory.st-andrews.ac.uk/Miscellaneous/copyright/: \"Except where otherwise noted, the "
                      "text of MacTutor by JOC / EFR is licensed under a Creative Commons Attribution-ShareAlike 4.0 "
                      "International License. Exceptions include: Extras pages\" (not read).",
    "otext_sicp": "SICP's site: \"Structure and Interpretation of Computer Programs by Harold Abelson and Gerald Jay "
                  "Sussman with Julie Sussman is licensed under a Creative Commons Attribution-ShareAlike 4.0 "
                  "International License by the MIT Press.\"",
    "otext_d2l": "d2l.ai: \"The text is licensed under CC BY-SA 4.0 (LICENSE), and the sample and reference code "
                 "under a modified MIT license\".",
    "otext_aosa": "aosabook.org/en/: \"This work is made available under the Creative Commons Attribution 3.0 "
                  "Unported license.\"",
    "otext_turing_way": "book.the-turing-way.org: \"Content License: Creative Commons Attribution 4.0 International "
                        "(CC-BY-4.0)\".",
    "otext_carpentries": "Each lesson page's footer: \"Materials licensed under CC-BY 4.0 by the authors\".",
    "otext_repos": "github.com/ossu/computer-science and github.com/exercism/problem-specifications LICENSE: \"The "
                   "MIT License (MIT)\"; github.com/EbookFoundation/free-programming-books LICENSE: \"Attribution 4.0 "
                   "International\" (each licence file checked at every build).",
    "otext_african_minds": "www.africanminds.co.za: \"The content of this website is licensed under a Creative "
                           "Commons Attribution 4.0 International License\"; each book is kept only when its own "
                           "front pages say CC BY 4.0 (checked at every build).",
    "otext_open_wa": "www.openwa.org: \"Unless otherwise noted, content on this site is licensed under CC BY 4.0.\"",
    "otext_nwe": "www.newworldencyclopedia.org: its articles are under CC BY-SA 3.0 (and the GFDL), as its "
                 "licence page says; robots.txt allows /entry/.",
    "otext_index": "The index (otext:index) is the toolkit's own facts and links, CC0.",
}

NOT_INCLUDED = [
    ("Teach Computing Curriculum (National Centre for Computing Education, England)", "Open Government Licence v3.0, "
     "but each unit's lessons say \"Log in to download\" (checked 2026-11-28); the library never signs in. Index: "
     "https://teachcomputing.org/curriculum"),
    ("WikiDoc (the Living Textbook of medicine)", "CC BY-SA 3.0, but the site did not answer on 2026-11-28 (timed "
     "out). Index: https://www.wikidoc.org/"),
    ("Commonwealth of Learning OAsis and the Pressbooks university networks (eCampusOntario, CAUL and others)",
     "Open licences, but the sites now answer programs with a bot check or \"Request blocked\"; the library does not "
     "get past them. Index: https://oasis.col.org/"),
    ("Kuphaldt's other Socratic Instrumentation files (the old public-domain e-books on his site)", "Not part of "
     "this note's list; the textbook and worksheets are built. Index: https://www.ibiblio.org/kuphaldt/socratic/"
     "sinst/doc/books.html"),
]


def main(argv=None):
    """The command line (see the module docstring)."""
    return K.main_for(COLLECTION, __doc__, argv)


if __name__ == "__main__":
    sys.exit(main())
