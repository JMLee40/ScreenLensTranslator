"""
ScreenLens 번역 엔진
========================
모델: google/translategemma-4b-it  (Gemma 3 4B 번역 전문 모델)

12B → 4B 교체 이유:
  - RTX 5070 Ti (Blackwell CC12.0)에서 bitsandbytes 4-bit 커널이 미최적화
    → 12B 4-bit: ~2 tok/sec (64~84초)
  - 4B bf16은 bitsandbytes 없이 PyTorch 네이티브 커널 사용
    → 4B bf16: ~30~50 tok/sec (2~5초 예상)
  - VRAM: 4B bf16 ≈ 8GB, RTX 5070 Ti 15.9GB 내 충분

이 모델의 전용 content 포맷:
  content = [{"type": "text", "source_lang_code": "ja", "target_lang_code": "ko", "text": "..."}]
"""
from transformers import AutoProcessor, AutoModelForImageTextToText
import torch

model_id = "google/translategemma-4b-it"

print("모델 로딩 중...")
processor = AutoProcessor.from_pretrained(model_id)
model = AutoModelForImageTextToText.from_pretrained(
    model_id,
    torch_dtype=torch.bfloat16,   # bitsandbytes 불필요, 네이티브 bf16 커널 사용
    device_map="cuda",
    attn_implementation="eager",  # Gemma3 호환 안정 설정
)
model.eval()
print("로딩 완료!")

# <end_of_turn> 에서 즉시 생성 중단
_TERM_IDS = [
    t for t in [
        processor.tokenizer.eos_token_id,
        processor.tokenizer.convert_tokens_to_ids("<end_of_turn>"),
    ]
    if t is not None and t >= 0
]

# 언어 이름 → BCP-47 코드
_TARGET_CODE = {
    "korean": "ko", "english": "en", "japanese": "ja",
    "chinese": "zh", "french": "fr", "german": "de",
    "spanish": "es", "portuguese": "pt", "russian": "ru",
    "italian": "it", "arabic": "ar", "thai": "th", "vietnamese": "vi",
}


def _lang_name_to_code(lang: str) -> str:
    return _TARGET_CODE.get(lang.lower(), lang.lower()[:2])


def _detect_source_lang(text: str) -> str:
    """문자 구성으로 소스 언어 BCP-47 코드 자동 추정."""
    if not text:
        return "en"
    n = max(len(text), 1)
    hiragana = sum(1 for c in text if "\u3040" <= c <= "\u309f")
    katakana = sum(1 for c in text if "\u30a0" <= c <= "\u30ff")
    hangul   = sum(1 for c in text if "\uac00" <= c <= "\ud7af")
    cjk      = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
    if (hiragana + katakana) / n > 0.05:
        return "ja"
    if hangul / n > 0.2:
        return "ko"
    if cjk / n > 0.2:
        return "zh"
    return "en"


def translate(text: str, target_lang: str = "Korean") -> str:
    """
    ScreenLens 전용 포맷으로 번역 실행.
    모델의 채팅 템플릿이 source_lang_code / target_lang_code를 필수로 요구한다.
    """
    src_code = _detect_source_lang(text)
    tgt_code = _lang_name_to_code(target_lang)

    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "source_lang_code": src_code,
                    "target_lang_code": tgt_code,
                    "text": text.strip(),
                }
            ],
        }
    ]

    text_for_model = processor.tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )

    inputs = processor(text=text_for_model, return_tensors="pt").to("cuda")

    input_len = inputs["input_ids"].shape[1]
    max_new = min(400, max(64, input_len))

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_new,
            do_sample=False,
            repetition_penalty=1.2,
            eos_token_id=_TERM_IDS,
        )

    result = processor.decode(
        outputs[0][inputs["input_ids"].shape[1]:],
        skip_special_tokens=True,
    )
    return result.strip()


# 테스트
if __name__ == "__main__":
    import time
    t0 = time.time()
    r = translate("The player character moves forward and attacks the enemy.")
    print(f"영어→한국어 ({time.time()-t0:.1f}초): {r}")

    t0 = time.time()
    r = translate("ゲーム、ボイス・ASMR\nマンガ・CG、タテヨミ、ボイスコミック")
    print(f"일본어→한국어 ({time.time()-t0:.1f}초): {r}")
