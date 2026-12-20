# QA Report: Aimen Amanzhol's Project Contributions

## Scope and Attribution

This report summarizes Aimen Amanzhol's QA and reliability contributions as evidenced by Git history and the repository's recorded evaluation artifacts. The project is a FastAPI application for searching, analyzing, and comparing Kazakhstan procurement tenders and contracts, with a browser UI and a tool-using AI agent.

## Automated Test Coverage

Aimen added tests at several application boundaries:

- **API:** The project already had `TestClient` coverage for health, tender category filters, contract amount filtering, contract details/comparison, analytics, fallback chat, and a missing contract. Aimen's commit `28d0b4d` added four focused API tests: tender and contract result limits, invalid search inputs (over-limit and nonnumeric amount), tender detail plus not-found behavior, and invalid tender IDs. These additions extend existing project coverage; they are not the source of all API tests listed here.
- **Business logic and financial analytics:** unit tests for tender totals, medians, regional/category/status breakdowns, contract spend and savings, supplier concentration (HHI), single-source share, risk flags, and contract-comparison insights.
- **AI agent and evaluation framework:** tests for tool specifications and argument validation, unknown/missing tool cases, mocked tool-use exchanges, step limits, fallback behavior, nonempty ground truth, exact answer checks, and hallucinated identifiers.
- **Provider compatibility:** after provider selection became explicit, tests use mocked settings to select Anthropic or Gemini deterministically rather than relying on local environment configuration. This is test compatibility work; it does not claim Aimen authored the provider integrations.

The supplied historical test result is **48 passed in 2.99 seconds**; that timing was not found in the checked-in QA artifacts inspected for this report. A fresh verification run on 2026-12-14 completed with **48 passed in 3.79 seconds**. Runtime varies by environment; both figures report the same test count.

## Manual Browser Testing

Aimen manually checked the local application in a browser on December 14, 2026. These were observed manual checks, not automated browser tests:

- The local application started successfully.
- Tender search with regional filtering returned four repair tenders in Almaty.
- Searching for `zzzz999999` displayed an empty-results state.
- The analytics dashboard displayed 120 tenders and 50 contracts.
- Manual contract comparison displayed an average amount of 35,223,500 KZT.
- After the local server was stopped, the UI displayed its network-error handling state.
- A live Groq chat request for repair tenders in Almaty returned a response successfully.

Separately, the project log `agent-logs/2026-12-12_01_build.md` records an initial-build Playwright smoke check: screenshots were taken of the tenders tab, analytics tab, and chat, with no JavaScript errors observed. That earlier log is project-level QA evidence, not attributed here to Aimen. The December 14 manual checks and earlier smoke check do not establish comprehensive cross-browser, mobile/responsive, accessibility, live procurement API, or live-provider reliability testing; the Groq observation is a single successful chat request. Aimen's frontend changes are separately evidenced by commit `5bc7cc2`.

## AI Evaluation Results

The saved LLM evaluation covers **20 cases** across Russian, English, and Kazakh, with search, analytics, and comparison tasks. The evaluated model is Groq GPT-OSS 120B; results identify it as `openai/gpt-oss-120b` through the OpenAI-compatible provider interface.

| Measurement | Fallback | GPT-OSS 120B |
|---|---:|---:|
| Original evaluation | 35% | 65% |
| Offline rescore after parser correction | 35% | 95% |

The original result snapshots are preserved under `eval/results/archive/2026-12-14_pre-hyphen-fix_*`. The corrected result files are `eval/results/fallback.json` and `eval/results/llm.json`. Offline rescoring reused the saved answers; it made no new model requests and did not change expected answers or evaluation criteria.

The cause of the LLM score correction was an evaluator defect: procurement IDs containing Unicode dash characters were not recognized by an ASCII-hyphen-only regular expression. The evaluator now normalizes Unicode hyphen variants before extracting IDs. This changes measurement, not model behavior. In particular, the increase from 65% to 95% is **not evidence of improved model performance**; it is the corrected score for the same stored responses. The fallback score remained 35%.

## Remaining Failures and Limitations

- **s02 remains the one failed GPT-OSS case.** The stored response contains two of the three IDs in the evaluator's gold set. The query substring `охран` also matches `здравоохранения` in customer names, causing broad substring-based search to include unrelated records in the gold set. The response itself notes an irrelevant software tender, but misses another ID expected by that gold set. This exposes a search-relevance and evaluator-ground-truth limitation; it is not an identifier-normalization failure.
- The 20-case evaluation is a small sample over fictional demo data. Its scores should not be generalized to production traffic or other models.
- Search scoring is based on identifier overlap and a minimum-hit threshold; it does not fully judge semantic relevance. Comparison scoring checks whether all expected contract IDs appear, not whether every financial conclusion is correct. The faithfulness check also only detects record identifiers outside the gold set.
- The saved GPT-OSS run records **zero API errors**, so no result in this 20-case run is identified as a rate-limit failure. Provider rate limits can still affect future live runs; API exceptions are tracked separately and should not be interpreted as model answer failures.
- Browser evidence is smoke-level only, as described above. Project logs also record that live provider and procurement API access was unavailable during earlier testing, so automated mocks and saved evaluations do not establish live-service reliability.

## Git References

Aimen-authored commits in the current Git history substantiate the contributions summarized here:

- `28d0b4d` — API tests for input validation and tender search.
- `6f2fefc` — unit tests for procurement analytics and contract comparison.
- `d637242` — AI-agent and evaluation-framework tests.
- `5bc7cc2` — frontend reliability improvements and AI-provider test compatibility.
- `e96fc87` — Unicode identifier parsing correction and offline rescoring.

Provider integrations were contributed separately by Didar Sunnetulla: `8f4fc91` adds Google Gemini support, and `1e39407` adds the OpenAI-compatible provider used for Groq GPT-OSS. Aimen's provider-related contribution documented above is compatibility of the tests and frontend with the multi-provider configuration, not authorship of those integrations.
