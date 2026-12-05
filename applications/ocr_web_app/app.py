from __future__ import annotations

import json
import html
import math
import os
import re
import sys
import tempfile
import requests
import unicodedata
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

# Set PaddleX's cache before importing Streamlit or PaddleOCR/PaddleX. Keep it
# inside the project so the app can write model files without user-folder ACL issues.
REPO_ROOT = Path(__file__).resolve().parents[2]
PADDLEX_CACHE_HOME = REPO_ROOT / ".paddlex_cache"
PADDLEX_CACHE_HOME.mkdir(parents=True, exist_ok=True)
os.environ["PADDLE_PDX_CACHE_HOME"] = str(PADDLEX_CACHE_HOME)

import streamlit as st


if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

st.set_page_config(
    page_title="PaddleOCR · Document Search",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
            .stApp {
                background: #f5f7fb;
                color: #1f2937;
                --text-color: #1f2937;
                --background-color: #f5f7fb;
                --secondary-background-color: #ffffff;
                --border-color: #dbe3ee;
                --primary-color: #2563eb;
            }
      [data-testid="stSidebar"] { background: #101a2d; }
      [data-testid="stSidebar"] * { color: #eef4ff; }
            /* The language selector is an input in current Streamlit versions. */
            [data-testid="stSidebar"] input[role="combobox"] {
                background: #ffffff !important;
                color: #1f2937 !important;
                -webkit-text-fill-color: #1f2937 !important;
                border-color: #cbd5e1 !important;
            }
            /* Streamlit renders select menus in a portal outside the sidebar. */
            [role="listbox"] {
                background: #ffffff !important;
                color: #1f2937 !important;
                border: 1px solid #cbd5e1 !important;
            }
            [role="listbox"] *,
            [role="option"] {
                color: #1f2937 !important;
                -webkit-text-fill-color: #1f2937 !important;
            }
            [role="option"] { background: #ffffff !important; }
            [role="option"][aria-selected="true"],
            [role="option"][data-focused="true"] {
                background: #dbeafe !important;
            }
            [data-testid="stMain"] [data-testid="stFileUploader"] {
                background: #ffffff; border: 1px solid #dbe3ee; border-radius: 14px;
            }
            [data-testid="stMain"] [data-testid="stFileUploader"] * {
                color: #334155 !important;
            }
            [data-testid="stMain"] [data-testid="stFileUploaderDropzone"] {
                background: #ffffff !important; border: 1px dashed #94a3b8 !important;
            }
            [data-testid="stMain"] [data-testid="stFileUploader"] button {
                background: #eef4ff !important; color: #1d4ed8 !important;
                border: 1px solid #cbd5e1 !important;
            }
            [data-testid="stMain"] [data-testid="stBaseButton-secondary"] {
                background: #ffffff; color: #1f2937; border-color: #cbd5e1;
            }
            [data-testid="stMain"] [data-testid="stWidgetLabel"],
            [data-testid="stMain"] [data-testid="stWidgetLabel"] *,
            [data-testid="stMain"] [data-testid="stCaptionContainer"],
            [data-testid="stMain"] [data-testid="stCaptionContainer"] * {
                color: #334155 !important; opacity: 1 !important;
            }
            [data-testid="stMain"] textarea,
            [data-testid="stMain"] input:not([type="checkbox"]):not([type="file"]),
            [data-testid="stMain"] [data-baseweb="select"] > div {
                background: #ffffff !important; color: #1f2937 !important;
                border-color: #cbd5e1 !important; -webkit-text-fill-color: #1f2937;
            }
            [data-testid="stMain"] textarea::placeholder,
            [data-testid="stMain"] input::placeholder {
                color: #64748b !important; opacity: 1 !important;
            }
            [data-testid="stMain"] [data-baseweb="tag"] {
                background: #dbeafe !important; color: #1e3a8a !important;
            }
            [data-testid="stMain"] [data-baseweb="tag"] * {
                color: #1e3a8a !important; -webkit-text-fill-color: #1e3a8a;
            }
            [data-testid="stMain"] [data-tag] {
                background: #dbeafe !important; color: #1e3a8a !important;
            }
            [data-testid="stMain"] [data-tag] * {
                color: #1e3a8a !important; -webkit-text-fill-color: #1e3a8a;
            }
            [data-testid="stMain"] [data-testid="stExpander"] details,
            [data-testid="stMain"] [data-testid="stExpander"] summary,
            [data-testid="stMain"] [data-testid="stExpanderDetails"] {
                background: #ffffff !important; color: #1f2937 !important;
                border-color: #dbe3ee !important;
            }
            [data-testid="stMain"] [data-testid="stExpander"] summary * {
                color: #1f2937 !important; -webkit-text-fill-color: #1f2937;
            }
      .hero { padding: 1.5rem 1.8rem; border-radius: 22px; color: white;
        background: linear-gradient(120deg, #10243f, #2457a6 65%, #3b82f6);
        margin-bottom: 1rem; box-shadow: 0 16px 40px #17335e26; }
      .hero h1 { margin: 0 0 .4rem; font-size: 2rem; }
      .hero p { margin: 0; color: #dce9ff; }
      div[data-testid="stMetric"] { background: white; padding: 1rem;
        border: 1px solid #e6ebf2; border-radius: 16px; }
            [data-testid="stMain"] [data-testid="stMetric"] {
                background: #ffffff !important;
                color: #111827 !important;
                border: 1px solid #dbe3ee !important;
            }
            [data-testid="stMain"] [data-testid="stMetricLabel"],
            [data-testid="stMain"] [data-testid="stMetricLabel"] *,
            [data-testid="stMain"] [data-testid="stMetricValue"],
            [data-testid="stMain"] [data-testid="stMetricValue"] * {
                color: #111827 !important;
                -webkit-text-fill-color: #111827 !important;
                opacity: 1 !important;
            }
            [data-testid="stMain"] [data-testid="stMetricLabel"] {
                font-size: 1rem !important;
                font-weight: 700 !important;
            }
            [data-testid="stMain"] [data-testid="stMetricValue"] {
                font-size: 1.8rem !important;
                font-weight: 750 !important;
            }
      .hint { color: #64748b; font-size: .9rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


STOPWORDS = set(
    """
    và là của có trong cho với một những các được từ này đó khi thì mà không đã sẽ
    đang vào trên dưới tại theo như để về bởi hoặc nếu cũng rất còn hơn nhất người
    tôi bạn chúng ta họ nó mình ông bà anh chị em cái những ấy này kia được đang
    về bởi nên còn lại như vậy rất hơn nhất từng mỗi mọi cùng giữa sau trước khi
    chương mục phần trang tập quyển sách đọc viết xem nói rằng rằng-là nội dung bày
    ba một hai bốn năm sáu bảy tám chín mười
    the a an and or but is are was were be been being of to in on for with by from
    this that these those it as at we you they he she them their our your not no
    chapter section part page book contents introduction conclusion
    """.split()
)
GENERIC_BOOK_PHRASES = {
    "noi dung",
    "muc luc",
    "trinh bay",
    "chuong trinh",
    "tac gia",
    "nguoi dich",
    "nha xuat ban",
    "gioi thieu",
    "loi noi dau",
    "loi ket",
}
AUTHOR_LABEL_PATTERN = re.compile(
    r"(?:tác\s+giả|tac\s+gia|author|written\s+by|by)\s*[:：\-–]?\s*(.*)$",
    flags=re.IGNORECASE,
)
AUTHOR_RULES_PATH = Path(__file__).with_name("author_rules.json")


def load_author_rules() -> dict[str, Any]:
    try:
        with AUTHOR_RULES_PATH.open("r", encoding="utf-8") as rules_file:
            data = json.load(rules_file)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


AUTHOR_RULES = load_author_rules()
SUPPORTED_TYPES = ["png", "jpg", "jpeg", "webp", "bmp", "tif", "tiff"]
MAX_BATCH_FILES = 3
MAX_TOTAL_UPLOAD_BYTES = 30 * 1024 * 1024


@st.cache_resource(
    show_spinner="Đang khởi tạo mô hình OCR lần đầu...",
    max_entries=1,
)
def get_ocr_engine(
    language: str,
    use_orientation: bool,
    use_textline_orientation: bool,
) -> Any:
    # Import the heavy OCR stack only when someone actually starts an OCR job.
    from paddleocr import PaddleOCR

    # Community Cloud has a tight RAM budget; small/mobile models avoid loading
    # the larger default PP-OCRv6 medium models into the app process.
    if language == "korean":
        detection_model = "PP-OCRv5_mobile_det"
        recognition_model = "korean_PP-OCRv5_mobile_rec"
    elif language == "vi":
        # Vietnamese book covers benefit from the higher-accuracy PP-OCRv6 tier.
        detection_model = "PP-OCRv6_medium_det"
        recognition_model = "PP-OCRv6_medium_rec"
    else:
        detection_model = "PP-OCRv6_small_det"
        recognition_model = "PP-OCRv6_small_rec"

    return PaddleOCR(
        text_detection_model_name=detection_model,
        text_recognition_model_name=recognition_model,
        use_doc_orientation_classify=use_orientation,
        use_doc_unwarping=False,
        use_textline_orientation=use_textline_orientation,
        enable_mkldnn=False,
        cpu_threads=1,
    )


@st.cache_resource(
    show_spinner="Đang tải mô hình KeyBERT lần đầu...",
    max_entries=1,
)
def get_keyword_model() -> Any:
    from keybert import KeyBERT

    # Use a multilingual model because OCR text may be Vietnamese or another
    # language. The model is cached for the lifetime of the Streamlit process.
    return KeyBERT(model="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")


@st.cache_data(show_spinner=False, max_entries=32)
def extract_keybert_phrases(document: str) -> list[tuple[str, float]]:
    return get_keyword_model().extract_keywords(
        document,
        keyphrase_ngram_range=(1, 3),
        stop_words=None,
        top_n=20,
    )


def result_value(result: Any, key: str, default: Any = None) -> Any:
    try:
        return result.get(key, default)
    except (AttributeError, TypeError):
        return default


_SPECIAL_LATIN_TRANSLATION = str.maketrans({
    "đ": "d", "Đ": "D", "ø": "o", "Ø": "O", "ł": "l", "Ł": "L",
    "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ß": "ss", "ẞ": "SS",
    "ð": "d", "Ð": "D", "þ": "th", "Þ": "TH", "ı": "i",
    "ħ": "h", "Ħ": "H", "ŋ": "n", "Ŋ": "N",
})


def normalize_latin_diacritics(text: str) -> str:
    """Remove diacritics from Latin letters while preserving other characters."""
    decomposed = unicodedata.normalize("NFKD", text)
    without_marks = "".join(
        character for character in decomposed
        if not unicodedata.combining(character)
    )
    return without_marks.translate(_SPECIAL_LATIN_TRANSLATION)


def collect_result_rows(
    filename: str, results: Any, normalize_latin: bool = False
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for result in results:
        texts = result_value(result, "rec_texts", []) or []
        scores = result_value(result, "rec_scores", []) or []
        page_index = result_value(result, "page_index")
        page_label = str(int(page_index) + 1) if isinstance(page_index, (int, float)) else ""

        for index, text in enumerate(texts):
            text = str(text).strip()
            if normalize_latin:
                text = normalize_latin_diacritics(text)
            if not text:
                continue
            score: float | None = None
            if index < len(scores):
                try:
                    score = float(scores[index])
                except (TypeError, ValueError):
                    pass
            rows.append(
                {
                    "file": filename,
                    "page": page_label,
                    "text": text,
                    "confidence": score,
                }
            )
    return rows


def normalize_search_text(text: str) -> str:
    text = text.casefold().replace("đ", "d")
    decomposed = unicodedata.normalize("NFKD", text)
    without_marks = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(re.findall(r"[a-z0-9]+", without_marks))


def known_author_names() -> list[str]:
    configured = AUTHOR_RULES.get("known_names", {})
    if not isinstance(configured, dict):
        return []
    return [
        name
        for names in configured.values()
        if isinstance(names, list)
        for name in names
        if isinstance(name, str)
    ]


def is_publisher_text(normalized_text: str) -> bool:
    labels = [
        normalize_search_text(label)
        for label in AUTHOR_RULES.get("publisher_labels", [])
        if isinstance(label, str)
    ]
    publishers = AUTHOR_RULES.get("known_publishers", {})
    names = {
        normalize_search_text(name)
        for values in publishers.values()
        if isinstance(values, list)
        for name in values
        if isinstance(name, str)
    } if isinstance(publishers, dict) else set()
    return any(label and label in normalized_text for label in labels) or any(
        name and name in normalized_text for name in names
    )


def is_promotional_text(normalized_text: str) -> bool:
    labels = [
        normalize_search_text(label)
        for label in AUTHOR_RULES.get("promotional_labels", [])
        if isinstance(label, str)
    ]
    return any(label and label in normalized_text for label in labels)


def match_known_authors(text: str) -> list[tuple[str, float]]:
    """Return configured author names matching OCR text at the JSON threshold."""
    normalized_text = normalize_search_text(text)
    if (
        not normalized_text
        or is_publisher_text(normalized_text)
        or is_promotional_text(normalized_text)
    ):
        return []

    rules = AUTHOR_RULES.get("recognition_rules", {})
    threshold = (
        float(rules.get("fuzzy_author_match_threshold", 0.90))
        if isinstance(rules, dict)
        else 0.90
    )
    names = known_author_names()
    words = normalized_text.split()
    matches: dict[str, float] = {}

    for start in range(len(words)):
        for size in range(2, min(5, len(words) - start) + 1):
            phrase = " ".join(words[start : start + size])
            best_name = ""
            best_ratio = 0.0
            for name in names:
                normalized_name = normalize_search_text(name)
                if abs(len(normalized_name.split()) - size) > 1:
                    continue
                ratio = SequenceMatcher(None, phrase, normalized_name).ratio()
                if ratio > best_ratio:
                    best_name, best_ratio = name, ratio
            if best_name and best_ratio >= threshold:
                matches[best_name] = max(matches.get(best_name, 0.0), best_ratio)

    # Keep exact matching for one-word entries in the configured author list.
    for name in names:
        normalized_name = normalize_search_text(name)
        if normalized_name and re.search(
            rf"(?<![a-z0-9]){re.escape(normalized_name)}(?![a-z0-9])",
            normalized_text,
        ):
            matches[name] = 1.0

    return sorted(matches.items(), key=lambda item: -item[1])


def extract_author_names(
    rows: list[dict[str, Any]], min_confidence: float = 0.60
) -> list[str]:
    """Extract labeled names and known names configured in author_rules.json."""
    found: dict[str, tuple[str, float]] = {}
    labels = AUTHOR_RULES.get("author_labels", [])
    ignored = AUTHOR_RULES.get("ignore_labels", [])
    settings = AUTHOR_RULES.get("ocr_settings", {})
    # Match names only within a single sufficiently reliable OCR line. Joining
    # lines can create a name that never appeared in the recognized text.
    for row in rows:
        confidence = row.get("confidence")
        if confidence is not None and confidence < min_confidence:
            continue
        raw_text = str(row.get("text", "")).strip()
        for name, _ in match_known_authors(raw_text):
            found.setdefault(
                normalize_search_text(name), (name, confidence or 0.75)
            )

    for index, row in enumerate(rows):
        confidence = row.get("confidence")
        if confidence is not None and confidence < min_confidence:
            continue
        raw_text = str(row["text"])
        normalized_text = normalize_search_text(raw_text)
        # Config labels are accentless by design; match them against a
        # normalized OCR line and use the built-in pattern for same-line names.
        has_configured_label = any(
            normalized_text.startswith(normalize_search_text(str(label)))
            for label in labels if isinstance(label, str)
        )
        if is_promotional_text(normalized_text) or any(
            normalized_text.startswith(normalize_search_text(str(label)))
            for label in ignored
            if isinstance(label, str)
        ):
            continue
        match = AUTHOR_LABEL_PATTERN.search(raw_text)
        if not match and not has_configured_label:
            continue

        name = (match.group(1) if match else "").strip(" \t:：-–—|.,;()[]{}")
        if not name:
            max_after = int(settings.get("max_lines_after_label", 1)) if isinstance(settings, dict) else 1
            for offset in range(1, max_after + 1):
                if index + offset >= len(rows):
                    break
                next_row = rows[index + offset]
                same_page = (
                    next_row.get("file") == row.get("file")
                    and next_row.get("page") == row.get("page")
                )
                next_confidence = next_row.get("confidence")
                if not same_page:
                    break
                if next_confidence is not None and next_confidence < min_confidence:
                    continue
                candidate = str(next_row["text"]).strip(" \t:：-–—|.,;()[]{}")
                if candidate and not any(
                    normalize_search_text(candidate).startswith(normalize_search_text(str(label)))
                    for label in ignored if isinstance(label, str)
                ):
                    name = candidate
                    break

        name_tokens = re.findall(r"[\wÀ-ỹ]+", name, flags=re.UNICODE)
        if not 1 <= len(name_tokens) <= 5:
            continue
        if any(token.casefold() in {"nhà", "xuất", "bản", "dịch", "publisher"} for token in name_tokens):
            continue

        known_matches = match_known_authors(name)
        if known_matches:
            name = known_matches[0][0]
        normalized = normalize_search_text(name)
        if normalized:
            old_name, old_score = found.get(normalized, (name, 0.0))
            found[normalized] = (old_name, old_score + (confidence or 0.75))

    return [name for name, _ in sorted(found.values(), key=lambda item: -item[1])]


def suggest_keywords(
    rows: list[dict[str, Any]], limit: int = 20, min_confidence: float = 0.60
) -> list[str]:
    author_names = extract_author_names(rows, min_confidence)
    normalized_author_names = {normalize_search_text(name) for name in author_names}
    publisher_labels = [
        normalize_search_text(label)
        for label in AUTHOR_RULES.get("publisher_labels", [])
        if isinstance(label, str)
    ]
    known_publishers = AUTHOR_RULES.get("known_publishers", {})
    publisher_names = {
        normalize_search_text(name)
        for names in known_publishers.values()
        if isinstance(names, list)
        for name in names
        if isinstance(name, str)
    } if isinstance(known_publishers, dict) else set()
    ranked_candidates: list[tuple[int, float, str, str]] = []

    for row_index, row in enumerate(rows):
        confidence = row.get("confidence")
        if confidence is not None and confidence < min_confidence:
            continue
        weight = confidence if confidence is not None else 0.75
        # Suggestions are complete OCR lines, preserving their original text.
        # Never build a phrase across lines or normalize away OCR characters.
        line = str(row.get("text", "")).strip()
        normalized = normalize_search_text(line)
        if not line or not normalized or len(normalized.split()) > 14:
            continue
        if normalized in GENERIC_BOOK_PHRASES:
            continue
        if is_promotional_text(normalized):
            continue
        if any(normalized.startswith(normalize_search_text(str(label))) for label in AUTHOR_RULES.get("ignore_labels", []) if isinstance(label, str)):
            continue
        if any(label and label in normalized for label in publisher_labels) or any(
            name and name in normalized for name in publisher_names
        ):
            continue
        if match_known_authors(line) or any(
            name and re.search(rf"(?<![a-z0-9]){re.escape(name)}(?![a-z0-9])", normalized)
            for name in normalized_author_names
        ):
            continue
        tokens = normalized.split()
        is_label = any(
            normalized == normalize_search_text(str(label))
            for label in AUTHOR_RULES.get("author_labels", [])
            if isinstance(label, str)
        )
        if is_label:
            continue
        is_title = (
            2 <= len(tokens) <= 8
            and len(normalized) <= 80
            and row_index < max(1, len(rows) // 2 + 1)
        )
        role = 1 if is_title else 2
        uppercase_ratio = sum(char.isupper() for char in line if char.isalpha()) / max(
            1, sum(char.isalpha() for char in line)
        )
        title_bonus = uppercase_ratio * 0.2 if is_title else 0.0
        ranked_candidates.append((role, -(weight + title_bonus), normalized, line))

    # KeyBERT ranks complete OCR lines against the combined cover text. This
    # keeps suggestions easy to verify against OCR while improving relevance.
    # If model loading fails (for example, no Internet on first use), retain
    # the existing confidence and layout based ranking.
    keybert_scores: dict[str, float] = {}
    unique_lines = {item[2]: item[3] for item in ranked_candidates}
    if len(unique_lines) >= 2:
        try:
            line_candidates = list(unique_lines.values())
            document = "\n".join(line_candidates)
            extracted = extract_keybert_phrases(document)
            for phrase, score in extracted:
                normalized_phrase = normalize_search_text(str(phrase))
                if not normalized_phrase:
                    continue
                for normalized_line in unique_lines:
                    if re.search(
                        rf"(?<![a-z0-9]){re.escape(normalized_phrase)}(?![a-z0-9])",
                        normalized_line,
                    ):
                        keybert_scores[normalized_line] = max(
                            keybert_scores.get(normalized_line, 0.0), float(score)
                        )
        except Exception as exc:
            st.session_state["keybert_error"] = str(exc)
        else:
            st.session_state.pop("keybert_error", None)

    # Authors are displayed separately; KeyBERT ranks only the other OCR lines.
    ranked_candidates.sort(
        key=lambda item: (
            item[0],
            -(max(0.0, -item[1]) * 0.35 + keybert_scores.get(item[2], 0.0)),
            item[2],
        )
    )
    result: list[str] = []
    seen: set[str] = set()
    for _, _, normalized, line in ranked_candidates:
        if normalized not in seen:
            result.append(line)
            seen.add(normalized)
        if len(result) >= limit:
            break
    return result


def row_matches_query(text: str, query: str) -> bool:
    normalized_text = normalize_search_text(text)
    normalized_query = normalize_search_text(query)
    if not normalized_query:
        return True
    return normalized_query in normalized_text


def update_web_query() -> None:
    picker_key = st.session_state.get("active_keyword_picker_key", "keyword_picker_0")
    query_key = st.session_state.get("active_web_query_key", "web_search_query_0")
    authors = st.session_state.get("ocr_authors", [])
    st.session_state["web_search_query"] = " ".join(
        compact_keywords(authors + st.session_state.get(picker_key, []))
    )
    st.session_state[query_key] = st.session_state["web_search_query"]


def compact_keywords(keywords: list[str]) -> list[str]:
    compacted: list[str] = []
    used_phrases: set[str] = set()
    for keyword in keywords:
        normalized = normalize_search_text(keyword)
        if normalized and normalized not in used_phrases:
            compacted.append(keyword)
            used_phrases.add(normalized)
    return compacted


def serper_search(api_key: str, query: str) -> list[dict[str, Any]]:
    response = requests.post(
        "https://google.serper.dev/search",
        headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
        json={"q": query, "gl": "vn", "hl": "vi", "num": 5},
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    return payload.get("organic", [])


def build_serper_queries(query: str) -> list[tuple[str, str]]:
    return [
        ("Web bán sách · Shopee", f"site:shopee.vn {query}"),
        ("Web bán sách · Fahasa", f"site:fahasa.com {query}"),
        ("Kết quả liên quan · nội dung sách", f"{query} sách nội dung"),
        ("Kết quả liên quan · thông tin thêm", f"{query} tác giả giới thiệu đánh giá"),
    ]


def configured_serper_key() -> str:
    try:
        return str(st.secrets.get("SERPER_API_KEY", os.getenv("SERPER_API_KEY", "")))
    except Exception:
        return os.getenv("SERPER_API_KEY", "")




def run_uploaded_files(
    files: list[Any], engine: PaddleOCR, language: str
) -> tuple[list[dict[str, Any]], list[str]]:
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix="paddleocr_app_") as temp_dir:
        for index, uploaded in enumerate(files):
            suffix = Path(uploaded.name).suffix.lower()
            input_path = Path(temp_dir) / f"document_{index}{suffix}"
            input_path.write_bytes(uploaded.getvalue())
            try:
                results = engine.predict(str(input_path))
                rows.extend(
                    collect_result_rows(
                        uploaded.name,
                        results,
                        normalize_latin=language == "vi",
                    )
                )
            except Exception as exc:  # Keep a bad file from blocking the rest of the batch.
                errors.append(f"{uploaded.name}: {exc}")
    return rows, errors


with st.sidebar:
    with st.expander("❔ Hướng dẫn sử dụng", expanded=False):
        st.markdown(
            """
            **1. Chọn ngôn ngữ và ảnh**

            Chọn ngôn ngữ OCR ở phần **Cấu hình OCR**, sau đó tải ảnh PNG, JPG/JPEG, WEBP, BMP hoặc TIFF lên. Mỗi lượt nhận tối đa **3 ảnh**, tổng dung lượng tối đa **30 MB** (mỗi ảnh tối đa 15 MB).

            **2. Cấu hình nhận dạng**

            - **Tự xoay / phân loại hướng tài liệu**: bật để app nhận biết ảnh tài liệu bị xoay.
            - **Nhận diện hướng dòng chữ**: bật để app nhận biết dòng chữ bị xoay.
            - Hai tùy chọn này mặc định bật. App không dùng hiệu chỉnh cong/méo.
            - Với Tiếng Việt, kết quả OCR được chuyển thành chữ **không dấu** sau khi nhận dạng. Lần chạy đầu có thể mất thêm thời gian để tải mô hình.

            **3. Chạy OCR và xem kết quả**

            Xem trước ảnh rồi nhấn **Bắt đầu OCR**. Bảng kết quả có nội dung từng dòng và độ tin cậy. Dùng **Tìm trong nội dung OCR** để lọc dòng; chỉnh **Ngưỡng tin cậy OCR** để ẩn/hiện các dòng ít chắc chắn. Mở **Văn bản OCR đầy đủ** để xem toàn bộ nội dung.

            **4. Tìm kiếm trên web**

            Tác giả khớp danh sách được hiển thị riêng. App chọn sẵn **3 gợi ý khác**, không gồm tên/nhãn nhà xuất bản. Sau khi OCR xong, app tự gửi bốn truy vấn bằng Serper và hiện URL kết quả để bấm mở.

            **5. Tải kết quả hoặc xử lý lỗi**

            Dùng **Tải TXT** hoặc **Tải JSON** để lưu kết quả. Nếu OCR không chạy được ở lần đầu, chờ quá trình tải mô hình hoàn tất và thử lại; nếu vẫn lỗi, kiểm tra thông báo trên trang và kết nối Internet.
            """
        )
    st.markdown("## ⚙️ Cấu hình OCR")
    language = st.selectbox(
        "Ngôn ngữ nhận dạng",
        options=["vi", "en"],
        format_func=lambda value: {
            "vi": "Tiếng Việt (không dấu)",
            "en": "English",
        }[value],
    )
    use_orientation = st.toggle("Tự xoay / phân loại hướng tài liệu", value=True)
    use_textline_orientation = st.toggle("Nhận diện hướng dòng chữ", value=True)
    st.caption("Nhận diện hướng giúp xử lý ảnh tài liệu bị xoay; các bước này có thể tăng thời gian chạy.")
    st.markdown("---")
    st.markdown("**Chạy cục bộ** · Tệp được xử lý trên máy này.")

st.markdown(
    """
    <div class="hero">
      <h1>🔎 PaddleOCR Document Search</h1>
    <p>Đọc chữ từ ảnh, tìm ngay trong nội dung và mở tìm kiếm web bằng từ khóa.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if language == "vi":
    st.info(
        "Tiếng Việt dùng model PP-OCRv6 medium để ưu tiên độ chính xác; "
        "kết quả sẽ được chuyển sang không dấu sau khi nhận dạng. Lần đầu có thể tải model."
    )

left, right = st.columns([1.25, 1], gap="large")
with left:
    st.subheader("1 · Tải tài liệu")
    uploaded_files = st.file_uploader(
        "Chọn một hoặc nhiều ảnh",
        type=SUPPORTED_TYPES,
        accept_multiple_files=True,
        help="Hỗ trợ PNG, JPG, WEBP, BMP và TIFF.",
    )
    if uploaded_files:
        total_bytes = sum(file.size for file in uploaded_files)
        st.caption(f"{len(uploaded_files)} tệp · {total_bytes / (1024 * 1024):.1f} MB")
        upload_limit_exceeded = (
            len(uploaded_files) > MAX_BATCH_FILES
            or total_bytes > MAX_TOTAL_UPLOAD_BYTES
        )
        if len(uploaded_files) > MAX_BATCH_FILES:
            st.warning(f"Để app ổn định, mỗi lượt chỉ xử lý tối đa {MAX_BATCH_FILES} tệp.")
        if total_bytes > MAX_TOTAL_UPLOAD_BYTES:
            st.warning("Tổng dung lượng mỗi lượt không được vượt quá 30 MB. Hãy chia nhỏ tệp.")
        image_files = uploaded_files
        if image_files and not upload_limit_exceeded:
            with st.expander(f"Xem trước {len(image_files)} ảnh đã chọn", expanded=True):
                preview_columns = st.columns(min(3, len(image_files)))
                for index, image_file in enumerate(image_files):
                    with preview_columns[index % len(preview_columns)]:
                        st.image(
                            image_file.getvalue(),
                            caption=image_file.name,
                            width="stretch",
                        )
        if st.button(
            "✨ Bắt đầu OCR",
            type="primary",
            width="stretch",
            disabled=upload_limit_exceeded,
        ):
            try:
                ocr_engine = get_ocr_engine(
                    language,
                    use_orientation,
                    use_textline_orientation,
                )
                with st.spinner("Đang nhận dạng tài liệu... lần chạy đầu có thể cần tải mô hình."):
                    new_rows, new_errors = run_uploaded_files(
                        uploaded_files, ocr_engine, language
                    )
                st.session_state["ocr_rows"] = new_rows
                st.session_state["ocr_errors"] = new_errors
                st.session_state["ocr_files"] = [file.name for file in uploaded_files]
                st.session_state["ocr_language"] = language
                recognized_authors = extract_author_names(new_rows, min_confidence=0.60)
                st.session_state["ocr_authors"] = recognized_authors
                revision = int(st.session_state.get("ocr_revision", 0)) + 1
                st.session_state["ocr_revision"] = revision
                picker_key = f"keyword_picker_{revision}"
                query_key = f"web_search_query_{revision}"
                st.session_state["active_keyword_picker_key"] = picker_key
                st.session_state["active_web_query_key"] = query_key
                suggested_keywords = suggest_keywords(new_rows, min_confidence=0.60)
                default_keywords = suggested_keywords[:5]
                st.session_state[picker_key] = default_keywords
                search_query = " ".join(
                    compact_keywords(recognized_authors + default_keywords)
                )
                st.session_state[query_key] = search_query

                serper_results: dict[str, list[dict[str, Any]]] = {}
                serper_errors: dict[str, str] = {}
                serper_queries = build_serper_queries(search_query)
                api_key = configured_serper_key().strip()
                if search_query and api_key:
                    with st.spinner("OCR xong. Đang tìm 4 gợi ý bằng Serper..."):
                        progress = st.progress(0, text="Đang tìm trên các website...")
                        for search_index, (label, query) in enumerate(serper_queries, start=1):
                            try:
                                serper_results[label] = serper_search(api_key, query)
                            except (requests.RequestException, ValueError) as error:
                                serper_errors[label] = str(error)
                            progress.progress(
                                search_index / len(serper_queries),
                                text=f"Đã tìm {search_index}/{len(serper_queries)} gợi ý...",
                            )
                        progress.empty()
                elif search_query:
                    serper_errors["Cấu hình"] = "Chưa cấu hình Serper API key."
                st.session_state["serper_suggestion_results"] = serper_results
                st.session_state["serper_suggestion_errors"] = serper_errors
                st.session_state["serper_suggestion_query"] = search_query
            except Exception as exc:
                st.error(f"Không khởi tạo được PaddleOCR: {exc}")

with right:
    st.subheader("2 · Tìm kiếm trên web")
    st.write("Tên tác giả được đưa riêng vào cụm tìm kiếm; KeyBERT đề xuất tối đa năm từ khóa khác, không tính tên/nhãn nhà xuất bản.")
    st.markdown('<p class="hint">Sau khi OCR xong, Serper tự tìm bốn gợi ý và hiển thị URL kết quả.</p>', unsafe_allow_html=True)

rows = st.session_state.get("ocr_rows", [])
errors = st.session_state.get("ocr_errors", [])
if st.session_state.get("keybert_error"):
    st.warning(
        "KeyBERT chưa tải được mô hình; app đang dùng cách xếp hạng dự phòng. "
        "Kiểm tra kết nối Internet rồi thử lại."
    )
if errors:
    for error in errors:
        st.warning(f"Không xử lý được {error}")

if rows:
    all_text = "\n".join(row["text"] for row in rows)
    st.markdown("---")
    st.subheader("3 · Kết quả OCR")
    metric_cols = st.columns(3)
    metric_cols[0].metric("Tệp đã xử lý", len(st.session_state.get("ocr_files", [])))
    metric_cols[1].metric("Dòng văn bản", len(rows))
    scored = [row["confidence"] for row in rows if row["confidence"] is not None]
    metric_cols[2].metric("Độ tin cậy trung bình", f"{sum(scored) / len(scored):.1%}" if scored else "—")

    within_query = st.text_input("Tìm trong nội dung OCR", placeholder="Nhập từ hoặc cụm từ...")

    min_confidence = st.slider(
        "Ngưỡng tin cậy OCR",
        min_value=0.0,
        max_value=1.0,
        value=0.60,
        step=0.05,
        help="Loại dòng nhận dạng thiếu chắc chắn khỏi kết quả và gợi ý từ khóa.",
    )
    reliable_rows = [
        row
        for row in rows
        if row["confidence"] is None or row["confidence"] >= min_confidence
    ]
    recognized_authors = extract_author_names(
        reliable_rows, min_confidence=min_confidence
    )
    st.session_state["ocr_authors"] = recognized_authors
    keywords = suggest_keywords(reliable_rows, min_confidence=min_confidence)
    if "active_keyword_picker_key" not in st.session_state:
        st.session_state["active_keyword_picker_key"] = "keyword_picker_0"
    if "active_web_query_key" not in st.session_state:
        st.session_state["active_web_query_key"] = "web_search_query_0"
    picker_key = st.session_state["active_keyword_picker_key"]
    query_key = st.session_state["active_web_query_key"]
    if picker_key not in st.session_state:
        st.session_state[picker_key] = keywords[:5]
    else:
        # Remove selections left over from an earlier OCR result or confidence
        # threshold; they are no longer supported by the visible OCR rows.
        st.session_state[picker_key] = [
            item for item in st.session_state[picker_key] if item in keywords
        ]
    if query_key not in st.session_state:
        st.session_state[query_key] = " ".join(
            compact_keywords(recognized_authors + st.session_state[picker_key])
        )
    if within_query.strip():
        visible_rows = [
            row
            for row in reliable_rows
            if row_matches_query(row["text"], within_query)
        ]
        st.caption(
            f"Tìm thấy {len(visible_rows)} dòng khớp trong {len(reliable_rows)} dòng đủ tin cậy."
        )
    else:
        visible_rows = reliable_rows
        st.caption(
            f"Hiển thị {len(visible_rows)} dòng đạt ngưỡng tin cậy "
            f"{min_confidence:.0%} trở lên."
        )

    st.dataframe(
        [
            {
                "Tệp": row["file"],
                "Trang": row["page"],
                "Nội dung": row["text"],
                "Độ tin cậy": f"{row['confidence']:.1%}" if row["confidence"] is not None else "—",
            }
            for row in visible_rows
        ],
        width="stretch",
        hide_index=True,
    )

    with st.expander("Văn bản OCR đầy đủ"):
        st.text_area("Nội dung nhận dạng", value=all_text, height=220, label_visibility="collapsed")

    search_query = st.session_state.get("serper_suggestion_query", "")
    st.text_input(
        "Từ khóa đã gửi Serper",
        value=search_query,
        disabled=True,
        placeholder="Sẽ tự tìm sau khi OCR hoàn tất",
    )
    suggestion_results = st.session_state.get("serper_suggestion_results", {})
    suggestion_errors = st.session_state.get("serper_suggestion_errors", {})
    if suggestion_results or suggestion_errors:
        st.markdown("#### Kết quả tìm kiếm bằng Serper")
        if "Cấu hình" in suggestion_errors:
            st.warning(suggestion_errors["Cấu hình"])
        for index, (label, _query) in enumerate(build_serper_queries(search_query), start=1):
            st.markdown(f"**{index}. {label}**")
            if label in suggestion_errors:
                st.error(f"Không tìm được: {suggestion_errors[label]}")
                continue
            results = suggestion_results.get(label, [])
            if not results:
                st.caption("Không có kết quả phù hợp.")
            for result in results[:3]:
                title = result.get("title") or result.get("link") or "Kết quả"
                link = result.get("link", "")
                if link:
                    if urlsplit(link).scheme in {"http", "https"}:
                        st.markdown(
                            f'<a href="{html.escape(link, quote=True)}" '
                            'target="_self" rel="noopener noreferrer" '
                            f'referrerpolicy="no-referrer">{html.escape(link)}</a>',
                            unsafe_allow_html=True,
                        )
                        st.caption(title)
                if result.get("snippet"):
                    st.caption(result["snippet"])

    json_payload = {
        "language": st.session_state.get("ocr_language", language),
        "files": st.session_state.get("ocr_files", []),
        "results": rows,
    }
    download_col1, download_col2 = st.columns(2)
    with download_col1:
        st.download_button(
            "Tải TXT",
            data=all_text,
            file_name="paddleocr_results.txt",
            mime="text/plain; charset=utf-8",
            width="stretch",
        )
    with download_col2:
        st.download_button(
            "Tải JSON",
            data=json.dumps(json_payload, ensure_ascii=False, indent=2),
            file_name="paddleocr_results.json",
            mime="application/json",
            width="stretch",
        )
elif not uploaded_files:
    st.info("Tải ảnh lên để bắt đầu. Hỗ trợ xử lý nhiều ảnh trong một lần.")
