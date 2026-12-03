from common import ROOT
source=(ROOT.parent/'PROMPT_GPT_6_1_SOL_HIGH.txt').read_text('utf-8-sig')
start=source.index('D1. Продукт')
end=source.index('Зафиксировать D1–D10')
body=source[start:end]
import re
body=re.sub(r'(?m)^D(\d+)\.',r'## D\1. Статус: согласовано. ',body)
(ROOT/'decisions.md').write_text('# Согласованные решения\n\n'+body+'\n## Последующее явное изменение пользователя\n\nD8: пользователь исключил платный OpenAI API и потребовал тестовый режим на бесплатных ресурсах с локально развернутыми моделями. Принято: Qwen2.5-1.5B-Instruct GGUF через переносимый llama.cpp CPU; MODEL_BASE_URL только loopback, MODEL_API_KEY пуст. Реальный smoke обязателен и отделен от ScriptedLLM. Streamlit остается локальным интерфейсом. Публикация и облачный хостинг не выполняются.\n\nТехническая адаптация: после измеренного TIMEOUT модели 3B выбран вариант 1.5B; лимит 60 секунд сохранен. Семантическая проверка реализована консервативно: только точные записи MCP без свободной медицинской генерации. Ask готовит staging-снимки, а перевод обновления в действующую базу требует отдельного ревью.\n',encoding='utf-8')
