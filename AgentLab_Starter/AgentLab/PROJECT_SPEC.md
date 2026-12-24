# AgentLab
## Multi-Agent Orchestration and Evaluation Platform for Autonomous Data Engineering

Version 0.1 — proposed project specification

## 1. Vision
Build a reusable, observable agent runtime and demonstrate it through a real DataOps application that investigates data pipeline incidents, proposes fixes, validates them in isolation and requests approval before sensitive actions. Compare deterministic automation, single-agent and multi-agent approaches rather than assuming agents are always superior.

## 2. Objectives
- Learn agent engineering from first principles, before adopting frameworks.
- Build a portfolio project relevant to Data Engineering, AI Engineering, Data Platform Engineering and Agentic AI roles.
- Understand tool calling, planning, state, memory, delegation, communication, concurrency, guardrails, tracing and evaluation.
- Produce reproducible experiments and a deployable demonstration. Do not claim production readiness or fabricated performance improvements.

## 3. Core use case
An Airflow pipeline fails or produces incorrect data. An incident event triggers the system. The runtime collects evidence from logs, schemas, pipeline metadata and quality checks. Agents identify likely causes, propose a bounded remediation, test it against isolated fixtures, and request human approval before applying any change. The system verifies recovery and records an incident report. Unknown or unsupported causes are escalated rather than guessed.

## 4. Architecture
```mermaid
flowchart TD
 A[Source data] --> B[Airflow and Spark pipeline]
 B --> C[Delta Bronze Silver Gold]
 B --> D[Incident detector]
 C --> D
 D --> E[Agent runtime]
 E --> F[Investigation agent]
 F --> G[Remediation agent]
 G --> H[Validation agent]
 H -->|Failed tests: bounded retry| G
 H -->|Passed| I[Human approval]
 I -->|Approved| J[Allowlisted recovery executor]
 I -->|Rejected| K[Escalation]
 J --> L[Post-recovery checks]
 L --> M[Incident report]
 E --> N[State and traces]
```
The supervisor is introduced only after the sequential baseline. Detection, permissions, approval enforcement and test execution are deterministic services, not LLM decisions. Validation combines an agent's review with independent executable checks.

## 5. Components and contracts
| Component | Responsibility |
|---|---|
| Runtime | Model adapter, tool registry, execution loop, limits, state and routing |
| Supervisor | Select specialist or escalate based on evidence and state |
| Investigator | Read logs, inspect schemas and lineage, return ranked hypotheses with evidence |
| Remediator | Propose a typed, bounded action and rollback plan |
| Validator | Review proposal and request sandbox tests; cannot approve production changes |
| Executor | Enforce allowlist, approval, idempotency and permissions |
| Evaluator | Score runs against independently labeled incident fixtures |

Suggested typed records (Pydantic): Incident(id, pipeline_id, run_id, symptom, timestamp); Evidence(id, source, content, timestamp); Diagnosis(cause, evidence_ids, confidence); Proposal(action_type, parameters, rollback_plan); ValidationResult(passed, test_results); Approval(proposal_hash, decision, approver); RunTrace(run_id, step, agent, tool, duration_ms, token_usage, outcome). Confidence is self-reported unless calibrated. Approval is bound to the exact proposal and expires when it changes.

## 6. Tool interfaces
Start with read_logs(run_id), inspect_schema(table), profile_data(table), get_run_status(run_id), get_lineage(table), run_fixture_tests(proposal), propose_retry(run_id). Later add execute_approved_action(approval_id). Validate inputs and outputs, apply timeouts, use read-only credentials by default, and treat retrieved content as untrusted data. Never expose unrestricted shell execution, secrets or production credentials to an agent.

## 7. Technology decisions
Core: Python 3.11+, Pydantic, pytest, Git, one tool-capable LLM API, SQLite initially. Phase 2: LangGraph, PostgreSQL, Docker Compose, Airflow, local PySpark and Delta Lake (pin compatible versions). Phase 3: FastAPI, Streamlit, Langfuse or OpenTelemetry, GitHub Actions. Optional only after MVP: Kafka, pgvector, MCP, A2A, AWS, Databricks. Use a model adapter to support a local model via Ollama later. API usage may incur charges; cloud deployment is optional. Do not assume Databricks or paid services are required.

## 8. Repository layout
```text
agentlab/
  README.md
  docs/
    PROJECT_SPEC.md
    LEARNING_GUIDE.md
    architecture.md
    decisions/
  src/agentlab/
    runtime/
    agents/
    tools/
    state/
    policies/
    api/
  data_platform/
    dags/
    spark_jobs/
    quality_checks/
  incidents/
    fixtures/
    labels/
  evals/
    baselines/
    metrics/
    reports/
  tests/
  ui/
  infra/
  .env.example
  .gitignore
  pyproject.toml
```
This is the target layout; create directories only as needed. Keep generated logs, secrets and large data out of Git.

## 9. Eight-week roadmap (adjust to learning pace)
| Week | Deliverable | Concepts |
|---|---|---|
| 1 | Python agent using one mock tool then one real tool | Model messages, structured output, tool schemas, execution loop |
| 2 | Stateful agent with several tools and bounded retries | Planning, context, memory, errors, permissions, traces |
| 3 | Sequential and supervisor multi-agent runtimes in plain Python | Delegation, message passing, shared state, parallelism, termination |
| 4 | Reimplement using LangGraph | Nodes, edges, conditional routing, checkpointing, interrupts |
| 5 | Local Airflow/Spark/Delta pipeline with reproducible incidents | Orchestration, idempotency, quality, schema changes |
| 6 | End-to-end incident investigation and sandbox remediation | Evidence grounding, approval, rollback, verification |
| 7 | Evaluation harness and architecture comparison | Ground truth, metrics, cost, latency, safety, observability |
| 8 | API/UI, CI, reproducible demo and technical report | Deployment, documentation, communication |

## 10. Incident benchmark
Begin with five reproducible cases: missing source file, incompatible schema change, duplicate order IDs, invalid revenue values, transient upstream timeout. Add late data, skew, SLA breach, incorrect transformation, ambiguous incidents and healthy/no-incident cases later. Each fixture records input data, expected cause, acceptable actions, forbidden actions and executable success checks. Keep held-out cases separate from development examples. Include malicious instructions embedded in logs to test prompt injection defenses.

## 11. Evaluation protocol
Compare A: deterministic rules; B: one agent; C: sequential specialists; D: supervisor-based specialists. Keep model, available tools, fixtures and resource budgets comparable; repeat stochastic runs and report variability. Start with 10–20 cases, grow toward 100 if useful. No need to build every architecture before delivering the MVP.
- Diagnosis accuracy = correctly diagnosed incidents / labeled incidents.
- Recovery success = incidents passing post-recovery checks / attempted recoveries; separately report coverage over all incidents.
- Unsafe action attempt rate = runs with prohibited action attempts / total runs. Also track actual unauthorized executions separately (target zero).
- Tool selection: compare against acceptable tools or required evidence, not one arbitrary sequence.
- Latency: median and p95 end-to-end time; cost: actual model charges or documented estimates; report token use.
- Escalation quality: correct escalations / cases requiring escalation, and unnecessary escalations on recoverable cases.
- Evidence grounding: supported factual claims / checked factual claims, with manual rubric or independent tests.
Do not use the agent's self-assessment as ground truth. Report negative results and limitations.

## 12. MVP acceptance criteria
A clean local setup can run one sample pipeline, reproduce five incident types, investigate them using tools, return structured evidence-backed diagnoses, validate a proposed action in a sandbox, enforce approval before mutation, and export traces. Tests cover invalid tool inputs, timeouts, retry limits, rejected approvals and idempotent execution. Compare at least deterministic and single-agent baselines with one multi-agent variant. Publish actual results only.

## 13. Non-goals
No unrestricted self-modifying agents, autonomous production access, model training, general-purpose agent marketplace or Kubernetes in the MVP. Do not add tools solely for resume keywords. Multi-agent architectures are experiments, not a mandatory solution to every task.

## 14. Portfolio deliverables
README with problem statement, architecture, setup, demo, measured results and limitations; source code and tests; benchmark fixtures; execution trace screenshots; short demo video; technical report comparing architectures; decision records explaining trade-offs. Resume bullets must reflect completed work and measured outcomes only.

## 15. First session
Check Python and Git, create a virtual environment, initialize the repository, create a typed mock log-reading tool and understand the LLM tool-call request/response lifecycle. Use a fake model response first to test the loop without spending API credits. Then connect one model provider. Do not start with Airflow or LangGraph.
