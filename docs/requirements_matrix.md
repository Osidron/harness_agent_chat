# Матрица требований

| Требование | Файл / функция | Проверка | Доказательство | Статус |
|---|---|---|---|---|
| Новый локальный чат, история, два режима | app.py, ui/chat.py, harness/store.py | AppTest + browser + SQLite test | eval/unit-results.xml; verification.md | pass |
| Чат первый, гайд вторичный, две страницы, узкий экран | app.py, ui/guide.py | 1280×720 и 390×844 | verification.md | pass |
| Три инструкции + архив, provenance | scripts/prepare_sources.py, archive_source.py | XML setid/version/SHA, архив zip | source_manifest.json; eval/archive_difference.json | pass |
| Русский перевод сохранен вместе с оригиналом | corpus/translations/, data/translations.json | локальный NMT; 216 фрагментов, восемь редакционных переводов | eval/translation-preparation.json | pass |
| Клиническая проверка всех машинных переводов | corpus/translations/ | черновики не используются в ответах | verification.md | not_run |
| FDA product cross-reference | scripts/verify_fda.py | официальный API + страницы Drugs@FDA | source_manifest.json; corpus/originals/*drugsfda.html | pass |
| Настоящие e5 и Qdrant | rag/index.py | build_index + search | data/index_manifest.json; embedder_manifest.json | pass |
| BM25+dense/RRF, порог, бюджет | rag/index.py, ui/chat.py | семь размеченных вопросов | eval/results-live.json | pass |
| Retired только raw | rag/index.py | Q6, валидатор | eval/results-live.json; unit-results.xml | pass |
| Версии, claims, provenance, числа/коды/таблицы только MCP | clinical_mcp/logic.py, rag/citations.py | точные записи, поля, отрицательные тесты | eval/mcp-live.json; unit-results.xml | pass |
| Два настоящих MCP-инструмента и наблюдаемый обмен | clinical_mcp/server.py, client.py | initialize/list/call обоих | eval/mcp-live.json | pass |
| Два настоящих Agent Skills | skills/, harness/skills.py | skills-ref validate; sandbox | eval/skill-*.txt; unit-results.xml | pass |
| Harness/policy/ask/deny/deadline/повтор | harness/engine.py, store.py, policy.yaml | целевые тесты | unit-results.xml; extended-live.json | pass |
| Остановка без медицинской рекомендации | harness/guards.py, ui/chat.py | guard test + browser RED_FLAG | unit-results.xml; traces/demo.jsonl | pass |
| Живая локальная модель, бесплатный тестовый режим | harness/model.py, scripts/bootstrap_local.py | live smoke + сценарии | eval/model-smoke.json; results-live.json | pass |
| Семь основных вопросов и метрики | eval/questions.jsonl | живой и ScriptedLLM прогоны | eval/results-*.json | pass |
| P-0042 как отдельный fixture; второй случай | data/fixtures/, eval/p0042_prompts.jsonl | extended_live + unit | eval/extended-live.json; unit-results.xml | pass |
| Расширение корпуса без изменения промпта, временный индекс | rag/prepare.py | изолированные build_index и Qdrant search | eval/extension-check.json | pass |
| Атрибуция, mapping, D1–D10, инструкция защиты | docs/, decisions.md, README.md | просмотр файлов | локальные документы | pass |
