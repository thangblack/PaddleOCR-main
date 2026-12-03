from __future__ import annotations

import json
import math
import re
import sys
import tempfile
import unicodedata
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

import streamlit as st


REPO_ROOT = Path(__file__).resolve().parents[2]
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
    use_unwarping: bool,
    use_textline_orientation: bool,
) -> Any:
    # Import the heavy OCR stack only when someone actually starts an OCR job.
    from paddleocr import PaddleOCR

    # Community Cloud has a tight RAM budget; small/mobile models avoid loading
    # the larger default PP-OCRv6 medium models into the app process.
    if language == "korean":
        detection_model = "PP-OCRv5_mobile_det"
        recognition_model = "korean_PP-OCRv5_mobile_rec"
    else:
        detection_model = "PP-OCRv6_small_det"
        recognition_model = "PP-OCRv6_small_rec"

    return PaddleOCR(
        text_detection_model_name=detection_model,
        text_recognition_model_name=recognition_model,
        use_doc_orientation_classify=use_orientation,
        use_doc_unwarping=use_unwarping,
        use_textline_orientation=use_textline_orientation,
        enable_mkldnn=False,
        cpu_threads=1,
    )


def result_value(result: Any, key: str, default: Any = None) -> Any:
    try:
        return result.get(key, default)
    except (AttributeError, TypeError):
        return default


def collect_result_rows(filename: str, results: Any) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for result in results:
        texts = result_value(result, "rec_texts", []) or []
        scores = result_value(result, "rec_scores", []) or []
        page_index = result_value(result, "page_index")
        page_label = str(int(page_index) + 1) if isinstance(page_index, (int, float)) else ""

        for index, text in enumerate(texts):
            text = str(text).strip()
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


def extract_author_names(
    rows: list[dict[str, Any]], min_confidence: float = 0.60
) -> list[str]:
    """Extract author names only when OCR contains an explicit author label."""
    found: dict[str, tuple[str, float]] = {}

    for index, row in enumerate(rows):
        confidence = row.get("confidence")
        if confidence is not None and confidence < min_confidence:
            continue
        match = AUTHOR_LABEL_PATTERN.search(str(row["text"]))
        if not match:
            continue

        name = match.group(1).strip(" \t:：-–—|.,;()[]{}")
        if not name and index + 1 < len(rows):
            next_row = rows[index + 1]
            same_page = (
                next_row.get("file") == row.get("file")
                and next_row.get("page") == row.get("page")
            )
            next_confidence = next_row.get("confidence")
            if same_page and (next_confidence is None or next_confidence >= min_confidence):
                name = str(next_row["text"]).strip(" \t:：-–—|.,;()[]{}")

        name_tokens = re.findall(r"[\wÀ-ỹ]+", name, flags=re.UNICODE)
        if not 2 <= len(name_tokens) <= 5:
            continue
        if any(token.casefold() in {"nhà", "xuất", "bản", "dịch", "publisher"} for token in name_tokens):
            continue

        normalized = normalize_search_text(name)
        if normalized:
            old_name, old_score = found.get(normalized, (name, 0.0))
            found[normalized] = (old_name, old_score + (confidence or 0.75))

    return [name for name, _ in sorted(found.values(), key=lambda item: -item[1])]


def suggest_keywords(
    rows: list[dict[str, Any]], limit: int = 20, min_confidence: float = 0.60
) -> list[str]:
    weighted_frequency: Counter[str] = Counter()
    document_frequency: Counter[str] = Counter()
    phrase_lengths: dict[str, int] = {}
    document_candidates: dict[str, set[str]] = {}

    for row in rows:
        confidence = row.get("confidence")
        if confidence is not None and confidence < min_confidence:
            continue
        weight = confidence if confidence is not None else 0.75
        document_id = f"{row.get('file', '')}:{row.get('page', '')}"
        candidates = document_candidates.setdefault(document_id, set())
        if AUTHOR_LABEL_PATTERN.search(str(row["text"])):
            continue
        tokens = [
            token.casefold()
            for token in re.findall(r"[\wÀ-ỹ]+", row["text"], flags=re.UNICODE)
        ]

        # Form short key phrases only within each OCR line; never join the end
        # of one line to the beginning of another.
        for size in (1, 2, 3, 4):
            for start in range(max(0, len(tokens) - size + 1)):
                phrase_tokens = tokens[start : start + size]
                if any(
                    token in STOPWORDS or token.isdigit() or len(token) < 2
                    for token in phrase_tokens
                ):
                    continue
                phrase = " ".join(phrase_tokens)
                if normalize_search_text(phrase) in GENERIC_BOOK_PHRASES:
                    continue
                candidates.add(phrase)
                phrase_lengths[phrase] = size
                weighted_frequency[phrase] += weight * (1 + 0.25 * (size - 1))

    for candidates in document_candidates.values():
        document_frequency.update(candidates)

    document_count = max(1, len(document_candidates))
    ranked: list[tuple[str, float]] = []
    for phrase, frequency in weighted_frequency.items():
        page_count = document_frequency[phrase]
        idf = math.log1p(document_count / page_count)
        repeat_boost = 1 + math.log1p(page_count) * 0.35
        phrase_boost = 1 + 0.20 * (phrase_lengths[phrase] - 1)
        ranked.append((phrase, frequency * idf * repeat_boost * phrase_boost))

    ranked.sort(key=lambda item: (-item[1], item[0]))
    author_names = extract_author_names(rows, min_confidence=min_confidence)
    author_tokens = {
        token
        for author in author_names
        for token in normalize_search_text(author).split()
    }
    book_phrases = [
        term
        for term, _ in ranked
        if not set(normalize_search_text(term).split()).intersection(author_tokens)
    ]
    return compact_keywords(author_names + book_phrases)[:limit]


def row_matches_query(text: str, query: str, allow_fuzzy: bool = False) -> bool:
    normalized_text = normalize_search_text(text)
    normalized_query = normalize_search_text(query)
    if not normalized_query:
        return True
    if normalized_query in normalized_text:
        return True
    if not allow_fuzzy:
        return False

    text_tokens = normalized_text.split()
    query_tokens = normalized_query.split()
    if len(query_tokens) == 1:
        candidates = text_tokens
    else:
        candidates = [
            " ".join(text_tokens[start : start + size])
            for size in {max(1, len(query_tokens) - 1), len(query_tokens), len(query_tokens) + 1}
            for start in range(max(0, len(text_tokens) - size + 1))
        ]
    return any(
        SequenceMatcher(None, normalized_query, candidate).ratio() >= 0.82
        for candidate in candidates
    )


def update_web_query() -> None:
    picker_key = st.session_state.get("active_keyword_picker_key", "keyword_picker_0")
    query_key = st.session_state.get("active_web_query_key", "web_search_query_0")
    st.session_state["web_search_query"] = " ".join(
        compact_keywords(st.session_state.get(picker_key, []))
    )
    st.session_state[query_key] = st.session_state["web_search_query"]


def compact_keywords(keywords: list[str]) -> list[str]:
    compacted: list[str] = []
    used_tokens: set[str] = set()
    for keyword in keywords:
        tokens = set(normalize_search_text(keyword).split())
        if tokens and not tokens.intersection(used_tokens):
            compacted.append(keyword)
            used_tokens.update(tokens)
    return compacted


def search_url(engine: str, query: str) -> str:
    encoded = quote_plus(query)
    bases = {
        "Google": f"https://www.google.com/search?q={encoded}",
        "Bing": f"https://www.bing.com/search?q={encoded}",
        "DuckDuckGo": f"https://duckduckgo.com/?q={encoded}",
    }
    return bases[engine]


def run_uploaded_files(files: list[Any], engine: PaddleOCR) -> tuple[list[dict[str, Any]], list[str]]:
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix="paddleocr_app_") as temp_dir:
        for index, uploaded in enumerate(files):
            suffix = Path(uploaded.name).suffix.lower()
            input_path = Path(temp_dir) / f"document_{index}{suffix}"
            input_path.write_bytes(uploaded.getvalue())
            try:
                results = engine.predict(str(input_path))
                rows.extend(collect_result_rows(uploaded.name, results))
            except Exception as exc:  # Keep a bad file from blocking the rest of the batch.
                errors.append(f"{uploaded.name}: {exc}")
    return rows, errors


with st.sidebar:
    st.markdown("## ⚙️ Cấu hình OCR")
    language = st.selectbox(
        "Ngôn ngữ nhận dạng",
        options=["vi", "en", "ch", "japan", "korean"],
        format_func=lambda value: {
            "vi": "Tiếng Việt",
            "en": "English",
            "ch": "中文",
            "japan": "日本語",
            "korean": "한국어",
        }[value],
    )
    use_orientation = st.toggle("Tự xoay / phân loại hướng tài liệu", value=False)
    use_unwarping = st.toggle("Hiệu chỉnh cong / méo tài liệu", value=False)
    use_textline_orientation = st.toggle("Nhận diện hướng dòng chữ", value=False)
    st.caption("Các bước tiền xử lý có thể tăng thời gian chạy và tải mô hình bổ sung.")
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
                    use_unwarping,
                    use_textline_orientation,
                )
                with st.spinner("Đang nhận dạng tài liệu... lần chạy đầu có thể cần tải mô hình."):
                    new_rows, new_errors = run_uploaded_files(uploaded_files, ocr_engine)
                st.session_state["ocr_rows"] = new_rows
                st.session_state["ocr_errors"] = new_errors
                st.session_state["ocr_files"] = [file.name for file in uploaded_files]
                st.session_state["ocr_language"] = language
                revision = int(st.session_state.get("ocr_revision", 0)) + 1
                st.session_state["ocr_revision"] = revision
                picker_key = f"keyword_picker_{revision}"
                query_key = f"web_search_query_{revision}"
                st.session_state["active_keyword_picker_key"] = picker_key
                st.session_state["active_web_query_key"] = query_key
                suggested_keywords = suggest_keywords(new_rows, min_confidence=0.60)
                st.session_state[picker_key] = suggested_keywords[:3]
                st.session_state[query_key] = " ".join(
                    compact_keywords(suggested_keywords[:3])
                )
            except Exception as exc:
                st.error(f"Không khởi tạo được PaddleOCR: {exc}")

with right:
    st.subheader("2 · Tìm kiếm trên web")
    st.write("Sau khi OCR, ứng dụng ưu tiên tên tác giả có nhãn rõ ràng rồi xếp hạng cụm từ theo độ tin cậy và mức lặp lại giữa các ảnh.")
    st.markdown('<p class="hint">Ba gợi ý đầu được tự chọn; bạn có thể thêm hoặc bỏ từ khóa trước khi mở Google, Bing hoặc DuckDuckGo.</p>', unsafe_allow_html=True)

rows = st.session_state.get("ocr_rows", [])
errors = st.session_state.get("ocr_errors", [])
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

    search_col, engine_col = st.columns([2, 1])
    with search_col:
        within_query = st.text_input("Tìm trong nội dung OCR", placeholder="Nhập từ hoặc cụm từ...")
    with engine_col:
        search_engine = st.selectbox("Công cụ tìm web", ["Google", "Bing", "DuckDuckGo"])

    accuracy_col, fuzzy_col = st.columns([1, 1])
    with accuracy_col:
        min_confidence = st.slider(
            "Ngưỡng tin cậy OCR",
            min_value=0.0,
            max_value=1.0,
            value=0.60,
            step=0.05,
            help="Loại dòng nhận dạng thiếu chắc chắn khỏi kết quả và gợi ý từ khóa.",
        )
    with fuzzy_col:
        allow_fuzzy = st.checkbox(
            "Cho phép sai khác nhỏ do OCR",
            value=False,
            help="Bật để tìm cả trường hợp OCR nhầm một vài ký tự. Có thể làm xuất hiện thêm kết quả gần đúng.",
        )

    reliable_rows = [
        row
        for row in rows
        if row["confidence"] is None or row["confidence"] >= min_confidence
    ]
    keywords = suggest_keywords(reliable_rows, min_confidence=min_confidence)
    if "active_keyword_picker_key" not in st.session_state:
        st.session_state["active_keyword_picker_key"] = "keyword_picker_0"
    if "active_web_query_key" not in st.session_state:
        st.session_state["active_web_query_key"] = "web_search_query_0"
    picker_key = st.session_state["active_keyword_picker_key"]
    query_key = st.session_state["active_web_query_key"]
    if picker_key not in st.session_state:
        st.session_state[picker_key] = keywords[:3]
    if query_key not in st.session_state:
        st.session_state[query_key] = " ".join(
            compact_keywords(keywords[:3])
        )
    if within_query.strip():
        visible_rows = [
            row
            for row in reliable_rows
            if row_matches_query(row["text"], within_query, allow_fuzzy)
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

    keyword_col, button_col = st.columns([2, 1])
    with keyword_col:
        st.multiselect(
            "Từ khóa quan trọng (tự chọn 3 gợi ý đầu, có thể sửa/chọn thêm)",
            options=keywords,
            accept_new_options=True,
            key=picker_key,
            on_change=update_web_query,
        )
        web_query = st.text_input(
            "Cụm từ gửi tới công cụ tìm kiếm",
            key=query_key,
            placeholder="Ví dụ: tên sản phẩm hoặc cụm từ chính xác",
        )
    with button_col:
        st.write("")
        st.write("")
        exact_phrase = st.checkbox(
            "Tìm đúng cụm từ",
            value=False,
            help="Thêm dấu ngoặc kép để ưu tiên kết quả chứa nguyên cụm từ này.",
        )
        if web_query.strip():
            web_query = web_query.strip()
            if exact_phrase:
                web_query = f'"{web_query}"'
            st.link_button(
                "Tìm trên web ↗",
                search_url(search_engine, web_query),
                width="stretch",
            )
        else:
            st.button("Tìm trên web ↗", disabled=True, width="stretch")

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
