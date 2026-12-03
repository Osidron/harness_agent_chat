import asyncio
import json
from datetime import date
import streamlit as st
from common import load, ROOT
from harness.store import Store
from harness.engine import run
from scripts.prepare_update import prepare_update
from ui.presentation import source_html, notices, technical_export, answer_text
from ui.style import STYLE

MODES={'Взаимодействия препаратов':'drug-interactions','Противопоказания и ограничения':'drug-contraindications'}
CATEGORIES={'contraindication':'Противопоказание','warning':'Предупреждение','population':'Специальные группы','dosage':'Положение инструкции о применении','interaction':'Взаимодействие'}

@st.dialog('Подробности запроса',width='large')
def request_details(payload):
    result=payload['result']
    st.download_button('Скачать JSON',json.dumps(payload,ensure_ascii=False,indent=2),file_name='request-'+str(result.get('run_id',payload['message_id']))+'.json',mime='application/json',on_click='ignore')
    overview,search,trace,mcp,usage=st.tabs(['Запрос','Поиск','Трасса','MCP','Модель'])
    with overview:
        st.json({k:v for k,v in payload.items() if k!='result'})
        st.json({k:v for k,v in result.items() if k not in {'retrieval','trace','mcp_exchange','usage'}})
    with search:st.json(result.get('retrieval',{}))
    with trace:st.json(result.get('trace',[]))
    with mcp:st.json(result.get('mcp_exchange',[]))
    with usage:st.json(result.get('usage',[]))

@st.dialog('Переименовать чат')
def rename_chat(store,cid,title):
    with st.form('rename_chat_form'):
        new_title=st.text_input('Название чата',value=title,max_chars=120)
        save=st.form_submit_button('Сохранить',type='primary')
    if save:
        try:store.rename(cid,new_title)
        except ValueError as exc:st.error(str(exc))
        else:st.rerun()

def sidebar(store):
    chats=store.chats()
    if not chats:st.session_state.chat_id=store.new();chats=store.chats()
    ids=[cid for cid,_ in chats]
    if st.session_state.get('chat_id') not in ids:st.session_state.chat_id=ids[0]
    with st.sidebar:
        if st.button('Новый чат',icon=':material/edit_square:',type='tertiary',width='stretch'):
            st.session_state.chat_id=store.new();st.rerun()
        st.markdown('### Чаты')
        for cid,title in chats:
            selected='__selected' if cid==st.session_state.chat_id else ''
            with st.container(key='chat_row_'+cid+selected,horizontal=True,wrap=False,vertical_alignment='center',gap='xxsmall'):
                with st.popover('⋯',icon=':material/chat_bubble_outline:',help='Меню чата: '+title,type='tertiary',key='chat_menu_'+cid):
                    with st.container(key='chat_actions_'+cid,gap='xxsmall'):
                        if st.button('Переименовать',key='rename_'+cid,type='tertiary',width='stretch'):
                            rename_chat(store,cid,title)
                        if st.button('Удалить чат',key='delete_'+cid,type='tertiary',width='stretch'):
                            try:store.delete(cid)
                            except ValueError as exc:st.error(str(exc))
                            else:
                                st.session_state.last_deleted_chat=cid
                                st.rerun()
                if st.button(title,key='open_chat_'+cid,type='tertiary',width='stretch',wrap=True):
                    st.session_state.chat_id=cid;st.rerun()
        if deleted:=st.session_state.get('last_deleted_chat'):
            st.caption('Чат удалён из списка.')
            if st.button('Восстановить удалённый чат',type='tertiary'):
                store.restore(deleted);st.session_state.chat_id=deleted
                del st.session_state.last_deleted_chat;st.rerun()
    return st.session_state.chat_id

def evidence_value(e):
    labels={'egfr_display':'Расчётная СКФ','category_G':'Категория G','lab':'Исходный анализ','age':'Возраст на дату среза','medications':'Назначения из синтетических данных'}
    field=e['field'];value=e['value']
    if field in {'input_refs','limitations'}:return
    st.markdown('**'+labels.get(field,field)+'**')
    if field=='lab' and isinstance(value,dict):
        st.write(f"{value.get('value','—')} {value.get('unit','')} · {value.get('date','')}")
    elif field=='medications' and isinstance(value,list):
        for med in value:st.write(med.get('source_text','')+' · '+', '.join(d.get('text','') for d in med.get('dosage',[])))
    elif not isinstance(value,(dict,list)):st.write(str(value)+(' '+e['unit'] if e.get('unit') else ''))
    else:st.write('Подробности исходных данных доступны в меню сообщения.')

def display(result,payload):
    with st.container(horizontal=True,horizontal_alignment='right',key='message_header_'+str(payload['message_id'])):
        if st.button('⋯',key='message_menu_'+str(payload['message_id']),help='Подробности запроса',type='tertiary'):
            request_details(payload)
    if result['status']!='COMPLETE':
        st.write('В базе не найдено подтверждённых сведений для этого запроса.' if result['status']=='NO_EVIDENCE' else result.get('message',result['status']))
        if result['status']!='NO_EVIDENCE':st.caption('Ожидается ваше решение.' if result['status']=='WAITING_HUMAN' else 'Выполнение остановлено.')
        if result['status']=='NO_EVIDENCE':st.caption(notices(result))
        return
    answer=result['answer'];previous_category=None
    for claim in answer['claims']:
        if claim['category']!=previous_category:st.markdown('**'+CATEGORIES[claim['category']]+'**')
        previous_category=claim['category']
        st.write(answer_text(claim))
        st.html(source_html(claim))
    for e in answer.get('evidence',[]):evidence_value(e)
    st.caption(notices(result))

def pending_actions(store,cid):
    catalog=load('data/catalog.json')
    for p in store.pending(cid):
        if p['state']=='WAITING_HUMAN':
            names=[catalog.get(d,[d])[0] for d in p['args'].get('doc_ids',[])]
            st.write('Подготовить обновление инструкций: '+', '.join(names)+'?')
            st.caption('Будут загружены снимки из DailyMed для проверки. Действующий индекс остаётся прежним.')
            a,b=st.columns(2)
            if a.button('Подтвердить',key=p['id']+'yes'):
                store.decide(cid,p['id'],True,prepare_update);st.rerun()
            if b.button('Отклонить',key=p['id']+'no'):
                store.decide(cid,p['id'],False,prepare_update);st.rerun()
        else:st.caption('Решение по обновлению: '+p['state'])

def composer():
    st.html('<div id="chat-input" tabindex="-1"></div>')
    with st.container(key='chat_composer'):
        question=st.chat_input('Справочный вопрос о препаратах',key='drug_question')
        with st.container(horizontal=True,wrap=True,key='composer_tools',gap='small'):
            with st.popover('Режим',type='tertiary',icon=':material/tune:'):
                mode=st.radio('Выберите режим',list(MODES),key='drug_mode')
            with st.popover('Поиск',type='tertiary',icon=':material/search:'):
                top_k=st.slider('Число фрагментов top_k',1,20,8)
                min_cosine=st.slider('Минимальная cosine similarity',0.0,1.0,0.78,0.01)
                budget=st.slider('Бюджет контекста, символов',500,20000,6000,500)
                retrieval_mode=st.radio('Тип поиска',['hybrid','dense'],horizontal=True)
                st.caption('Cosine и RRF — оценки поиска, не вероятность правильности.')
            with st.popover('Демо',type='tertiary',icon=':material/science:'):
                cases=load('data/cases.json')
                selected=st.radio('Синтетический случай',['Без случая']+list(cases))
                as_of=st.date_input('Дата среза',value=date(2026,12,3))
                st.caption('Используйте только синтетические данные.')
        st.caption(mode+(' · '+selected if selected!='Без случая' else ''))
    return question,MODES[mode],None if selected=='Без случая' else selected,str(as_of),dict(top_k=top_k,min_cosine=min_cosine,budget=budget,mode=retrieval_mode)

def chat():
    st.html(STYLE)
    store=Store();cid=sidebar(store)
    st.html('<a class="jump-to-input" href="#chat-input" title="К строке ввода" aria-label="К строке ввода">↓</a>')
    with st.container(key='chat_layout'):
        st.title('Лекарственный справочник')
        if not (ROOT/'data/index_manifest.json').exists():st.warning('Индекс ещё не построен. Команды подготовки — в README.')
        messages=store.messages(cid)
        if not messages:
            st.write('О каких препаратах хотите узнать?')
            st.caption('Например: взаимодействие аторвастатина и гемфиброзила или противопоказания метформина.')
        question_text=''
        pending_by_id={p['id']:p for p in store.pending(cid)}
        for i,msg in enumerate(messages):
            with st.chat_message(msg['role']):
                if msg['role']=='user':question_text=msg['content'];st.write(question_text)
                else:
                    payload=technical_export(msg['content'],cid,msg.get('id',i),msg['skill_id'],question_text)
                    if pending:=pending_by_id.get(msg['content'].get('pending_id')):payload['pending_action']=pending
                    display(msg['content'],payload)
        pending_actions(store,cid)
        question,skill,case_id,as_of,settings=composer()
        if question:
            with st.spinner('Проверка источников и инструментов…'):
                result=asyncio.run(run(question,skill,cid,case_id,as_of,settings,store=store))
            store.add(cid,'user',question,skill,result['run_id'])
            store.add(cid,'assistant',result,skill,result['run_id'])
            st.rerun()
