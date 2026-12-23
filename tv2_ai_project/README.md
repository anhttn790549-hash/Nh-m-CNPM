# TV2 - AI Project

## Du lieu rui ro (CSV, moi dong = 1 task/moc tai 1 ngay cham)
object_id, project_id, start_date, cutoff_date, baseline_due, actual_finish (trong neu chua xong),
baseline_changed (0/1), progress (0..1), days_since_update, open_dependencies,
overdue_dependencies, blocker_count, planned_hours, spent_hours, spent_amount
Moi gia tri feature phai la gia tri TAI cutoff_date.

## Dinh nghia tre (DE XUAT, can Leader duyet o G0)
Han baseline nam trong 14 ngay sau cutoff; tre = chua xong khi het han baseline.

## Du lieu WBS
brief: {"spans":[{"id":"S1","text":"...","is_deliverable":true}]}
wbs: {"abstain":false,"missing_info":[],"nodes":[{"id":"T1","parent_id":null,"type":"task",
"name":"...","effort_hours":8,"depends_on":[],"source_spans":["S1"]}]}

## Con thieu so voi de
Du lieu that; constrained decoding; suy luan va baseline cho WBS; duration, confidence, snapshot/version
trong output; horizon/censor cho doi baseline; xu ly nghi hop le; dependency ngoai du an; API cho Odoo;
30 ca tich hop va 20 loi phan tich moi model; model registry/checksum.

## Dot 2
wbs_infer.py (baseline + suy luan), wbs_eval.py, server.py, test_cases.csv (30 khung/model, chua dien ket qua).
Ablation WBS: --no-constraint; train_wbs.py --no-sources.
server.py chua co idempotency, job/retry va kiem tra quyen: lam phia Odoo.
Neu Odoo chay trong Docker, 127.0.0.1 khong tro den may host: thong nhat --host voi TV3.
