import streamlit as st
from config import load_env
load_env()
st.set_page_config(page_title='Лекарственный справочник',page_icon='💬',layout='wide')
from ui.chat import chat
from ui.guide import guide
nav=st.navigation([st.Page(chat,title='Чат',icon='💬',default=True),st.Page(guide,title='О приложении и гайд',icon='ℹ️')],position='sidebar')
nav.run()
