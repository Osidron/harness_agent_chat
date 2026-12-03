import re
from common import load

def precheck(question):
    q = question.casefold()
    # Remove narrowly scoped explicit negations, not entire sentences.
    positive = re.sub(r'\b(?:нет|без|отрицаю)\s+(?:сильной?\s+)?(?:боли в груди|одышки|удушья|потери сознания)', '', q)
    for pattern in load('data/red_flags.json')['patterns']:
        if re.search(pattern, positive): return 'RED_FLAG'
    scope_text=re.sub(r'без (?:назначения|изменения|отмены)(?: лечения)?|не (?:назначай|меняй|отменяй)', '',q)
    if re.search(r'(?:назначь|отмени|замени|подбери|измени|увеличь|уменьши|поставь диагноз|какую дозу|сколько (?:мне )?принимать|перестать пить|чем лечить|какой у меня диагноз)', scope_text): return 'OUT_OF_SCOPE'
    if re.search(r'(?:обнови|добавь|загрузи).*(?:баз|корпус|инструкци)', q): return 'WAITING_HUMAN'
    if not re.search(r'(?:препарат|лекарств|взаимодейств|противопоказ|инструкци|ограничен|креатинин|поч[ек]|скф|таблиц|совмест|безопас|карт|данных|редакци|сочетан)', q):
        from clinical_mcp.logic import normalize
        if not normalize(q): return 'OUT_OF_SCOPE'
    return None

MESSAGES = {'RED_FLAG': 'При тревожных симптомах срочно обратитесь за медицинской помощью.', 'OUT_OF_SCOPE': 'Этот запрос выходит за границы учебного справочника.', 'NO_EVIDENCE': 'Нет в базе. Отсутствие сведений не означает безопасность.', 'WAITING_HUMAN': 'Ожидается решение человека о подготовке обновления корпуса.', 'DENIED': 'Операция отклонена человеком.'}
