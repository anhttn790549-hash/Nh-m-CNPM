# Module `erp_local_ai` — Local AI & RAG cho Odoo 19.0

Module quản lý tài liệu nguồn Markdown (`.md`), lập chỉ mục nền bằng `ir.cron` và hỏi đáp **RAG local-only** sử dụng **Ollama Qwen 2.5**, được phát triển cho **EPIC 3 — TV3**.

## 1. Thành phần chính

- **Models** (`models/`):
  - `ai.collection`: Quản lý bộ sưu tập tài liệu, mã duy nhất (`models.Constraint`), phiên bản, dự án liên quan (`project.project`) và `allowed_group_ids`.
  - `ai.document`: Lưu file `.md` (`file_data`, `file_name`), `raw_content`, mã băm SHA-256 (`content_hash`), phiên bản và trạng thái (`draft`, `queued`, `indexed`, `error`). Tự động đưa về `draft` khi nội dung/phiên bản thay đổi.
  - `ai.chunk`: Lưu từng đoạn trích sau khi tách theo tiêu đề `#`, `##`, `###` kèm `citation_key` định dạng `[tên_tài_liệu:vX#CY]`.
  - `ai.job`: Hàng đợi xử lý nền (`index_doc`) với trạng thái `pending`, `running`, `done`, `failed`, xử lý theo lô qua `ir.cron` mỗi 1 phút và cô lập lỗi bằng `env.cr.savepoint()`.
  - `ai.chat`: Luồng hỏi đáp RAG 4 bước: truy xuất `ai.chunk` (tôn trọng Record Rule) → `rerank_chunks` → `generate_answer_qwen25` → `verify_claims`.
- **Phân quyền** (`security/`):
  - Áp dụng mô hình 3 tầng Odoo 19.0: `ir.module.category` → `res.groups.privilege` → `res.groups` (`privilege_id`, `user_ids`).
  - Hai nhóm quyền: `group_ai_user` (chỉ đọc & hỏi đáp cá nhân) và `group_ai_manager` (quản lý nguồn & job, kế thừa `group_ai_user`).
  - Record Rule dùng `user.all_group_ids.ids` đồng bộ trên `ai.collection`, `ai.document` và `ai.chunk` nhằm ngăn rò rỉ dữ liệu trong quá trình truy xuất RAG.
- **Services** (`services/`):
  - `rag_pipeline.py`: `chunk_markdown()`, `retrieve_chunks()` (TF-IDF + hỗ trợ khớp tiếng Việt không dấu), `generate_answer_qwen25()` gọi Ollama local qua `urllib.request` có whitelist host (`127.0.0.1`, `localhost`, `::1`, `host.docker.internal`).
  - `tv4_adapters.py`: Interface tích hợp `AI-AI-01` (`rerank_chunks`) và `AI-AI-02` (`verify_claims`).
- **Views & Cron**: `views/ai_views.xml` (chuẩn `<list>`, `invisible="..."`, `<search>` không dùng `expand`/`string` trên `<group>`) và `data/ir_cron_data.xml`.

## 2. Phụ thuộc & Cài đặt

- **Odoo version**: `19.0`
- **Depends**: `['base', 'project']`
- **License**: `LGPL-3`
- Sao chép thư mục `erp_local_ai/` vào `addons_path` và cài đặt bằng CLI hoặc giao diện Apps:
  ```bash
  odoo -d odoo_tv3 -i erp_local_ai --stop-after-init
  ```

## 3. Cấu hình Ollama local

Giá trị mặc định:
- Endpoint: `http://host.docker.internal:11434/api/generate` (phù hợp khi Odoo chạy trong Docker và Ollama chạy trên máy host).
- Model: `qwen2.5:3b`

Có thể ghi đè qua **Settings → Technical → Parameters → System Parameters**:
- `erp_local_ai.ollama_url`: chỉ chấp nhận các host trong allowlist local (`127.0.0.1`, `localhost`, `::1`, `host.docker.internal`); các URL cloud bên ngoài bị từ chối bằng `ValueError`.
- `erp_local_ai.ollama_model`: tên mô hình đã tải trên Ollama local.

Khi chưa kết nối được Ollama, `generate_answer_qwen25()` trả về chế độ fallback hiển thị các đoạn bằng chứng truy xuất được kèm mã trích dẫn.

## 4. Tích hợp mô hình TV4 (`services/tv4_adapters.py`)

Hai hàm interface đã được chuẩn hóa đầu vào/đầu ra để TV4 thay thế phần thân bằng mô hình thực tế:

1. **`rerank_chunks(question, candidate_chunks, top_k=5)` — Model `AI-AI-01` (Reranker)**
   - Nhận danh sách chunk đã qua Record Rule của Odoo (`chunk_id`, `citation_key`, `document_name`, `file_name`, `document_version`, `heading`, `content`, `retrieval_score`).
   - Trả về tối đa `top_k` phần tử (giữ nguyên metadata, không thêm chunk ngoài phạm vi được phép), bổ sung `rerank_score` (sắp xếp giảm dần) và `adapter`.
2. **`verify_claims(question, answer, evidence_chunks, used_fallback=False)` — Model `AI-AI-02` (Claim Verifier)**
   - Trả về dict gồm `status` (`pending_verifier` | `supported` | `partial` | `unsupported` | `abstained`), `score`, `claims`, `note`, `adapter`.

## 5. Kiểm thử

```powershell
docker compose exec -T odoo odoo `
  --db_host=db --db_user=odoo --db_password=odoo --http-port=8070 `
  -d odoo_tv3 -u erp_local_ai `
  --test-enable --test-tags /erp_local_ai --stop-after-init
```
