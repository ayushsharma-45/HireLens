from __future__ import annotations
import sys
import base64
import binascii
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPSHandler, HTTPRedirectHandler
from http.client import HTTPException
from datetime import datetime, timezone
import socket
import ssl
import os
import time
import threading
import zlib
import uuid

import analytics_core as core
import role_context as rc
import runs
from word_resume import read_word
import pymupdf
import reading
import review
import matching
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "resume_job_matcher_xgb.pkl"
VECTORIZER_PATH = BASE_DIR / "models" / "tfidf_vectorizer.pkl"
MAX_SKILLS = 80
SCORE_BLOCK = 32
DOC_PAGE = 15
FILE_MB = 8

VOCAB = """
Python|Python3|Python 3; Java; JavaScript|JS|ECMAScript; TypeScript|TS; C++; C#|C sharp; C/C++; Objective-C; Swift; Kotlin; Go|Golang; Ruby; Rust; Scala; PHP; Perl; Bash; Shell scripting|shell scripts; PowerShell; R; MATLAB; Dart; VBA; DSA|data structures and algorithms; Data structures|data structure; Algorithms|algorithm design; OOP|OOPS|object oriented programming; System design; Design patterns; Microservices; Distributed systems; Multithreading|multi-threading; Concurrency; Debugging; CMake; Embedded C; Embedded systems; Firmware; Linux; Unix; Windows Server; Operating systems
Machine learning|ML|machine-learning; Deep learning|DL; Artificial intelligence|AI; Generative AI|GenAI|gen AI; NLP|natural language processing; Computer vision; Speech recognition; Speech emotion recognition; Transformers|sentence transformers; BERT; LLMs|LLM|large language models; RAG|retrieval augmented generation; Prompt engineering; PyTorch|torch; TensorFlow; Keras; scikit-learn|sklearn|scikit learn; NumPy; Pandas; Matplotlib; Seaborn; OpenCV; XGBoost; Statistics; Data science; Data analysis|data analytics; Data visualization|data visualisation; Data engineering; Data modeling|data modelling; Data mining; Data cleaning; Data warehousing; Time series forecasting; Statistical analysis; Hypothesis testing; Data pipelines; Data preprocessing; Model evaluation; Web analytics; Business intelligence; Feature selection; A/B testing; Feature engineering; MLOps; Model deployment; Predictive modeling; Time series; Reinforcement learning; LangChain; Hugging Face; Streamlit
HTML|HTML5; CSS|CSS3; Tailwind CSS|tailwind; Bootstrap; React|react.js|reactjs; React Native; Vue.js|Vue|vuejs; Angular|AngularJS; Next.js|nextjs; Node.js|nodejs|node js; Express.js|expressjs; MERN; Django; Flask; FastAPI; Spring Boot; .NET|dotnet; ASP.NET; REST APIs|REST API|RESTful APIs|RESTful API|REST; GraphQL; API development; Web scraping; Frontend development|front-end development; Backend development|back-end development; Full stack development|full-stack development; Flutter; Android; iOS; Web development; UI design; UX design; UI/UX|UX/UI; Figma; Illustrator; Photoshop; Canva; Graphic design; Video editing; AutoCAD; SolidWorks
SQL; NoSQL; MySQL; PostgreSQL|Postgres; SQL Server|MSSQL; SQLite; MongoDB; Oracle; Redis; Snowflake; Databricks; ETL; Kafka; Apache Spark|Spark|PySpark; Hadoop|apache hadoop; Apache Airflow|Airflow; Power BI|PowerBI; Tableau; Excel|Microsoft Excel|MS Excel; Advanced Excel; Pivot tables|pivot table; VLOOKUP; Power Query; MS Office|Microsoft Office; Word|MS Word|Microsoft Word; PowerPoint|Power Point; Google Sheets; SharePoint; Salesforce; SAP; CRM; ERP; Power Automate; Power Apps
Git; GitHub; GitLab; Docker; Kubernetes|K8s; AWS|Amazon Web Services; Azure|Microsoft Azure; Google Cloud|GCP; Cloud computing; DevOps; CI/CD|continuous integration; GitHub Actions; Terraform; Ansible; Jenkins; Prometheus; Grafana; Nginx; SRE; Unit testing; Integration testing; Test automation|automation testing; Manual testing; Selenium|selenium webdriver; Playwright; Cypress; Pytest; JUnit; Postman; Quality assurance|QA; Agile; Scrum; Jira; SDLC
Networking|computer networks; TCP/IP|TCP IP; TCP; UDP; HTTP; DNS; DHCP; VLAN; Routing; Switching; Subnetting; Packet analysis; Deep packet inspection|DPI; Wireshark; Network security; Cybersecurity|cyber security; Firewalls|firewall; Information security; Troubleshooting; Technical support; Hardware; IoT; VLSI; Circuit design; PCB design; Quality control
Communication|communication skills|verbal communication|written communication|interpersonal communication; Public speaking; Technical writing; Business writing; Presentation skills|presentation; Teamwork|team player|team work; Collaboration|collaborative; Leadership|team leadership; Team management; Problem solving|problem-solving|problem solving skills; Critical thinking; Analytical thinking|analytical skills; Logical reasoning; Decision making|decision-making; Creativity; Adaptability; Time management; Attention to detail|detail-oriented; Organization skills|organisational skills|organizational skills; Conflict resolution; Listening|active listening; Interpersonal skills; Empathy; Negotiation|negotiation skills; Mentoring; Coaching; Stakeholder management; Client management; Customer service|customer support; Customer success; Project management; Product management; Business analysis; Requirements gathering; Risk management; Research; Documentation; Sales; B2B sales; Lead generation; Cold calling; Business development; Marketing; Digital marketing; Market research; SEO|search engine optimization; SEM; Content writing; Copywriting; Social media management; Google Analytics; Email marketing; Recruiting|recruitment|talent acquisition; Onboarding; Payroll; Human resources|HR operations; Accounting; Bookkeeping; Financial analysis; Financial modeling; Taxation; Auditing; Tally; GST; Supply chain management; Logistics; Inventory management; Procurement; Operations management; Data entry; Typing; Clinical research; Pharmacovigilance; Nursing; Patient care; Medical coding; First aid; Quality management; Regulatory compliance; Legal research; Contract drafting; Teaching; Lesson planning; Classroom management; Curriculum development; Counseling; Business English; Customer relations; Vendor management; Client relations; Account management; Brand management; Content creation; Campaign management; Email writing; Business communication; Written English; Graphic illustration; Public relations; Proofreading; Translation; Budgeting; Financial reporting; Cost estimation; Tax preparation; Reconciliation; Bookkeeping; Field sales; Sales forecasting; Product design; Manufacturing; Process improvement; Project planning; Demand forecasting; Mechanical design; Welding; Maintenance; CNC machining; Lean Six Sigma; Six Sigma; Revit; CAD; Microsoft Teams; Outlook; Excel macros; Zoho; HubSpot; Workday; Google Ads; Google Workspace; User research; Adobe Premiere Pro; Animation; Motion graphics; Copy editing; WordPress; Decision making; Detail orientation; Strategic planning; Emotional intelligence; Relationship management; People management; Negotiation; Supervisory skills; Cross-functional collaboration; Client communication; Problem analysis; Self-motivation|self motivated; E-commerce|ecommerce; Web design; Public relations; Robotics; Debugging; QA testing; Performance testing; Apache Flink; dbt; BigQuery; Redshift; DynamoDB; Elasticsearch; Kibana; Splunk; Data governance; Team building; Scheduling; Cash handling; Calendar management; Event planning; Sustainability; Solid mechanics; Signal processing; Electrical engineering; Circuit analysis; Machine design; LabVIEW; Verilog; AutoCAD Electrical; CATIA; Tableau Prep; DAX; Microsoft Dynamics; Google Looker Studio; Qlik; Snowpark; Neural networks|neural network; Computer networking; Backend engineering; Play Framework; Node-RED; ASP.NET Core; Spring; Redis; Flask; Fastify; jQuery; Bootstrap; Material UI; Redux; Svelte; Vite; Webpack; NLTK; spaCy; SciPy; Matplotlib; NumPy; IoT development; Object detection; Image processing; Generative adversarial networks; LSTM; CNN; Kubernetes administration
"""
LANGUAGES = "English Hindi French Spanish German Arabic Japanese Mandarin Chinese Bengali Tamil Telugu Marathi Kannada Malayalam Gujarati Punjabi Urdu Portuguese Italian Korean Russian".split()


def clean(text):
    return re.sub(
        r"\s+", " ", unicodedata.normalize("NFKC", text).replace("\u00ad", "")
    ).strip()


def key(text):
    return clean(text).casefold()


def words(pattern):
    return r"(?<![\w+#])(?:" + pattern + r")(?![\w+#])"


ALIASES = {}
for item in VOCAB.replace("\n", ";").split(";"):
    terms = [s.strip() for s in item.split("|") if s.strip()]
    if terms:
        for term in terms:
            ALIASES[key(term)] = terms[0]
for lang in LANGUAGES:
    ALIASES[key(lang)] = lang
ALIASES["c"] = "C"
SHORT = {"go", "r", "c", "rest", "word", "ts", "sem", "react", "rust", "spark"}
LOOKUP = re.compile(
    words("|".join(re.escape(k) for k in sorted(ALIASES, key=len, reverse=True))), re.I
)
LANG = "(?:" + "|".join(LANGUAGES) + ")"
FLUENT = re.compile(
    r"\b(?:fluent(?:ly)?|fluency|full professional proficiency|native[- ]level|c[12])\s+(?:(?:in|at|spoken|written|business|level|and|both)\s+){0,5}("
    + LANG
    + r")\b"
    r"|\b("
    + LANG
    + r")\s*[(\-:–,|]*\s*(?:language\s+)?(?:fluency|fluent|c[12]|native[- ]level)\b",
    re.I,
)
IGNORED = r"(?:about(?:\s+(?:our|the))?(?:\s+(?:company|us|organization|team|business))?|who we are|company (?:overview|profile|background|description|introduction|culture)|our (?:mission|values|story|products|clients|benefits|company|vision|culture|services|platform)|why (?:join|work with) us\??|what we offer|life at [\w &]+|our history|company information|organization overview|additional information|employee benefits|remuneration|who we are\?|perks(?: and benefits)?|benefits(?: and perks)?|compensation(?: and benefits)?|salary|equal (?:employment )?opportunity|how to apply|contact(?: us)?|application process|disclaimer|diversity(?: and inclusion)?|privacy(?: policy)?|what we provide)"
RELEVANT = r"(?:(?:(?:essential|mandatory|preferred|desired|key|core|minimum|basic|additional|required|technical|professional|soft|job|candidate|other|relevant|educational|ideal|language|role|hard|good to have) )*(?:skills?(?: required| and qualifications| & qualifications| and experience| & expertise| set)?|skillset|requirements?|required|expertise|qualifications?(?: and skills)?|experience|competenc(?:ies|y)|responsibilities|duties|criteria|profile|languages?|proficiencies|tools|tech stack|knowledge|expectations)|must[ -]haves?|nice[ -]to[ -]haves?|good[ -]to[ -]haves?|about (?:the |this )?(?:job|role|position)|job (?:description|summary|details|title)|role (?:description|overview|summary)|what (?:you(?:’|')?ll (?:do|need|bring)|you (?:need|bring|will do)|we(?:’|')?re looking for|we expect)|who (?:you are|we need)|your (?:role|profile|impact|background)|roles (?:and|&) responsibilities|job specifications?|what you will need|position summary|we are looking for|eligibility(?: criteria)?)"
HEADER = re.compile(r"^(" + RELEVANT + "|" + IGNORED + r")\s*(?:[:|–—-]\s*|$)", re.I)
CUE = re.compile(
    r"\b(?:you (?:will|must|should|need)|candidates? (?:should|must|will)|(?:we (?:seek|require|are (?:hiring|looking for)))|experience (?:with|in)|required skills?|must (?:have|know|be)|proficien(?:t|cy) in|fluency in|knowledge of|skills? required|looking for (?:a|an)|must[ -]have|candidate profile|job seekers?)\b",
    re.I,
)
COMPANY = re.compile(
    r"^(?:at [^,]+, we |we (?:are (?!hiring|looking|seeking)|build|help|provide|offer|serve|deliver|speciali[sz]e|use|believe|have|work|power)|our (?:company|clients|mission|platform|products?|services|teams?|customers|offices|values|vision|business)|as (?:a|an) (?:global|leading)|founded in|established in|headquartered in)|\b(?:is (?:a|an) (?:leading|global|fast-growing)|equal opportunity employer|(?:global|market) leader in|headquartered in|speciali[sz]es in|serves customers|is (?:a|an) .{0,50}(?:company|firm|provider|startup|agency))\b",
    re.I,
)
NEEDLESS = re.compile(
    r"(?:\b(?:no|without|lacks?|excluding)\s+(?:prior |any |hands-on )?(?:experience (?:with|in) )?|\b(?:does not|doesn.t) (?:know|require) )$",
    re.I,
)


def mentioned(line, listing=False):
    out = []
    fluent = {next(v for v in m.groups() if v).title() for m in FLUENT.finditer(line)}
    for match in LOOKUP.finditer(line):
        term = match.group()
        alias = term.lower()
        before, after = line[: match.start()], line[match.end() :]
        if alias in SHORT and (
            not listing or (len(line.split()) > 4 and not re.search(r"[,|;]", line))
        ):
            if alias in ("r", "c", "go", "ts", "sem", "rest") and not term[0].isupper():
                continue
            if (
                alias in ("word", "spark", "react", "rust")
                and term.islower()
                and len(line.split()) > 5
            ):
                continue
        if alias == "c" and re.match(r"[- ](?:suite|level)|\d", after, re.I):
            continue
        if NEEDLESS.search(before) or re.match(
            r"\s+(?:is |experience )?not (?:required|necessary|needed)", after, re.I
        ):
            continue
        name = ALIASES[alias]
        if name in LANGUAGES and re.search(
            r"(?i)\bflu(?:ent|ency)(?: in)? [a-z]+(?:, [a-z]+)* (?:and|or) $", before
        ):
            fluent.add(name)
        if name in fluent:
            name = "Fluent " + name
        if name not in out:
            out.append(name)
    return out


def candidates_from_list(line, in_section):
    prefix = re.match(
        r"^(?:(?:strong|solid|advanced|practical|hands.on|proven|good|working|demonstrated|basic|excellent) )*(?:experience (?:using|with|in)|expertise in|ability to|proficien(?:t|cy) in|knowledge of|familiarity with|skilled in|understanding of|must (?:know|have)|comfortable with|using)\s*:?\s+",
        line,
        re.I,
    )
    if not prefix and not in_section:
        return []
    tail = line[prefix.end() :] if prefix else line
    values = []
    for chunk in re.split(r"[,;|•·]|\s+(?:or|and|&)\s+|\s+/\s+", tail):
        chunk = re.sub(r"\s*\([^)]*\)", "", chunk).strip(" :–-").rstrip(".")
        chunk = re.sub(
            r"\s+(?:(?:is|are) )?(?:mandatory|preferred|required|skills?|experience|a plus)$",
            "",
            chunk,
            flags=re.I,
        )
        if not (
            2 <= len(chunk) <= 47
            and len(chunk.split()) <= 4
            and re.fullmatch(r"[\w+#./& -]+", chunk)
            and any(c.isalpha() for c in chunk)
        ):
            continue
        if re.search(
            r"\b(?:a|of|job|years?|yrs?|months?|degree|diploma|education|bachelor\w*|master\w*|b\.?tech|m\.?tech|bsc|mba|university|salary|lpa|remote|location|office|us|you|he|she|they|this|work|team|teams|we|must|be|with|some|have|at|in|our|your|for|to|from|on|under|per|will|full time|part time|minimum|apply|experience|preferred|e.g|etc|good|excellent|strong|skills?|communication skills|candidate|hiring|knowledge|proficiency|fluent|internship|any|all|only|required|qualifications?|benefits|competitive|flexible|compensation|responsibilities|bengaluru|india|mumbai|delhi|pune|fresher\w*|interested|notice period|passion|gender|age|race|religion|nationality|marital|willing|immediate|plus|bonus|preferred)\b",
            chunk,
            re.I,
        ):
            continue
        if mentioned(chunk, True) or HEADER.match(chunk):
            continue
        if (
            len(chunk.split()) > 2
            and not prefix
            and not re.search(r"[A-Z].*?[A-Z]", chunk)
        ):
            continue
        values.append(chunk)
    return values


def extract_job(text):
    text = reading.normalize(text)
    found, unseen = {}, []
    explicit = set()
    section = "normal"
    raw = re.sub(
        r"(?i)(?<=\s)((?:" + RELEVANT + "|" + IGNORED + r")\s*[:])", r"\n\1", text
    )
    for segment in re.split(r"\n|[•●▪◆➢►]|(?<=[.!?])\s+(?=[A-Z])", raw):
        line = clean(segment).strip(" #-*–—:•\t")
        line = re.sub(r"^\d{1,2}[.)]\s+", "", line)
        if not line:
            continue
        head = HEADER.match(line)
        if head:
            title = head[1].lower()
            if re.fullmatch(RELEVANT, title):
                section = (
                    "list"
                    if re.search(
                        "skill|stack|tools|competenc|must|languages|nice|preferred|good.to.have",
                        title,
                    )
                    else "required"
                )
            else:
                section = "skip"
            line = line[head.end() :].strip()
        if not line:
            continue
        cue = CUE.search(line)
        if section == "skip" and not cue:
            continue
        if COMPANY.search(line) or re.search(
            r"^((?:job )?location|package|work mode|salary range|designation|benefits|ctc|send your|apply at|our tech stack)\s*[:\-]",
            line,
            re.I,
        ):
            if not cue:
                continue
            line = line[cue.start() :]
        if cue:
            section = "required" if section == "skip" else section
        listing = section == "list" or (
            len(line.split()) <= 12 and ("," in line or "|" in line)
        )
        # Keep positive skill lists separate from exclusions in the same sentence.
        if re.search(
            r"(?i)\b(?:never used|not required to know|no (?:prior )?(?:experience|knowledge) (?:with|in|of))\b",
            line,
        ):
            line = core.positive(line)
        for name in mentioned(line, listing):
            found.setdefault(key(name), name)
            if section == "list":
                explicit.add(key(name))
        if (
            section == "list"
            or (section == "required" and listing and len(line.split()) < 8)
            or (
                listing
                and not head
                and section == "normal"
                and not re.search(r"[/]", line)
            )
        ):
            unseen.extend(candidates_from_list(line, listing or section == "required"))
    for lang in LANGUAGES:
        if key("Fluent " + lang) in found:
            found.pop(key(lang), None)
    if "advanced excel" in found:
        found.pop("excel", None)
    unknown = {
        key(t): t
        for t in unseen
        if key(t) not in found
        and not re.search(
            r"(?i)\b(?:internships?|projects?|employment|examples?|targets|records|figures)\b",
            t,
        )
    }
    if explicit:
        for name in list(found):
            if name not in explicit and not name.startswith("fluent "):
                unknown[name] = found.pop(name)
    return list(found.values())[:MAX_SKILLS], list(unknown.values())[:25]


ACTION = re.compile(
    r"\b(?:built|developed|led|implemented|used|created|shipped|trained|wrote|deployed|managed|analy[sz]ed|designed|integrated|automated|maintained|architected|configured|prepared|negotiated|answered|performed|reduced|delivered|supported|improved|increased|presented|optimized|taught|debugged|tested|migrated|coordinated|collaborated|published|conducted|authored|resolved|handled|facilitated|engineered|translated|mentored)\b",
    re.I,
)
DETAIL = re.compile(
    r"\d+\s*(?:%|ms\b|users|hours|clients|requests|projects|customers|reports|rows|seconds|students)|\b(?:by|using|for|with|to)\b",
    re.I,
)


def pdf_pages(data, role, layout_flags=None):
    if len(data) > FILE_MB * 1024 * 1024:
        raise ValueError(f"{role} exceeds the {FILE_MB} MB limit.")
    try:
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            if not doc.is_pdf:
                raise ValueError("Select a PDF file.")
            if doc.needs_pass:
                raise ValueError(
                    f"{role} is password-protected. Upload an unlocked copy."
                )
            if len(doc) > 60:
                raise ValueError(f"Choose a {role} with 60 pages or fewer.")
            pages, recognized = reading.read_pages(doc, layout_flags)
    except (RuntimeError, OSError, OverflowError) as exc:
        raise ValueError(
            f"Unable to open {role}. Check the PDF and try again."
        ) from exc
    if sum(len(p) for p in pages) > 180000:
        raise ValueError(f"This {role} is too long. Upload a shorter document.")
    blanks = [str(i) for i, p in enumerate(pages, 1) if not any(c.isalpha() for c in p)]
    if len(blanks) == len(pages):
        raise ValueError(
            "We could not read this file. Paste the job description instead."
            if role == "job description"
            else "We could not read this resume. Upload a searchable PDF or a Word file."
        )
    warning = (
        "No text on page(s) " + ", ".join(blanks) + ". Check for missing details."
        if blanks
        else ""
    )
    if recognized:
        warning = (
            warning
            + " Read from a scan (OCR) on page(s) "
            + ", ".join(recognized)
            + ". Verify scanned text."
        ).strip()
    return pages, warning


def evidence(pages, skills, *, check_intro=True):
    wanted = {key(s): s for s in skills}
    extra = {
        s: re.compile(words(re.escape(s)), re.I)
        for s in skills
        if key(s) not in ALIASES and s not in {"Fluent " + lang for lang in LANGUAGES}
    }
    best = {s: dict(level=0, quote="", page=0) for s in skills}
    denied = {}
    for pg, original in core.units(pages):
        normalized = reading.normalize(original)
        line, tail = core.split_evidence(normalized)
        if tail:
            negnames = set(mentioned(tail))
            for name, canonical in wanted.items():
                if canonical in negnames or (
                    canonical in extra and extra[canonical].search(tail)
                ):
                    denied[canonical] = dict(
                        level=0, denied=True, quote=original[:360], page=pg
                    )
        if not line:
            continue
        mentions = set(mentioned(line))
        for lang in LANGUAGES:
            if "Fluent " + lang in mentions:
                mentions.add(lang)
        if "Advanced Excel" in mentions:
            mentions.add("Excel")
        if "C/C++" in mentions:
            mentions.update(["C", "C++"])
        if mentions & {"C", "C++"}:
            mentions.add("C/C++")
        for s, pat in extra.items():
            m = pat.search(line)
            if m and not NEEDLESS.search(line[: m.start()]):
                mentions.add(s)
        for mention in mentions:
            s = wanted.get(key(mention))
            if not s:
                continue
            applied = bool(ACTION.search(line)) and len(line.split()) >= 5
            level = (
                3
                if applied and DETAIL.search(line) and len(line.split()) >= 8
                else (2 if applied else 1)
            )
            intro = check_intro and matching.applied_intro(line, s, mentioned)
            if intro:
                level = 1
            if (level, -int(intro)) > (
                best[s]["level"],
                -int(bool(best[s].get("intro"))),
            ) or (
                level == best[s]["level"]
                and intro == bool(best[s].get("intro"))
                and len(line) > len(best[s]["quote"])
            ):
                quote = original[:360] if normalized != original else line
                if len(line) > 260 and normalized == original:
                    hit = next(
                        (
                            m.start()
                            for m in LOOKUP.finditer(line)
                            if ALIASES[m[0].lower()] == s
                        ),
                        max(0, key(line).find(key(s))),
                    )
                    start = max(0, hit - 85)
                    quote = (
                        ("…" if start else "")
                        + line[start : start + 245]
                        + ("…" if start + 245 < len(line) else "")
                    )
                best[s] = dict(level=level, quote=quote, page=pg)
                if intro:
                    best[s]["intro"] = True
    for name, negative in denied.items():
        if best[name]["level"] < 2:
            best[name] = negative
        else:
            best[name]["conflict"] = True
    return [best[s] for s in skills]


STARTUP_STEPS = (
    ("Skills", "Preparing the skill list"),
    ("Rules", "Loading the matching rules"),
    ("Language", "Starting the language tools"),
    ("Reading", "Preparing to read work examples"),
    ("Check", "Checking that everything works"),
)


class ModelLoader:
    """One model load per server process. The worker never receives session data."""

    def __init__(self):
        self.lock = threading.Lock()
        self.thread = None
        self.models = None
        self.finished = 0
        self.failure = ""

    def snapshot(self, retry=False):
        with self.lock:
            if self.thread is None or (retry and self.failure):
                self.finished = 0
                self.failure = ""
                self.thread = threading.Thread(
                    target=self._load, name="matcher-models", daemon=True
                )
                self.thread.start()
            return dict(
                done=self.finished,
                ready=self.models is not None,
                failure=self.failure,
                steps=STARTUP_STEPS,
            )

    def _mark(self, completed):
        with self.lock:
            self.finished = completed

    def _load(self):
        try:
            if not MODEL_PATH.is_file() or not VECTORIZER_PATH.is_file():
                raise FileNotFoundError
            import joblib

            vectorizer = joblib.load(VECTORIZER_PATH)
            self._mark(1)
            model = joblib.load(MODEL_PATH)
            self._mark(2)
            from sentence_transformers import SentenceTransformer

            self._mark(3)
            name = (
                os.getenv("MATCHER_MINILM_DIR")
                or "sentence-transformers/all-MiniLM-L6-v2"
            )
            try:
                encoder = SentenceTransformer(name, local_files_only=True)
            except (OSError, ValueError, RuntimeError):
                encoder = SentenceTransformer(name)
            self._mark(4)
            import numpy as np

            check = encoder.encode(
                ["Role skills"], normalize_embeddings=True, show_progress_bar=False
            )
            if (
                check.ndim != 2
                or check.shape[0] != 1
                or not check.shape[1]
                or not np.isfinite(check).all()
            ):
                raise ValueError("Encoder self-test failed")
            with self.lock:
                self.models = model, vectorizer, encoder
                self.finished = len(STARTUP_STEPS)
        except Exception:
            with self.lock:
                self.failure = (
                    "Showing skill coverage only. "
                    "We could not start full matching. Check your connection and try again."
                )

    def get(self):
        self.snapshot()
        with self.lock:
            worker = self.thread
        worker.join()
        with self.lock:
            if self.models is None:
                raise RuntimeError(self.failure or "Model startup failed")
            return self.models


@st.cache_resource(show_spinner=False)
def model_loader():
    return ModelLoader()


def load_models():
    return model_loader().get()


def hybrid_scores(rows, texts, skills):
    import numpy as np

    if isinstance(texts[0], dict):
        return matching.rank(rows, texts, skills, load_models()[2], mentioned)
    import pandas as pd
    from sklearn.metrics.pairwise import cosine_similarity

    model, vectorizer, encoder = load_models()
    inputs = [", ".join(skills)] + texts
    vectors = vectorizer.transform(inputs)
    keywords = cosine_similarity(vectors[1:], vectors[:1]).ravel()
    embeddings = encoder.encode(
        inputs, normalize_embeddings=True, show_progress_bar=False
    )
    similarities = cosine_similarity(embeddings[1:], embeddings[:1]).ravel()
    features = pd.DataFrame(
        {"tfidf_similarity": keywords, "skill_overlap": [r["coverage"] for r in rows]}
    )
    predictions = model.predict(features)
    for row, sem, tf, xgb, text in zip(
        rows, similarities, keywords, predictions, texts
    ):
        sem, tf, xgb = [float(np.clip(v, 0, 1)) for v in (sem, tf, xgb)]
        if not np.isfinite([sem, tf, xgb]).all():
            raise ValueError("Invalid prediction")
        if not text:
            sem = tf = xgb = 0.0
        # Direct examples carry more weight than unverified lists.
        score = (
            0.32 * sem
            + 0.12 * tf
            + 0.10 * xgb
            + 0.16 * row["coverage"]
            + 0.30 * row["support"]
        )
        factor = 0.55 + 0.45 * row["applied"] / max(1, row["covered"])
        row["score"] = score * factor


def analyze(documents, skills, coverage_reason=""):
    if not skills or not documents:
        raise ValueError("Add at least one skill and a resume to continue.")
    rows = []
    texts = []
    for n, d in enumerate(documents):
        pages = d["pages"]
        ev = evidence(pages, skills, check_intro=d.get("priorities") is not None)
        covered = sum(e["level"] > 0 for e in ev)
        applied = sum(e["level"] >= 2 for e in ev)
        flags = core.context_flags(pages, ev, skills)
        texts.append(reading.normalize(core.canonical_text(pages, skills, ev)))
        rows.append(
            dict(
                id=d["id"],
                name=d["name"],
                evidence=ev,
                coverage=covered / len(skills),
                applied=applied,
                covered=covered,
                support=sum((0, 0.2, 0.8, 1)[e["level"]] for e in ev) / len(skills),
                flags=flags,
                position=n,
            )
        )
    modern = documents[0].get("priorities") is not None
    reason = coverage_reason
    if not reason and (not MODEL_PATH.is_file() or not VECTORIZER_PATH.is_file()):
        reason = "Full matching is unavailable. Scores show skill coverage only. Ask your administrator to check the installation."
    if not reason:
        try:
            hybrid_scores(rows, documents if modern else texts, skills)
            for row, doc in zip(rows, documents):
                if not modern and doc.get("context"):
                    row["base_score"] = row["score"]
                    row["score"], row["context_hits"] = rc.adjust(
                        row["score"], doc["context"], "\n".join(doc["pages"])
                    )
        except Exception:
            reason = "Full matching is unavailable. Scores only show the share of skills found. Try again or contact your administrator."
    for r in rows:
        if reason:
            for col in ("semantic", "keyword", "xgb", "factor"):
                r.pop(col, None)
            r["score"] = r["coverage"]
    rows.sort(key=lambda r: -r["score"])
    return rows, "Coverage only" if reason else "Hybrid", reason


PROMPTS = {
    "Python": (
        "A Python job is slow on a large input. How would you isolate the bottleneck?",
        "Profiling, memory use and a measured comparison.",
    ),
    "SQL": (
        "A join doubles the number of rows in your report. How do you debug it?",
        "Key cardinality, duplicates and checks against source totals.",
    ),
    "Machine learning": (
        "How would you tell whether a model’s gains come from data leakage?",
        "A baseline, a split strategy and a held-out metric.",
    ),
    "Fluent English": (
        "In English, explain a project delay to a nontechnical client in one minute.",
        "Clarity, accurate details and a practical next step. Ignore accent.",
    ),
    "Communication": (
        "Walk me through a time you explained a complex problem to a nontechnical colleague.",
        "A specific audience, a clear message and how understanding was checked.",
    ),
    "Docker": (
        "Your service works locally but fails in a container. What do you inspect first?",
        "Logs, environment variables, ports and a reproducible test.",
    ),
    "AWS": (
        "How would you investigate an unexpected increase in your cloud bill?",
        "Service-level usage, a change timeline and cost controls.",
    ),
    "Excel": (
        "Two totals disagree after importing a spreadsheet. How would you reconcile them?",
        "Data types, duplicate checks and an independent control total.",
    ),
    "React": (
        "A search screen rerenders slowly on every keystroke. How do you measure and improve it?",
        "Profiler output, state boundaries and a before-and-after check.",
    ),
    "Git": (
        "Two people changed the same code before a release. How do you combine and test their work?",
        "A branch strategy, conflict resolution, tests and a rollback plan.",
    ),
    "Pandas": (
        "A dataset exceeds available memory. How would you reduce memory use and validate the result?",
        "Column types, filtering, chunking and consistency checks.",
    ),
    "Java": (
        "A Java service slows down as requests increase. How would you isolate the cause?",
        "Thread state, heap use and measurement under a representative load.",
    ),
    "Power BI": (
        "A report shows different totals when filtered by month. How would you trace the discrepancy?",
        "Filter context, model relationships and a source-data check.",
    ),
    "Customer service": (
        "How would you respond to a frustrated customer when you cannot promise a resolution today?",
        "Acknowledgment, clear ownership and a realistic follow-up.",
    ),
    "Leadership": (
        "When did you change a team decision after getting new information?",
        "The original trade-off, who was consulted and an observable outcome.",
    ),
    "Sales": (
        "A prospective customer says they can get the same product for less. How do you respond?",
        "Discovery, a relevant value comparison and a concrete next step.",
    ),
    "Teamwork": (
        "Describe a disagreement about a deadline. What did you personally do to help?",
        "Listening, shared decisions and an observable outcome.",
    ),
}


def interview(skills, row):
    items = []
    for skill, ev in zip(skills, row["evidence"]):
        if ev.get("denied"):
            opener = f"The resume disclaims {skill}. Is there any more recent practice to discuss?"
        elif ev["level"] >= 2:
            opener = f"In the example below, which part involving {skill} did you own, and how did you check the result?"
        elif ev["level"] == 1:
            opener = f"You mention {skill}. Describe one real task where you used it. What was the hardest part?"
        else:
            opener = f"This role calls for {skill}. What relevant experience or practice would you like to share?"
        prompt, signal = PROMPTS.get(
            skill,
            (
                f"If your first approach with {skill} failed, what would you try next and why?",
                "A specific task, individual contribution, trade-off and a checkable outcome.",
            ),
        )
        items.append(
            dict(skill=skill, question=opener, follow=prompt, listen=signal, **ev)
        )
    return items


def profile_suggestion(pages):
    urls = re.findall(
        r"(?<![\w.-])(?:https?://)?(?:www\.)?github\.com/([A-Za-z0-9-]{1,39})(?=[/\s?#.,)]|$)",
        "\n".join(pages),
        re.I,
    )
    handles = {
        u.lower()
        for u in urls
        if u.lower()
        not in {
            "orgs",
            "topics",
            "explore",
            "features",
            "settings",
            "users",
            "login",
            "marketplace",
        }
    }
    return next(iter(handles)) if len(handles) == 1 else ""


GH_PAGE = 100


def github_handle(raw):
    value = raw.strip().rstrip("/")
    if value.startswith("@"):
        value = value[1:]
    if re.match(r"^(?:www\.)?github\.com/", value, re.I):
        value = "https://" + value
    if "://" in value:
        u = urlsplit(value)
        if u.netloc.lower() not in ("github.com", "www.github.com") or u.scheme not in (
            "http",
            "https",
        ):
            raise ValueError("Enter a public github.com profile or username.")
        value = u.path.strip("/")
    if not re.fullmatch(
        r"(?!.*--)[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", value
    ):
        raise ValueError(
            "Enter a username or a GitHub profile URL without a repository name."
        )
    return value


class NoProfileRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def github_open(request, timeout):
    context = ssl.create_default_context()
    try:
        import certifi

        context.load_verify_locations(cafile=certifi.where())
    except (ImportError, OSError):
        pass
    client = build_opener(NoProfileRedirects(), HTTPSHandler(context=context))
    return client.open(request, timeout=timeout)


def github_token():
    secret = os.environ.get("GITHUB_TOKEN", "")
    if not secret:
        try:
            secret = st.secrets.get("GITHUB_TOKEN", "")
        except (
            FileNotFoundError,
            KeyError,
            getattr(st.errors, "StreamlitSecretNotFoundError", FileNotFoundError),
        ):
            pass
    return str(secret or "").strip()


def github_failure(exc):
    if isinstance(exc, HTTPError):
        code = exc.code
        if code == 404:
            return ("Profile not found. Check the GitHub username.", False)
        if code == 401:
            return (
                "GitHub rejected the server token. Check GITHUB_TOKEN in the server settings.",
                False,
            )
        if code in (403, 429):
            headers = exc.headers or {}
            if (
                code == 429
                or headers.get("X-RateLimit-Remaining") == "0"
                or headers.get("Retry-After")
            ):
                reset = headers.get("X-RateLimit-Reset", "")
                try:
                    when = datetime.fromtimestamp(float(reset), timezone.utc).strftime(
                        "%H:%M UTC"
                    )
                    return (
                        "GitHub request quota reached. Retry after " + when + ".",
                        False,
                    )
                except (ValueError, OSError, OverflowError):
                    delay = headers.get("Retry-After", "")
                    wait = ("in " + delay + " seconds") if delay.isdigit() else "later"
                    return ("GitHub request quota reached. Retry " + wait + ".", False)
            return (
                "GitHub denied the server request (403). Check network policy or the server token.",
                False,
            )
        if 300 <= code < 400:
            return (
                "GitHub redirected this profile. Check the current username.",
                False,
            )
        return (
            f"GitHub returned HTTP {code}. Please try again shortly.",
            code in (500, 502, 503, 504),
        )
    reason = getattr(exc, "reason", exc)
    if isinstance(reason, ssl.SSLError):
        return (
            "The server could not verify GitHub’s TLS connection. Check the certificates trusted by the server.",
            False,
        )
    if isinstance(reason, socket.gaierror):
        return (
            "The server could not resolve api.github.com. Check the server DNS settings.",
            True,
        )
    if isinstance(reason, TimeoutError):
        return (
            "The server timed out contacting GitHub. Try again when the connection recovers.",
            True,
        )
    if isinstance(reason, (ValueError, UnicodeError)):
        return (
            "GitHub returned an unexpected response. A proxy or sign-in page may be interfering.",
            False,
        )
    error_name = type(reason).__name__
    error_number = getattr(reason, "winerror", None) or getattr(reason, "errno", None)
    detail = (
        f"{error_name} {error_number}" if isinstance(error_number, int) else error_name
    )
    return (
        f"Server connection to api.github.com failed ({detail}). Check the firewall or proxy settings.",
        True,
    )


def github_check(raw, skills, opener=None, token=""):
    user = github_handle(raw)
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ResumeMatcher-public-profile",
    }
    if token:
        headers["Authorization"] = "Bearer " + token
    request = Request(
        f"https://api.github.com/users/{user}/repos?type=owner&sort=pushed&per_page={GH_PAGE}",
        headers=headers,
    )
    for attempt in range(2):
        try:
            with (opener or github_open)(request, timeout=14) as response:
                records = json.loads(response.read(8 * 1024 * 1024))
            if not isinstance(records, list) or any(
                not isinstance(r, dict) for r in records
            ):
                raise ValueError("Unexpected response type")
            break
        except (HTTPError, HTTPException, OSError, ValueError) as exc:
            if isinstance(exc, HTTPError):
                exc.close()
            message, can_retry = github_failure(exc)
            if not can_retry or attempt:
                raise ValueError(message) from exc
            time.sleep(0.35)
    return repo_signals(user, skills, records, "server")


def repo_signals(raw, skills, records, source_type):
    raw = github_handle(raw)
    if not isinstance(records, list) or len(records) > GH_PAGE:
        raise ValueError("Invalid repository data. Retry the lookup.")
    repos = []
    for repo in records:
        if not isinstance(repo, dict) or repo.get("private") or repo.get("fork"):
            continue
        owner = repo.get("owner") or {}
        if (
            not isinstance(owner, dict)
            or str(owner.get("login", raw)).lower() != raw.lower()
        ):
            continue
        name = str(repo.get("name", ""))
        if not re.fullmatch(r"[\w.-]{1,100}", name) or name in (".", ".."):
            continue
        lang = str(repo.get("language") or "")[:80]
        tags = repo.get("topics") or []
        tags = (
            [str(t)[:80].replace("-", " ") for t in tags[:25]]
            if isinstance(tags, list)
            else []
        )
        desc = str(repo.get("description") or "")[:550]
        hits = []
        for source, info in [
            ("Language", lang),
            ("Topic", ", ".join(tags)),
            ("Description", desc),
        ]:
            if not info:
                continue
            known = set(mentioned(info, True))
            for s in skills:
                if any(h["skill"] == s for h in hits):
                    continue
                if s in known or re.search(words(re.escape(s)), info, re.I):
                    hits.append(dict(skill=s, source=source))
        repos.append(
            dict(
                name=name,
                language=lang,
                description=desc[:170],
                hits=hits,
                url=f"https://github.com/{raw}/{name}",
            )
        )
    return dict(
        user=raw,
        repos=sorted(repos, key=lambda r: -len(r["hits"])),
        checked=len(records),
        source=source_type,
    )


APP = Path(__file__).resolve().parent


def asset(name):
    return (APP / name).read_text(encoding="utf-8")


STYLE = asset("style.css") + "\n" + asset("studio.css") + "\n" + asset("workspace.css")
SCRIPT = asset("ui.js").replace("/* STUDIO */", asset("studio.js"))

TITLES = {
    "single": "Single resume",
    "batch": "Candidate ranking",
    "evidence": "Candidate details",
    "ranking": "Rankings",
    "compare": "Compare",
    "interview": "Interview questions",
    "github": "GitHub check",
    "runs": "Saved screenings",
}
SAMPLE_JD = """About us
We build marketing tools with Java, Kubernetes and AWS.
Responsibilities
Build and evaluate machine learning models for customer retention.
Required skills: Python, SQL, ML, Pandas and fluent English.
Preferred skills: Docker and Git.
The role is hybrid."""
SAMPLES = [
    (
        "Asha Mehta.pdf",
        "Built Python and SQL data pipelines for 120 stores.\nTrained a machine learning model using Pandas to predict churn.\nDeployed a scheduled scoring service using Docker for the analytics team.\nSkills: Python, Git and SQL.\nFluent in English.",
    ),
    (
        "Kabir Roy.pdf",
        "Built a Python service to process 30,000 customer events per day.\nManaged code reviews using Git and tested Docker containers.\nSkills: SQL, Flask, REST APIs.\nLanguages: Fluent English.",
    ),
    (
        "Neel Shah.pdf",
        "Analyzed churn for three product lines using SQL and Pandas.\nDeveloped ML experiments for estimating conversion.\nSkills: Python, Excel and Power BI.",
    ),
    (
        "Riya Das.pdf",
        "Automated monthly reports using Python and Pandas for finance.\nSkills: Machine learning, Docker, Git.\nLanguages: English (fluent).",
    ),
]


def empty_state():
    return dict(
        job=None,
        oidc=False,
        owner=None,
        preview=None,
        reader=None,
        next_number=1,
        docs={"single": [], "batch": []},
        results={},
        mode="single",
        selected=None,
        github={},
        demo=False,
        error="",
        draft=None,
        revision=0,
        session=uuid.uuid4().hex,
        startup=None,
        batch_ids=set(),
        batch_names=set(),
        task=None,
        doc_start=0,
        gh_cache={},
        handles={},
        compare=[],
        ack="",
        receipt=None,
    )


def set_job(s, text, name, kind, warning=""):
    skills, pending = extract_job(text)
    terms, priorities = matching.job_options(text, skills, mentioned)
    s["job"] = dict(
        skills=skills,
        priorities=priorities,
        pending=pending,
        context=terms,
        name=name,
        kind=kind,
        warning=warning,
        text=text if kind == "text" else "",
    )
    s["results"].clear()
    s["github"].clear()


def read_bytes(upload):
    b64 = upload.get("payload", "")
    if not isinstance(b64, str) or len(b64) > FILE_MB * 1400000:
        raise ValueError(f"Choose a file of {FILE_MB} MB or less.")
    try:
        return base64.b64decode(b64, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ValueError("Incomplete file. Please upload it again.") from exc


def current(s):
    bundle = s["results"].get(s["mode"], {})
    rows = bundle.get("rows", [])
    return next(
        (r for r in rows if r["id"] == s["selected"]), rows[0] if rows else None
    )


def process(s, page, cmd):
    action = cmd.get("action")
    startup = s.get("startup") or {}
    s["startup"] = None
    s["receipt"] = None
    s["error"] = ""
    if action not in ("scoreMore", "docPage"):
        s["task"] = None
    dest = extension(s, page, cmd)
    if dest is not None:
        return dest
    if action == "prepare":
        if (
            page not in ("single", "batch")
            or not s["job"]
            or not s["job"]["skills"]
            or not s["docs"][page]
        ):
            raise ValueError("Select role skills and upload a resume first.")
        s["startup"] = model_loader().snapshot(retry=bool(cmd.get("start")))
        return page
    if action == "docPage":
        s["doc_start"] = max(0, int(cmd.get("start", 0)))
        return page
    if action == "comparePick":
        values = cmd.get("values", [])
        known = {r["id"] for r in s["results"].get("batch", {}).get("rows", [])}
        if (
            2 <= len(values) <= 3
            and len(set(values)) == len(values)
            and set(values) <= known
        ):
            s["compare"] = values
        return page
    if action == "cancelRank":
        return page
    if action == "scoreMore":
        if (
            page != "batch"
            or not s["task"]
            or cmd.get("offset") != len(s["task"]["rows"])
        ):
            return page
        return score_chunk(s)
    if page in ("single", "batch") and "draft" in cmd:
        s["draft"] = str(cmd["draft"])[:50000]
    if action in ("job", "clearJob", "skills", "cancelEdit"):
        s["draft"] = None
    if s["demo"] and action in ("job", "clearJob", "files"):
        for group in s["docs"]:
            s["docs"][group] = [
                item for item in s["docs"][group] if not item["id"].startswith("sample")
            ]
        s["results"].clear()
        s["github"].clear()
        s["demo"] = False
    mode = "batch" if page == "batch" else "single"
    job = s["job"]
    if action == "go":
        dest = cmd.get("dest")
        if dest not in TITLES:
            raise ValueError("Unknown page.")
        if dest == "evidence" and cmd.get("single") and s["results"].get("single"):
            s["mode"] = "single"
        elif dest in ("batch", "ranking", "compare"):
            s["mode"] = "batch"
        elif dest == "single":
            s["mode"] = "single"
        if cmd.get("pick") and any(
            item["id"] == cmd["pick"]
            for item in s["results"].get(s["mode"], {}).get("rows", [])
        ):
            s["selected"] = cmd["pick"]
        return dest
    if action == "reset":
        reset_state(s)
        return "single"
    if action == "sample":
        reset_state(s)
        s["mode"] = "batch"
        s["demo"] = True
        set_job(s, SAMPLE_JD, "ML analyst · sample role", "example")
        for i, (name, body) in enumerate(SAMPLES):
            s["docs"]["batch"].append(
                dict(id="sample" + str(i), name=name, pages=[body], warning="")
            )
        s["docs"]["single"] = [s["docs"]["batch"][0]]
        return "batch"
    if action == "job":
        s["job"] = None
        s["results"].clear()
        s["github"].clear()
        s["demo"] = False
        if cmd.get("file"):
            f = cmd["file"]
            name = str(f["name"])
            kind = Path(name).suffix.lower().lstrip(".")
            raw = read_bytes(f)
            if len(raw) > FILE_MB * 1024 * 1024:
                raise ValueError(f"Job description exceeds {FILE_MB} MB.")
            if kind == "docx":
                pages, _ = read_word(raw)
                warning = ""
            elif kind == "pdf":
                pages, warning = pdf_pages(raw, "job description")
            else:
                raise ValueError("Choose a PDF or DOCX job description.")
            set_job(
                s,
                "\n".join(pages),
                name if len(name) <= 130 else name[:124] + "." + kind,
                kind,
                warning,
            )
        else:
            body = str(cmd.get("text", "")).strip()
            if not 1 <= len(body) <= 50000:
                raise ValueError("Enter a job description of up to 50,000 characters.")
            set_job(s, body, "Pasted job description", "text")
    elif action == "clearJob":
        s["job"] = None
        s["results"].clear()
        s["github"].clear()
    elif action == "priority" and job:
        term = cmd.get("skill")
        if term not in job["skills"]:
            raise ValueError("Choose a skill from this job.")
        required = set(job.get("priorities", []))
        required.symmetric_difference_update([term])
        job["priorities"] = [t for t in job["skills"] if t in required]
        s["results"].clear()
        s["github"].clear()
        s["compare"] = []
    elif action == "removeContext" and job:
        terms = job.get("context", [])
        job["context"] = (
            [t for t in terms if t != cmd.get("term")] if cmd.get("term") else []
        )
        s["results"].clear()
        s["github"].clear()
    elif action == "skills":
        if not job:
            set_job(s, "", "Custom skills", "manual")
            job = s["job"]
        names = {}
        for word in cmd.get("values", []):
            term = clean(str(word)).strip(", ")
            if not term:
                continue
            if len(term) > 60:
                raise ValueError("Use a short skill name of up to 60 characters.")
            canonical = ALIASES.get(key(term), term)
            names.setdefault(key(canonical), canonical)
        if len(names) > MAX_SKILLS:
            raise ValueError(f"Keep up to {MAX_SKILLS} skills for this role.")
        job["skills"] = list(names.values())
        job["priorities"] = [t for t in job.get("priorities", []) if t in job["skills"]]
        job["context"] = [t for t in job.get("context", []) if t not in names]
        job["pending"] = [
            p for p in job["pending"] if key(p) not in names and p != cmd.get("dismiss")
        ]
        s["results"].clear()
        s["github"].clear()
    elif action == "files":
        add_files(s, mode, cmd.get("files", []))
    elif action == "remove":
        token = cmd.get("id")
        if mode == "batch":
            for doc in s["docs"]["batch"]:
                if doc["id"] == token:
                    s["batch_ids"].discard(token)
                    s["batch_names"].discard(doc["name"])
                    break
        s["docs"][mode] = [d for d in s["docs"][mode] if d["id"] != token]
        s["results"].pop(mode, None)
        s["compare"] = []
        s["github"].pop(token, None)
        s["handles"].pop(token, None)
    elif action == "run":
        if not job or not job["skills"]:
            raise ValueError("Review or add the role’s skills first.")
        if not s["docs"][mode]:
            raise ValueError("Upload a resume to continue.")
        if mode == "batch":
            s["task"] = dict(rows=[], message=startup.get("failure", ""), some=0, all=0)
            return score_chunk(s)
        inputs = [
            dict(
                d,
                context=job.get("context"),
                priorities=job.get("priorities"),
                pages=text_pages(d),
            )
            for d in s["docs"][mode]
        ]
        rows, label, message = analyze(
            inputs, job["skills"], coverage_reason=startup.get("failure", "")
        )
        for r in rows:
            r["levels"] = "".join(str(e["level"]) for e in r["evidence"])
        s["results"][mode] = dict(rows=rows, label=label, message=message)
        s["mode"] = mode
        s["selected"] = rows[0]["id"]
        return "evidence"
    elif action == "select":
        s["selected"] = cmd.get("id")
    elif action in ("check", "browserCheck"):
        try:
            profile_lookup(s, cmd, job)
        except ValueError as exc:
            if action == "check" and cmd.get("browserUnavailable"):
                raise ValueError("Browser lookup was unavailable. " + str(exc)) from exc
            raise
    return page


def text_pages(doc):
    if "packed" in doc:
        return json.loads(zlib.decompress(doc["packed"]))
    return doc["pages"]


def add_files(s, mode, uploads):
    if mode == "single" and len(uploads) != 1:
        raise ValueError("Choose one resume for single analysis.")
    docs = s["docs"][mode]
    if mode == "single":
        docs.clear()
    ids = s["batch_ids"] if mode == "batch" else set()
    names = s["batch_names"] if mode == "batch" else set()
    skipped = []
    file_ids = []
    before = len(docs)
    for f in uploads:
        file_ids.append(None)
        name = str(f.get("name", "resume.pdf"))
        suffix = Path(name).suffix.lower()
        name = name[:135] + suffix if len(name) > 140 else name
        try:
            if f.get("skip"):
                raise ValueError(str(f["skip"])[:110])
            raw = read_bytes(f)
            if suffix not in (".pdf", ".docx"):
                raise ValueError("Choose a PDF or DOCX resume.")
            if len(raw) > FILE_MB * 1024 * 1024:
                raise ValueError("Resume exceeds the file size limit.")
            layout_flags = []
            pages, warning = (
                read_word(raw)
                if suffix == ".docx"
                else pdf_pages(raw, "resume", layout_flags)
            )
            token = hashlib.sha256("\n".join(pages).encode("utf-8")).hexdigest()[:20]
            if token in ids:
                raise ValueError("Same resume text already added. Duplicate skipped.")
            if name in names:
                name = f"{name} · {token[:6]}"
            packed = zlib.compress(
                json.dumps(pages, ensure_ascii=False).encode(), level=3
            )
            docs.append(
                dict(
                    name=name,
                    id=token,
                    packed=packed,
                    number=s["next_number"] if mode == "batch" else 1,
                    word=suffix == ".docx",
                    layout_flags=layout_flags,
                    pdf_hash=hashlib.sha256(raw).hexdigest()
                    if suffix == ".pdf"
                    else None,
                    count=len(pages),
                    warning=warning,
                )
            )
            if mode == "batch":
                s["next_number"] += 1
            file_ids[-1] = token
            ids.add(token)
            names.add(name)
        except (ValueError, OverflowError, RuntimeError, OSError) as exc:
            skipped.append(name + " · " + str(exc))
    s["error"] = " ".join(skipped[:3])
    s["receipt"] = dict(added=len(docs) - before, skipped=skipped, ids=file_ids)
    s["doc_start"] = max(0, (len(docs) - 1) // DOC_PAGE * DOC_PAGE)
    if len(docs) > before or mode == "single":
        s["results"].pop(mode, None)
        s["compare"] = []
        s["task"] = None


def score_chunk(s):
    docs = s["docs"]["batch"]
    job = s["task"]
    if job is None:
        raise ValueError("Start a new ranking run.")
    start = len(job["rows"])
    block = max(1, (len(docs) + 3) // 4) if len(docs) <= SCORE_BLOCK else SCORE_BLOCK
    subset = docs[start : start + block]
    inputs = [
        dict(
            id=d["id"],
            name=d["name"],
            priorities=s["job"].get("priorities"),
            context=s["job"].get("context"),
            pages=text_pages(d),
        )
        for d in subset
    ]
    rows, label, message = analyze(
        inputs, s["job"]["skills"], coverage_reason=job["message"]
    )
    if label != "Hybrid":
        job["message"] = message
    by_id = {r["id"]: r for r in rows}
    for item in subset:
        r = by_id[item["id"]]
        r["levels"] = "".join(str(e["level"]) for e in r.pop("evidence"))
        r["position"] = len(job["rows"])
        job["some"] += int(r["covered"] > 0)
        job["all"] += int(r["covered"] == len(s["job"]["skills"]))
        job["rows"].append(r)
    if len(job["rows"]) < len(docs):
        return "batch"
    if job["message"]:
        for r in job["rows"]:
            r["score"] = r["coverage"]
            for signal in ("semantic", "xgb", "keyword"):
                r.pop(signal, None)
    job["rows"].sort(key=lambda r: -r["score"])
    s["results"]["batch"] = dict(
        rows=job["rows"],
        tally=dict(done=len(job["rows"]), some=job["some"], all=job["all"]),
        message=job["message"],
        label="Coverage only" if job["message"] else "Hybrid",
    )
    s["task"] = None
    s["compare"] = []
    s["mode"] = "batch"
    s["selected"] = job["rows"][0]["id"]
    return "ranking"


def profile_lookup(s, cmd, job):
    row = current(s)
    if not row:
        raise ValueError("Analyze a resume first.")
    ident = row["id"]
    submitted = str(cmd.get("username", "")).strip()[:220]
    s["handles"][ident] = submitted
    s["github"].pop(ident, None)
    user = github_handle(submitted)
    s["handles"][ident] = user
    if cmd["action"] == "browserCheck":
        if cmd.get("imported"):
            records = cmd.get("repos")
            if not isinstance(records, list) or any(
                not isinstance(r, dict)
                or not isinstance(r.get("owner"), dict)
                or str(r["owner"].get("login", "")).lower() != user.lower()
                or r.get("private") is not False
                for r in records
            ):
                raise ValueError(
                    "This file must contain public repositories for the confirmed account."
                )
        result = repo_signals(
            user,
            job["skills"],
            cmd.get("repos"),
            "imported · unverified" if cmd.get("imported") else "browser",
        )
    else:
        cache_key = (user.lower(), tuple(job["skills"]))
        until, cached = s["gh_cache"].get(cache_key, (0, None))
        if until > time.monotonic():
            result = cached
        else:
            result = github_check(user, job["skills"], token=github_token())
            if len(s["gh_cache"]) >= 32:
                s["gh_cache"].pop(next(iter(s["gh_cache"])))
            s["gh_cache"][cache_key] = (time.monotonic() + 300, result)
    s["github"][ident] = result


def review_row(row):
    # Old saved runs can carry additional model diagnostics. Only forward visible fields.
    return {
        k: row[k]
        for k in (
            "name",
            "id",
            "score",
            "coverage",
            "applied",
            "covered",
            "evidence",
            "levels",
            "context_hits",
            "work_areas",
            "priority_total",
            "priority_hits",
            "priority_used",
            "base_score",
            "flags",
        )
        if k in row
    }


def base_data(s, page):
    if page in ("batch", "compare", "ranking"):
        s["mode"] = "batch"
    elif page == "single":
        s["mode"] = "single"
    if page in ("evidence", "interview", "github") and not current(s) and s["results"]:
        s["mode"] = next(iter(s["results"]))
    mode = s["mode"]
    result = s["results"].get(mode, {})
    documents = s["docs"][mode]
    total = len(documents)
    start = (
        min(s["doc_start"], max(0, (total - 1) // DOC_PAGE * DOC_PAGE))
        if mode == "batch"
        else 0
    )
    docs = (
        [
            dict(
                id=d["id"],
                name=d["name"],
                count=d.get("count", len(d.get("pages", []))),
                warning=d["warning"],
            )
            for d in documents[start : start + DOC_PAGE]
        ]
        if page in ("batch", "single")
        else []
    )
    task = s["task"]
    data = dict(
        page=page,
        mode=mode,
        titles=TITLES,
        job=s["job"],
        docs=docs,
        docCount=total,
        docStart=start,
        docSize=DOC_PAGE,
        batch=len(s["results"].get("batch", {}).get("rows", [])),
        error=s["error"],
        draft=s["draft"] if page in ("single", "batch") else None,
        revision=s["revision"],
        demo=s["demo"],
        mb=FILE_MB,
        ghPage=GH_PAGE,
        ack=s["ack"],
        session=s["session"],
        stages=STARTUP_STEPS,
        receipt=s["receipt"],
        startup=s["startup"] if page in ("batch", "single") else None,
        progress=dict(
            done=len(task["rows"]),
            some=task["some"],
            all=task["all"],
            coverage=bool(task["message"]),
        )
        if task is not None and page == "batch"
        else None,
        selected="",
        bundle={},
    )
    data["singleReady"] = bool(s["results"].get("single"))
    data["hasInputs"] = bool(
        s["job"] or s["draft"] or s["docs"]["single"] or s["docs"]["batch"]
    )
    if page in ("single", "batch", "runs") or not result:
        return data
    rows = result["rows"]
    row = current(s)
    data["selected"] = row["id"]
    if page == "ranking":
        data["bundle"] = dict(result, rows=[review_row(r) for r in rows])
        return data
    needed = [row["id"]]
    if page == "compare":
        choices = s["compare"] or [item["id"] for item in rows[:2]]
        needed = choices
        data["choices"] = choices
    lookup = {d["id"]: d for d in documents if d["id"] in needed}
    display = []
    for item in rows:
        if item["id"] not in needed:
            display.append(dict(name=item["name"], id=item["id"]))
            continue
        full = dict(item)
        if "evidence" not in full:
            full["evidence"] = evidence(
                text_pages(lookup[item["id"]]), s["job"]["skills"]
            )
        display.append(review_row(full))
        if item["id"] == data["selected"]:
            row = full
    data["bundle"] = dict(result, rows=display)
    if page == "interview":
        data["questions"] = interview(s["job"]["skills"], row)
    if page == "github":
        data["git"] = s["github"].get(row["id"])
        data["suggested"] = s["handles"].get(row["id"]) or profile_suggestion(
            text_pages(lookup[row["id"]])
        )
    return data


@st.cache_resource(show_spinner=False)
def store():
    return runs.start(analyze)


def find_doc(s, ident):
    doc = next((d for d in s["docs"][s["mode"]] if d["id"] == ident), None)
    if not doc:
        raise ValueError("Select an uploaded resume first.")
    return doc


def selected_evidence(s, row):
    return row.get("evidence") or evidence(
        text_pages(find_doc(s, row["id"])), s["job"]["skills"]
    )


def candidate_labels(s):
    """Candidate numbers follow upload order within a run, independently of rank."""
    return {
        doc["id"]: f"Candidate {doc.get('number', i):04}"
        for i, doc in enumerate(s["docs"][s["mode"]], 1)
    }


def verified_pdf(doc, upload):
    if doc.get("word"):
        raise ValueError("Open the Word resume in text view.")
    body = read_bytes(upload)
    digest = doc.get("pdf_hash")
    if digest and hashlib.sha256(body).hexdigest() != digest:
        raise ValueError("Choose the original PDF for this candidate.")
    # Legacy saved runs have extracted pages but no file fingerprint.
    pages, _ = pdf_pages(body, "resume")
    if pages != text_pages(doc):
        raise ValueError("Choose the original PDF for this candidate.")
    return body


def resume_reader(s, page, cmd, previous):
    """Check the exact result ID. Never fall back to the highest-ranked applicant."""
    ident = cmd.get("id")
    if page not in ("ranking", "evidence") or not ident:
        raise ValueError("Select a ranked resume first.")
    mode = s["mode"]
    rows = s["results"].get(mode, {}).get("rows", [])
    row = next((r for r in rows if r["id"] == ident), None)
    if (
        row is None
        or (page == "ranking" and mode != "batch")
        or (page == "evidence" and current(s)["id"] != ident)
    ):
        raise ValueError("Select a candidate in the current results.")
    doc = find_doc(s, ident)
    scope = (page, mode, ident)
    if cmd["action"] == "resume":
        body = verified_pdf(doc, cmd["file"]) if cmd.get("file") else None
        number = 1
    else:
        if not previous or previous["scope"] != scope:
            raise ValueError("Reopen the selected resume.")
        body = previous["body"]
        number = cmd.get("number")
    pages = text_pages(doc)
    if type(number) is not int or not 1 <= number <= len(pages):
        raise ValueError("Choose a page in this resume.")
    view = dict(
        id=ident,
        candidate=candidate_labels(s)[ident],
        filename=doc["name"],
        word=bool(doc.get("word")),
        number=number,
        total=len(pages),
        text=pages[number - 1],
        image=None,
    )
    if body:
        try:
            with pymupdf.open(stream=body, filetype="pdf") as pdf:
                p = pdf[number - 1]
                scale = 1760 / max(1, p.rect.width, p.rect.height)
                pixmap = p.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
                view["image"] = base64.b64encode(pixmap.tobytes("png")).decode("ascii")
        except (RuntimeError, ValueError, OverflowError, OSError):
            view["renderError"] = True
    # Hold at most one open PDF in session memory. The browser gets one page.
    return dict(scope=scope, body=body, view=view)


def view_source(s, cmd, row):
    skill = int(cmd["skill"])
    hit = selected_evidence(s, row)[skill]
    if not hit["page"]:
        raise ValueError("There is no page for this skill.")
    body = verified_pdf(find_doc(s, row["id"]), cmd["file"])
    with pymupdf.open(stream=body, filetype="pdf") as doc:
        page = doc[hit["page"] - 1]
        pieces = hit["quote"].strip("…").split()
        marks = page.search_for(hit["quote"].strip("…"))
        if not marks:
            for i in range(0, len(pieces), 6):
                if len(pieces[i : i + 6]) >= 2:
                    marks.extend(page.search_for(" ".join(pieces[i : i + 6])))
        if not marks:
            marks = page.search_for(s["job"]["skills"][skill])
        if marks:
            page.add_highlight_annot(marks[:60])
        pix = page.get_pixmap(
            matrix=pymupdf.Matrix(
                1330 / max(1, page.rect.width, page.rect.height),
                1330 / max(1, page.rect.width, page.rect.height),
            ),
            alpha=False,
        )
        return dict(
            page=hit["page"],
            skill=s["job"]["skills"][skill],
            marked=bool(marks),
            image=base64.b64encode(pix.tobytes("png")).decode(),
        )


def open_run(s, uid):
    meta, docs, rows, fallback = store().restore(s["owner"], uid)
    meta["job"].pop("checks", None)
    reset_state(s)
    s.update(
        job=meta["job"],
        demo=meta["demo"],
        mode="batch",
        selected=rows[0]["id"],
        next_number=1 + max(d.get("number", i) for i, d in enumerate(docs, 1)),
        batch_names={d["name"] for d in docs},
        batch_ids={d["id"] for d in docs},
    )
    s["docs"]["batch"] = docs
    s["results"]["batch"] = dict(
        rows=rows,
        label="Coverage only" if fallback else "Hybrid",
        message=fallback,
        tally=dict(
            done=len(rows),
            some=sum(bool(r["covered"]) for r in rows),
            all=sum(r["covered"] == len(s["job"]["skills"]) for r in rows),
        ),
    )


def reset_state(s):
    keep = {k: s.get(k) for k in ("owner", "oidc")}
    s.clear()
    s.update(empty_state())
    s.update(keep)


def extension(s, page, cmd):
    a = cmd["action"]
    s["preview"] = None
    previous = s.pop("reader", None)
    if a in ("resume", "resumePage"):
        s["reader"] = resume_reader(s, page, cmd, previous)
        return page
    if a == "closeResume":
        return page
    if a == "disconnect" and not s["oidc"]:
        s["owner"] = None
        return page
    if a == "connect":
        if not s["oidc"]:
            code = str(cmd.get("code", ""))
            if not re.fullmatch("[a-f0-9]{64}", code):
                raise ValueError("Unable to set up a browser workspace.")
            s["owner"] = runs.owner_id("device/" + code)
        return page
    if a == "logout" and s["oidc"]:
        st.session_state.clear()
        st.logout()
    if a in ("enqueue", "saved", "refresh", "openRun"):
        if not s["owner"]:
            raise ValueError("Connect this browser or sign in to use saved runs.")
        if a == "saved":
            store().change(s["owner"], cmd["id"], cmd["verb"])
        if a == "openRun":
            open_run(s, cmd["id"])
            return "ranking"
        if a == "enqueue":
            if not s["docs"]["batch"]:
                raise ValueError("Upload resumes in Candidate ranking first.")
            title = clean(str(cmd.get("title", ""))) or (s["job"] or {}).get(
                "name", "Screening"
            )
            store().add(
                s["owner"],
                title,
                s["job"],
                s["docs"]["batch"],
                text_pages,
                s["demo"],
            )
        return "runs"
    if a == "source":
        row = current(s)
        if not row or page != "evidence":
            raise ValueError("Open a candidate's evidence first.")
        s["preview"] = view_source(s, cmd, row)
        return page
    return None


def client_data(s, page):
    d = base_data(s, page)
    d.update(
        connected=bool(s["owner"]),
        oidc=s["oidc"],
        pool=len(s["docs"]["batch"]),
        pg=bool(os.getenv("MATCHER_DATABASE_URL")),
        retention=max(1, int(os.getenv("MATCHER_RETENTION_HOURS", 24))),
        preview=s["preview"] if page == "evidence" else None,
    )
    if page == "runs":
        d["saved"] = []
        if s["owner"]:
            try:
                d["saved"] = store().mine(s["owner"])
            except Exception:
                d["error"] = (
                    "Could not open saved runs. Check database and key configuration."
                )
        d["job"] = s["job"]
    if d.get("bundle"):
        by_id = candidate_labels(s)
        word_ids = {v["id"] for v in s["docs"][s["mode"]] if v.get("word")}
        for item in d["bundle"]["rows"]:
            item["word"] = item["id"] in word_ids
            item["candidate"] = by_id[item["id"]]
    reader = s.get("reader")
    if reader:
        view = reader["view"]
        scope = (page, s["mode"], view["id"])
        if reader["scope"] == scope and d.get("bundle"):
            d["reader"] = view
        else:
            s["reader"] = None
    return d


def streamlit_script():
    """Load the bundled React dialogs locally. The API host uses its own entry."""
    bridge = (BASE_DIR / "frontend" / "dist" / "streamlit.js").read_text(
        encoding="utf-8"
    )
    return (
        bridge
        + "\n"
        + SCRIPT.replace(
            "/* STREAMLIT_REVIEWS */",
            "onReview = HireLensReviews.attach(parentElement, d, setTriggerValue, "
            "() => dispatchStudio({action: 'connect'}));",
        )
    )


def review_reply(state, cmd):
    reply = {"eid": cmd["eid"]}
    try:
        reply["value"] = review.dispatch(
            sys.modules[__name__], state, cmd.get("request")
        )
    except ValueError as exc:
        reply["error"] = str(exc)[:400]
    except Exception:
        reply["error"] = (
            "Could not finish this review. Check the model or storage settings and try again."
        )
    return reply


def mount(page):
    user = runs.authenticate(st)
    if user and st.session_state.get("workspace", {}).get("owner") != user:
        st.session_state["workspace"] = dict(empty_state(), owner=user, oidc=True)
    state = st.session_state.setdefault("workspace", empty_state())
    data = client_data(state, page)
    if state.get("reviewReply"):
        data["reviewReply"] = state["reviewReply"]
    widget = desk(key="desk_" + page, data=data, on_command_change=lambda: None)
    cmd = widget.command
    if not isinstance(cmd, dict) or cmd.get("eid") == st.session_state.get("_event"):
        return
    st.session_state["_event"] = cmd.get("eid")
    if cmd.get("action") == "review":
        # These requests leave the live ranking and its revision unchanged.
        state["reviewReply"] = review_reply(state, cmd)
        st.rerun()
    state.pop("reviewReply", None)
    dest = page
    try:
        dest = process(state, page, cmd)
    except (
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RuntimeError,
        OSError,
        IndexError,
    ) as exc:
        state["task"] = None
        state["error"] = (
            str(exc)
            if isinstance(exc, ValueError)
            else "Could not process that request. Try again."
        )
    except Exception:
        state["error"] = (
            "The operation failed. Check the server configuration and retry."
        )
        state["task"] = None
    state["ack"] = cmd["eid"]
    state["revision"] += 1
    if dest != page:
        st.switch_page(routes[dest])
    else:
        st.rerun()


def run():
    global desk, routes
    st.set_page_config(
        page_title="HireLens",
        page_icon=":material/description:",
        layout="wide",
        initial_sidebar_state="collapsed",
        menu_items={},
    )
    if not getattr(st.components, "v2", None):
        st.error("Upgrade Streamlit using the included requirements file and restart.")
        st.stop()
    st.markdown(
        """<style>
    [data-testid="stHeader"],[data-testid="stToolbar"],.stAppDeployButton,#MainMenu,footer,[data-testid="stStatusWidget"]{display:none!important}
    .stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:#0d0d0d;color:#f5f5f5}
    .block-container,[data-testid="stMainBlockContainer"]{padding:0!important;max-width:none!important;width:100%!important}
    [data-testid="stElementContainer"]{min-width:0}
    [data-testid="stVerticalBlock"]{gap:0}
    </style>""",
        unsafe_allow_html=True,
    )
    desk = st.components.v2.component(
        "matcher_studio",
        html='<div id="studio"></div><div id="reviewMount"></div>',
        css=STYLE,
        js=streamlit_script(),
    )
    routes = {
        k: st.Page(
            lambda k=k: mount(k),
            title=v + " · HireLens",
            url_path=k,
            default=k == "single",
        )
        for k, v in TITLES.items()
    }
    st.navigation(list(routes.values()), position="hidden").run()


if __name__ == "__main__":
    run()
