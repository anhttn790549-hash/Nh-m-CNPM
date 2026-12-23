# -*- coding: utf-8 -*-
{
    "name": "ERP Local AI & RAG",
    "version": "19.0.1.0.0",
    "category": "Productivity/AI",
    "summary": "Local-only Markdown RAG powered by Ollama Qwen 2.5 with TV4 integration interfaces",
    "description": """
ERP Local AI & RAG (EPIC 3 - TV3)
=================================
- Quản lý bộ sưu tập và tài liệu nguồn Markdown (.md) trực tiếp trên Odoo 19 / PostgreSQL.
- Hàng đợi xử lý nền (ai.job + ir.cron) tách chunk theo tiêu đề #, ##, ### và sinh mã trích dẫn [tên_tài_liệu:vX#CY].
- Phân quyền đọc bộ sưu tập, tài liệu và đoạn trích bằng Record Rules theo allowed_group_ids.
- Vận hành cục bộ (local-only) qua Ollama (mặc định http://host.docker.internal:11434/api/generate, model qwen2.5:3b), chặn toàn bộ endpoint bên ngoài.
- Cung cấp interface tích hợp mô hình Reranker (AI-AI-01) và Claim Verifier (AI-AI-02) do TV4 phụ trách.
    """,
    "author": "Nhom CNPM - TV3 (EPIC 3)",
    "license": "LGPL-3",
    "depends": ["base", "project"],
    "data": [
        "security/ai_security.xml",
        "security/ir.model.access.csv",
        "data/ir_cron_data.xml",
        "views/ai_views.xml",
    ],
    "installable": True,
    "application": True,
}
