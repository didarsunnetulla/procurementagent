# Project Plan: Procurement Agent AI

## 1. Project Goal

Our goal is to create an AI assistant for public procurement in Kazakhstan.

The system will help users find tenders, compare contracts, analyze prices and identify risk flags.

## 2. Project Architecture

User → Web Interface → FastAPI → AI Agent → Tool Calling → Dataset → Answer

## 3. Development Plan
## General Project Plan

1. Problem Definition
   - Identify problems in public procurement in Kazakhstan.
   - Define the project goal and user needs.

2. Project Planning
   - Design the system architecture.
   - Divide tasks between team members.

3. Data Preparation
   - Prepare demo data with tenders and contracts.

4. Backend Development (Didar)
   - Create the REST API using Python and FastAPI.
   - Develop tools for search, analytics and comparison.

5. AI Integration (Didar)
   - Connect GPT-OSS 120B through Groq API.
   - Implement tool calling and fallback mode.

6. Frontend Development (Nariman)
   - Build the website using HTML, CSS and JavaScript.
   - Add filters, contract details and risk flags.

7. Testing and Evaluation (Aimen)
   - Write automated tests using Pytest.
   - Evaluate AI answers.
   - Compare LLM and fallback results.
   - Find and fix errors.

8. Project Integration (All Members)
   - Merge team branches into main.
   - Run automated CI tests using GitHub Actions.

9. Deployment (Aimen)
   - Deploy the application on Render.
   - Check public access to the website.

10. Future Improvements
    - Connect real public procurement data.
    - Expand the evaluation dataset.
    - Improve accuracy, security and performance.

| Step | Task | Responsible |
|---|---|---|
| 1 | Define the problem and project goal | All team members |
| 2 | Prepare the dataset | Didar |
| 3 | Build the backend using Python and FastAPI | Didar |
| 4 | Connect the AI model and create tools | Didar |
| 5 | Build the website using HTML, CSS and JavaScript | Nariman |
| 6 | Add search, analytics and contract comparison | Nariman |
| 7 | Write automated tests using Pytest | Aimen |
| 8 | Evaluate AI answers and fix errors | Aimen |
| 9 | Merge all parts using GitHub | All team members |
| 10 | Deploy the website on Render | Aimen |

## 4. AI Model

We will use an existing language model through Groq API. We will use tool calling to connect the AI agent with procurement data.

We will also create a rule-based fallback mode.

## 5. Evaluation

We will check:

- Correct tool selection.
- Correct tool parameters.
- Correct answers.
- Faithfulness to the dataset.
- Differences between the AI agent and the baseline.

Our target is at least 80% pass rate and 100% faithfulness on the test dataset.

## 6. Expected Result

A working website where users can search, compare and analyze public procurement data using natural language.

## 7. Future Improvements

- Connect real government procurement data.
- Add more test questions.
- Improve multilingual support.
- Improve website security and performance.
