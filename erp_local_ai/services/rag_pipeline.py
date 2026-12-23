# -*- coding: utf-8 -*-
"""Local-only Markdown RAG pipeline for Odoo 19 (Ollama Qwen 2.5).

Tuyệt đối không gọi API cloud bên ngoài. Mọi request HTTP đều phải qua
`_validate_local_endpoint()` để đảm bảo chỉ kết nối tới loopback local.
"""

from collections import Counter
import json
import logging
import math
import re
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

_logger = logging.getLogger(__name__)

DEFAULT_OLLAMA_URL = "http://host.docker.internal:11434/api/generate"
DEFAULT_OLLAMA_MODEL = "qwen2.5:3b"
DEFAULT_TIMEOUT_SECONDS = 30
DEFAULT_MAX_CHUNK_CHARS = 1800
ALLOWED_LOCAL_HOSTS = frozenset({
    "127.0.0.1",
    "localhost",
    "::1",
    "host.docker.internal",
})

_HEADING_RE = re.compile(r"^(#{1,3})\s+(.+?)\s*$")
_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
_TOKEN_RE = re.compile(r"\w+", flags=re.UNICODE)
_STOPWORDS = frozenset({
    # Vietnamese
    "la", "là", "cua", "của", "va", "và", "cac", "các", "co", "có",
    "duoc", "được", "cho", "trong", "mot", "một", "nhung", "những",
    "nay", "này", "khi", "voi", "với", "tai", "tại", "ve", "về",
    "nao", "nào", "nhu", "như", "the", "thế", "gi", "gì", "sao",
    "de", "để", "tu", "từ", "den", "đến", "hay", "hoac", "hoặc",
    # English
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "how", "in", "is", "it", "of", "on", "or", "that", "the", "this",
    "to", "was", "were", "what", "when", "where", "which", "who", "with",
})


def _fold_accents(text):
    """Chuẩn hóa chuỗi tiếng Việt/Latin về chữ thường không dấu."""
    normalized = unicodedata.normalize("NFKD", (text or "").lower())
    without_marks = "".join(
        ch for ch in normalized if unicodedata.category(ch) != "Mn"
    )
    return without_marks.replace("đ", "d")


def _tokenize(text, fold=False):
    """Tách từ khóa phục vụ xếp hạng cơ bản, ưu tiên bỏ stopwords."""
    source = _fold_accents(text) if fold else (text or "").lower()
    raw_tokens = _TOKEN_RE.findall(source)
    filtered = [tok for tok in raw_tokens if tok not in _STOPWORDS and len(tok) > 1]
    return filtered or raw_tokens


def _split_oversized_text(text, max_chars):
    """Chia nhỏ đoạn văn quá dài theo ranh giới đoạn/dòng để giữ ngữ cảnh."""
    if len(text) <= max_chars:
        return [text]

    parts = []
    current_lines = []
    current_len = 0

    for paragraph in re.split(r"\n{2,}", text):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if len(paragraph) > max_chars:
            if current_lines:
                parts.append("\n\n".join(current_lines))
                current_lines = []
                current_len = 0
            for start in range(0, len(paragraph), max_chars):
                piece = paragraph[start:start + max_chars].strip()
                if piece:
                    parts.append(piece)
            continue

        added_len = len(paragraph) + (2 if current_lines else 0)
        if current_lines and current_len + added_len > max_chars:
            parts.append("\n\n".join(current_lines))
            current_lines = [paragraph]
            current_len = len(paragraph)
        else:
            current_lines.append(paragraph)
            current_len += added_len

    if current_lines:
        parts.append("\n\n".join(current_lines))
    return parts


def chunk_markdown(markdown_text, max_chunk_chars=DEFAULT_MAX_CHUNK_CHARS):
    """Cắt tài liệu Markdown (.md) thành các chunk theo tiêu đề `#`, `##`, `###`.

    - Bỏ qua dòng bắt đầu bằng `#` bên trong fenced code block (``` hoặc ~~~).
    - Giữ đường dẫn tiêu đề cha > con trong trường `heading` để tăng ngữ cảnh RAG.
    - Nếu section vượt quá `max_chunk_chars`, tự chia nhỏ theo ranh giới đoạn văn.

    Args:
        markdown_text (str): Nội dung file Markdown.
        max_chunk_chars (int): Số ký tự tối đa cho mỗi chunk.

    Returns:
        list[dict]: Danh sách `[{"heading": str, "content": str}, ...]`.
    """
    if not markdown_text or not markdown_text.strip():
        return []

    max_chars = max(200, int(max_chunk_chars or DEFAULT_MAX_CHUNK_CHARS))
    normalized = markdown_text.replace("\r\n", "\n").replace("\r", "\n")

    chunks = []
    heading_stack = {}
    current_heading = "Tổng quan"
    current_lines = []
    in_fence = False
    fence_char = ""

    def flush_section():
        body = "\n".join(current_lines).strip()
        if not body:
            return
        for piece in _split_oversized_text(body, max_chars):
            if piece.strip():
                chunks.append({
                    "heading": current_heading[:255],
                    "content": piece.strip(),
                })

    for line in normalized.split("\n"):
        fence_match = _FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
            elif marker[0] == fence_char:
                in_fence = False
                fence_char = ""
            current_lines.append(line)
            continue

        if not in_fence:
            heading_match = _HEADING_RE.match(line)
            if heading_match:
                flush_section()
                current_lines = []
                level = len(heading_match.group(1))
                title = re.sub(r"\s+#+\s*$", "", heading_match.group(2)).strip()
                heading_stack = {
                    lvl: val for lvl, val in heading_stack.items() if lvl < level
                }
                heading_stack[level] = title
                current_heading = " > ".join(
                    heading_stack[lvl] for lvl in sorted(heading_stack)
                )
                continue

        current_lines.append(line)

    flush_section()
    return chunks


def _extract_chunk_payload(chunk):
    """Chuẩn hóa record `ai.chunk` hoặc dict thành payload thống nhất."""
    if isinstance(chunk, dict):
        return {
            "chunk_id": chunk.get("chunk_id") or chunk.get("id"),
            "citation_key": chunk.get("citation_key") or "",
            "document_name": chunk.get("document_name") or "",
            "file_name": chunk.get("file_name") or "",
            "document_version": chunk.get("document_version") or "",
            "heading": chunk.get("heading") or "Tổng quan",
            "content": chunk.get("content") or "",
        }

    doc = chunk.document_id
    return {
        "chunk_id": chunk.id,
        "citation_key": chunk.citation_key or "",
        "document_name": doc.name or "",
        "file_name": doc.file_name or "",
        "document_version": doc.version or "",
        "heading": chunk.heading or "Tổng quan",
        "content": chunk.content or "",
    }


def retrieve_chunks(chunks, query, top_k=5):
    """Truy xuất & xếp hạng từ khóa cơ bản trên danh sách `ai.chunk` được phép đọc.

    Hỗ trợ đồng thời tiếng Việt có dấu và khớp mềm không dấu để hạn chế bỏ sót
    bằng chứng khi người dùng gõ truy vấn không dấu.

    Args:
        chunks: Recordset `ai.chunk` hoặc iterable các dict chunk.
        query (str): Câu hỏi người dùng.
        top_k (int): Số chunk tối đa cần trả về.

    Returns:
        list[dict]: Các chunk có `retrieval_score > 0`, sắp xếp giảm dần theo điểm.
    """
    query_text = (query or "").strip()
    if not query_text or not chunks:
        return []

    limit = max(1, int(top_k or 5))
    query_tokens = set(_tokenize(query_text, fold=False))
    query_folded = set(_tokenize(query_text, fold=True))
    query_lower = query_text.lower()
    query_folded_phrase = _fold_accents(query_text)

    items = [_extract_chunk_payload(chunk) for chunk in chunks]
    doc_count = len(items)
    if not doc_count:
        return []

    prepared = []
    df_exact = Counter()
    df_folded = Counter()

    for payload in items:
        heading_tokens = _tokenize(payload["heading"], fold=False)
        content_tokens = _tokenize(payload["content"], fold=False)
        heading_folded = _tokenize(payload["heading"], fold=True)
        content_folded = _tokenize(payload["content"], fold=True)

        exact_set = set(heading_tokens) | set(content_tokens)
        folded_set = set(heading_folded) | set(content_folded)
        for tok in exact_set:
            df_exact[tok] += 1
        for tok in folded_set:
            df_folded[tok] += 1

        prepared.append({
            "payload": payload,
            "heading_counts": Counter(heading_tokens),
            "content_counts": Counter(content_tokens),
            "heading_folded_counts": Counter(heading_folded),
            "content_folded_counts": Counter(content_folded),
        })

    scored = []
    for entry in prepared:
        payload = entry["payload"]
        score = 0.0

        # Exact-token TF-IDF + heading boost
        for tok in query_tokens:
            tf_content = entry["content_counts"].get(tok, 0)
            tf_heading = entry["heading_counts"].get(tok, 0)
            if tf_content or tf_heading:
                idf = math.log(1.0 + (doc_count / (1.0 + df_exact.get(tok, 0))))
                score += (math.log1p(tf_content) + 2.0 * math.log1p(tf_heading)) * idf

        # Accent-insensitive bonus (helps Vietnamese queries without diacritics)
        exact_folded_covered = {_fold_accents(t) for t in query_tokens if (
            entry["content_counts"].get(t, 0) or entry["heading_counts"].get(t, 0)
        )}
        for tok in query_folded - exact_folded_covered:
            tf_content = entry["content_folded_counts"].get(tok, 0)
            tf_heading = entry["heading_folded_counts"].get(tok, 0)
            if tf_content or tf_heading:
                idf = math.log(1.0 + (doc_count / (1.0 + df_folded.get(tok, 0))))
                score += 0.45 * (math.log1p(tf_content) + 1.8 * math.log1p(tf_heading)) * idf

        # Phrase match bonus
        heading_lower = payload["heading"].lower()
        content_lower = payload["content"].lower()
        if len(query_lower) >= 3:
            if query_lower in heading_lower:
                score += 2.0
            elif query_lower in content_lower:
                score += 1.2
            elif query_folded_phrase in _fold_accents(payload["heading"]):
                score += 1.0
            elif query_folded_phrase in _fold_accents(payload["content"]):
                score += 0.6

        if score > 0.0:
            result = dict(payload)
            result["retrieval_score"] = round(score, 4)
            scored.append(result)

    scored.sort(
        key=lambda item: (-item["retrieval_score"], item.get("chunk_id") or 0)
    )
    return scored[:limit]


def _validate_local_endpoint(endpoint_url):
    """Chặn tuyệt đối mọi endpoint không phải loopback local (LOCAL-01..03)."""
    parsed = urllib.parse.urlparse((endpoint_url or "").strip())
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https") or host not in ALLOWED_LOCAL_HOSTS:
        raise ValueError(
            "Vi phạm quy định local-only: chỉ được phép kết nối Ollama local "
            "(127.0.0.1, localhost, ::1 hoặc host.docker.internal). Giá trị hiện tại: %r" % (endpoint_url,)
        )
    return parsed.geturl()


def _build_rag_prompt(question, evidence_chunks):
    """Xây dựng prompt ràng buộc Qwen 2.5 chỉ trả lời từ bằng chứng cung cấp."""
    evidence_blocks = []
    for chunk in evidence_chunks:
        citation = chunk.get("citation_key") or "[unknown]"
        heading = chunk.get("heading") or "Tổng quan"
        content = (chunk.get("content") or "").strip()
        evidence_blocks.append(
            f"Nguồn {citation} | Mục: {heading}\n{content}"
        )
    context_text = "\n\n---\n\n".join(evidence_blocks)
    return (
        "Bạn là trợ lý ERP nội bộ chạy hoàn toàn offline.\n"
        "Quy tắc bắt buộc:\n"
        "1. Chỉ trả lời dựa trên các đoạn bằng chứng bên dưới, không suy diễn ngoài nguồn.\n"
        "2. Mọi nhận định quan trọng phải gắn đúng mã trích dẫn dạng [tên_tài_liệu:vX#CY].\n"
        "3. Nếu bằng chứng không đủ để trả lời, hãy nói rõ 'Không đủ bằng chứng trong tài liệu được phép truy cập'.\n"
        "4. Trả lời ngắn gọn, rõ ràng bằng tiếng Việt.\n\n"
        f"BẰNG CHỨNG:\n{context_text}\n\n"
        f"CÂU HỎI: {question}\n\n"
        "TRẢ LỜI:"
    )


def _format_evidence_fallback(evidence_chunks, reason):
    """Tạo câu trả lời fallback hiển thị bằng chứng khi dịch vụ Ollama local chưa khả dụng."""
    lines = [
        "[Chế độ fallback - dịch vụ Ollama local chưa khả dụng]",
        f"Lý do: {reason}",
        "Các đoạn bằng chứng liên quan đã truy xuất:",
    ]
    for idx, chunk in enumerate(evidence_chunks, start=1):
        citation = chunk.get("citation_key") or "[unknown]"
        heading = chunk.get("heading") or "Tổng quan"
        excerpt = re.sub(r"\s+", " ", (chunk.get("content") or "").strip())
        if len(excerpt) > 350:
            excerpt = excerpt[:347] + "..."
        lines.append(f"{idx}. {citation} ({heading}): {excerpt}")
    return "\n".join(lines)


def generate_answer_qwen25(
    question,
    evidence_chunks,
    ollama_url=DEFAULT_OLLAMA_URL,
    model_name=DEFAULT_OLLAMA_MODEL,
    timeout=DEFAULT_TIMEOUT_SECONDS,
):
    """Gọi Ollama Qwen 2.5 local qua `urllib.request`, có fallback bằng chứng.

    Args:
        question (str): Câu hỏi người dùng.
        evidence_chunks (list[dict]): Danh sách chunk bằng chứng đã rerank.
        ollama_url (str): Endpoint Ollama local (mặc định `http://host.docker.internal:11434/api/generate`).
        model_name (str): Tên model local (mặc định `qwen2.5:3b`).
        timeout (int): Thời gian chờ tối đa tính bằng giây.

    Returns:
        dict: `{answer, model, used_fallback, endpoint, error}`.
    """
    # Always enforce local-only policy before returning or calling network.
    safe_url = _validate_local_endpoint(ollama_url)
    model = (model_name or DEFAULT_OLLAMA_MODEL).strip()

    if not evidence_chunks:
        return {
            "answer": (
                "Không tìm thấy bằng chứng phù hợp trong các tài liệu "
                "người dùng được phép truy cập để trả lời câu hỏi này."
            ),
            "model": model,
            "used_fallback": False,
            "endpoint": safe_url,
            "error": None,
        }

    prompt = _build_rag_prompt(question, evidence_chunks)
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.1},
    }).encode("utf-8")

    request = urllib.request.Request(
        safe_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw_body = response.read().decode("utf-8")
        data = json.loads(raw_body)
        answer_text = (data.get("response") or "").strip()
        if not answer_text:
            reason = f"Ollama ({model}) trả về nội dung rỗng."
            return {
                "answer": _format_evidence_fallback(evidence_chunks, reason),
                "model": model,
                "used_fallback": True,
                "endpoint": safe_url,
                "error": reason,
            }
        return {
            "answer": answer_text,
            "model": model,
            "used_fallback": False,
            "endpoint": safe_url,
            "error": None,
        }
    except (
        urllib.error.HTTPError,
        urllib.error.URLError,
        TimeoutError,
        OSError,
        json.JSONDecodeError,
    ) as exc:
        reason = f"Không thể gọi Ollama tại {safe_url} (model={model}): {exc}"
        _logger.warning("%s", reason)
        return {
            "answer": _format_evidence_fallback(evidence_chunks, reason),
            "model": model,
            "used_fallback": True,
            "endpoint": safe_url,
            "error": str(exc),
        }
