# Báo cáo cá nhân · Day26 Release gate — Trần Đăng Khoa

## 1. Thông tin

- Họ tên: Trần Đăng Khoa
- MSSV (trùng `student.yaml`): 2A202603364
- Track: Track 2
- Email:26ai.khoatd2@vinuni.edu.vn
- Link repository: https://github.com/khoatran134563-2k3/K5-Track2-DAY26-TranDangKhoa-2A202603364-LLMOps-AgentOps-Release-Observability
- Dataset version: `ds-dc181d17d5` (main), `ds-fbbee15762` (peak)
- Môi trường live: Ubuntu WSL2, CPython 3.11.18, Google ADK 2.16.1, Langfuse SDK 4.18.0, pytest 9.2.0.

Các report nộp bài do CLI chính thức tạo với Langfuse bật. Đã đối chiếu 270 trace evaluation và 4 trace ADK qua API, gồm version, bundle digest, dataset, ticket, latency và chi phí đối với từng generation evaluation. Snapshot offline được lưu nguyên byte tại `.venv/day26-offline-snapshot/`, kèm manifest SHA-256. [Kết quả kiểm chứng Langfuse](../../submission/evidence/langfuse-live-verification.json)

## 2. CP1 — Trace agent ADK

Đã chạy đủ bốn ví dụ với Gemini thật. Langfuse xác nhận từng trace sau khi SDK flush. Trong project Langfuse đã đăng nhập, mở Traces và tìm theo ID, hoặc thay phần sau `/traces/` trong URL của một trace đang mở bằng ID tương ứng. Các ảnh đã lưu dưới `submission/evidence/`. Evidence lưu đường dẫn tương đối để tránh đưa giá trị cấu hình vào bài nộp.

| Ví dụ | Trace đã xác minh | Tên ảnh cần lưu | Nội dung |
|---|---|---|---|
| 1 | `5cbe1132e433fa7b00fc371dd185df21` | [cp1-trace-example1.png](../../submission/evidence/cp1-trace-example1.png) | Tool span `say_hello` và các LLM call |
| 2 | `49ddf073b9af78d3957af52a706b9ff7` | [cp1-trace-named.png](../../submission/evidence/cp1-trace-named.png) | Tên `hello-agent-request`, hai tag và metadata `example=named-trace` |
| 3 | `bea327d265100509fa6e40f18a1c7b89` | [cp1-trace-pipeline.png](../../submission/evidence/cp1-trace-pipeline.png) | Hai span agent `researcher` rồi `writer` và token của từng LLM call |
| 4 | `a3a2dd96802227c6b934de8946555a12` | [cp1-trace-score.png](../../submission/evidence/cp1-trace-score.png) | `adk-request` và score `user-feedback=1` kiểu NUMERIC, comment `The answer was helpful.` |

Example 2 đặt `propagate_attributes` quanh vòng lặp `run_async()`, để các span được tạo khi OTel context của lời gọi còn hiệu lực. `run()` dùng luồng thực thi riêng, nên attributes từ context của caller có thể mất tại ranh giới luồng. Khi chạy live, kiểm tra `hello-agent-request`, tag `google-adk`, `cookbook` và metadata `example=named-trace`. [Langfuse Google ADK](https://langfuse.com/integrations/frameworks/google-adk)

## 3. CP2 — Release unit và baseline

Digest v1 là `sha256:417e8368e80dc27a`. SHA-256 băm JSON chuẩn hóa của `model`, `params`, `prompt` và `tools`. Sắp xếp key giúp thứ tự mapping không ảnh hưởng digest. Thứ tự phần tử trong danh sách vẫn được giữ. `name`, `description` và `commit_message` là thông tin mô tả nên nằm ngoài digest.

Registry lưu digest khi đăng ký. CLI tải và tính lại digest của bundle production trước khi eval. Sửa trường pinned trong file đã đăng ký làm kiểm tra digest thất bại, bảo vệ khả năng tái lập và rollback. Kiểm tra digest được thực hiện trên dữ liệu test để giữ nguyên v1.

Seed lấy từ tên dataset, MSSV và salt. Selector chọn 20 ticket, sắp theo ID và kiểm tra có ít nhất 4 ticket cần tra cứu. Dataset version băm danh sách ID có thứ tự. Mock dùng seed theo ticket để coach chạy lại và so sánh metric giữa hai bundle trên cùng mẫu. [Baseline v1](../../submission/reports/eval-v1-417e8368.json)

Field yếu nhất là `escalate` (55%). T006 và T024 có output `escalate=true` trong v1, trong khi nhãn gold là `false`. Cả hai bản ghi đều parse được JSON. Ảnh Langfuse Traces hiển thị bộ lọc version `v1-417e8368` [cp2-langfuse-filter-v1.png](../../submission/evidence/cp2-langfuse-filter-v1.png). T006 · `8db6eb44f998c54d12cbf876bfd72276`, T024 · `945ba8734f256736e541f25bfa9d7811`

## 4. CP3 — Eval gate

- `eval --bundle release/bundles/v1.yaml --limit 10` rồi so với baseline đầy đủ bằng `gate` cho INCONCLUSIVE (exit 2), vì 10 < 15 mẫu. [Log gate](../../submission/evidence/cp3-gate-inconclusive.txt)
- `eval --bundle scratch/v1-temp.yaml` rồi so với baseline cho FAIL (exit 1). Tăng temperature từ 0,2 lên 0,9 làm score giảm từ 70,00% xuống 58,33%, tức 11,67 điểm phần trăm so với giới hạn 2. Cả bốn check còn lại đạt. [Log gate](../../submission/evidence/cp3-gate-scratch.txt)

INCONCLUSIVE giữ release ở trạng thái chờ vì thiếu bằng chứng để đánh giá. FAIL nghĩa là bằng chứng đã đủ và ít nhất một điều kiện chất lượng bị vi phạm. So score với baseline giúp nhận ra một bản mới kém hơn bản đang phục vụ, kể cả khi JSON và tool vẫn đạt ngưỡng tuyệt đối.

## 5. CP4 — Candidate và phát hành

v2 thêm điều kiện chuyển cấp, ví dụ về đơn trễ và quy tắc P1/P2/P3. Model, temperature và tool schema vẫn như v1. Priority tăng 20 điểm phần trăm, escalate tăng 30 điểm và category giữ nguyên. Với trọng số bằng nhau, score tăng 16,67 điểm phần trăm. Sau promote, p95 tăng 2,83% so với giới hạn 30%, chi phí mỗi ticket tăng 18,75% so với giới hạn 100%. [Candidate và gate](../../submission/reports/rel-399ab384bc-gate.json)

| Metric | v1 | v2 promote | v3 hotfix | v2 sau rollback | v2 peak |
|---|---:|---:|---:|---:|---:|
| Mẫu / đã chấm | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| Judge coverage | 100% | 100% | 100% | 100% | 100% |
| JSON validity | 95% | 95% | 95% | 95% | 95% |
| Tool error | 0% | 0% | 0% | 0% | 0% |
| Category | 85% | 85% | 95% | 85% | 75% |
| Priority | 70% | 90% | 90% | 90% | 90% |
| Escalate | 55% | 85% | 95% | 85% | 95% |
| Score | 70,00% | 86,67% | 93,33% | 86,67% | 86,67% |
| p95 (ms) | 1073,6 | 1104,0 | 1938,6 | 1104,0 | 1114,3 |
| Chi phí/mẫu (USD) | 0,000064 | 0,000076 | 0,001259 | 0,000076 | 0,000075 |

T006 ở v1 dự đoán chuyển cấp. v2 cho kết quả đúng ở cả ba field. Ảnh Chrome split view đặt v2 bên trái và v1 bên phải [cp4-trace-v1-vs-v2.png](../../submission/evidence/cp4-trace-v1-vs-v2.png). v1 T006 · `8db6eb44f998c54d12cbf876bfd72276`, v2 T006 · `2a20e2bbf1ec3c88e50718d25648f281`, [Report v2](../../submission/reports/rel-399ab384bc-candidate.json)

PR #1, nhánh `day26/cp4-candidate-v2`, head `1ca6ed503d4bea7cc0342262c79c8b5f9d7f650a`, check `eval-gate / gate` kết luận success. Log xác nhận baseline v1 `sha256:417e8368e80dc27a`, candidate v2 `sha256:2053270ce83eacc7` và gate PASS. Merge trung gian `0562e81944d78f63628976d7cb619a4133627385`. Ảnh check GitHub Actions [cp4-pr-green.png](../../submission/evidence/cp4-pr-green.png). [PR #1](https://github.com/khoatran134563-2k3/K5-Track2-DAY26-TranDangKhoa-2A202603364-LLMOps-AgentOps-Release-Observability/pull/1), [Actions](https://github.com/khoatran134563-2k3/K5-Track2-DAY26-TranDangKhoa-2A202603364-LLMOps-AgentOps-Release-Observability/actions/runs/48972653788), [Trích log](../../submission/evidence/cp4-actions-check.txt)

## 6. CP5 — Báo cáo sự cố hotfix

| Giờ UTC+7 | Release | Gate / hành động | Production sau bước |
|---|---|---|---|
| 19:09:05 | `rel-67cc9ffa38` | INCONCLUSIVE → paused, coverage 70% < 90% | v1 |
| 19:09:15 | `rel-399ab384bc` | PASS → promoted | v2 |
| 19:10:01 | `rel-245c71efe3` | FAIL → blocked | v2 |
| 19:10:11 | `rel-42ebe8f438` | FAIL → override-promoted, `INC-26` | v3 |
| 19:10:33 | `rel-856b819fa0` | rolled-back, `INC-26` | v2 |

CLI `make-fault` tạo v3. `diff` cho thấy trường pinned duy nhất thay đổi là `model`, từ `logix-mini` sang `logix-pro`. Score tăng 6,67 điểm phần trăm, đồng thời p95 và chi phí/mẫu lần lượt lên 1,756× và 16,566× v2, vượt giới hạn 1,3× và 2×. Hai check tuyệt đối vẫn đạt, với JSON validity 95% và tool error 0%. Policy chỉ có hai ngưỡng tuyệt đối hiện tại sẽ cho hotfix đi tiếp. Giới hạn p95 bảo vệ thời gian phản hồi của nhóm ticket chậm nhất, còn trần chi phí/mẫu bảo vệ ngân sách khi lưu lượng tăng. [Gate v3](../../submission/reports/rel-245c71efe3-gate.json)

T006 tăng từ 827,3 lên 1664,1 ms và từ 0,0000753 lên 0,001255 USD. T010 tăng từ 1114,9 lên 1950,1 ms và từ 0,00007575 lên 0,0012625 USD. Hai generation v3 đã được đối chiếu với report. Ảnh hiển thị `logix-pro`, chi phí và metadata `latency_ms_simulated` cho từng ticket [cp5-trace-hotfix-1.png](../../submission/evidence/cp5-trace-hotfix-1.png) và [cp5-trace-hotfix-2.png](../../submission/evidence/cp5-trace-hotfix-2.png). T006 · `a9ffadc307de85eccdb2c9f32eb7c9f5`, T010 · `ac9c029076bcc25c4064f713c0c18516`, [Quan sát production v3](../../submission/reports/eval-v3-hotfix-117bcc89.json)

Override dùng `emergency-promotion-v1` với ticket `INC-26` và reason `Simulated emergency promotion for DAY26 incident drill`. Trong quy trình thật, người phê duyệt phải có thẩm quyền, ghi thời hạn override, theo dõi SLO và xác định điều kiện rollback trước khi dời nhãn.

`rollback --to-version 2 --reason "Restore the verified stable bundle after hotfix regression" --ticket INC-26` mất 10,688 giây trong phiên live, gồm khởi động Python, gọi Langfuse và cập nhật file. Rollback dời nhãn về digest v2 đã qua gate. Report sau rollback khớp toàn bộ metric của lần promote và đưa p95 cùng chi phí về mức đã chấp thuận. Quy trình phòng ngừa nên yêu cầu review riêng khi đổi model và theo dõi ngân sách theo ticket trong canary. [Audit log](../../release/audit_log.jsonl), [Registry](../../release/registry.json), [Report sau rollback](../../submission/reports/eval-v2-post-rollback.json)

PR #2, nhánh `day26/cp5-hotfix-v3`, head `9cdb945a880d2fe74e522d47e02ee490e6a66470`, vẫn mở. GitHub Actions cài dependency và chạy 24 test thành công. Bước gate thoát mã 1 ở hai check p95 và cost, với baseline v2 và hotfix `sha256:117bcc89dcfce97e`. Ảnh check GitHub Actions [cp5-pr-red.png](../../submission/evidence/cp5-pr-red.png). [PR #2](https://github.com/khoatran134563-2k3/K5-Track2-DAY26-TranDangKhoa-2A202603364-LLMOps-AgentOps-Release-Observability/pull/2), [Actions](https://github.com/khoatran134563-2k3/K5-Track2-DAY26-TranDangKhoa-2A202603364-LLMOps-AgentOps-Release-Observability/actions/runs/48973075303), [Trích log](../../submission/evidence/cp5-actions-check.txt)

## 7. Bonus

- **B1 — Canary:** 46 trên 1.000 session vào canary ở cấu hình 5%. Test xác minh cohort cũ được giữ khi tăng tỷ lệ, ngưỡng bucket dùng phép so sánh nhỏ hơn, và abort trả về danh sách canary đã sắp xếp để drain. Cùng một bucket có thể nằm ở hai phía ngưỡng sau khi tăng tỷ lệ, nên cần lưu cohort tại lần gán đầu. [Test canary](../../tests/test_my_canary.py)
- **B2 — Drift:** PSI 0,5161 vượt ngưỡng drift 0,2. Tỷ trọng giao trễ tăng từ 35,0% lên 57,5%, hàng hỏng giảm từ 25,0% còn 5,0%. Trên mẫu peak riêng của học viên, category giảm 10 điểm phần trăm và escalate tăng 10 điểm, khiến score tổng giữ ở 86,67%. Dùng mức 0,1 để theo dõi và 0,2 để cảnh báo khi lặp lại qua nhiều cửa sổ đủ mẫu. Log PSI dùng toàn bộ pool peak, còn report peak dùng mẫu 20 ticket, nên hai kết quả có phạm vi khác nhau. [Log drift](../../submission/evidence/b2-drift.txt), [Report peak](../../submission/reports/eval-v2-peak.json)

## 8. Khó khăn và cách xử lý

- Phiên sandbox ban đầu không vào được WSL hoặc kết nối PyPI/GitHub. Cơ chế cấp quyền chính thức của Codex cho phép Ubuntu WSL2 truy cập mạng. Virtualenv Linux riêng dùng Python 3.11.18 và giữ lại môi trường Windows.
- Launcher Windows và module `_overlapped` bị Application Control chặn. WSL import được `asyncio`, ADK, Langfuse và OpenTelemetry. [Log lỗi ban đầu](../../submission/evidence/cp1-offline-error.txt)
- Langfuse trả HTTP 410 ở API traces cũ. Việc xác minh dùng Observations API v2 và Scores API v3. [Langfuse Public API](https://langfuse.com/docs/api-and-data-platform/features/public-api)
- Fork ban đầu liệt kê 0 workflow. Sau khi chủ repo bật Actions, một commit rỗng trên nhánh CP4 kích hoạt lại sự kiện `pull_request`. GitHub check được đối chiếu theo commit SHA.
- Browser host không khả dụng, nhưng Windows Computer Use truy cập được Chrome đã đăng nhập. Mười ảnh chụp tới từ dashboard thật. Ảnh baseline và hai ảnh hotfix được cắt mép để loại vùng metadata cấu hình. Ảnh so sánh dùng Chrome split view trong một lần chụp.
- Baseline 9 fail do TODO. Sau triển khai, 24 test pass, gồm 9 public và 15 test bổ sung. Hai workflow GitHub cũng chạy đủ 24 test. [Log pytest](../../submission/evidence/offline-pytest.txt)

### Tái lập phần live và CI

1. Dùng một bản sao sạch có các thay đổi source và `student.yaml`, với registry và thư mục report đầu ra mới. Giữ nguyên snapshot offline để đối chiếu. Cài `requirements.txt` vào môi trường Python hoạt động.
2. Sao chép `.env.example` thành `.env` nếu chưa có file, rồi điền `GOOGLE_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` và `LANGFUSE_BASE_URL` theo region của project. `GEMINI_MODEL` có thể cấu hình nếu tài khoản cần model khác. Chạy `python src/part1_adk_tracing.py` và lưu bốn ảnh theo [quy ước evidence](../../submission/evidence/README.md).
3. Chạy `init`, `eval --label production` và hai lần eval/gate ở mục 4 với trace bật. Dùng `--out` riêng cho report giới hạn 10 mẫu và report scratch. Kiểm tra `traced`, trace ID và version trong Langfuse.
4. PR v2 cần chứa source, MSSV, registry trỏ v1 và v2. Sau check xanh, chạy `release --candidate release/bundles/v2.yaml --judge-timeout 0.3`, rồi chạy release đầy đủ. Merge PR v2 theo quy trình và đưa registry trỏ v2 vào phần chuẩn bị cho PR hotfix.
5. Từ production v2, chạy `make-fault`, mở PR v3 và ghi nhận check đỏ do gate. Chạy release v3 để ghi blocked, chạy lại với override `INC-26`, eval production v3 rồi rollback về v2 với cùng ticket. Chạy lại eval sau rollback và peak bằng hai đường dẫn `--out` khác nhau. Đối chiếu số liệu với bản offline và bổ sung ảnh, trace ID, PR URL và Actions URL.

## 9. Tự đánh giá

- Điểm tự chấm theo `RUBRIC.md` (C1–C6, bonus): 100. Bài làm đã hoàn thành đầy đủ CP0–CP5 và B1–B2, vượt qua 24/24 test, có đầy đủ evidence và kết quả GitHub Actions theo yêu cầu.
- Điều bạn học được nhiều nhất: Qua bài lab, em hiểu được quy trình quản lý phiên bản, đánh giá, triển khai và giám sát hệ thống AI Agent trong môi trường production. Em nhận thấy một phiên bản có độ chính xác cao hơn chưa chắc đã phù hợp để triển khai nếu chi phí và độ trễ vượt quá giới hạn cho phép. Ngoài ra, em hiểu thêm về cách sử dụng Langfuse để theo dõi trace, GitHub Actions để kiểm soát release, cũng như cơ chế rollback, Canary Deployment và Data Drift nhằm đảm bảo tính ổn định của hệ thống AI.

## 10. Tài liệu tham khảo

- [Google ADK Workflow](https://github.com/google/adk-python/blob/main/docs/guides/workflow/workflow/index.md)
- [Langfuse Google ADK](https://langfuse.com/integrations/frameworks/google-adk)
