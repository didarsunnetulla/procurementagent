# REFLECTION.md

> **Это заготовка.** Разделы с пометкой ✍️ пишет каждый участник сам, своими словами: о них спросят лично на защите. Агент заполнил только раздел «Факты», и его можно проверить по DECISIONS.md и agent-logs/.

## Факты (заполнено по истории работы)
- **Что делегировали агенту:** архитектуру и весь первый вариант кода (API, интерфейс, ИИ-агент, клиент API госзакупок, демо-данные), тесты, систему оценки, Docker, CI, черновики документов.
- **Что агент сделал сам без подсказок:** запускал тесты и сервер, делал скриншоты интерфейса и проверял их, нашёл и исправил ошибку форматирования (E1) и пустой эталон в тестовом кейсе (E2).
- **Где агент ошибся или был ограничен:** E1–E6 в DECISIONS.md. Главное: поля реального API не проверены, а код написан до плана.
- **Результаты оценки:** базовый режим 40%, ИИ-агент (Groq, gpt-oss-120b) 100% на 20 вопросах. Первый прогон показал 60%, но разница оказалась ошибками системы оценки (E9, E10). До Groq пробовали Gemini: Google закрыл бесплатный доступ (E8).

## ✍️ Что мы делегировали и почему
*(Почему отдали агенту именно это? Что оставили себе?)*

## ✍️ Где агент не справился
*(Ваши собственные случаи: что агент сделал не так, как вы это поняли, сколько времени ушло на исправление.)*

## ✍️ Что сделали бы иначе
*(Например: написать PLAN.md до кода, раньше получить токен API, раньше начать оценку.)*

## ✍️ Что думаем об инструментах
*(Платный или бесплатный и почему; что удобно, что мешает; стали бы вы так работать дальше.)*

## ✍️ Личные разделы
### Участник 3 — Aimen Amanzhol (Software Quality Assurance and AI Evaluation)

My main responsibility was software testing, frontend reliability, and AI evaluation. I used GitHub Copilot Agent to generate automated tests, investigate errors, and improve the existing code. I reviewed its changes, ran tests, checked the application manually in the browser, and managed my contributions through a separate Git branch.

The agent was useful, but its code was not always correct. For example, it forgot to import pytest and accidentally removed a required import while fixing provider compatibility tests. These problems were identified through automated testing. This experience showed me why AI-generated code requires human supervision.

One of my most important contributions was investigating the AI evaluation results. The initial GPT-OSS 120B score was 65%. During the investigation, we identified a problem with Unicode hyphens in procurement identifiers. After correcting the evaluation parser and rescoring the same saved responses, the result reached 95%, while the fallback score remained 35%. This was an improvement in evaluation accuracy rather than model performance.

By the end of my testing work, all 48 automated tests passed. I also documented my contributions, experimental results, and limitations in QA_REPORT.md.

If I were to repeat this project, I would start testing earlier, define evaluation criteria more carefully, and consider API rate limits from the beginning. I found GitHub Copilot useful for accelerating development, but I learned that its output should never be accepted without verification.____
### Участник 1 — Didar Sunnetulla (ИИ-агент и оценка)

Проект мы делали вместе с ИИ-агентом (Claude). Я ставил задачи и принимал решения, агент писал код, запускал его и проверял. Начали с того, что я описал тему проекта, и мы получили первую рабочую версию: API, интерфейс, ИИ-агента и демо-данные. Потом я дал агенту требования курса, мы вместе сверили с ними проект и добавили то, чего не хватало: оценку ИИ и документы.

Лучше всего наше разделение труда было видно на оценке. Я получал ключи, запускал прогоны на GitHub Actions и приносил результаты, а агент их разбирал. Первый прогон дал 60%. Мы посмотрели на сами ответы и увидели, что модель отвечала правильно, а ошибка была в проверке: модель писала номера через другой символ дефиса. Ещё один «провал» оказался ошибкой в самом тестовом вопросе. После исправлений вышло 100% против 40% у режима без ИИ. Главный вывод для меня: цифрам оценки нельзя верить, пока не посмотришь на сами ответы.

Были и трудности. Агент не мог сам проверить код с живыми API (Gemini, Groq), потому что из его среды они недоступны, поэтому каждую проверку запускал я. С Gemini не получилось: Google закрыл бесплатный доступ для нашего проекта. Мы нашли бесплатную замену, Groq, и агент переделал под неё код.

Что сделал бы иначе: начал бы раньше и написал бы PLAN.md до кода, как требует курс. Сначала проверил бы, какие бесплатные API реально работают, а не узнавал бы это после первого прогона. Остальных участников подключил бы с самого начала, а не в конце.

Что думаю об инструментах: агент сильно ускоряет работу: то, что вручную заняло бы недели, мы сделали за несколько дней. Но он не заменяет понимание. Нужно проверять, что он сделал, и уметь объяснить каждую часть кода самому. Работать так я буду и дальше, но с привычкой проверять результат, а не принимать его на веру.

### Участник 2 — Nariman Kuzeubai (продукт: API, сервисы, интерфейс)
*(Пишет сам участник.)*


