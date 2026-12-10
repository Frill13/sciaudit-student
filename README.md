# SciAudit Student — проверка научных утверждений

Проект сравнивает ручную разметку, однопроходную LLM и многошагового агента на двух статьях:

- **SCORE** (`SCORE_2025`) — development;
- **Flaw or Artifact?** (`FLAW_OR_ARTIFACT_2025`) — holdout.

В `data/submission/inputs.jsonl` подготовлены 12 claims, по 6 на статью. Полные тексты находятся в `data/papers/`: 84 блока SCORE и 73 блока Flaw or Artifact?, включая разделы, таблицы, подписи, страницы и стабильные `bid`.

## Среда и установка

Проверенный интерпретатор: `~/.venvs/llm_hw1/bin/python`. Основные зависимости: `jsonschema==4.26.0`, `rank-bm25==0.2.2`; для PDF — `Markdown==3.11`, `weasyprint==70.0` (все включены в requirements). Для первичного PDF→text нужен системный `pdftotext`; для запуска уже подготовленных JSON он не нужен.

Стандартная установка:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

На файловой системе, которая не разрешает symlink `lib64`:

```bash
mkdir -p .venv/lib64
python3 -m venv --copies .venv
.venv/bin/python -m pip install -r requirements.txt
```

Скопировать `.env.example` в `.env` и заполнить локально:

```bash
cp -n .env.example .env
```

```text
NYXOS_API_KEY=...
NYXOS_BASE_URL=https://api.nyxos.shop/v1
SCIAUDIT_MODEL=gpt-5.6-terra
```

`.env` gitignored. Ключи нельзя коммитить или записывать в логи. Anthropic-family модели не используются. Основная модель — `gpt-5.6-terra`; отдельная paraphrase QA — `glm-5.4`.

Важно: upstream `gpt-5.6-terra` отклоняет `temperature=0`. Поэтому параметр не передаётся (`temperature: null`), применяется provider default 1. Это стохастическая настройка; она сохранена в конфиге и логах.

## Обязательный порядок эксперимента

1. Студент самостоятельно заполняет только `../manual-annotation/manual.jsonl` без LLM. Самостоятельная инструкция и все исходники: `../manual-annotation/README.md`.
2. После локального `validate.py` создаётся проверенная копия в submission repo; исходник остаётся отдельно:
   ```bash
   python scripts/import_manual.py
   ```
   Только после этого запускаются baseline и agent на реальных claims.
3. Студент редактирует только `../human-correction/llm_corrected.jsonl` и `../human-correction/agent_corrected.jsonl`; инструкция, raw/manual, PDF и blocks самодостаточны. После локального validator выполняется `python scripts/import_corrections.py`. Включаются все изменения и реальное `human_minutes`.
4. После проверки формируется `final_annotations.jsonl`.
5. Настройки нельзя менять после просмотра holdout-результатов Flaw or Artifact?.
6. Независимая человеческая проверка не выполняется; `reviews.jsonl` остаётся пустым, а checker выдаёт предупреждение. Model-assisted QA не считается проверкой другим студентом.

## Запуск

Baseline получает полную статью и делает один LLM-вызов:

```bash
python run.py --method baseline --input data/submission/inputs.jsonl --output data/submission/llm_raw.jsonl --run-name main-baseline
```

Агент выполняет BM25 + exact-number retrieval по всем блокам, verification и отдельный self-check:

```bash
python run.py --method agent --input data/submission/inputs.jsonl --output data/submission/agent_raw.jsonl --run-name main-agent
```

Программа не перезаписывает существующий raw output. Для повторного прогона выбрать новый output и `run-name`. Технический сбой не подменяется вердиктом `insufficient`.

Для development-only запуска на отдельных claims:

```bash
python run.py --method agent --input data/submission/inputs.jsonl --output outputs/dev_agent.jsonl --only score_01,score_02 --run-name dev-agent
```

## Проверки и метрики

```bash
python scripts/validate.py --kind paper --path data/papers/SCORE_2025.json
python scripts/validate.py --kind paper --path data/papers/FLAW_OR_ARTIFACT_2025.json
python scripts/validate.py --kind input --path data/submission/inputs.jsonl
python scripts/validate.py --kind prediction --path data/submission/agent_raw.jsonl --inputs data/submission/inputs.jsonl
python scripts/validate.py --kind annotation --path data/submission/manual.jsonl --inputs data/submission/inputs.jsonl
python scripts/check_submission.py --data-dir data/submission
```

Метрики одного метода против финальной разметки:

```bash
python scripts/score.py --gold data/submission/final_annotations.jsonl --pred data/submission/agent_raw.jsonl --output outputs/agent_score.json
```

Сравнение методов, исправлений и человеческого времени:

```bash
python scripts/compare.py
```

Score сообщает evidence precision/recall (micro и macro), verdict accuracy с числителем/знаменателем, confusion counts и macro-F1 по присутствующим классам. Пустые evidence множества не превращаются в искусственную precision 1: неопределённые значения сохраняются как `null`.

## Ablation

Без self-check:

```bash
python run.py --method agent --input data/submission/inputs.jsonl --output outputs/agent_no_self_check.jsonl --config config.no_self_check.json --run-name ablation-no-self-check
```

Контрольный однопроходный baseline на тех же retrieved blocks, а не полной статье:

```bash
python run.py --method baseline --input data/submission/inputs.jsonl --output outputs/llm_retrieved_context.jsonl --config config.retrieved_baseline.json --run-name retrieved-context-baseline
```

## Robustness

Уже подготовлены 16 вариантов для 8 исходных claims: 8 paraphrase и 8 whitespace-only formatting. В formatting-копиях сохранены содержимое и `bid`.

Пересоздание входов:

```bash
python scripts/make_robustness.py
```

Скрипт не перезаписывает непустые данные. Paraphrase QA отдельной моделью:

```bash
python scripts/check_paraphrases.py --model glm-5.4 --output logs/paraphrase_checks_v2.jsonl
```

Первый проход с `gpt-5.6-sol` сохранён в `logs/paraphrase_checks.jsonl`: 4/8 приняты. После исправления формулировок второй проход `glm-5.4` принял 8/8. `checked_by` явно указывает model-assisted QA, не независимого человека.

После основного agent-прогона:

```bash
python run.py --method agent --input data/robustness/inputs.jsonl --output data/robustness/predictions.jsonl --run-name robustness-main
python scripts/robustness_score.py
```

Помимо verdict/evidence/accuracy, scorer отдельно сообщает дословное совпадение rationale. В текущих трёх запусках оно составляет 1/48; это не метрика семантической эквивалентности. Качественный разбор находится в отчёте.

Поскольку модель стохастическая, при бюджете желательно выполнить ещё два повторных прогона с отдельными файлами и сравнить каждый отдельно.

## Тесты и синтетический пример

```bash
PYTHONPATH=src:scripts python -m unittest discover -s tests -v
python scripts/check_submission.py --data-dir data/examples
python scripts/score.py --gold data/examples/final_annotations.jsonl --pred data/examples/agent_raw.jsonl
```

На 2026-12-10: 11 тестов проходят. Реальный synthetic API smoke для baseline и agent прошёл; сырые результаты в `outputs/synthetic_*.jsonl`, полные вызовы и usage в `logs/synthetic-live-*`.

## Подготовка полных текстов

PDF находятся вне сдаваемого репозитория в `../papers/`. Для воспроизведения JSON:

```bash
python scripts/prepare_papers.py --source-dir ../papers --output-dir data/papers
```

Скрипт использует `pdftotext -raw`, извлекает все страницы и секции, отдельно сохраняет таблицы и captions. Для графиков без машиночитаемых значений сохраняется caption; содержимое не выдумывается. Двухколоночные PDF и переносы слов требуют ручной сверки ключевых блоков с PDF. После review зафиксированы `b032` (§4.1, а не §4.2), `b071` (продолжение Appendix D, а не E) и извлечение `1.315.2%` вместо `1.3–15.2%`. Исходные JSON намеренно не изменены после запусков, чтобы текущий retrieval воспроизводил сохранённые логи; ограничения раскрыты в отчёте.

## Структура

- `src/llm_client.py` — OpenAI-compatible HTTP, `.env`, retries, latency и usage;
- `src/retrieval.py` — BM25 и exact-number boost;
- `src/baseline.py` — один проход;
- `src/agent.py` — retrieval → verification → self-check;
- `src/validation.py` — JSON Schema и существование `bid`;
- `scripts/` — подготовка данных, проверки, метрики, robustness и ablation;
- `logs/` — кандидаты, сырые ответы моделей, self-check, конфигурация и usage;
- `reports/` — итоговый отчёт, презентация для защиты и личный вклад.

## Текущее состояние

Завершены manual, основные raw/corrected результаты и `final_annotations.jsonl`. Выполнены три robustness-запуска, no-self-check ablation и retrieved-context control. Метрики: `outputs/summary.json`; отчёт: `reports/report.md` и `reports/report.pdf`; презентация для защиты: `reports/presentation.pdf`. PDF отчёта собирается командой `python scripts/build_report.py` (дополнительно требует `markdown` и `weasyprint`).
