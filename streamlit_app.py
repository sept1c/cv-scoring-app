import os
import streamlit as st
from openai import OpenAI
from dotenv import load_dotenv
from parse_hh import parse_hh_vacancy, vacancy_to_text

# ===== API KEY =====
load_dotenv()




api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    st.error("Не найден OPENAI_API_KEY. Добавь его в .env или в переменные окружения")
    st.stop()

client = OpenAI(
    api_key=api_key,
    project=os.getenv("OPENAI_PROJECT_ID")
)

SYSTEM_PROMPT = """
Проскорь кандидата, насколько он подходит для данной вакансии.

Сначала напиши короткий анализ, который будет пояснять оценку.
Отдельно оцени качество заполнения резюме (понятно ли, с какими задачами сталкивался кандидат и каким образом их решал?).
Потом представь результат в виде оценки от 1 до 10.
""".strip()

def request_gpt(system_prompt: str, user_prompt: str) -> str:
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
        max_tokens=900,
    )
    return response.choices[0].message.content


st.title("CV Scoring App")
st.caption("VERSION: HH TABS ENABLED ✅")  # маркер версии

tab1, tab2 = st.tabs(["Вакансия текстом", "Вакансия по ссылке (HH)"])

job_description = ""
with tab1:
    job_description = st.text_area("Введите описание вакансии", height=220)

with tab2:
    st.caption("Вставь ссылку на вакансию hh.ru и нажми кнопку парсинга.")
    job_url = st.text_input("Ссылка на вакансию hh.ru", placeholder="https://hh.ru/vacancy/....")

    if "parsed_job" not in st.session_state:
        st.session_state.parsed_job = ""

    if st.button("Спарсить вакансию"):
        if not job_url.strip():
            st.warning("Сначала вставь ссылку.")
        else:
            try:
                with st.spinner("Парсим hh.ru..."):
                    data = parse_hh_vacancy(job_url.strip())
                    st.session_state.parsed_job = vacancy_to_text(data)
                st.success("Готово! Вакансия распознана.")
            except Exception as e:
                st.error(f"Не удалось спарсить hh.ru: {e}")

    st.text_area(
        "Распарсенная вакансия (можно отредактировать)",
        value=st.session_state.parsed_job,
        height=260
    )

use_parsed = st.checkbox("Использовать распарсенную вакансию из вкладки HH", value=False)

cv = st.text_area("Введите описание резюме", height=220)

if st.button("Оценить резюме"):
    if not cv.strip():
        st.warning("Заполни резюме.")
        st.stop()

    if use_parsed:
        if not st.session_state.parsed_job.strip():
            st.warning("Сначала спарси вакансию (или вставь вакансию текстом).")
            st.stop()
        job_text = st.session_state.parsed_job
    else:
        if not job_description.strip():
            st.warning("Заполни описание вакансии (или включи использование HH).")
            st.stop()
        job_text = job_description

    with st.spinner("Оцениваем резюме..."):
        user_prompt = f"# ВАКАНСИЯ\n{job_text}\n\n# РЕЗЮМЕ\n{cv}"
        result = request_gpt(SYSTEM_PROMPT, user_prompt)

    st.subheader("Результат")
    st.write(result)
