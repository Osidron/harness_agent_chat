from streamlit.testing.v1 import AppTest
from common import ROOT
from harness.store import Store
import ui.chat as chat_ui

def test_chat_default_and_history():
    app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value=='Лекарственный справочник'
    assert len(app.chat_input)==1 and len(app.radio[0].options)==2
    assert any(x.label=='Новый чат' for x in app.button)

def test_composer_stays_after_history_when_switching_modes(monkeypatch,tmp_path):
    store=Store(tmp_path/'history.sqlite')
    cid=store.new()
    # Include both saved modes and every diagnostic panel, without model/network.
    for skill in ['drug-interactions','drug-contraindications']:
        store.add(cid,'user','Синтетический тестовый вопрос',skill,'test')
        store.add(cid,'assistant',{'status':'NO_EVIDENCE','message':'Нет в базе.','step':2,'retrieval':{},'trace':[],'mcp_exchange':[],'usage':[]},skill,'test')
    monkeypatch.setattr(chat_ui,'Store',lambda:store)
    app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=30).run()
    for mode in ['Противопоказания и ограничения','Взаимодействия препаратов','Противопоказания и ограничения']:
        app.radio[0].set_value(mode).run()
        assert not app.exception
        assert len(app.chat_message)==4
        assert len(app.chat_input)==1 and app.chat_input[0].key=='drug_question'
        # A floating bottom-layer widget would overlay content again in a browser.
        assert not app.chat_input[0].proto.is_auto_positioned_at_bottom
        assert len(app.expander)==0
        assert not app.json  # diagnostics are only mounted inside the dialog
        assert len([b for b in app.button if b.key and b.key.startswith('message_menu_')])==2
    assert len(store.messages(cid))==4

def test_inline_composer_submits_once_in_selected_mode(monkeypatch,tmp_path):
    store=Store(tmp_path/'history.sqlite')
    cid=store.new()
    calls=[]
    async def fake_run(question,skill,*args,**kwargs):
        calls.append((question,skill))
        return {'run_id':'ui-test','status':'NO_EVIDENCE','message':'Нет в базе.','step':2}
    monkeypatch.setattr(chat_ui,'Store',lambda:store)
    monkeypatch.setattr(chat_ui,'run',fake_run)
    app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=30).run()
    app.radio[0].set_value('Противопоказания и ограничения').run()
    app.chat_input[0].set_value('Синтетический тестовый вопрос').run()
    assert not app.exception
    assert calls==[('Синтетический тестовый вопрос','drug-contraindications')]
    assert len(store.messages(cid))==2
    app.radio[0].set_value('Взаимодействия препаратов').run()
    assert not app.exception
    assert len(calls)==1 and len(store.messages(cid))==2
    assert not app.chat_input[0].proto.is_auto_positioned_at_bottom

def test_chat_management_and_message_dialog(monkeypatch,tmp_path):
    store=Store(tmp_path/'history.sqlite');first,second=store.new(),store.new()
    store.add(second,'user','Тестовый вопрос','drug-interactions','test-run')
    store.add(second,'assistant',{'status':'NO_EVIDENCE','message':'Нет в базе.','run_id':'test-run','trace':[]},'drug-interactions','test-run')
    monkeypatch.setattr(chat_ui,'Store',lambda:store)
    app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=30).run()
    assert not app.selectbox
    assert len([b for b in app.button if b.key and b.key.startswith('open_chat_')])==2
    mid=store.messages(second)[1]['id']
    app.button(key='message_menu_'+str(mid)).click().run()
    assert not app.exception
    assert len(app.get('download_button'))==1
    app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=30).run()
    app.button(key='rename_'+second).click().run()
    app.text_input[0].set_value('Проверка названия')
    next(b for b in app.button if b.label=='Сохранить').click().run()
    assert not app.exception and dict(store.chats())[second]=='Проверка названия'
    app.button(key='delete_'+second).click().run()
    assert not app.exception and second not in dict(store.chats())
    assert app.session_state['chat_id']==first
    next(b for b in app.button if b.label=='Восстановить удалённый чат').click().run()
    assert second in dict(store.chats()) and len(store.messages(second))==2
