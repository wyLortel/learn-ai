from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()

client = Anthropic()
MODEL = "claude-sonnet-4-6"


#프롬프트 보낸거 답변 받는 코드
def call_llm(system, user_message):
    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=system,
        messages=[{"role": "user", "content": user_message}],
    )
    return response.content[0].text


print("=" * 60)
print("1부: 단일 호출 vs Prompt Chaining 비교")
print("관찰 포인트: 체인은 앞 단계 출력을 다음 단계 입력으로 전달합니다.")
print("=" * 60)

article = """인공지능 기술이 의료 분야에 혁신을 가져오고 있다.
특히 영상 진단에서 AI는 전문의 수준의 정확도를 보여주고 있으며,
조기 진단율을 30% 이상 높이는 성과를 거두었다.
그러나 의료 AI의 판단에 대한 법적 책임 소재가 불분명하고,
환자 데이터 프라이버시 문제도 여전히 과제로 남아있다.
또한 AI 진단 시스템 도입에 필요한 비용이 높아
소규모 병원에서는 접근이 어려운 실정이다."""


print("\n--- 단일 호출 ---")
result = call_llm(
    system="",
    user_message=f"""다음 기사를 분석하여:
1) 핵심 요약 (1줄)
2) 찬성 논점과 반대 논점 정리
3) 종합 평가

기사:
{article}""",
)
print(result)

# --- Prompt Chaining: 작업을 3단계로 나누어 연결 ---
print("\n--- Prompt Chaining (3단계) ---")

# Step 1: 긴 기사에서 핵심 사실만 먼저 뽑습니다.
print("[Step 1] 핵심 내용 추출")
step1_result = call_llm(
    system="기사의 핵심 내용을 요약하세요. 주요 사실과 수치만 간결하게 정리하세요.",
    user_message=article,
)
print(f"  → {step1_result}\n")

# Step 2: 1단계 요약을 바탕으로 찬반 논점을 나눕니다.
print("[Step 2] 찬반 논점 분석")
step2_result = call_llm(
    system="""아래 요약을 바탕으로 찬성 논점과 반대 논점을 각각 정리하세요.
형식:
찬성: ...
반대: ...""",
    user_message=f"기사 요약:\n{step1_result}",
)
print(f"  → {step2_result}\n")

# Step 3: 요약과 논점 분석을 합쳐 최종 평가를 만듭니다.
print("[Step 3] 종합 평가")
step3_result = call_llm(
    system="요약과 찬반 논점을 바탕으로 균형 잡힌 종합 평가를 2~3문장으로 작성하세요.",
    user_message=f"요약:\n{step1_result}\n\n논점 분석:\n{step2_result}",
)
print(f"  → {step3_result}")

'''
단일 호출에서는 그냥 한프롬프트에 다 작성함
하지만 프롬프트 체이닝에서는 나누어서 잘게 문제를 나누어서 해결
그럼으로서 보다 더 퀄리티가 높은 대답을 얻는게 가능해짐
llm은 프롬프트가 길수록 멍청해지기 떄문
'''
