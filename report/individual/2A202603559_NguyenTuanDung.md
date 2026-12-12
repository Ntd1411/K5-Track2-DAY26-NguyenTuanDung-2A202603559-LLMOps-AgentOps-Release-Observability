# Báo cáo cá nhân · Day26 Release gate — NguyenTuanDung-2A202603559

> Mọi nhận định dưới đây đều dẫn bằng chứng trực tiếp từ trace ID trên Langfuse, digest/version trong `release/registry.json`, số liệu trong `submission/reports/*.json`, log trong `submission/evidence/*.txt` và `release/audit_log.jsonl`. Không có API key, token hay dữ liệu cá nhân nhạy cảm nào trong báo cáo.

## 1. Thông tin

- **Họ tên:** Nguyễn Tuấn Dũng
- **MSSV (trùng `student.yaml`):** `2A202603559`
- **Email:** `dungnguyentuan080@gmail.com`
- **Link repository:** https://github.com/Ntd1411/K5-Track2-DAY26-NguyenTuanDung-2A202603559-LLMOps-AgentOps-Release-Observability
- **Dataset version:**
  - Dataset thường (`tickets.jsonl`, chọn theo MSSV `2A202603559`): `ds-362b073dcb` (`n = 20`)
  - Dataset mùa cao điểm (`tickets_peak.jsonl`, Bonus B2): `ds-68600d0bd9` (`n = 20`)
- **Hệ điều hành / Python:** `Linux (7.3.4-1-cachyos x86_64)` / `Python 3.11.18` (trong `.venv`, `google-adk==2.16.1`, `langfuse==4.18.0`, `openinference-instrumentation-google-adk==1.1.12`)

---

## 2. CP1 — Trace agent ADK

File code đã hoàn thành: [src/part1_adk_tracing.py](../../src/part1_adk_tracing.py) (TODO 2–7), model chạy thực tế `GEMINI_MODEL=gemini-3.5-flash-lite`, user filter `USER_ID=2A202603559`.

- **Log chạy đầy đủ (đã kiểm tra không chứa secret):** [cp1-run.txt](../../submission/evidence/cp1-run.txt)
- **4 trace CP1 đã xác minh trên Langfuse Cloud:**

| Example | Trace Name / Session | Trace ID | Bằng chứng & Spans / Attributes / Score đã xác minh | Link Langfuse & Ảnh |
|---|---|---|---|---|
| **Example 1** (Hello world + tool call) | `invocation [hello_app]` (`demo-session`) | `c05a5c435048755e142fb8f6a7595745` | `invocation [hello_app]` (CHAIN) → `agent_run [hello_agent]` (AGENT) → `call_llm` (GENERATION, 45/10/55 tok) → `say_hello` (TOOL) → `call_llm` (GENERATION, 72/14/86 tok) | [Trace](https://cloud.langfuse.com/project/cmxkinlak01yxad0nhcsgbw7k/traces/c05a5c435048755e142fb8f6a7595745) · [cp1-trace-example1.png](../../submission/evidence/cp1-trace-example1.png) |
| **Example 2** (Named & filterable trace) | `hello-agent-request` (`demo-session-2`) | `b9f4f3478d7efe27896a07122c617ca6` | `langfuse.trace.name = "hello-agent-request"`, `tags = ["google-adk", "cookbook"]`, `metadata = {"example": "named-trace"}`; gồm `say_hello` (TOOL) + 2× `call_llm` (45/10/55 & 72/12/84 tok) | [Trace](https://cloud.langfuse.com/project/cmxkinlak01yxad0nhcsgbw7k/traces/b9f4f3478d7efe27896a07122c617ca6) · [cp1-trace-named.png](../../submission/evidence/cp1-trace-named.png) |
| **Example 3** (Multi-agent `Workflow`) | `research-pipeline` (`pipeline-session`) | `5f99818a7ffe7a3b508c24e5262b3b33` | `tags = ["google-adk", "multi-agent"]`; `invoke_workflow research_pipeline` (CHAIN) → `agent_run [researcher]` (`output_key="research_notes"`, `call_llm` 20/52/72 tok) → `agent_run [writer]` (`call_llm` 113/41/154 tok) | [Trace](https://cloud.langfuse.com/project/cmxkinlak01yxad0nhcsgbw7k/traces/5f99818a7ffe7a3b508c24e5262b3b33) · [cp1-trace-pipeline.png](../../submission/evidence/cp1-trace-pipeline.png) |
| **Example 4** (Score user feedback) | `adk-request` (`scored-session`) | `a9ca2bfa4aa95a0f101997ef2109207e` | Span cha `adk-request` → `hello_agent` + `say_hello`; score `id=23f236f7a62f3242`: `name="user-feedback"`, `value=1`, `dataType="NUMERIC"`, `comment="The answer was helpful."` | [Trace](https://cloud.langfuse.com/project/cmxkinlak01yxad0nhcsgbw7k/traces/a9ca2bfa4aa95a0f101997ef2109207e) · [cp1-trace-score.png](../../submission/evidence/cp1-trace-score.png) |

- **Vì sao Example 2 phải dùng `runner.run_async()` thay vì `runner.run()`:**
  - Trong Python, OpenTelemetry và `langfuse.propagate_attributes(...)` lan truyền context (trace name, tags, metadata) bằng `contextvars`.
  - Phương thức đồng bộ `runner.run()` của Google ADK tạo một background thread riêng để chạy event loop nội bộ. Trong Python, thread mới tạo không tự động kế thừa `contextvars` hiện hành của thread gọi, nên các span do `GoogleADKInstrumentor` tạo ra bên trong `runner.run()` sẽ mất context từ `propagate_attributes(...)`.
  - Ngược lại, `await runner.run_async(...)` chạy trực tiếp trên coroutine/async task trong cùng ngữ cảnh `with propagate_attributes(...)`, giữ nguyên `contextvars` hiện tại. Nhờ vậy, toàn bộ 5 span của trace `b9f4f3478d7efe27896a07122c617ca6` đều nhận đúng `langfuse.trace.name = "hello-agent-request"`, `tags = ["google-adk", "cookbook"]` và `example = "named-trace"`.

---

## 3. CP2 — Release unit và baseline

- **Digest của `v1` (`release/bundles/v1.yaml`):** `sha256:417e8368e80dc27a` (đăng ký trong [registry.json](../../release/registry.json) lúc `2026-12-12T14:38:26+00:00` / `21:38:26 GMT+7`, gán nhãn `production -> 1`, `langfuse_version: 1`).
- **Trường nào nằm trong digest, trường nào không, vì sao:**
  - Theo cài đặt `compute_digest` trong [src/lab/bundle.py](../../src/lab/bundle.py), chỉ `PINNED_FIELDS = ("model", "params", "prompt", "tools")` được chuẩn hóa thành JSON (`sort_keys=True, separators=(",", ":"), ensure_ascii=False`) rồi băm SHA-256 lấy 16 ký tự hex đầu tiên. Đây là 4 thành phần trực tiếp quyết định hành vi suy luận và gọi tool của agent.
  - Các trường mô tả như `name`, `description`, `commit_message` bị bỏ qua khỏi digest để việc chỉnh mô tả hoặc ghi chú commit không tạo ra một định danh hành vi giả khác biệt, đồng thời bảo đảm hai bundle giống hệt hành vi (dù đổi thứ tự key lồng nhau trong `params`) luôn cho cùng digest.
- **Metric baseline `v1`** (nguồn: [eval-v1-417e8368.json](../../submission/reports/eval-v1-417e8368.json), `traced: true`, dataset `ds-362b073dcb`, ảnh lọc Langfuse theo version: [cp2-langfuse-filter-v1.png](../../submission/evidence/cp2-langfuse-filter-v1.png)):
  - `n = 20`, `scored = 20`, `judge_coverage = 1.0` (100.0%)
  - `score = 0.733333` (73.3%) — `category_acc = 0.80` (80.0%), `priority_acc = 0.60` (60.0%), `escalate_acc = 0.80` (80.0%)
  - `json_valid_rate = 0.95` (95.0%, hỏng JSON 1/20 ticket)
  - `tool_error_rate = 0.0` (0.0%)
  - `p95_latency_ms = 1062.4 ms`
  - `cost_per_item_usd = $0.000064` (`6.4e-05`)
- **Field yếu nhất và các trace minh họa:**
  - Field yếu nhất của `v1` là **`priority`** (`priority_acc = 60.0%`, sai 8/20 ticket), nguyên nhân chính là prompt `v1.yaml` chỉ liệt kê `priority là P1, P2 hoặc P3` mà không có tiêu chí phân mức rõ ràng theo giá trị đơn hàng, số ngày trễ hay yếu tố pháp lý.
  - **Minh họa 1 — Ticket `T021`** (`trace_id: 9a4da8f2e52b89154e144e7d689ed325`):
    - Nội dung: *"Nhận tủ lạnh mini sáng nay thì hộp bị móp, sản phẩm vỡ. Giá trị đơn khoảng 11.500.000 đồng, mã LX946104."*
    - Gold: `{"category": "hang_hong", "priority": "P1", "escalate": true}`
    - Output `v1`: `{"category": "hang_hong", "priority": "P3", "escalate": true, ...}` → sai `priority` (`P3` thay vì `P1` dù giá trị đơn 11,5 triệu đồng, hàng vỡ).
  - **Minh họa 2 — Ticket `T053`** (`trace_id: d2ae9cfa60663b99b51e79ec78efb40d`):
    - Nội dung: *"Tôi chờ đơn LX471649 (tủ lạnh mini) đã quá hạn 8 ngày, tra cứu thì vẫn 'đang vận chuyển' ở kho Huế."*
    - Gold: `{"category": "giao_tre", "priority": "P1", "escalate": true}`
    - Output `v1`: `{"category": "giao_tre", "priority": "P2", "escalate": true, ...}` → sai `priority` (`P2` thay vì `P1` dù đơn đã trễ 8 ngày).
  - **Minh họa bổ sung — Ticket `T049`** (`trace_id: 359577ee0300be769d31603481c3d5b4`):
    - Nội dung: giao nhầm địa chỉ + dọa nhờ luật sư (`gold: sai_dia_chi / P1 / escalate=true`), nhưng `v1` sinh JSON thiếu dấu ngoặc kép mở trước `P3` (`"priority": P3"`), khiến `json_valid = false` và cả 3 trường bị chấm `false`.
- **Điều gì xảy ra khi sửa `v1.yaml` sau khi đã đăng ký, và vì sao như vậy là đúng:**
  - Khi thử tăng `temperature` trong `release/bundles/v1.yaml` (`0.2 -> 0.3`) rồi chạy `.venv/bin/python src/run.py eval --label production --no-trace`, CLI dừng với exit code `1` và báo lỗi:
    `File release/bundles/v1.yaml đã bị sửa sau khi đăng ký: digest sha256:f749318531a3be89 khác sha256:417e8368e80dc27a trong registry. Version là bất biến — hoàn tác thay đổi và tạo bundle mới.`
    (Sau đó đã hoàn tác ngay bằng `git checkout -- release/bundles/v1.yaml`.)
  - Thiết kế này đúng vì trong release engineering, một version đã đăng ký phải **bất biến (immutable)**: digest gắn chặt nội dung thực thi với số version trong registry, audit log và trace trên Langfuse. Nếu cho phép sửa `v1.yaml` tại chỗ, toàn bộ số liệu baseline cũ sẽ không còn khớp với file trên đĩa và rollback về `v1` sẽ không khôi phục đúng hành vi đã kiểm chứng.

---

## 4. CP3 — Eval gate

Gate được cài đặt trong [src/lab/gate.py](../../src/lab/gate.py) theo policy `gate-v1` ([release/policy.yaml](../../release/policy.yaml)).

- **Lần `INCONCLUSIVE`:**
  - **Lệnh:**
    1. `.venv/bin/python src/run.py eval --bundle release/bundles/v1.yaml --limit 10 --out submission/reports/eval-v1-limit10.json`
    2. `.venv/bin/python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-limit10.json`
  - **Kết quả & bằng chứng:** `GATE (gate-v1): INCONCLUSIVE`, `EXIT_CODE=2`, lý do `- candidate n=10 < min_samples=15` (xem [cp3-gate-inconclusive.txt](../../submission/evidence/cp3-gate-inconclusive.txt) và [eval-v1-limit10.json](../../submission/reports/eval-v1-limit10.json)). Dù bản chạy 10 mẫu đạt `score = 0.80` (cao hơn baseline `0.733333`) và `json_valid_rate = 1.0`, gate vẫn không chạy 5 check chất lượng vì chưa đủ số mẫu tối thiểu.
- **Lần thử với bundle trong `scratch/` ([scratch/v1-temp.yaml](../../scratch/v1-temp.yaml), `temperature: 1.3`, digest `sha256:18b58de1b60f11cc`):**
  - **Lệnh:**
    1. `.venv/bin/python src/run.py eval --bundle scratch/v1-temp.yaml` → [eval-v1-temp-18b58de1.json](../../submission/reports/eval-v1-temp-18b58de1.json) (`n=20`, `score = 0.55` [`cat 0.65`, `pri 0.45`, `esc 0.55`], `json_valid_rate = 0.90`).
    2. `.venv/bin/python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-temp-18b58de1.json`
  - **Kết quả & bằng chứng:** `GATE (gate-v1): FAIL`, `EXIT_CODE=1` ([cp3-gate-scratch.txt](../../submission/evidence/cp3-gate-scratch.txt)):
    - `[X  ] json_valid_rate`: `0.9000 >= 0.95` (hỏng)
    - `[OK ] tool_error_rate`: `0.0000 <= 0.05` (đạt)
    - `[X  ] score_drop`: `0.1833 <= 0.02` (`0.733333 - 0.55 = 0.183333`, hỏng)
    - `[OK ] p95_latency_ratio`: `1.0000 <= 1.3` (đạt)
    - `[OK ] cost_ratio`: `1.0000 <= 2.0` (đạt)
- **Vì sao `INCONCLUSIVE` khác `FAIL`, và không được coi là `PASS`:**
  - `FAIL` nghĩa là đã có **đủ bằng chứng** (`n >= 15`, `judge_coverage >= 0.9`, metric hợp lệ) và kết quả đo chứng minh candidate không đạt ít nhất một tiêu chí chất lượng/chi phí/độ trễ.
  - `INCONCLUSIVE` nghĩa là **chưa đủ dữ liệu đáng tin cậy** để kết luận (ví dụ `n=10 < 15` ở trên hoặc `judge_coverage=0.65 < 0.9` ở CP4). Nếu coi `INCONCLUSIVE` là `PASS` (fail-open), chỉ cần giảm `--limit` hoặc làm timeout judge là có thể đẩy bản lỗi ra production. Ngược lại, gate phải fail-closed (`paused` — giữ nguyên production hiện tại).
- **Vì sao `score_drop` so với baseline thay vì một ngưỡng tuyệt đối:**
  - Ngưỡng tuyệt đối cố định (ví dụ `score >= 0.70`) sẽ bỏ lọt tình huống **suy giảm âm thầm (silent regression)**: chẳng hạn nếu production hiện tại đạt `score = 0.9167` và một candidate mới tụt xuống `0.85`, nó vẫn cao hơn ngưỡng `0.70` nhưng thực tế đã mất `6.67` điểm % so với bản đang phục vụ người dùng. So sánh `baseline.score - candidate.score <= 0.02` đảm bảo mọi bản phát hành không làm chất lượng tụt lùi quá 2 điểm % so với hiện trạng.

---

## 5. CP4 — Candidate và phát hành

- **Thay đổi trong [release/bundles/v2.yaml](../../release/bundles/v2.yaml) (`sha256:61c2aa38de37a1e8`):**
  - Giữ nguyên `model: logix-mini`, `params: {temperature: 0.2, max_tokens: 256}` và schema tool `lookup_order`.
  - Bổ sung trực tiếp vào prompt nhằm khắc phục điểm yếu `priority_acc = 60.0%` và `escalate_acc = 80.0%` ở CP2:
    1. Định nghĩa ngắn gọn 5 `category` (`giao_tre`, `hang_hong`, `sai_dia_chi`, `hoan_tien`, `khac`).
    2. Luật phân mức `priority` rõ ràng (`P1`: đơn `>= 5 triệu`, hỏng nặng, trễ `>= 5 ngày` hoặc dọa khiếu nại/luật sư; `P2`: trễ 2–4 ngày, sai địa chỉ, hoàn tiền hoặc hư hỏng trung bình; `P3`: hỏi đáp chung, trễ 1 ngày, sự cố nhẹ).
    3. Luật `escalate`: `true` khi `priority == P1` hoặc khách dọa kiện/truyền thông; ngược lại `false`.
    4. Nhấn mạnh chỉ xuất JSON hợp lệ kèm 1 ví dụ ngắn gọn để giữ prompt súc tích, tránh đội chi phí và độ trễ.
  - Kiểm thử local bằng `.venv/bin/python src/run.py ci --candidate release/bundles/v2.yaml` đạt `PASS` (`EXIT_CODE=0`, log tại [cp4-ci-v2.txt](../../submission/evidence/cp4-ci-v2.txt)).

- **Bảng so sánh metric `v1` → `v2`** (nguồn: [rel-58bba29456-baseline.json](../../submission/reports/rel-58bba29456-baseline.json), [rel-58bba29456-candidate.json](../../submission/reports/rel-58bba29456-candidate.json), [rel-58bba29456-gate.json](../../submission/reports/rel-58bba29456-gate.json)):

| Metric | v1 (`sha256:417e8368e80dc27a`) | v2 (`sha256:61c2aa38de37a1e8`) | Chênh lệch / Gate (`gate-v1`) |
|---|---:|---:|---|
| `score` | `0.733333` (73.3%) | `0.916667` (91.7%) | `+18.33 pp` (`score_drop = -0.183334 <= 0.02`, **OK**) |
| `category_acc` / `priority_acc` / `escalate_acc` | `80.0%` / `60.0%` / `80.0%` | `85.0%` / `95.0%` / `95.0%` | `priority` tăng `+35.0 pp`, `escalate` `+15.0 pp`, `category` `+5.0 pp` |
| `json_valid_rate` | `0.95` (95.0%) | `0.95` (95.0%) | `0.9500 >= 0.95` (**OK**) |
| `tool_error_rate` | `0.0` (0.0%) | `0.0` (0.0%) | `0.0000 <= 0.05` (**OK**) |
| `p95_latency_ms` | `1062.4 ms` | `1110.4 ms` | `+48.0 ms` (`p95_latency_ratio = 1.04518 <= 1.3`, **OK**) |
| `cost_per_item_usd` | `$0.000064` (`6.4e-05`) | `$0.000082` (`8.2e-05`) | `+$0.000018` (`cost_ratio = 1.28125 <= 2.0`, **OK**) |

- **Đánh đổi cost/latency so với giới hạn trong policy:**
  - Do prompt `v2.yaml` dài hơn để chứa luật `P1/P2/P3`, `escalate` và ví dụ JSON, chi phí mỗi ticket tăng `+28.125%` (`cost_ratio = 1.28125`), vẫn còn biên an toàn lớn dưới ngưỡng `2.0` (`cost_ratio_max`) của `gate-v1`.
  - Độ trễ P95 tăng `+4.52%` (`p95_latency_ratio = 1.04518`), rất xa ngưỡng `1.3` (`p95_latency_ratio_max`), đổi lại chất lượng tổng thể tăng `+18.33 điểm %` và `priority_acc` tăng từ `60.0%` lên `95.0%`.
- **Release `paused` (`--judge-timeout 0.3`) và `promoted`:**
  - **Paused:** `rel-84beff33ce` (`2026-12-12T15:01:53+00:00` / `22:01:53 GMT+7`) — `judge_coverage = 0.65 < 0.9` trên cả baseline và candidate nên gate trả `INCONCLUSIVE`, giữ nguyên `production -> v1`. Log: [cp4-release-paused.txt](../../submission/evidence/cp4-release-paused.txt); reports: [rel-84beff33ce-baseline.json](../../submission/reports/rel-84beff33ce-baseline.json), [rel-84beff33ce-candidate.json](../../submission/reports/rel-84beff33ce-candidate.json), [rel-84beff33ce-gate.json](../../submission/reports/rel-84beff33ce-gate.json).
  - **Promoted:** `rel-58bba29456` (`2026-12-12T15:02:07+00:00` / `22:02:07 GMT+7`) — `judge_coverage = 1.0`, tất cả 5 check đạt `PASS`, dời nhãn `production -> v2`. Log: [cp4-release-promoted.txt](../../submission/evidence/cp4-release-promoted.txt); reports: [rel-58bba29456-baseline.json](../../submission/reports/rel-58bba29456-baseline.json), [rel-58bba29456-candidate.json](../../submission/reports/rel-58bba29456-candidate.json), [rel-58bba29456-gate.json](../../submission/reports/rel-58bba29456-gate.json).
- **Link PR #1 có check `eval-gate` xanh:**
  - PR #1 (`feat/cp4-v2-bundle` → `main`, đã merge tại commit `5c0ac62`): https://github.com/Ntd1411/K5-Track2-DAY26-NguyenTuanDung-2A202603559-LLMOps-AgentOps-Release-Observability/pull/1
  - GitHub Actions run (`eval-gate / gate (pull_request)`, conclusion: `success`): https://github.com/Ntd1411/K5-Track2-DAY26-NguyenTuanDung-2A202603559-LLMOps-AgentOps-Release-Observability/actions/runs/48988698467
  - Ảnh chụp check xanh: [cp4-pr-green.png](../../submission/evidence/cp4-pr-green.png)
- **So sánh trace `v1` và `v2` trên cùng ticket** (ảnh: [cp4-trace-v1-vs-v2.png](../../submission/evidence/cp4-trace-v1-vs-v2.png)):
  - **Ticket `T021`** (tủ lạnh mini hỏng, 11,5 triệu đồng; gold: `hang_hong / P1 / escalate=true`):
    - `v1` (baseline CP2 `9a4da8f2e52b89154e144e7d689ed325` / baseline CP4 `2e314f5725cd176727f4915908b758cc`): dự đoán `priority = "P3"` (sai).
    - `v2` (`d23e56719234f2dd34c2943987797d5b`): dự đoán `hang_hong / P1 / escalate=true` (đúng cả 3 trường).
  - **Ticket `T053`** (đơn tủ lạnh mini trễ 8 ngày; gold: `giao_tre / P1 / escalate=true`):
    - `v1` (baseline CP2 `d2ae9cfa60663b99b51e79ec78efb40d` / baseline CP4 `ec393d269addfc0b1d9477349b190e72`): dự đoán `priority = "P2"` (sai).
    - `v2` (`c2132ede703cc439deb35f9b40b0b3df`): dự đoán `giao_tre / P1 / escalate=true` (đúng cả 3 trường).

---

## 6. CP5 — Báo cáo sự cố hotfix

### Timeline sự cố (UTC / GMT+7)

| Thời gian (UTC) | Thời gian (GMT+7) | Sự kiện & `release_id` | Kết quả / `production` sau bước |
|---|---|---|---|
| `2026-12-12T15:03:12+00:00` | `22:03:12` | Sinh `v3-hotfix.yaml` (`sha256:818a2cf2ed1afbe0`), PR #2 bị CI chặn đỏ; chạy `release --candidate release/bundles/v3-hotfix.yaml` (`rel-f942e36cfe`) | Gate `FAIL` → `blocked`, `production` giữ nguyên `v2` ([cp5-release-blocked.txt](../../submission/evidence/cp5-release-blocked.txt)) |
| `2026-12-12T15:03:18+00:00` | `22:03:18` | Sales ép phát hành khẩn cấp: chạy `release` với `--override emergency-promotion-v1 --ticket INC-2601` (`rel-027cb64c8e`) | `override-promoted`, `production -> v3` ([cp5-release-override.txt](../../submission/evidence/cp5-release-override.txt)) |
| `2026-12-12T15:03:28+00:00` | `22:03:28` | Chạy `eval --label production` quan sát production ([eval-v3-hotfix-prod-observe.json](../../submission/reports/eval-v3-hotfix-prod-observe.json)) | Xác nhận regression toàn diện trên 20/20 ticket: `score = 0.0`, `json_valid_rate = 0.0` ([cp5-observe-prod.txt](../../submission/evidence/cp5-observe-prod.txt)) |
| `2026-12-12T15:03:29+00:00` | `22:03:29` | Chạy `rollback --to-version 2 --ticket INC-2601` (`rel-44459c6dc8`) | `rolled-back`, `production -> v2` trong `1.305s` ([cp5-rollback.txt](../../submission/evidence/cp5-rollback.txt)) |

- **Thay đổi trong hotfix (`diff` giữa `v2.yaml` và `v3-hotfix.yaml`):**
  - Theo [cp5-diff.txt](../../submission/evidence/cp5-diff.txt), trường pinned duy nhất thay đổi là `params`:
    - `v2.yaml` (`sha256:61c2aa38de37a1e8`): `{"temperature": 0.2, "max_tokens": 256}`
    - `v3-hotfix.yaml` (`sha256:818a2cf2ed1afbe0`): `{"temperature": 0.2, "max_tokens": 40}`
  - Các trường `model`, `prompt`, `tools` giữ nguyên giống `v2`.
- **Nguyên nhân gốc và chuỗi bằng chứng:**
  1. **Thay đổi cấu hình:** Đồng nghiệp giảm `max_tokens` từ `256` xuống `40` với mục tiêu tiết kiệm chi phí output token (`commit_message`: *"Giảm chi phí output token theo yêu cầu tài chính"*).
  2. **Biểu hiện trong trace (20/20 ticket bị cắt cụt với `finish_reason="length"`):**
     - **Trace `T009`** (`trace_id: d0d1aed4a086754262e1a66368f4c8c9`, [cp5-trace-hotfix-1.png](../../submission/evidence/cp5-trace-hotfix-1.png)): `finish_reason = "length"`, `json_valid = false`, output bị cắt giữa chuỗi JSON:
       `'{"category": "hoan_tien", "priority": "P2", "escalate": false, "summary": "[hoan_tien/P2] Đơn LX207559 trả hàng thành cô'`
     - **Trace `T014`** (`trace_id: 65445fb835c83cb8630b4ca28fb16dc5`, [cp5-trace-hotfix-2.png](../../submission/evidence/cp5-trace-hotfix-2.png)): `finish_reason = "length"`, `json_valid = false`, output bị cắt giữa chuỗi JSON:
       `'{"category": "hoan_tien", "priority": "P2", "escalate": false, "summary": "[hoan_tien/P2] Tôi đã hủy đơn LX951340 từ tuầ'`
  3. **Check gate hỏng** (trong [rel-f942e36cfe-gate.json](../../submission/reports/rel-f942e36cfe-gate.json)):
     - `json_valid_rate = 0.0000` (yêu cầu `>= 0.95`) → **FAIL**
     - `score_drop = 0.916667` (`0.916667 - 0.0000`, yêu cầu `<= 0.02`) → **FAIL**
     - Trong khi `tool_error_rate = 0.0000 <= 0.05`, `p95_latency_ratio = 0.8809 <= 1.3`, `cost_ratio = 0.8415 <= 2.0` đều đạt do output bị cắt ngắn nên nhanh và rẻ hơn.
- **Nếu policy chỉ có ngưỡng tuyệt đối, lỗi này có bị bắt không?**
  - **Có.** Ở lỗi này, `max_tokens = 40` cắt cụt toàn bộ output khiến `json_valid_rate = 0.0000` (thấp hơn rất nhiều so với ngưỡng tuyệt đối `json_valid_rate_min = 0.95`) và `score = 0.0000`. Do đó chỉ cần ngưỡng tuyệt đối về tính hợp lệ JSON (hoặc bất kỳ ngưỡng `score_min` dương nào) cũng đã bắt được lỗi này.
  - Tuy vậy, kết hợp thêm ngưỡng tương đối `score_drop <= 0.02` vẫn rất quan trọng cho các sự cố tinh vi hơn (ví dụ chỉnh prompt hoặc `temperature` làm `score` giảm từ `0.9167` xuống `0.83` nhưng `json_valid_rate` vẫn đạt `0.95` — khi đó ngưỡng tuyệt đối có thể bỏ lọt nếu đặt sàn điểm thấp hơn `0.83`).
- **Override và cách kiểm soát:**
  - Thông tin đã dùng: `--override emergency-promotion-v1`, `--reason "Sales yeu cau phat hanh khan trong dem de giam chi phi output token"`, `--ticket INC-2601` (ghi vào `release/audit_log.jsonl` tại `rel-027cb64c8e`).
  - Cách kiểm soát override trong thực tế: (1) yêu cầu phê duyệt 2 người (dual-approval / tech lead + on-call) khi `decision == FAIL`; (2) giới hạn TTL cho bản override (tự động nhắc hoặc rollback nếu chưa khắc phục sau N giờ); (3) bắt buộc chạy canary 5–10% traffic hoặc auto-rollback ngay khi tỷ lệ lỗi JSON/5xx sau phát hành vượt ngưỡng; (4) chặn hoàn toàn override với một số lỗi nghiêm trọng như `json_valid_rate < 0.50`.
- **Rollback:**
  - **Lệnh:** `.venv/bin/python src/run.py rollback --to-version 2 --reason "Hotfix max_tokens=40 cat output JSON gay giam manh json_valid_rate va score tren production" --ticket INC-2601`
  - **Thời gian thực hiện:** `1.305 giây` (`ELAPSED_SECONDS=1.305`, log tại [cp5-rollback.txt](../../submission/evidence/cp5-rollback.txt), audit `rel-44459c6dc8`).
  - **Vì sao nhanh hơn rollback code:** Thao tác rollback của hệ thống chỉ cập nhật con trỏ nhãn `labels.production` từ `3` về `2` trong `release/registry.json` (và đồng bộ prompt label lên Langfuse) mà không cần rebuild image, cài dependency, chạy CI test hay redeploy container code. Vì `v2` là bản bất biến đã được đăng ký và lưu trữ sẵn với digest `sha256:61c2aa38de37a1e8`, việc trỏ nhãn về `v2` khôi phục chính xác cấu hình production chỉ trong ~1.3 giây.
- **Phòng ngừa:**
  - Thêm cảnh báo/rule kiểm tra cấu hình tĩnh cho `max_tokens` tối thiểu (ví dụ yêu cầu `max_tokens >= 128` cho tác vụ xuất JSON có `summary`).
  - Quy định giờ đóng băng phát hành (change freeze ban đêm) nếu không có sự cố P0 thực sự, tránh ép override các thay đổi tối ưu chi phí chưa qua review.
  - Tự động kích hoạt rollback nếu tỷ lệ lỗi parse JSON trên production sau khi promote vượt quá `5%` trong cửa sổ 5 phút đầu.
- **Link PR #2 có check `eval-gate` đỏ (KHÔNG merge):**
  - PR #2 (`fix/cp5-v3-hotfix` → `main`): https://github.com/Ntd1411/K5-Track2-DAY26-NguyenTuanDung-2A202603559-LLMOps-AgentOps-Release-Observability/pull/2
  - GitHub Actions run (`eval-gate / gate (pull_request)`, conclusion: `failure`): https://github.com/Ntd1411/K5-Track2-DAY26-NguyenTuanDung-2A202603559-LLMOps-AgentOps-Release-Observability/actions/runs/48988973001
  - Ảnh chụp PR đỏ: [cp5-pr-red.png](../../submission/evidence/cp5-pr-red.png)

---

## 7. Bonus

- **B1 — Canary (`src/lab/canary.py`, `tests/test_my_canary.py`):**
  - Đã cài `StickyRouter.assign` và `StickyRouter.abort` trong [src/lab/canary.py](../../src/lab/canary.py), và bổ sung 4 unit test trong [tests/test_my_canary.py](../../tests/test_my_canary.py) (toàn bộ suite `pytest -q`: `13 passed in 0.05s`):
    1. `test_sticky_assignment_across_ramp_and_drop`: kiểm tra khi tăng tỉ lệ canary `5% -> 25% -> 50%`, các session đang `stable` có bucket trong `[5, 50)` vẫn phải giữ `stable`; khi hạ `50% -> 0%`, các session đã vào `canary` vẫn phải giữ `canary` (test này sẽ fail ngay nếu `assign()` bốc thăm/đánh giá lại `bucket < canary_percent` ở mỗi lượt).
    2. `test_abort_drains_and_blocks_new_canary`: kiểm tra `abort()` đặt `aborted=True`, `canary_percent=0`, trả về danh sách session canary hiện hành đã sắp xếp để drain có kiểm soát, session canary cũ giữ nguyên cohort khi gọi lại `assign()`, còn session mới đi `stable` kể cả khi tăng lại tỉ lệ.
    3. `test_end_session_releases_assignment`: kiểm tra `end_session()` giải phóng sticky mapping khi ticket đóng để phiên mới được định tuyến theo tỉ lệ hiện tại.
    4. `test_set_percent_validation`: kiểm tra biên `0..100` và `ValueError` ngoài khoảng.
  - **Vì sao hash ổn định theo `session_id` vẫn chưa đủ:** Hash chỉ đảm bảo `bucket(session_id)` cố định, nhưng nếu mỗi lượt gọi lại so sánh `bucket(session_id) < canary_percent` hiện tại thì khi tăng tỉ lệ `5% -> 25%`, một ticket đang mở có `bucket = 12` sẽ bị đổi đột ngột từ `stable` sang `canary` ở giữa cuộc hội thoại (hoặc ngược lại khi hạ về `0%`). Do đó phải lưu trạng thái `assignments[session_id]` một lần cho đến khi kết thúc session.

- **B2 — Drift (`src/lab/drift.py`, [b2-drift.txt](../../submission/evidence/b2-drift.txt), [b2-eval-peak.txt](../../submission/evidence/b2-eval-peak.txt)):**
  - Chạy `.venv/bin/python src/run.py drift`:
    - Phân phối category dịch chuyển mạnh sang `giao_tre` mùa cao điểm: `giao_tre` `25.0% -> 57.5%`, `hang_hong` `25.0% -> 5.0%`, `sai_dia_chi` `20.0% -> 17.5%`, `hoan_tien` `15.0% -> 10.0%`, `khac` `15.0% -> 10.0%`.
    - **`PSI = 0.6365` → mức `drift`** (`> 0.2`, gấp hơn 3 lần ngưỡng drift đáng kể).
  - Chạy `.venv/bin/python src/run.py eval --label production --dataset peak --out submission/reports/eval-v2-peak.json` (`ds-68600d0bd9`, `v2.yaml` giữ nguyên `sha256:61c2aa38de37a1e8`):
    - Dù bundle `v2` không hề thay đổi, metric trên dữ liệu mùa cao điểm giảm rõ rệt so với dữ liệu thường:
      - `score`: `91.7% (0.916667)` → **`83.3% (0.833333)`** (`-8.33 pp`)
      - `category_acc`: `85.0%` → **`75.0%`** (`-10.0 pp`)
      - `priority_acc`: `95.0%` → **`90.0%`** (`-5.0 pp`)
      - `escalate_acc`: `95.0%` → **`85.0%`** (`-10.0 pp`)
      - `json_valid_rate`: giữ `95.0%`, `tool_error_rate`: `0.0%`, `p95_latency_ms`: `1110.2 ms`, `cost_per_item_usd`: `$0.000082`.
  - **Đề xuất ngưỡng cảnh báo chống báo động giả:** Kết hợp quy ước `PSI < 0.1` (`stable`), `0.1 <= PSI <= 0.2` (`watch` — chỉ ghi log theo dõi), và chỉ phát cảnh báo hành động khi `PSI > 0.2` **kèm** điều kiện cỡ mẫu tối thiểu (ví dụ `n >= 100` ticket hoặc duy trì liên tiếp trong 2 cửa sổ thời gian liên tiếp) để tránh nhiễu khi lưu lượng thấp vào ban đêm/đầu ngày.

---

## 8. Khó khăn và cách xử lý

1. **Môi trường Python hệ thống là 3.14.10:**
   - *Nguyên nhân:* Máy chạy Arch/CachyOS có `python3` mặc định `3.14.10`, trong khi `requirements.txt` khuyến nghị Python 3.11 để tương thích đầy đủ với `google-adk>=2.2` và các thư viện OTel.
   - *Cách xử lý:* Tạo môi trường `.venv` riêng bằng `uv venv --python 3.11 .venv && uv pip install --python .venv/bin/python -r requirements.txt` (Python `3.11.18`), mọi lệnh kiểm tra đều chạy qua `.venv/bin/python` và `.venv/bin/pytest`.
2. **Lỗi quota & deprecation model Gemini khi chạy live CP1:**
   - *Log lỗi (đã che key):*
     - Lần chạy đầu với model mặc định `gemini-3.5-flash` chạy qua Example 1–3, đến Example 4 gặp lỗi: `429 RESOURCE_EXHAUSTED ... Quota exceeded for metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: 5, model: gemini-3.6-flash ... Please retry in 13.675774102s.` (do 4 ví dụ gọi tổng cộng 8 request LLM liên tiếp trong ~24 giây, vượt giới hạn 5 RPM của Free Tier).
     - Khi thử đặt `GEMINI_MODEL=gemini-2.5-flash`, API trả về `404 NOT_FOUND: This model models/gemini-2.5-flash is no longer available to new users. Please update your code to use models/gemini-3.5-flash-lite...`.
   - *Cách xử lý:* Cập nhật `GEMINI_MODEL=gemini-3.5-flash-lite` trong `.env` (không commit `.env`) và chạy lại `.venv/bin/python src/part1_adk_tracing.py` — toàn bộ 4 example chạy thành công (`EXIT=0`), in `Scored trace_id: a9ca2bfa4aa95a0f101997ef2109207e`.
3. **GitHub Actions ban đầu bị khóa billing khi mở PR #1:**
   - *Log lỗi:* Lần chạy workflow đầu tiên (`actions/runs/48986975676`) báo `The job was not started because your account is locked due to a billing issue.`
   - *Cách xử lý:* Xử lý vấn đề billing trên tài khoản GitHub, sau đó push commit rỗng (`git commit --allow-empty`) để kích hoạt lại check `eval-gate` trên PR #1 và đạt kết quả xanh (`actions/runs/48988698467`).
4. **Endpoint Langfuse v3 công khai đã bị ngừng hoạt động (`410 LANGFUSE_V3_API_REMOVED`):**
   - *Nguyên nhân:* Khi dùng script Python kiểm tra trace/score qua `lf.api.trace.list()` / `GET /api/public/v2/scores`, Langfuse Cloud trả về HTTP `410` vì các API v3 đã sunset từ `2026-11-16`.
   - *Cách xử lý:* Chuyển sang truy vấn endpoint v2/v3 hiện hành (`GET /api/public/v2/observations` và `GET /api/public/v3/scores`) để đối chiếu đầy đủ span, attributes và score `user-feedback=1` của 4 trace CP1.

---

## 9. Tự đánh giá

| Tiêu chí (`RUBRIC.md`) | Tối đa | Tự chấm | Căn cứ đạt được |
|---|---:|---:|---|
| **C1 — Trace agent ADK (CP1)** | 10 | 10 | Hoàn thành TODO 2–7; 4 trace live trên Langfuse đủ span tool, tags/metadata, workflow multi-agent và score `user-feedback=1`; giải thích đúng `run_async()` qua `contextvars`. |
| **C2 — Release unit & baseline (CP2)** | 15 | 15 | Cài `compute_digest` đạt test công khai & ẩn biên; `v1` baseline `ds-362b073dcb` có trace; xác định đúng field yếu nhất (`priority_acc = 60.0%`), dẫn 3 trace minh họa và log lỗi immutability. |
| **C3 — Eval gate (CP3)** | 25 | 25 | Cài `decide` đủ 5 check và luật thiếu bằng chứng ưu tiên `INCONCLUSIVE`; có đầy đủ 2 log `gate` (`INCONCLUSIVE` exit 2 và `FAIL` exit 1 với `scratch/v1-temp.yaml`). |
| **C4 — Candidate & phát hành (CP4)** | 20 | 20 | Cài `decide_and_record`; `v2.yaml` tăng `score` `73.3% -> 91.7%` (`priority_acc` `60% -> 95%`), đạt `PASS` cả local CI lẫn PR #1 trên GitHub Actions; audit đủ `paused` + `promoted`. |
| **C5 — Sự cố hotfix (CP5)** | 20 | 20 | Sinh `v3-hotfix.yaml` theo MSSV, PR #2 check đỏ; audit đủ `blocked`, `override-promoted` (`INC-2601`), `rolled-back` trong `1.305s` về `v2`; báo cáo đầy đủ chuỗi bằng chứng và 2 trace bị cắt `finish_reason="length"`. |
| **C6 — Báo cáo & nộp bài** | 10 | 10 | Đúng tên file `2A202603559_NguyenTuanDung.md`, đủ 10 mục, không lộ key/PII, commit đầy đủ JSON/evidence không sửa tay. |
| **Tổng điểm chính** | **100** | **100** | |
| **B1 — Canary sticky (Bonus)** | 5 | 5 | Cài `assign` & `abort`, 4 test tự viết trong `tests/test_my_canary.py` fail nếu `assign()` không lưu sticky assignment. |
| **B2 — Drift (Bonus)** | 5 | 5 | Cài `psi`, xác định `PSI = 0.6365 -> drift`, chạy `eval --dataset peak` thấy `score` tụt `91.7% -> 83.3%` dù giữ nguyên `v2`. |

- **Điều học được nhiều nhất:** Phát hành LLM/Agent trong production không thể chỉ nhìn vào một con số điểm trung bình hay ngưỡng tuyệt đối; phải đóng gói toàn bộ `model + params + prompt + tools` thành bundle bất biến có digest, áp dụng eval gate fail-closed trước `INCONCLUSIVE` lẫn silent regression (`score_drop`), và luôn gắn trace ID với version bundle để truy vết tận gốc khi có sự cố hoặc drift dữ liệu.

---

## 10. Tài liệu tham khảo

- **Tài liệu đã dùng:**
  - Tài liệu hướng dẫn và quy định của bài lab: [README.md](../../README.md), [CHECKPOINTS.md](../../CHECKPOINTS.md), [RUBRIC.md](../../RUBRIC.md), [RULES.md](../../RULES.md), [SUBMISSION.md](../../SUBMISSION.md).
  - Langfuse Cookbook — Observability for Google ADK (được dẫn trong `src/part1_adk_tracing.py`): https://colab.research.google.com/github/langfuse/langfuse-docs/blob/main/cookbook/integration_google_adk.ipynb
  - Google ADK Docs — Handling 429 RESOURCE_EXHAUSTED & Workflow API (`google-adk==2.16.1`): https://google.github.io/adk-docs/agents/models/google-gemini/#error-code-429-resource_exhausted
  - Langfuse Public API Migration (v2 observations & v3 scores): https://langfuse.com/faq/all/deprecated-api-migration#traces
- **Công cụ AI đã dùng (theo quy định mục Sử dụng AI trong `RULES.md`):**
  - Sử dụng trợ lý AI (Antigravity) để hỗ trợ tra cứu API `google-adk` (`Workflow`/`START`), `langfuse` (`create_trace_id`, `create_score`, v2/v3 query API), kiểm tra cài đặt hàm TODO trong `src/lab/*` và `src/part1_adk_tracing.py`, viết bộ test bổ sung `tests/test_my_canary.py`, rà soát lỗi môi trường (Python 3.11, Gemini rate-limit/model deprecation) và tổng hợp cấu trúc báo cáo từ các file log/report đã chạy thực tế. Toàn bộ số liệu, trace ID, audit log và report JSON đều được sinh trực tiếp từ các lệnh CLI trên MSSV `2A202603559` và đã kiểm chứng lại.
