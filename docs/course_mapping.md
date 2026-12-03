# Соответствие курсу

Фактически использован проверенный срез EdwFa/MAS `401d7d47f0c42f205aad400fc33af3bfd3d2e5dd`. Снимки изученных материалов: `data/course/`. Основной продуктовый корпус содержит только DailyMed; учебные guidelines и Фабри не индексируются.

| Компонент | Курс | Адаптация и добавленное |
|---|---|---|
| MCP | Лекция_06; P-0042/p0042/server.py, calc.py, admit.py | Собственные renal_context и medication_rules; официальный SDK 2.3.0; отпечатки описаний/схем; реальные наблюдаемые stdio-пакеты |
| Индекс и цитаты | Лекция_07 | build_index/search, устойчивые UUID; точная проверка канонического текста, версии и run/chat/case |
| Гибридный поиск | Лекция_08; p0042/rag.py | BM25 + dense с RRF; настоящие веса e5 вместо hashed_embed; Qdrant вместо заглушки; связанные группы таблиц |
| Оркестрация | Лекция_09; p0042/orchestrate.py | Защитный precheck, выбранный skill, ограниченные уточнения поиска; raw/eligible разделены; повтор запроса остановлен |
| Эмбеддинги | Лекция_11 | multilingual-e5-small, query:/passage:, нормализация, ревизия весов, payload, проверка 512 токенов; корпус Фабри исключен |
| Harness | Лекция_13; p0042/harness.py, tools.py, trace.py | allow/ask/deny, SQLite pending, идемпотентность, deadline, JSONL без скрытых рассуждений |
| Agent Skills | Лекция_14/starter/skills.py | catalog/read_skill levels 1/2, четыре разрешенных скрипта, canonical path + хеш, изолированный Python, timeout; настоящий skills-ref |
| Сценарий | P-0042/data/README.md, P-0042.json, ext-090.md | Оригинальный synthetic fixture отдельно от модели; дубли/единицы/инъекция — проверки; случай не зашит в промпт |

Из прежнего проекта A изучены `dailymed.py`, `fda.py`, `coordinator.py`, `models.py`, `transport.py` и тесты: использованы паттерны setid/version проверки, метаданных продукта и строгой привязки формы/состава. Вместо извлечения только Contraindications новый pipeline включает предупреждения, взаимодействия и специальные группы.

Из проекта B изучены `client.py`, `server.py`, `calculators.py`, `lifecycle.py`, `sanitizer.py` и протокольные тесты: адаптирован паттерн прозрачного наблюдения SDK-потоков, ограничений расчета и владения дочерним процессом. SSE, PubMed и запись в карту в этот проект не перенесены.
