
import streamlit as st
import time
from agent import run_agent

# Налаштування сторінки
st.set_page_config(page_title="StudyBot", page_icon="🎓", layout="wide")

# Ініціалізація стану (Session State)
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": "Привіт! Я StudyBot 🎓. Я можу пояснювати терміни, складати навчальні плани та робити нотатки. Чим можу допомогти?"}]
if "thread_id" not in st.session_state:
    st.session_state.thread_id = "session_1"
if "notes" not in st.session_state:
    st.session_state.notes = []

# --- БІЧНА ПАНЕЛЬ (SIDEBAR) ---
with st.sidebar:
    st.title("⚙️ Налаштування")
    st.info("StudyBot — твій розумний навчальний асистент на базі LangGraph.")
    
    # Метрика (вимога завдання)
    st.metric(label="Кількість повідомлень у чаті", value=len(st.session_state.messages))
    
    if st.button("🗑️ Очистити історію чату"):
        st.session_state.messages = [{"role": "assistant", "content": "Історію очищено. Почнемо з початку!"}]
        st.session_state.thread_id = str(time.time()) # Новий ID сесії
        st.session_state.notes = []
        st.rerun()

# --- ГОЛОВНА ЧАСТИНА ---
st.title("🎓 StudyBot - Навчальний Асистент")

# Вкладки (Tabs - вимога завдання)
tab_chat, tab_notes = st.tabs(["💬 Чат з Асистентом", "📝 Мої Нотатки"])

with tab_chat:
    # Відображення історії повідомлень
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            
    # Поле вводу
    if prompt := st.chat_input("Напиши своє запитання тут..."):
        # Відображаємо запит юзера
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
            
        # Відображаємо спінер завантаження (вимога завдання)
        with st.chat_message("assistant"):
            with st.spinner("Думаю... шукаю інструменти..."):
                response, updated_notes = run_agent(prompt, st.session_state.thread_id)
                st.session_state.notes = updated_notes # Оновлюємо нотатки
                
                # Стрімінг відповіді (вимога завдання)
                def stream_data(text):
                    for word in text.split(" "):
                        yield word + " "
                        time.sleep(0.02)
                st.write_stream(stream_data(response))
                
        st.session_state.messages.append({"role": "assistant", "content": response})

with tab_notes:
    st.header("Твоя база знань")
    if not st.session_state.notes:
        st.info("Тут поки порожньо. Попроси бота 'занотувати' щось важливе!")
    else:
        # Експандер (Expander - вимога завдання)
        for i, note in enumerate(st.session_state.notes):
            with st.expander(f"📌 Нотатка #{i+1}"):
                st.write(note)
