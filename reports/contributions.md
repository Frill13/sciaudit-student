# Личный вклад

Проект выполняет **Яков Потехин** индивидуально; solo-команда зарегистрирована и принята.

Ответственность по всем компонентам:

- выбор статей ID 49 и ID 50 и проверка исходных PDF;
- полные машиночитаемые тексты и 12 claims;
- ручная разметка всех claims без LLM;
- архитектура и содержательная проверка кода retrieval, baseline, verification, self-check и validation;
- запуски, исправления ответов LLM/агента и учёт человеческого времени;
- robustness, ablation, метрики, анализ ошибок и отчёт;
- итоговая проверка воспроизводимости и защита.

Независимая проверка другим студентом не выполняется. `reviews.jsonl` остаётся пустым; model-assisted paraphrase QA не является её заменой и отмечен отдельно.

Завершённые результаты: 12 manual annotations, 24 проверенных исправления, 12 final annotations, три robustness-запуска (48 variant predictions), no-self-check ablation и retrieved-context control. Итоговые метрики и ошибки: `../outputs/summary.json`, `report.md` и `report.pdf`; логи всех этапов: `../logs/`.
