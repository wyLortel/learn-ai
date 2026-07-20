from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()

client = Anthropic()
MODEL = "claude-sonnet-4-6"


# ============================================================
# 1부: Zero-shot과 Few-shot 비교
# ============================================================

# 이 부분에서는 같은 감성 분류 문제를 두 가지 방법으로 실행합니다.
#
# 1. Zero-shot
#    예시 없이 명령만 줍니다.
#
# 2. Few-shot
#    정답 예시를 먼저 보여준 후 문제를 줍니다.
#
# 두 결과가 얼마나 다르게 나오는지 비교하는 실험입니다.



#ai에게 감성을 분류 시킬 실제 리뷰 문장 변수 저장
#이 문장은 2개의 감정이 들어감 긍정 과 부정 따라서 혼합을 기대
target_text = '배송이 하루만에 왔는데 포장이 찢어져 있었어요';

print("\n--- Zero-shot ---")

# ============================================================
print("=" * 60)
print("\n--- Zero-shot ---")


#클로드에 대한 응답 저장
response = client.messages.create(
    model=MODEL,
    max_tokens=100,
    messages=[{
        "role": "user",
        "content": f"다음 리뷰의 감성을 '긍정', '부정', '혼합' 중 하나로 분류.\n\n리뷰: {target_text}",
    }],
)

#컨텐츠의 첫번쨰 대답 0번쟤 블록
print(f"응답: {response.content[0].text}")


'''
이런 결과가 나옴 우리가 원하는 답은 아마 긍정 부정 혼합 중 하나인데 안나옴 ;;
### 분석 근거

| 요소 | 내용 | 감성 |
|------|------|------|
| 배송 속도 | 하루만에 도착 | ✅ 긍정 |
| 포장 상태 | 포장이 찢어져 있음
'''

# ------------------------------------------------------------
# Few-shot 실험
# ------------------------------------------------------------
#이번에는 정답 예시를 먼저 보여줌 먼저 사전에  user와 assistant 메시지를  넣ㅓ
#실제 대화한것처럼 해주고 클로드는 이걸 보고 같은형식으로 출력하게 유도
print("\n--- Few-shot ---")


response = client.messages.create(

    # 사용할 Claude 모델입니다.
    model=MODEL,

    # 답변에 사용할 최대 토큰 수입니다.
    max_tokens=100,

    # Claude에게 전달할 대화 기록입니다.
    messages=[

        # 예시를 주기 위해 대답을 넣어둠
        {
            "role": "user",
            "content": "리뷰: 정말 좋은 제품이에요! 추천합니다.",
        },
        {
            "role": "assistant",
            "content": "긍정",
        },
        {
            "role": "user",
            "content": "리뷰: 품질이 너무 안 좋고 환불도 어렵네요.",
        },


        {
            "role": "assistant",
            "content": "부정",
        },

        {
            "role": "user",
            "content": "리뷰: 기능은 좋은데 가격이 너무 비싸요.",
        },


        {
            "role": "assistant",
            "content": "혼합",
        },

        # 실제 문제
        {
            "role": "user",
            "content": f"리뷰: {target_text}",
        },
    ],
)

print(f"응답: {response.content[0].text}")
'''
이번에는 응답이 잘옴
응답: 혼합
'''


# 2부: Few-shot으로 출력 형식 통제
print()
print("=" * 60)
print("2부: Few-shot으로 출력 형식 통제")
response = client.messages.create(

    model=MODEL,

    max_tokens=100,

    messages=[

        {
            "role": "user",
            "content": (
                "텍스트: 오늘 서울에 폭우가 내려 "
                "지하철 운행이 지연되고 있습니다."
            ),
        },
        {
            "role": "assistant",
            "content": "#서울 #폭우 #지하철 #운행지연",
        },
        {
            "role": "user",
            "content": (
                "텍스트: 삼성전자가 신형 갤럭시를 출시하며 "
                "AI 기능을 대폭 강화했다."
            ),
        },
        {
            "role": "assistant",
            "content": "#삼성전자 #갤럭시 #출시 #AI",
        },
        # 실제 문제

        {
            "role": "user",
            "content": (
                "텍스트: 정부가 내년도 교육 예산을 늘려 "
                "초등학교 코딩 교육을 의무화한다."
            ),
        },
    ],
)
print(f"응답: {response.content[0].text}")

'''
결국 이것도 패턴을 미리 보여주고 레이블을 보여줌으로서 학습을 시키고 유도 하는듯
우리가 원하는 방식으로 출력시킬때 써먹을듯 말투나 아님 정해진 형식


이메일에서 일정 추출
이력서에서 이름·경력 추출
고객 문의에서 주문번호 추출
회의록에서 할 일과 담당자 추출
이럴때 많이 써먹는듯
'''
