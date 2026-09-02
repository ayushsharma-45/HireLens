from pathlib import Path
import re

import joblib
import numpy as np
import pandas as pd
import pymupdf
import streamlit as st

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


# =========================================================
# PATHS
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = BASE_DIR / "models" / "resume_job_matcher_xgb.pkl"
VECTORIZER_PATH = BASE_DIR / "models" / "tfidf_vectorizer.pkl"


# =========================================================
# LOAD MODELS
# =========================================================

@st.cache_resource
def load_models():
    xgb_model = joblib.load(MODEL_PATH)
    vectorizer = joblib.load(VECTORIZER_PATH)

    semantic_model = SentenceTransformer(
        "sentence-transformers/all-MiniLM-L6-v2"
    )

    return xgb_model, vectorizer, semantic_model


model, vectorizer, semantic_model = load_models()


# =========================================================
# SKILLS
# =========================================================

SKILL_LIBRARY = [
    "Python",
    "C/C++",
    "Java",
    "JavaScript",
    "TypeScript",
    "SQL",
    "HTML",
    "CSS",
    "React",
    "Node.js",
    "MERN",
    "MongoDB",
    "MySQL",
    "PostgreSQL",
    "Machine Learning",
    "Deep Learning",
    "Artificial Intelligence",
    "Natural Language Processing",
    "Computer Vision",
    "Speech Recognition",
    "Speech Emotion Recognition",
    "TensorFlow",
    "PyTorch",
    "Scikit-learn",
    "Pandas",
    "NumPy",
    "Docker",
    "AWS",
    "Azure",
    "Google Cloud",
    "FastAPI",
    "Flask",
    "Django",
    "Git",
    "Linux",
    "Data Structures",
    "Algorithms",
    "Web Scraping",
    "Data Analysis",
    "Data Science",
    "NLP",
    "Transformers",
    "BERT",
    "REST API",
    "API Development",
    "CMake",
    "Multithreading",
    "TCP/IP",
    "Packet Analysis",
    "Deep Packet Inspection"
]


SKILL_PATTERNS = {

    "Python": [r"\bpython\b"],

    "C/C++": [
        r"\bc\+\+\b",
        r"\bc/c\+\+\b"
    ],

    "Java": [r"\bjava\b"],

    "JavaScript": [
        r"\bjavascript\b",
        r"\bjs\b"
    ],

    "TypeScript": [
        r"\btypescript\b"
    ],

    "SQL": [
        r"\bsql\b"
    ],

    "HTML": [
        r"\bhtml\b"
    ],

    "CSS": [
        r"\bcss\b"
    ],

    "React": [
        r"\breact\b",
        r"\breact\.js\b"
    ],

    "Node.js": [
        r"\bnode\.?js\b"
    ],

    "MERN": [
        r"\bmern\b"
    ],

    "MongoDB": [
        r"\bmongodb\b"
    ],

    "MySQL": [
        r"\bmysql\b"
    ],

    "PostgreSQL": [
        r"\bpostgresql\b"
    ],

    "Machine Learning": [
        r"\bmachine learning\b",
        r"\bai\s*&\s*ml\b",
        r"\bai/ml\b"
    ],

    "Deep Learning": [
        r"\bdeep learning\b"
    ],

    "Artificial Intelligence": [
        r"\bartificial intelligence\b",
        r"\bai\s*&\s*ml\b",
        r"\bai/ml\b"
    ],

    "Natural Language Processing": [
        r"\bnatural language processing\b"
    ],

    "NLP": [
        r"\bnlp\b"
    ],

    "Computer Vision": [
        r"\bcomputer vision\b"
    ],

    "Speech Recognition": [
        r"\bspeech recognition\b",
        r"\bspeech emotion recognition\b"
    ],

    "Speech Emotion Recognition": [
        r"\bspeech emotion recognition\b"
    ],

    "TensorFlow": [
        r"\btensorflow\b"
    ],

    "PyTorch": [
        r"\bpytorch\b"
    ],

    "Scikit-learn": [
        r"\bscikit[- ]learn\b"
    ],

    "Pandas": [
        r"\bpandas\b"
    ],

    "NumPy": [
        r"\bnumpy\b"
    ],

    "Docker": [
        r"\bdocker\b"
    ],

    "AWS": [
        r"\baws\b",
        r"\bamazon web services\b"
    ],

    "Azure": [
        r"\bazure\b"
    ],

    "Google Cloud": [
        r"\bgoogle cloud\b",
        r"\bgcp\b"
    ],

    "FastAPI": [
        r"\bfastapi\b"
    ],

    "Flask": [
        r"\bflask\b"
    ],

    "Django": [
        r"\bdjango\b"
    ],

    "Git": [
        r"\bgit\b"
    ],

    "Linux": [
        r"\blinux\b"
    ],

    "Data Structures": [
        r"\bdata structures?\b",
        r"\bdsa\b"
    ],

    "Algorithms": [
        r"\balgorithms?\b",
        r"\bdsa\b"
    ],

    "Web Scraping": [
        r"\bweb scraping\b",
        r"\bweb scraper\b"
    ],

    "Data Analysis": [
        r"\bdata analysis\b",
        r"\bdata analytics\b"
    ],

    "Data Science": [
        r"\bdata science\b"
    ],

    "Transformers": [
        r"\btransformers?\b"
    ],

    "BERT": [
        r"\bbert\b"
    ],

    "REST API": [
        r"\brest api\b",
        r"\brestful api\b"
    ],

    "API Development": [
        r"\bapi development\b"
    ],

    "CMake": [
        r"\bcmake\b"
    ],

    "Multithreading": [
        r"\bmultithreading\b",
        r"\bmulti-threading\b"
    ],

    "TCP/IP": [
        r"\btcp/ip\b",
        r"\btcp\b"
    ],

    "Packet Analysis": [
        r"\bpacket analysis\b"
    ],

    "Deep Packet Inspection": [
        r"\bdeep packet inspection\b",
        r"\bdpi\b"
    ]
}


# =========================================================
# MODEL EMBEDDINGS
# =========================================================

@st.cache_resource
def build_skill_embeddings():
    return semantic_model.encode(
        SKILL_LIBRARY,
        normalize_embeddings=True
    )


skill_embeddings = build_skill_embeddings()


# =========================================================
# PDF
# =========================================================

def extract_pdf_text(uploaded_file):
    pdf = pymupdf.open(
        stream=uploaded_file.read(),
        filetype="pdf"
    )

    text = "\n".join(
        page.get_text()
        for page in pdf
    )

    pdf.close()

    return text.strip()


# =========================================================
# TEXT
# =========================================================

def split_text(text):
    parts = re.split(
        r"[.!?\n]+",
        text
    )

    return [
        re.sub(r"\s+", " ", part).strip()
        for part in parts
        if len(part.strip()) >= 8
    ]


# =========================================================
# EXACT SKILLS
# =========================================================

def detect_exact_skills(text):
    detected = {}
    units = split_text(text)

    for skill, patterns in SKILL_PATTERNS.items():

        for pattern in patterns:

            for unit in units:

                if re.search(
                    pattern,
                    unit,
                    flags=re.IGNORECASE
                ):

                    detected[skill] = {
                        "score": 1.0,
                        "evidence": unit,
                        "method": "Explicit"
                    }

                    break

            if skill in detected:
                break

    return detected


# =========================================================
# SEMANTIC SKILLS
# =========================================================

SEMANTIC_THRESHOLD = 0.72


def detect_semantic_skills(text):

    units = split_text(text)

    if not units:
        return {}

    embeddings = semantic_model.encode(
        units,
        normalize_embeddings=True
    )

    similarities = cosine_similarity(
        embeddings,
        skill_embeddings
    )

    detected = {}

    for i, unit in enumerate(units):

        best_index = int(
            np.argmax(similarities[i])
        )

        best_score = float(
            similarities[i][best_index]
        )

        if best_score < SEMANTIC_THRESHOLD:
            continue

        skill = SKILL_LIBRARY[best_index]

        if skill not in detected:

            detected[skill] = {
                "score": best_score,
                "evidence": unit,
                "method": "Semantic"
            }

    return detected


# =========================================================
# HYBRID SKILL DETECTION
# =========================================================

def detect_skills(text):

    exact = detect_exact_skills(text)
    semantic = detect_semantic_skills(text)

    detected = dict(exact)

    for skill, info in semantic.items():

        if skill not in detected:
            detected[skill] = info

    return detected


# =========================================================
# TF-IDF
# =========================================================

def calculate_tfidf_similarity(
    resume_text,
    job_text
):

    resume_vector = vectorizer.transform(
        [resume_text]
    )

    job_vector = vectorizer.transform(
        [job_text]
    )

    score = cosine_similarity(
        resume_vector,
        job_vector
    )[0][0]

    return float(
        np.clip(score, 0, 1)
    )


# =========================================================
# MINILM
# =========================================================

def calculate_semantic_similarity(
    resume_text,
    job_text
):

    embeddings = semantic_model.encode(
        [
            resume_text,
            job_text
        ],
        normalize_embeddings=True
    )

    score = cosine_similarity(
        [embeddings[0]],
        [embeddings[1]]
    )[0][0]

    return float(
        np.clip(score, 0, 1)
    )


# =========================================================
# SKILL COVERAGE
# =========================================================

def calculate_skill_coverage(
    resume_skills,
    job_skills
):

    resume_set = {
        skill.lower().strip()
        for skill in resume_skills
    }

    job_set = {
        skill.lower().strip()
        for skill in job_skills
    }

    if not job_set:
        return 0.0

    return float(
        len(
            resume_set & job_set
        ) / len(job_set)
    )


# =========================================================
# XGBOOST
# =========================================================

def calculate_xgb_score(
    tfidf_score,
    skill_coverage
):

    features = pd.DataFrame({
        "tfidf_similarity": [tfidf_score],
        "skill_overlap": [skill_coverage]
    })

    prediction = model.predict(features)[0]

    return float(
        np.clip(prediction, 0, 1)
    )


# =========================================================
# HYBRID SCORE
# =========================================================

def calculate_final_score(
    semantic_score,
    tfidf_score,
    skill_coverage,
    xgb_score
):

    score = (
        0.50 * semantic_score
        + 0.20 * skill_coverage
        + 0.15 * tfidf_score
        + 0.15 * xgb_score
    )

    return float(
        np.clip(score, 0, 1)
    )


# =========================================================
# ANALYSIS
# =========================================================

def analyze_resume(
    resume_text,
    job_description
):

    resume_data = detect_skills(
        resume_text
    )

    job_data = detect_skills(
        job_description
    )

    resume_skills = list(
        resume_data.keys()
    )

    job_skills = list(
        job_data.keys()
    )

    semantic_score = calculate_semantic_similarity(
        resume_text,
        job_description
    )

    tfidf_score = calculate_tfidf_similarity(
        resume_text,
        job_description
    )

    skill_coverage = calculate_skill_coverage(
        resume_skills,
        job_skills
    )

    xgb_score = calculate_xgb_score(
        tfidf_score,
        skill_coverage
    )

    final_score = calculate_final_score(
        semantic_score,
        tfidf_score,
        skill_coverage,
        xgb_score
    )

    resume_set = {
        skill.lower()
        for skill in resume_skills
    }

    matched_skills = [
        skill
        for skill in job_skills
        if skill.lower() in resume_set
    ]

    missing_skills = [
        skill
        for skill in job_skills
        if skill.lower() not in resume_set
    ]

    return {
        "score": final_score,
        "semantic_score": semantic_score,
        "tfidf_score": tfidf_score,
        "skill_coverage": skill_coverage,
        "xgb_score": xgb_score,
        "resume_data": resume_data,
        "job_data": job_data,
        "resume_skills": resume_skills,
        "job_skills": job_skills,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills
    }


# =========================================================
# RANKING EXPLANATION
# =========================================================

def generate_ranking_explanation(
    candidate_result,
    rank_number,
    all_results
):

    analysis = candidate_result["Analysis"]

    matched = analysis["matched_skills"]

    semantic = analysis["semantic_score"]
    skills = analysis["skill_coverage"]
    keywords = analysis["tfidf_score"]

    reasons = []

    if matched:

        reasons.append(
            f"Matches {len(matched)} job-relevant skill(s): "
            + ", ".join(matched)
        )

    if semantic >= 0.70:

        reasons.append(
            "Strong semantic similarity to the job description"
        )

    elif semantic >= 0.50:

        reasons.append(
            "Moderate semantic similarity to the job description"
        )

    if skills >= 0.60:

        reasons.append(
            "High coverage of detected job skills"
        )

    elif skills >= 0.40:

        reasons.append(
            "Moderate coverage of detected job skills"
        )

    if rank_number > 1:

        previous = all_results[
            rank_number - 2
        ]["Analysis"]

        if keywords > previous["tfidf_score"] + 0.05:

            reasons.append(
                "Higher keyword relevance than the candidate above"
            )

        if skills > previous["skill_coverage"] + 0.05:

            reasons.append(
                "Higher skill coverage than the candidate above"
            )

        if semantic > previous["semantic_score"] + 0.05:

            reasons.append(
                "Higher semantic relevance than the candidate above"
            )

    if not reasons:

        reasons.append(
            "Overall compatibility is based on multiple matching signals"
        )

    return reasons


# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="AI Resume Matcher",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# =========================================================
# TAKEUFORWARD-INSPIRED DARK UI
# =========================================================

st.markdown(
    """
    <style>

    /* ---------- GLOBAL ---------- */

    .stApp {
        background: #0d0d0d;
        color: #f5f5f5;
    }

    .main {
        background: #0d0d0d;
    }

    [data-testid="stHeader"] {
        background: #0d0d0d;
    }

    footer {
        visibility: hidden;
    }


    /* ---------- MAIN WIDTH ---------- */

    .block-container {
        max-width: 1200px;
        padding-top: 2.5rem;
        padding-bottom: 4rem;
    }


    /* ---------- TYPOGRAPHY ---------- */

    h1, h2, h3 {
        color: #ffffff !important;
        font-weight: 700 !important;
        letter-spacing: -0.5px;
    }

    p, label, span {
        color: #d1d1d1;
    }


    /* ---------- HEADER ---------- */

    .hero-title {
        font-size: 42px;
        font-weight: 800;
        color: #ffffff;
        margin-bottom: 4px;
    }

    .hero-title span {
        color: #ff6b35;
    }

    .hero-subtitle {
        color: #a1a1aa;
        font-size: 16px;
        margin-bottom: 28px;
    }


    /* ---------- CARDS ---------- */

    .dark-card {
        background: #151515;
        border: 1px solid #292929;
        border-radius: 10px;
        padding: 22px;
        margin-bottom: 16px;
    }


    /* ---------- INPUTS ---------- */

    textarea,
    input {
        background: #141414 !important;
        color: #f5f5f5 !important;
        border: 1px solid #303030 !important;
    }

    textarea:focus,
    input:focus {
        border-color: #ff6b35 !important;
        box-shadow: none !important;
    }


    /* ---------- FILE UPLOADER ---------- */

    [data-testid="stFileUploader"] {
        background: #141414;
        border: 1px dashed #444;
        border-radius: 10px;
        padding: 8px;
    }

    [data-testid="stFileUploader"]:hover {
        border-color: #ff6b35;
    }


    /* ---------- BUTTONS ---------- */

    .stButton > button {
        background: #ff6b35;
        color: #ffffff;
        border: 0;
        border-radius: 6px;
        font-weight: 700;
        min-height: 46px;
    }

    .stButton > button:hover {
        background: #ff7d4d;
        color: #ffffff;
    }


    /* ---------- METRICS ---------- */

    [data-testid="stMetric"] {
        background: #151515;
        border: 1px solid #292929;
        border-radius: 10px;
        padding: 18px;
    }

    [data-testid="stMetricLabel"] {
        color: #a1a1aa !important;
    }

    [data-testid="stMetricValue"] {
        color: #ffffff !important;
    }


    /* ---------- PROGRESS ---------- */

    [data-testid="stProgressBar"] > div > div > div > div {
        background: #ff6b35;
    }


    /* ---------- EXPANDERS ---------- */

    [data-testid="stExpander"] {
        background: #151515;
        border: 1px solid #292929;
        border-radius: 8px;
    }


    /* ---------- DATAFRAME ---------- */

    [data-testid="stDataFrame"] {
        border: 1px solid #292929;
        border-radius: 8px;
    }


    /* ---------- TABS ---------- */

    button[data-baseweb="tab"] {
        color: #a1a1aa;
    }

    button[data-baseweb="tab"][aria-selected="true"] {
        color: #ff6b35 !important;
    }


    /* ---------- DIVIDER ---------- */

    hr {
        border-color: #292929 !important;
    }


    /* ---------- SMALL LABEL ---------- */

    .section-label {
        color: #ff6b35;
        font-size: 13px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 4px;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# =========================================================
# HEADER
# =========================================================

st.markdown(
    """
    <div class="hero-title">
        AI <span>Resume Matcher</span>
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="hero-subtitle">
        Match candidates with jobs using semantic AI,
        NLP and machine learning.
    </div>
    """,
    unsafe_allow_html=True
)


# =========================================================
# MODE
# =========================================================

mode = st.radio(
    "Mode",
    [
        "Single Resume Analysis",
        "Candidate Ranking"
    ],
    horizontal=True
)

st.divider()


# =========================================================
# SINGLE RESUME
# =========================================================

if mode == "Single Resume Analysis":

    left, right = st.columns(
        2,
        gap="large"
    )

    with left:

        st.markdown(
            '<div class="section-label">Candidate</div>',
            unsafe_allow_html=True
        )

        st.subheader("Upload Resume")

        resume_file = st.file_uploader(
            "PDF only",
            type=["pdf"],
            key="single_resume"
        )


    with right:

        st.markdown(
            '<div class="section-label">Position</div>',
            unsafe_allow_html=True
        )

        st.subheader("Job Description")

        job_description = st.text_area(
            "Paste the job description",
            height=230,
            key="single_job"
        )


    st.write("")

    analyze = st.button(
        "Analyze Resume",
        type="primary",
        use_container_width=True
    )


    if analyze:

        if resume_file is None:

            st.error(
                "Upload a resume first."
            )

            st.stop()


        if not job_description.strip():

            st.error(
                "Paste a job description first."
            )

            st.stop()


        with st.spinner(
            "Running AI analysis..."
        ):

            resume_text = extract_pdf_text(
                resume_file
            )

            result = analyze_resume(
                resume_text,
                job_description
            )


        st.divider()

        st.markdown(
            '<div class="section-label">Analysis</div>',
            unsafe_allow_html=True
        )

        st.header("Compatibility Result")

        c1, c2, c3 = st.columns(3)

        with c1:
            st.metric(
                "Compatibility Score",
                f"{result['score']:.1%}"
            )

        with c2:
            st.metric(
                "Semantic Similarity",
                f"{result['semantic_score']:.1%}"
            )

        with c3:
            st.metric(
                "Skill Coverage",
                f"{result['skill_coverage']:.1%}"
            )


        st.progress(
            result["score"]
        )


        st.subheader("Score Breakdown")

        b1, b2, b3 = st.columns(3)

        with b1:
            st.write(
                f"🧠 Semantic similarity: "
                f"**{result['semantic_score']:.1%}**"
            )

        with b2:
            st.write(
                f"📝 Keyword similarity: "
                f"**{result['tfidf_score']:.1%}**"
            )

        with b3:
            st.write(
                f"🛠️ Skill coverage: "
                f"**{result['skill_coverage']:.1%}**"
            )


        st.divider()


        match_col, gap_col = st.columns(2)


        with match_col:

            st.subheader(
                "✅ Matching Skills"
            )

            if result["matched_skills"]:

                for skill in result["matched_skills"]:

                    info = result["resume_data"][
                        skill
                    ]

                    with st.expander(
                        f"{skill} · {info['score']:.0%}"
                    ):

                        st.caption(
                            info["method"]
                        )

                        st.write(
                            info["evidence"]
                        )

            else:

                st.info(
                    "No matching skills detected."
                )


        with gap_col:

            st.subheader(
                "⚠️ Skill Gaps"
            )

            if result["missing_skills"]:

                for skill in result["missing_skills"]:

                    st.write(
                        f"• {skill}"
                    )

            else:

                st.success(
                    "No major skill gaps detected."
                )


        st.divider()

        st.subheader(
            "🧠 AI Evidence"
        )

        evidence = sorted(
            result["resume_data"].items(),
            key=lambda x: x[1]["score"],
            reverse=True
        )

        for skill, info in evidence[:12]:

            st.markdown(
                f"**{skill} · {info['score']:.0%}**"
            )

            st.caption(
                f"{info['method']} · "
                f"{info['evidence']}"
            )


# =========================================================
# CANDIDATE RANKING
# =========================================================

else:

    st.markdown(
        '<div class="section-label">Recruitment</div>',
        unsafe_allow_html=True
    )

    st.header(
        "Candidate Ranking"
    )

    st.caption(
        "Upload multiple resumes and rank them against one job."
    )


    job_description = st.text_area(
        "Job Description",
        height=230,
        key="ranking_job"
    )


    resume_files = st.file_uploader(
        "Upload Candidate Resumes",
        type=["pdf"],
        accept_multiple_files=True,
        key="candidate_resumes"
    )


    rank = st.button(
        "Rank Candidates",
        type="primary",
        use_container_width=True
    )


    if rank:

        if not job_description.strip():

            st.error(
                "Enter a job description."
            )

            st.stop()


        if not resume_files:

            st.error(
                "Upload at least one resume."
            )

            st.stop()


        results = []

        progress = st.progress(0)


        with st.spinner(
            "Analyzing candidates..."
        ):

            for index, resume_file in enumerate(
                resume_files
            ):

                resume_text = extract_pdf_text(
                    resume_file
                )

                analysis = analyze_resume(
                    resume_text,
                    job_description
                )

                results.append({
                    "Candidate": resume_file.name,
                    "Match Score": analysis["score"],
                    "Semantic Match": analysis["semantic_score"],
                    "Skill Coverage": analysis["skill_coverage"],
                    "Keyword Match": analysis["tfidf_score"],
                    "Matched Skills": len(
                        analysis["matched_skills"]
                    ),
                    "Skill Gaps": len(
                        analysis["missing_skills"]
                    ),
                    "Analysis": analysis
                })

                progress.progress(
                    (index + 1)
                    /
                    len(resume_files)
                )


        results.sort(
            key=lambda x: x["Match Score"],
            reverse=True
        )


        st.divider()

        st.markdown(
            '<div class="section-label">Leaderboard</div>',
            unsafe_allow_html=True
        )

        st.header(
            "🏆 Candidate Leaderboard"
        )


        table_data = []

        for rank_number, result in enumerate(
            results,
            start=1
        ):

            table_data.append({
                "Rank": rank_number,
                "Candidate": result["Candidate"],
                "Compatibility": f"{result['Match Score']:.1%}",
                "Semantic": f"{result['Semantic Match']:.1%}",
                "Skill Coverage": f"{result['Skill Coverage']:.1%}",
                "Matched": result["Matched Skills"],
                "Gaps": result["Skill Gaps"]
            })


        ranking_df = pd.DataFrame(
            table_data
        )


        st.dataframe(
            ranking_df,
            use_container_width=True,
            hide_index=True
        )


        if results:

            top = results[0]

            st.divider()

            st.markdown(
                '<div class="section-label">Top Candidate</div>',
                unsafe_allow_html=True
            )

            st.header(
                "🥇 Recommended Candidate"
            )


            t1, t2 = st.columns(2)

            with t1:

                st.metric(
                    "Candidate",
                    top["Candidate"]
                )

            with t2:

                st.metric(
                    "Compatibility Score",
                    f"{top['Match Score']:.1%}"
                )


            st.progress(
                top["Match Score"]
            )


        st.divider()

        st.markdown(
            '<div class="section-label">Explainability</div>',
            unsafe_allow_html=True
        )

        st.header(
            "Why These Candidates Ranked This Way"
        )


        for rank_number, result in enumerate(
            results,
            start=1
        ):

            analysis = result["Analysis"]

            with st.expander(
                f"#{rank_number}  "
                f"{result['Candidate']}  ·  "
                f"{result['Match Score']:.1%}"
            ):

                reasons = generate_ranking_explanation(
                    result,
                    rank_number,
                    results
                )

                st.subheader(
                    "Why this candidate ranked here"
                )

                for reason in reasons:

                    st.write(
                        f"✓ {reason}"
                    )


                strengths = analysis[
                    "matched_skills"
                ]

                gaps = analysis[
                    "missing_skills"
                ]


                st.subheader(
                    "Strengths"
                )

                if strengths:

                    st.write(
                        ", ".join(
                            strengths
                        )
                    )

                else:

                    st.write(
                        "No strong detected matches."
                    )


                st.subheader(
                    "Skill Gaps"
                )

                if gaps:

                    st.write(
                        ", ".join(
                            gaps
                        )
                    )

                else:

                    st.write(
                        "No major skill gaps."
                    )


                st.subheader(
                    "Score Breakdown"
                )


                d1, d2, d3 = st.columns(3)

                with d1:
                    st.metric(
                        "Semantic",
                        f"{analysis['semantic_score']:.1%}"
                    )

                with d2:
                    st.metric(
                        "Skill Coverage",
                        f"{analysis['skill_coverage']:.1%}"
                    )

                with d3:
                    st.metric(
                        "Keywords",
                        f"{analysis['tfidf_score']:.1%}"
                    )

                st.subheader(
                    "Evidence"
                )


                evidence = sorted(
                    analysis["resume_data"].items(),
                    key=lambda x: x[1]["score"],
                    reverse=True
                )


                for skill, info in evidence[:6]:

                    st.write(
                        f"**{skill} · "
                        f"{info['score']:.0%}**"
                    )

                    st.caption(
                        f"{info['method']} · "
                        f"{info['evidence']}"
                    )