# REFLECTION.md

## Facts (from the project history)
- **What we gave to the agent:** the architecture and the whole first version of the code (API, web interface, AI agent, client for the procurement API, demo data), tests, the evaluation system, Docker, CI and first drafts of the documents.
- **What the agent did on its own:** it ran the tests and the server, took screenshots of the interface and checked them. It found and fixed a number formatting bug (E1) and an empty gold answer in a test case (E2).
- **Where the agent made mistakes or had limits:** E1–E6 and E11 in DECISIONS.md. The main ones: the fields of the real goszakup API are not checked, and the code was written before the plan.
- **Evaluation results:** 23 questions (20 search, analytics and compare questions plus 3 risk-flag questions). The rule-based baseline gets 39.1%. The AI agent (Groq, gpt-oss-120b) gets 95.7%: it answered all questions correctly but in one comparison question (c02) it did not call the compare tool. On the first 20 questions the first run showed 60%, but most of the difference was bugs in the evaluation itself (E9, E10). Before Groq we tried Gemini, but Google closed free access for our project (E8).

## What we gave to the agent and why
We gave the agent most of the coding: the API, the interface, the AI agent, tests and the first drafts of the documents. It writes code fast, and the course is about working with an AI agent. Each of us also used the agent in our own part: Didar for the AI agent and the evaluation, Nariman for the API and the interface, Aimen for tests and quality checks.

We kept the decisions for ourselves. We chose the topic, the parts of the work, the LLM provider and when to push code. We also kept everything the agent could not do from its environment: getting API keys, running the evaluation with live models on GitHub Actions and checking the app in the browser by hand.

## Where the agent failed
- **Live APIs.** The agent could not call Gemini or Groq from its environment. Every live check was run by a person, and the agent only read the results.
- **Evaluation numbers.** The first Groq run showed 60%. The agent first took this as model errors. When we read the real answers, we saw that most "errors" were in the checker: the model wrote IDs with a different dash symbol (E9), and one test case had a wrong gold answer (E10).
- **Real procurement API.** The GraphQL field names were written from the documentation and are still not checked, because we have no token (E3).
- **Input checks.** The first version did not check wrong input. `limit=-5` returned almost all records, and a wrong tool argument broke the chat with error 500 (E11). The tests did not find this because they used only correct data.
- **Small code mistakes.** In the tests, the agent forgot an import and removed a needed import. The automated tests found both.

Each of these took from a few minutes to one work session to fix. The evaluation bugs took the most time, because we had to read every answer.

## What we would do differently
- Write PLAN.md before the code, as the course asks.
- Agree on who does which part at the very start, and bring all members in from day one.
- Check which free AI APIs really work before writing code for them.
- Start testing and evaluation earlier, and test wrong input, not only correct input.
- Try to get the goszakup API token early, so the product can be checked on real data.
- Write some evaluation questions ourselves, not only questions made by the agent.

## What we think about the tools
We used Claude (Didar on the paid Claude Pro plan, Nariman in Claude Code) and GitHub Copilot (Aimen). For the AI feature of the product we use the free Groq plan, because Gemini stopped working for free and the Anthropic API is paid.

What helped: the agent does a lot of work fast. It writes code, runs tests, checks the interface and writes documents. It is also useful when it says that it is not sure, for example about an API field or a web address.

What got in the way: the agent does not know what is not in the repository, for example who does which part. It cannot reach some services from its environment. Its results look correct even when they are not, so we always have to check them.

We would work this way again, but we would always check the agent's results and make sure that each of us can explain every part of the code.

## Personal sections

### Participant 1 — Didar Sunnetulla (AI agent and evaluation)

We built the project together with an AI agent (Claude). I gave the tasks and made the decisions, and the agent wrote the code, ran it and checked it. First I described the project topic, and we got the first working version: the API, the interface, the AI agent and the demo data. Then I gave the agent the course requirements. We compared the project with them together and added what was missing: the AI evaluation and the documents.

Our division of work was clearest in the evaluation. I got the keys, started the runs on GitHub Actions and brought the results, and the agent analyzed them. The first run gave 60%. We looked at the answers themselves and saw that the model answered correctly, but the check was wrong: the model wrote the IDs with a different dash symbol. One more "failure" was a mistake in the test question itself. After the fixes we got 100% against 40% for the mode without AI. My main lesson: you cannot trust evaluation numbers until you look at the answers themselves.

There were also problems. The agent could not check the code with live APIs (Gemini, Groq) because they are not reachable from its environment, so I ran every check myself. Gemini did not work: Google closed free access for our project. We found a free replacement, Groq, and the agent changed the code for it.

What I would do differently: I would start earlier and write PLAN.md before the code, as the course asks. First I would check which free APIs really work, instead of learning it after the first run. I would bring the other members in from the start, not at the end.

What I think about the tools: the agent speeds up the work a lot. What would take weeks by hand, we did in a few days. But it does not replace understanding. You need to check what it did and be able to explain every part of the code yourself. I will keep working this way, but with the habit of checking the result instead of taking it on trust.

### Participant 2 — Nariman Kuzeubai (product: API, services, interface)

My part of the project is the product: the REST API (`app/main.py`), the analytics and comparison services (`app/services/`) and the web interface (`web/index.html`). I worked with the Claude Code agent in a cloud session. I decided which part to do and how to push the code. The agent wrote the code, ran the tests and checked the interface in a browser. Then I looked at the result and decided what to do next.

The main thing I made is the contract card. Before, the list showed only the amount. Now a click on the contract number opens a card: savings against the planned price, risk flags, the linked tender and a link to the source. Each risk flag has an explanation of why it is worth checking. The texts are neutral: a flag is a reason to check, not an accusation. A separate test checks this.

The agent was not perfect. From a screenshot, it noticed by itself that the contract number broke into three lines, and it fixed this. The agent did not know the address of the contract page on goszakup.gov.kz. It did not guess the address. It made a link to the tender announcement instead (D15). But this address is not checked on the live portal either, because we have no API token. Later, when we checked the whole project, we found two bugs that the agent missed in the first version: `limit=-5` returned almost all records, and a wrong tool argument broke the chat with error 500 (E11). The tests did not catch them, because they checked only correct data.

What I would do differently: at the start I would agree with the team on who does which part. In the first session the agent had to ask me about it, because the repository did not show it. I would also check the API with wrong data from the start, not only with normal data. And I would try to get the goszakup token earlier, because without it we do not know how the product works on real data.

What I think about the tools: the agent does a lot of work fast: the API, the interface, tests and documents. But it does not know what is not in the repository, for example who does which part or the address of a page on the portal. It is good when it says that it is not sure. Its results must be checked. I will keep working this way, but with this habit.

### Participant 3 — Aimen Amanzhol (Software Quality Assurance and AI Evaluation)

My main responsibility was software testing, frontend reliability, and AI evaluation. I used GitHub Copilot Agent to generate automated tests, investigate errors, and improve the existing code. I reviewed its changes, ran tests, checked the application manually in the browser, and managed my contributions through a separate Git branch.

The agent was useful, but its code was not always correct. For example, it forgot to import pytest and accidentally removed a required import while fixing provider compatibility tests. These problems were identified through automated testing. This experience showed me why AI-generated code requires human supervision.

One of my most important contributions was investigating the AI evaluation results. The initial GPT-OSS 120B score was 65%. During the investigation, we identified a problem with Unicode hyphens in procurement identifiers. After correcting the evaluation parser and rescoring the same saved responses, the result reached 95%, while the fallback score remained 35%. This was an improvement in evaluation accuracy rather than model performance.

By the end of my testing work, all 48 automated tests passed. I also documented my contributions, experimental results, and limitations in QA_REPORT.md.

If I were to repeat this project, I would start testing earlier, define evaluation criteria more carefully, and consider API rate limits from the beginning. I found GitHub Copilot useful for accelerating development, but I learned that its output should never be accepted without verification.
