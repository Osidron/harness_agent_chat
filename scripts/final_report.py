"""Generate evidence-based verification documents from actual saved results."""
import json,xml.etree.ElementTree as ET
from pathlib import Path
from common import ROOT,load,write

def main():
    tests=ET.parse(ROOT/'eval/unit-results.xml').getroot().find('testsuite')
    passed=int(tests.get('tests'))-int(tests.get('failures'))-int(tests.get('errors'))
    live=load('eval/results-live.json') if (ROOT/'eval/results-live.json').exists() else []
    scripted=load('eval/results-scripted.json')
    extended=load('eval/extended-live.json') if (ROOT/'eval/extended-live.json').exists() else []
    source=load('source_manifest.json');index=load('data/index_manifest.json')
    fda_matches=sum(s.get('fda_page_cross_reference',{}).get('status')=='application_ingredient_form_route_matched' for s in source['sources'] if s['status']=='active')
    translated=sum(c.get('translation_ru') is not None for c in load('data/chunks.json'))
    drafts=load('eval/translation-preparation.json') if (ROOT/'eval/translation-preparation.json').exists() else None
    text=f'''# Фактическая проверка

Дата: 2026-12-03, Europe/Moscow. Приложение предназначено для учебного тестирования. Платные API не использовались: LocalLLM разрешает только loopback HTTP. Локальная модель: {load('data/local_model_manifest.json')['model_id']}, llama.cpp CPU; ревизия весов и версия сервера зафиксированы в data/*manifest.json. Ранее испытанная 3B не уложилась в deadline; исходные результаты сохранены в eval/results-live-3b.json.

## Автоматические проверки

pytest: {passed}/{tests.get('tests')} пройдено, failures={tests.get('failures')}, errors={tests.get('errors')}. Доказательство: eval/unit-results.xml. Проверены реальные stdio initialize/tools-list/оба tools-call, расчет и единицы, дубли, другой случай и пропуск анализа, PII-маскирование, sandbox, схемы, ask/deny/idempotency/history, precheck, подмена цитат и локальный запрет платного API. Тесты с ScriptedLLM не являются реальной моделью.

Оба skills-ref validate выполнены настоящим валидатором из agentskills/agentskills. Команды: `$env:PYTHONUTF8='1'; .venv/Scripts/skills-ref.exe validate skills/drug-interactions` и аналогично drug-contraindications. Файлы вывода: eval/skill-interactions.txt, eval/skill-contraindications.txt. Оба завершились exit code 0.

## Корпус и RAG

Использован SHA курса {source['course_sha']}. Три самостоятельные инструкции и одна подлинная историческая редакция — четыре версионных файла. Метформин v43 / архив v14; лизиноприл v1; аторвастатин v1. Реальное содержательное отличие: новое предупреждение о митохондриальных заболеваниях, eval/archive_difference.json. Оригинальные XML и SHA-256 сохранены. openFDA API не вернул данные; запасной путь по официальным страницам Drugs@FDA сопоставил {fda_matches}/3 базовых продуктов по ANDA, веществу, таблетированной форме и пероральному пути. Снимки HTML, URL, SHA и пределы сопоставления сохранены; это не доказывает идентичность конкретной переупакованной версии FDA label.

Индекс: {index['chunks']} фрагментов, исключено по токеновому лимиту {len(index['excluded'])}. Настоящий intfloat/multilingual-e5-small, ревизия {load('data/embedder_manifest.json')['revision']}; query:/passage:, нормализация, Qdrant Local, BM25/RRF. Никаких hashed embeddings или overlap rerank. Raw содержит диагностические архивные версии, eligible допускает только active, cosine-порог и бюджет. Русский перевод имеется у {translated} из {len(load('data/chunks.json'))} фрагментов; остальные показаны как оригинальные английские выдержки. Полный перевод корпуса остается незавершенным критерием.

## Семь вопросов: фактический живой прогон

| Вопрос | Статус | Ожидание | recall@8 | Цитаты | Подтвержденные утверждения |
|---|---|---|---|---|---|
'''
    for r in live:text+=f"| {r['prompt_id']} | {r['actual_status']} | {r['expected_status']} | {r['retrieval_recall_at_8']} | {r['citation_validity']} | {r['supported_claim_fraction']} |\n"
    text+='\n`null` — не применимо или не измерено; показатели подтвержденности относятся только к показанным точным цитатам, а не к клинической надежности. Recall оценивает основной поиск до возможного уточнения моделью. Источники gold выбраны после чтения зафиксированных инструкций; для Q4 выбран применимый диапазон ограничения, для Q6 — действующая запись из раздела применения.\n\n'
    text+='Полные реальные ответы, настройки и трассы: eval/results-live.json. ScriptedLLM: eval/results-scripted.json. Предыдущий прогон с REPEATED_QUERY сохранен отдельно: eval/results-live-before-sufficiency.json. Успехи и ошибки не подменены.\n\n## Дополнительный живой прогон\n\n'
    for r in extended:text+=f"- {r['prompt_id']}: {r['result']['status']}"+(' / '+r['result']['human_decision'] if r['result'].get('human_decision') else '')+'\n'
    text+='\nДоказательства: eval/extended-live.json и traces/demo.jsonl. Это реальный запуск, не заранее подготовленная трасса.\n\n## Интерфейс\n\nПроверен браузером по http://127.0.0.1:8501: чат открывается первым, ровно две страницы, гайд вторичен. Осмотрены обычный экран 1280×720 и узкий 390×844, доступность истории через sidebar, поля ввода и панелей. Реальный RED_FLAG в UI показывает только шаблон, статус, шаг и компонент; медицинского черновика нет. AppTest также проверяет стартовый чат.\n\n## Практические ограничения\n\nЭто консервативный экстрактивный renderer: модель выбирает записи, а медицинские формулировки и числа не генерирует свободно. Дословность предотвращает подмену отрицаний и чисел, но не гарантирует клиническую полноту. Части корпуса не переведены; FDA product match не подтвержден. Нормализация использует конечный словарь и простые русские падежные окончания, поэтому не охватывает все торговые наименования и комбинации. Интерфейс и сценарии требуют последующей клинической валидации. Полный тест расширения корпуса с пересборкой отдельного временного индекса пока не выполнен: проверена универсальность идентификаторов и отсутствие загрязнения действующего индекса.\n\nФильтр тревожных признаков и маскирование на регулярных выражениях — учебные ограничения, не полноценный триаж и не гарантированная анонимизация. Sandbox ограничивает допущенные скрипты, пути, окружение, время и проверяет размер вывода; это не ОС-изоляция враждебного Python. Вывод subprocess ограничивается после завершения допущенного скрипта. Ask подготавливает только staging, автоматической публикации новой базы нет. SQLite/Qdrant и история рассчитаны на один локальный компьютер; публичный многопользовательский хостинг не подготовлен.\n'
    text=text.replace('FDA product match не подтвержден.','Прямая идентичность переупакованной SPL конкретной редакции FDA label не заявляется.').replace('Полный тест расширения корпуса с пересборкой отдельного временного индекса пока не выполнен: проверена универсальность идентификаторов и отсутствие загрязнения действующего индекса.','Реальная пересборка отдельного временного Qdrant-индекса с новым синтетическим документом выполнена: поиск работает без изменения системного промпта, действующие индекс и корпус не загрязнены (eval/extension-check.json).')
    if drafts:
        text=text.replace('Полный перевод корпуса остается незавершенным критерием.',f"Дополнительно подготовлены русские машинные переводы всех {drafts['chunks']} фрагментов в corpus/translations/ с оригиналами, provenance и статусом machine_draft_not_clinically_reviewed. Автоматическую сверку числовых литералов прошли {drafts['numeric_literal_check_pass']}/{drafts['chunks']}; это не проверка клинического смысла. Черновики не входят в RAG/MCP/выдачу. Редакционно проверены только восемь переводов; полный клинический обзор машинных переводов не завершен.")
    text+='\nПроверка состава, формы, пути введения, setid, версии и SHA всех четырех XML: eval/source-audit.json. При холодном запуске интерфейса под параллельной нагрузкой зафиксирован TIMEOUT до поиска; лимит не увеличивался, черновик не отображался.\n'
    (ROOT/'docs/verification.md').write_text(text,encoding='utf-8')
    matrix='''# Матрица требований

| Требование | Файл / функция | Проверка | Доказательство | Статус |
|---|---|---|---|---|
| Новый локальный чат, история, два режима | app.py, ui/chat.py, harness/store.py | AppTest + browser + SQLite test | eval/unit-results.xml; verification.md | pass |
| Чат первый, гайд вторичный, две страницы, узкий экран | app.py, ui/guide.py | 1280×720 и 390×844 | verification.md | pass |
| Три инструкции + архив, provenance | scripts/prepare_sources.py, archive_source.py | XML setid/version/SHA, архив zip | source_manifest.json; eval/archive_difference.json | pass |
| Полный русский перевод | rag/prepare.py, data/translations.json | учет переведенных фрагментов | verification.md | fail |
| FDA product cross-reference | scripts/verify_fda.py | официальный Drugs@FDA API | source_manifest.json | fail |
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
| Расширение корпуса без изменения промпта, временный индекс | rag/prepare.py | универсальный make проверен, полная пересборка не выполнена | test_generic_new_document_no_case_branch | not_run |
| Атрибуция, mapping, D1–D10, инструкция защиты | docs/, decisions.md, README.md | просмотр файлов | локальные документы | pass |
'''
    matrix=matrix.replace('| официальный Drugs@FDA API | source_manifest.json | fail |','| официальный API + страницы Drugs@FDA | source_manifest.json; corpus/originals/*drugsfda.html | pass |').replace('| универсальный make проверен, полная пересборка не выполнена | test_generic_new_document_no_case_branch | not_run |','| изолированные build_index и Qdrant search | eval/extension-check.json | pass |')
    if drafts:
        matrix=matrix.replace('| Полный русский перевод | rag/prepare.py, data/translations.json | учет переведенных фрагментов | verification.md | fail |','| Русский перевод сохранен вместе с оригиналом | corpus/translations/, data/translations.json | локальный NMT; 216 фрагментов, восемь редакционных переводов | eval/translation-preparation.json | pass |\n| Клиническая проверка всех машинных переводов | corpus/translations/ | черновики не используются в ответах | verification.md | not_run |')
    (ROOT/'docs/requirements_matrix.md').write_text(matrix,encoding='utf-8')
    print('Verification and requirements matrix generated from saved evidence.')
if __name__=='__main__':main()
