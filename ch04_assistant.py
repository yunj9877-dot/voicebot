

import os
import sys
import base64

# --- 0. 환경 설정 및 패치 ---
ffmpeg_path = r"C:\Users\asia\anaconda3\Library\bin"
if ffmpeg_path not in os.environ["PATH"]:
    os.environ["PATH"] += os.pathsep + ffmpeg_path

try:
    import audioop
except ImportError:
    from types import ModuleType
    mock_audioop = ModuleType("audioop")
    sys.modules["audioop"] = mock_audioop

import streamlit as st
from openai import OpenAI
from audiorecorder import audiorecorder

# --- 1. 페이지 설정 ---
st.set_page_config(page_title="AI 비서", page_icon="🎙️")

# 세션 상태 초기화
if "api_key" not in st.session_state:
    st.session_state.api_key = ""
if "query" not in st.session_state:
    st.session_state.query = ""
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "last_processed_audio" not in st.session_state:
    st.session_state.last_processed_audio = None
if "last_text" not in st.session_state:
    st.session_state.last_text = ""

# --- 2. 사이드바 ---
with st.sidebar:
    st.header("🔑 API 설정")
    if not st.session_state.api_key:
        temp_key = st.text_input("OpenAI API Key", type="password", placeholder="sk-...")
        if temp_key:
            st.session_state.api_key = temp_key
            st.rerun()
    else:
        st.success("✅ API 키 연결됨")
        if st.button("API 키 초기화"):
            st.session_state.api_key = ""
            st.session_state.chat_history = []
            st.rerun()
    
    st.divider()
    if st.button("대화 기록 삭제"):
        st.session_state.chat_history = []
        st.session_state.query = ""
        st.rerun()

# --- 3. 메인 화면 ---
st.title("🤖 AI 음성 & 텍스트 비서")

tab1, tab2 = st.tabs(["💬 텍스트 입력", "🎤 음성 입력"])

api_key = st.session_state.api_key

with tab1:
    user_text = st.text_input("질문을 입력하고 엔터를 치세요:", key="input_text")    # 1. 텍스트 입력 질문
    # 새로운 텍스트 질문이 들어왔을 때만 쿼리에 저장
    if user_text and user_text != st.session_state.last_text:
        st.session_state.query = user_text
        st.session_state.last_text = user_text

with tab2:
    st.write("마이크를 눌러 말씀하세요.")
    audio = audiorecorder("클릭하여 녹음", "녹음 중...", "녹음 완료", key="my_recorder")
    
    if len(audio) > 0:
        current_audio_bytes = audio.export().read()
        if st.session_state.last_processed_audio != current_audio_bytes:
            temp_file = "temp_audio.mp3"   # 음성입력내용읽기저장기능
            audio.export(temp_file, format="mp3")
            
            if api_key:
                client = OpenAI(api_key=api_key)
                with st.spinner("음성 인식 중..."):
                    with open(temp_file, "rb") as f:
                        transcript = client.audio.transcriptions.create(model="whisper-1", file=f)
                    st.session_state.query = transcript.text
                    st.session_state.last_processed_audio = current_audio_bytes

# --- 4. 처리 로직 (출력 변수 유지) ---
def autoplay_audio(file_path):
    with open(file_path, "rb") as f:
        data = f.read()
        b64 = base64.b64encode(data).decode()
        md = f'<audio src="data:audio/mp3;base64,{b64}" autoplay="true"></audio>'
        st.markdown(md, unsafe_allow_html=True)

# 질문 처리
if st.session_state.query and api_key:
    try:
        client = OpenAI(api_key=api_key)
        with st.spinner("AI 생각 중..."):
            res = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": st.session_state.query}]
            )
            answer = res.choices[0].message.content
        
        # TTS 생성
        out_file = "out6666.mp3"   #텍스트 질문입력에 대한 음성대답파일
        speech = client.audio.speech.create(model="tts-1", voice="alloy", input=answer)
        speech.write_to_file(out_file)

        # 대화 기록 저장
        st.session_state.chat_history.append({"role": "user", "content": st.session_state.query})
        st.session_state.chat_history.append({"role": "assistant", "content": answer})
        
        # 출력 후 쿼리 초기화
        st.session_state.query = ""
        
        # 중복 실행 방지를 위한 리런 (이 코드가 중복 출력을 막아줍니다)
        st.rerun()
        
    except Exception as e:
        st.error(f"오류 발생: {e}")
        st.session_state.query = ""

# --- 5. 대화 내역 표시 및 자동 재생 ---
# 가장 최근 답변이 있는 경우 음성 재생 (리런 후 여기서 한 번만 재생됨)
# if st.session_state.chat_history:
#     # 가장 마지막 메시지가 어시스턴트의 것이라면 오디오 재생
#     if st.session_state.chat_history[-1]["role"] == "assistant":
#         autoplay_audio("out8888.mp3")

# 채팅 로그 표시
for message in reversed(st.session_state.chat_history):
    with st.chat_message(message["role"]):
        st.write(message["content"])