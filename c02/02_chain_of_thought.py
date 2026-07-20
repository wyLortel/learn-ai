# ============================================================
# CoT가 무엇인가? 단계적으로 해결해라 문제를 한번에 풀지말고
# ============================================================
# 하지만 요즘 잘 안쓰는듯 모델의 발전으로 알아서 잘 해주는듯함


import json
from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()

client = Anthropic()
MODEL = "claude-sonnet-4-6"

problem = """학교에 학생이 450명 있습니다.
남학생이 여학생보다 30명 많습니다.
여학생 중 40%가 안경을 쓰고 있습니다.
안경을 쓴 여학생은 몇 명입니까?"""


print("=" * 60)
print("프롬프트 기반 CoT")

#간단 단계별로 풀어주세요만 추가하면 모델이 알아서 스스로 풀이형식을 정함
print("\n--- 자유 형식 CoT ---")
response = client.messages.create(
    model=MODEL,
    max_tokens=512,
    messages=[{
        "role": "user",
        "content": f"{problem}\n\n단계별로 풀어주세요.",
    }],
)

print(response.content[0].text)
print(f"\n  [토큰: 입력 {response.usage.input_tokens} / 출력 {response.usage.output_tokens}]")

#클로드에게 구조를 정해줌
print("\n--- 구조 지정 CoT ---")
response = client.messages.create(
    model=MODEL,
    max_tokens=512,
    system="""문제를 풀 때 반드시 다음 구조로 응답하세요:
[정보 정리] 주어진 조건을 나열
[풀이] 단계별 계산 과정
[최종 답] 숫자만""",
    messages=[{"role": "user", "content": problem}],
)
print(response.content[0].text)
print(f"\n  [토큰: 입력 {response.usage.input_tokens} / 출력 {response.usage.output_tokens}]")


##하나는 편하지만 답이 정해진형식이 아니고 하나는 정해진 형식으로


print("2부: Extended Thinking (Reasoning Model)")
print("=" * 60)

print("\n--- 같은 문제를 Extended Thinking으로 풀기 ---")
response = client.messages.create(
    model=MODEL,
    max_tokens=16000,
    #이거 온오프 물론 가능
    thinking={"type": "adaptive"},   # 모델이 필요한 만큼 스스로 생각 이걸로 띵킹 설정
    messages=[{"role": "user", "content": problem}],
)


# 응답 content에는 thinking 블록과 text 블록이 나뉘어 들어옴.
# thinking 블록이 있었는지 기록하는 변수.
# 처음에는 아직 확인하지 않았으므로 False로 시작.
has_thinking = False

# response.content 안에 들어 있는 블록을 하나씩 꺼내서 block 변수에.
for block in response.content:
    if block.type == "thinking":
        has_thinking = True
        print("[thinking 블록 — 모델이 제공한 추론 요약]")
        print(f"{block.thinking}\n")
    elif block.type == "text":
        print(f"[text 블록 — 최종 응답]")
        print(f"{block.text}")

if not has_thinking:
    # not False는 True입니다.
    #
    # 즉, thinking 블록이 없었을 때만
    # 이 안내 문장을 출력합니다.
    print(
        "\n(모델이 이 문제는 thinking 없이 풀 수 있다고 "
        "판단했습니다 — adaptive의 특징)"
    )

print(
    f"\n  [토큰: 입력 {response.usage.input_tokens}"
    f" / 출력 {response.usage.output_tokens}]"
)
