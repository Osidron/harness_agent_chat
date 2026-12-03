"""Display-only helpers: original quotes stay in sources, diagnostics in dialogs."""
import html
from urllib.parse import urlsplit
from harness.hooks import sanitize

SAFETY='Учебная справка по инструкциям США; лечение не изменяется. Отсутствие найденного взаимодействия не означает безопасность.'

def answer_text(claim):
    text=claim.get('translation_ru') or ''
    for boilerplate in ['Это перевод положения инструкции, а не назначение конкретному пациенту.','Это справочное положение инструкции.']:
        text=text.replace(boilerplate,'').strip()
    return text or 'Для этого положения ещё нет проверенного русского перевода. Оригинальный текст доступен в источнике.'

def technical_export(result,chat_id,message_id,skill_id,question):
    return sanitize({'chat_id':chat_id,'message_id':message_id,'skill_id':skill_id,'question':question,'result':result})

def source_html(claim):
    esc=lambda value:html.escape(str(value),quote=True)
    url=claim.get('source_url','');parts=urlsplit(url)
    link=f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">Официальная инструкция</a>' if parts.scheme=='https' and parts.hostname in {'dailymed.nlm.nih.gov','www.dailymed.nlm.nih.gov'} else ''
    ids=', '.join(claim.get('chunk_ids',[]));table=''
    if claim.get('rows'):
        table='<p>Таблица: '+esc(claim.get('table_id',''))+'</p><table>'
        for row in claim['rows']:
            table+='<tr><th>'+esc(row['row_id'])+'</th>'+''.join('<td>'+esc(cell)+'</td>' for cell in row['cells'])+'</tr>'
        table+='</table>'
    return '<details class="source-disclosure"><summary>Источник</summary><div class="source-body"><p>'+link+' · версия '+esc(claim.get('source_version',''))+'</p><p class="source-id">'+esc(ids)+'</p><div class="source-original">'+esc(claim.get('text',''))+'</div>'+table+'</div></details>'

def notices(result):
    answer=result.get('answer') or {};notes=[]
    if answer.get('open_questions'):notes.append('Недостающие сведения: '+', '.join(answer['open_questions'])+'.')
    pairs=answer.get('uncovered_pairs',result.get('uncovered_pairs',[]))
    if pairs:notes.append('Не подтверждены сочетания: '+'; '.join(' + '.join(p) for p in pairs)+'.')
    notes.extend(str(e['value']) for e in answer.get('evidence',[]) if e['field']=='limitations')
    if any(e['field']=='category_G' for e in answer.get('evidence',[])):notes.append('Категория G не является диагнозом.')
    notes.append(SAFETY)
    return ' '.join(dict.fromkeys(notes))
