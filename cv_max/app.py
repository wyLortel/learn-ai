import json
import time  # 걸린시간(elapsed) 측정용 - 실습 P02: 모델 플레이그라운드에서 씀
#파일 경로 다루기
from pathlib import Path

#웹서버 만들고  ender_template이걸로 html파일 보여주고
# 스트림으로 스트리밍 응답 도중에도 Flask의 현재 요청 정보(request context)를 유지해주는 함수
#여기서 플라스크 요청 정보란 리퀘스트에 오는 정보 덩어리들인듯
from flask import Flask, render_template, request, Response, stream_with_context, jsonify
from dotenv import load_dotenv
from anthropic import Anthropic


load_dotenv()

app = Flask(__name__)
client = Anthropic()
MODEL = "claude-sonnet-4-6"

##-----------여기서 부터는 실습 P02(모델 플레이그라운드) merge 코드--------------##
#모델 중앙관리 여기서 뺴옴
MODELS = {
    "haiku": {
        "id": "claude-haiku-4-5-20251001",
        "label": "Haiku 4.5",
        "speed": "가장 빠름",
        "cost": "가장 저렴",
        "suited": "분류, 추출, 간단 QA",
    },
    "sonnet": {
        "id": "claude-sonnet-4-6",
        "label": "Sonnet 4.6",
        "speed": "균형",
        "cost": "중간",
        "suited": "범용, 코딩, 분석",
    },
    "opus": {
        "id": "claude-opus-4-8",
        "label": "Opus 4.8",
        "speed": "느림",
        "cost": "비쌈",
        "suited": "복잡한 추론, 창작",
    },
}


DEFAULT_MODEL_KEY = "sonnet"
DEFAULT_TEMPERATURE = 1.0
DEFAULT_MAX_TOKENS = 1024

##-----------여기까지가 실습 P02 merge 코드--------------##

##프롬프트 로드 함수
# 자기 현재 폴더에 부모 폴더 찾기
BASE_DIR = Path(__file__).resolve().parent
#그 폴더에 프롬프트 라는 폴더를 찾음
PROMPT_DIR = BASE_DIR / "prompts"
#마크다운 파일을 읽어 문자열로 변환
def load_prompt(filename):
    #prompts 디렉토리에서 MD 파일을 읽어 문자열로 반환.
    return (PROMPT_DIR / filename).read_text(encoding="utf-8")


#페르소나 정의
PERSONAS = {
    "cvmax": {
        "system": load_prompt("cvmax.md"),
    },
}

DEFAULT_PERSONA_ID = "cvmax"

#세션별 대화 히스토리 (실습용이라 서버 메모리에만 저장)
# 아 대화 기록을 계속 기억할 빈상자
conversations: dict[str, list] = {}

@app.route('/')
def index():
    return render_template('index.html' , models = MODELS, default_model_key = DEFAULT_MODEL_KEY)


@app.route("/chat", methods=["POST"])
def chat():
    #프론트에서 보낸 json 요청 전체
    data = request.json
    #사용자가 보낸 메시지 담기
    user_message = data['message']
    #세션 아이디가 있으면 꺼내고 없으면 디폴트를 써라
    #세션아이디란 무엇인가 여러사용자들의 기록을 구분하기위한 식별자
    session_id = data.get("session_id", "default")

    #실습 P02: 모델 플레이그라운드 - 모델/온도/최대토큰을 프론트에서 고를 수 있게 함
    #안 보내면(예전 방식대로 호출하면) 기본값으로 지금까지와 똑같이 동작함
    #--처음 프론트에서 준값이 맞는지 검사 --
    #프론트에서 준 모델 받아옴 없으면 디폴트 모델값으로
    model_key = data.get("model", DEFAULT_MODEL_KEY)
    #또 모델을 받아왔는데 우리가 설정한 모델키에 없다면 디폴트 모델키사용
    if model_key not in MODELS:
        model_key = DEFAULT_MODEL_KEY
    #검사가 끝났으니 모델에서 정보를 꺼내옴
    model_info = MODELS[model_key]
    #타입 이상하게 줄수있으니 변형
    '''
    temperature 낮음
    → 답변이 차분하고 일정함
    → 코딩, 정확한 설명 등에 적합

    temperature 높음
    → 답변이 다양하고 창의적임
    → 아이디어, 이야기 만들기 등에 적합
    '''
    temperature = float(data.get("temperature", DEFAULT_TEMPERATURE))
    max_tokens = int(data.get("max_tokens", DEFAULT_MAX_TOKENS))

    #페르소나가 하나뿐이므로 서버에 고정해서 저장 누가 와도 이 디폴트 페르소나가 대응
    persona_id = DEFAULT_PERSONA_ID
    #실제 페르소나 정보 꺼내기  persona = 캐릭터 설정 전체 persona_id = 캐릭터 이름표
    persona = PERSONAS[persona_id]

    # 페르소나가 하나뿐이면 session_id만으로 대화방을 구분해도 됨.
    # 근데 이제 모델도 골라야 하니까 session+persona+model로 구분함 (실습 P02) - 이래야 모델별 히스토리가 따로 쌓여서 비교가 됨
    #conv_key 대화방 이름
    conv_key = f"{session_id}_{persona_id}_{model_key}"

    #만약 새로운 대화방이름의 사람이면 방하나 새로만듬
    if conv_key not in conversations:
        conversations[conv_key] = []

    #현재 대화방의 대화 기록 리스트 가져와서 거기에 추가
    history = conversations[conv_key]
    history.append({"role": "user", "content": user_message})


    '''
    stream.text_stream은 이터레이터. for 루프가 각 요소를 꺼낼 때:

    다음 요소가 올 때까지 블로킹됩니다 (네트워크 대기)
    요소가 오면 처리하고, 다시 다음 요소를 기다림
    모든 데이터가 다 올 때까지 반복
    데이터가 끝나면 루프 종료
    API 요청 시작
      ↓
    "안녕" 도착 → for 루프가 꺼냄 → yield로 브라우저에 전송
      ↓
    "하세" 도착 → for 루프가 꺼냄 → yield로 브라우저에 전송
      ↓
    "요" 도착 → for 루프가 꺼냄 → yield로 브라우저에 전송
      ↓
    (모두 완료) → 루프 종료 → 다음 코드 실행

    '''

    def generate():
        #스트리밍 응답 생성기 ai에게 스트리밍 요청보내기
        # 이설정으로 답변 만들어줄것 근데 한번에 주지말고 스트리밍으로 조금씩 줘
        #client.messages.create(...) 답변 만들고 한번에 다줘 이게 일반 요청
        #client.messages.stream(...) 답변 만드는대로 조금씩줘 (아 받는 족족 화면에 띄울려 그런거구나)
        start_time = time.time()  # 실습 P02: 응답 시간 측정 시작
        with client.messages.stream(
            model=model_info["id"],  # 실습 P02: 모델/온도/최대토큰을 요청에서 받은 값으로 설정
            max_tokens=max_tokens,
            temperature=temperature,
            #페르소나 문장꺼냄
            #이것도 스테일리스니까 계속 이 프롬프트를 계속 보내주는거구먼
            system=persona['system'],
            #지금 까지 대화 이력 같이 보내기 그래야 요놈이 기억해서 다읽고 할수있으니
            messages=history,
            #AI가 보내주는 실시간 답변 통로  as stream: 스트림에서 답변을 하나씩 뽑을수잇음
        ) as stream:
            #ai가 조각조각으로 나누어 보내는데 그 전체를 담을 바구니
            full_response = ''
            #ai가 답변 조각 줄때마다 하나씩 꺼내서 처리 그걸 바구니에 넣음
            #이 반복문은 Claude API 쪽에서 “더 이상 보낼 텍스트가 없음”이라고 알려주면 자동으로 끝.
            for text in stream.text_stream:
                full_response += text
                #스트리밍에선 한번에 보내는게 아닌 계속 보냄 그래서 return 대신 yield 사용
                # SSE는 각 이벤트를 "data: ...\n\n" 형태로 보냅니다.
                #서버가 브라우저에게 실시간으로 데이터 보냄
                #{json.dumps({'text': text})}파이썬 딕셔너리를 제이슨으로 바굼
                yield f"data: {json.dumps({'text': text})}\n\n"

            #응답이 끝나면 assistant 메시지를 히스토리에 저장
            history.append({"role": "assistant", "content": full_response})

            #브라우저에게 토큰 사용량도 알려주기
            #stream.get_final_message().usage 이게 토큰 사용량 꺼네는 거인듯
            usage = stream.get_final_message().usage
            elapsed = round(time.time() - start_time, 2)  # 실습 P02: 응답 시간 계산
            #done': True 데이터 다 나온거
            yield f"data: {json.dumps({'done': True, 'input_tokens': usage.input_tokens, 'output_tokens': usage.output_tokens, 'elapsed': elapsed})}\n\n"
    return Response(
        #스트리밍이 끝날때가지 지금 요청의 문맥을 유지해줘  계속 열어두고 데이터 받는듯
        stream_with_context(generate()),
        #이 응답은 SSE 스트림입니다.
        content_type="text/event-stream",
    )

@app.route("/reset", methods=["POST"])
def reset():
    """현재 페르소나의 대화 히스토리를 초기화합니다."""
    data = request.json
    session_id = data.get("session_id", "default")
    persona_id = data.get("persona", DEFAULT_PERSONA_ID)
    #실습 P02: 모델별로 히스토리를 분리했으니 reset도 현재 모델만 지워야 함
    model_key = data.get("model", DEFAULT_MODEL_KEY)
    if model_key not in MODELS:
        model_key = DEFAULT_MODEL_KEY
    conv_key = f"{session_id}_{persona_id}_{model_key}"
    #데이터 삭제
    conversations.pop(conv_key, None)
    #브라우저에게 응답 보내기
    return {"status": "ok"}





if __name__ == "__main__":
    app.run(debug=True, port=5001)
