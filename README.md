# Procurement Agent — AI

**ИИ-платформа для поиска, анализа и сравнения государственных закупок Республики Казахстан.**

> Данные о госзакупках сложны и объёмны: вручную трудно найти подходящие тендеры и разобраться в договорах. Procurement Agent позволяет бизнесу, исследователям и гражданам задавать вопросы на естественном языке и получать ответы на основе открытых данных портала [goszakup.gov.kz](https://goszakup.gov.kz).

🇬🇧 *Procurement Agent is an AI-powered platform to search, analyze and compare public procurement contracts in Kazakhstan. See [English summary](#english) below.*

---

## Возможности

| Функция | Описание |
|---|---|
| 🔍 **Поиск тендеров** | По ключевым словам, региону, категории (товары / работы / услуги), способу закупки, сумме, датам, БИН заказчика |
| 📄 **Договоры** | Поиск заключённых договоров, карточка договора, поставщик и заказчик |
| ⚖️ **Сравнение** | Сравнение нескольких договоров: суммы, экономия от плановой цены, разброс цен |
| 📊 **Аналитика** | Разбивка по регионам и категориям, топ заказчиков и поставщиков, экономия бюджета, индекс концентрации рынка (HHI), доля закупок из одного источника |
| 🚩 **Риск-флаги** | Прозрачные индикаторы для проверки: закупка из одного источника, отсутствие экономии, расторжение договора. В карточке договора каждый флаг сопровождается объяснением. ИИ-агент находит такие договоры по запросу пользователя с помощью инструмента `find_risk_flags`. Флаги не являются доказательством нарушения. |
| 🤖 **ИИ-агент** | Чат на русском, казахском или английском. Агент сам выбирает нужные инструменты (поиск, аналитику, сравнение) и объясняет результат |

## Как это работает

```
Пользователь ──► Веб-интерфейс / REST API (FastAPI)
                        │
                        ▼
         ИИ-агент (Groq / Gemini / Claude, tool use)
                        │  вызывает инструменты
     ┌──────────────────┼───────────────────┐
     ▼                  ▼                   ▼
 search_tenders   analytics_summary   find_risk_flags ...
     │                  │                   │
     └──────────► Слой данных (DataSource) ◄┘
                   │                    │
           MockSource (демо)    GoszakupSource
                                (ows.goszakup.gov.kz/v3/graphql)
```

Подробнее — в [docs/architecture.md](docs/architecture.md).

## Быстрый старт

Нужен Python 3.11 или новее.

```bash
git clone https://github.com/didarsunnetulla/procurementagent.git
cd procurementagent
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Откройте http://localhost:8000. Документация API: http://localhost:8000/docs

По умолчанию приложение работает на **демо-данных** (`data/sample_data.json`): 120 тендеров и 50 договоров. Все организации и БИН в них вымышленные. Ключи для запуска не нужны.

### Подключение ИИ

Агент работает с одной из трёх моделей. Добавьте в `.env` один из ключей:

```
# Groq: бесплатно, без карты. Ключ из https://console.groq.com (начинается с "gsk_")
GROQ_API_KEY=gsk_...
OPENAI_MODEL=openai/gpt-oss-120b

# Google Gemini: ключ из https://aistudio.google.com (начинается с "AQ." или "AIza")
GEMINI_API_KEY=AQ....
GEMINI_MODEL=gemini-flash-latest

# или Anthropic Claude: ключ из https://console.anthropic.com
ANTHROPIC_API_KEY=sk-ant-...
LLM_MODEL=claude-sonnet-5-5
```

Если задано несколько ключей, порядок такой: Groq, затем Gemini, затем Claude. Выбрать явно можно через `LLM_PROVIDER=openai|gemini|anthropic`. Режим `openai` работает с любым OpenAI-совместимым API (Groq, OpenRouter, OpenAI): адрес задаётся в `OPENAI_BASE_URL`.

Без ключа агент работает в базовом режиме: распознаёт регион, категорию и сумму по простым правилам.

### Подключение реальных данных goszakup.gov.kz

1. Получите токен доступа к Унифицированным сервисам (OWS) портала госзакупок. Порядок получения указан на портале goszakup.gov.kz.
2. В `.env`:
   ```
   DATA_SOURCE=goszakup
   GOSZAKUP_TOKEN=ваш_токен
   ```
3. Сверьте названия полей в `app/goszakup/queries.py` с актуальной схемой на https://ows.goszakup.gov.kz/help. При изменениях API правки нужны только в `queries.py` и `client.py`.

### Docker

```bash
docker compose up --build
```

## REST API

| Метод | Путь | Назначение |
|---|---|---|
| GET | `/api/tenders?q=&region=&category=&min_amount=&date_from=` | Поиск тендеров |
| GET | `/api/tenders/{id}` | Карточка тендера |
| GET | `/api/contracts?q=&supplier_bin=&customer_bin=` | Поиск договоров |
| GET | `/api/contracts/{id}` | Карточка договора: экономия, риск-флаги с объяснением, тендер, ссылка на источник |
| GET | `/api/compare?ids=5004,5010` | Сравнение договоров |
| GET | `/api/analytics?region=&category=` | Сводная аналитика |
| POST | `/api/agent/chat` | Чат с ИИ-агентом `{"message": "...", "history": []}` |

Пример:

```bash
curl -X POST localhost:8000/api/agent/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Какие договоры на ремонт дорог больше 100 млн? Кто основные поставщики?"}'
```

## Структура проекта

```
procurement-agent/
├── app/
│   ├── main.py              # FastAPI: REST API и раздача веб-интерфейса
│   ├── config.py            # настройки из .env
│   ├── models.py            # единые модели Tender / Contract
│   ├── goszakup/
│   │   ├── base.py          # интерфейс источника данных
│   │   ├── client.py        # клиент OWS API goszakup.gov.kz (GraphQL)
│   │   ├── queries.py       # GraphQL-запросы
│   │   └── mock.py          # демо-источник
│   ├── services/
│   │   ├── analytics.py     # сводки, HHI, экономия, риск-флаги
│   │   └── compare.py       # сравнение договоров
│   └── agent/
│       ├── agent.py         # цикл ИИ-агента и базовый режим
│       └── tools.py         # инструменты агента
├── web/index.html           # веб-интерфейс
├── data/sample_data.json    # демо-данные (вымышленные)
├── scripts/generate_sample_data.py
├── eval/                # оценка ИИ: кейсы, скрипт, результаты
├── agent-logs/          # сессии с агентом
├── tests/
└── docs/architecture.md
```

## Оценка ИИ-функции

23 тестовых вопроса (`eval/cases.json`): поиск, аналитика, сравнение и риск-флаги на русском, английском и казахском. Эталонные ответы считаются кодом из демо-данных. Для каждого вопроса проверяется:

- **tool** — агент вызвал нужный инструмент;
- **args** — передал правильные фильтры (регион, категория, сумма, БИН);
- **answer** — в ответе есть верные факты (номера записей, количества, экономия);
- **faithful** — в ответе нет выдуманных номеров тендеров или договоров.

```bash
python eval/run_eval.py --mode fallback   # базовый режим по правилам (baseline)
python eval/run_eval.py --mode llm        # ИИ-агент, нужен GROQ_API_KEY, GEMINI_API_KEY или ANTHROPIC_API_KEY
```

Оценку можно запустить и на GitHub, без установки. Добавьте секрет `GROQ_API_KEY` (или `GEMINI_API_KEY`) в Settings → Secrets and variables → Actions, затем откройте Actions → «LLM evaluation» → Run workflow. Результаты сохранятся в `eval/results/`.

| Режим | Pass rate | Tool | Args | Answer | Faithful | ru | en | kk |
|---|---|---|---|---|---|---|---|---|
| Базовый (правила), 23 вопроса | 39.1% | 73.9% | 47.8% | 52.2% | 52.2% | 56.2% | 0% | 0% |
| **ИИ-агент (Groq, gpt-oss-120b)**, 20 вопросов до `find_risk_flags` | **100%** | 100% | 100% | 100% | 100% | 100% | 100% | 100% |

Результат ИИ-агента получен до добавления инструмента `find_risk_flags` и кейсов r01–r03; прогон на 23 вопросах нужно повторить (см. DECISIONS.md, D13). На 20 вопросах агент ответил правильно на все и ни разу не выдумал номер тендера или договора. Базовый режим не справляется с английским, казахским и сравнением договоров. Набор небольшой (20 вопросов), и два исправления в самой системе оценки сделаны после первого прогона; оба описаны в [DECISIONS.md](DECISIONS.md) (E9, E10). Исходный результат первого прогона сохранён в `eval/results/archive/`.


Подробные результаты и ответы модели лежат в `eval/results/`. Пересчитать сохранённые ответы без обращения к модели: `python eval/run_eval.py --rescore llm`.

## Тесты

```bash
pytest -q
```

## Процесс разработки с агентом

| Файл | Содержание |
|---|---|
| [PLAN.md](PLAN.md) | План и распределение задач |
| [AGENTS.md](AGENTS.md) | Инструкции для ИИ-агента |
| [DECISIONS.md](DECISIONS.md) | Решения и ошибки агента |
| [agent-logs/](agent-logs/) | Ключевые сессии с агентом |
| [REFLECTION.md](REFLECTION.md) | Рефлексия команды |

## Используемые компоненты

- [FastAPI](https://fastapi.tiangolo.com), [Uvicorn](https://www.uvicorn.org), [Pydantic](https://docs.pydantic.dev), [httpx](https://www.python-httpx.org): веб-сервер и HTTP;
- [OpenAI Python SDK](https://github.com/openai/openai-python): клиент для OpenAI-совместимых API (по умолчанию [Groq](https://groq.com), модель gpt-oss-120b);
- [Google GenAI SDK](https://github.com/googleapis/python-genai): модель Gemini;
- [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python): модель Claude, второй вариант;
- [pytest](https://pytest.org): тесты;
- Унифицированные сервисы (OWS API) портала [goszakup.gov.kz](https://goszakup.gov.kz): источник реальных данных.

## Дорожная карта

- [ ] Кэширование и локальная база (PostgreSQL) для быстрых запросов по истории
- [ ] Семантический поиск по описаниям лотов (эмбеддинги)
- [ ] Планы закупок и реестр недобросовестных поставщиков
- [ ] Уведомления о новых тендерах по подписке (Telegram, email)
- [ ] Интерфейс на казахском языке
- [ ] Интеграция с другими площадками (zakup.sk.kz, fms.ecc.kz)

## Ограничения

- Риск-флаги — это повод для проверки, а не вывод о нарушении.
- Ответы ИИ нужно сверять с первоисточником на goszakup.gov.kz.

## Лицензия

MIT. См. [LICENSE](LICENSE).

---

<a name="english"></a>
## English summary

Government procurement data is complex and hard to analyze manually. **Procurement Agent** lets businesses, researchers and citizens search tenders, inspect and compare contracts, and get analytics (regional and category breakdowns, top suppliers, budget savings, market concentration, transparent risk flags) through a web UI, a REST API and an AI agent that uses tools over the data.

- Runs out of the box on a fictional demo dataset. No keys are needed.
- Set `GROQ_API_KEY` (free), `GEMINI_API_KEY` or `ANTHROPIC_API_KEY` to enable the LLM agent.
- Set `DATA_SOURCE=goszakup` and `GOSZAKUP_TOKEN` to use live data from the goszakup.gov.kz OWS API.

Quick start: `pip install -r requirements.txt && uvicorn app.main:app --reload`, then open http://localhost:8000.
