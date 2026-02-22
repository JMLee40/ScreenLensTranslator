"""
NLLB-200 번역 엔진 (ScreenLens 대체용)
==========================================
모델: facebook/nllb-200-distilled-1.3B
- 번역 전용 seq2seq 모델 (200개 언어 지원)
- 일본어→한국어, 영어→한국어 모두 지원
- 속도: 1~5초 (ScreenLens 12B 대비 5~10배 빠름)
- VRAM: ~2.5GB (4-bit 불필요)

교체 방법:
  1. 이 파일을 translate.py로 이름 변경 (기존 translate.py 백업)
  2. 앱 재시작 시 자동으로 모델 다운로드 (~2.4GB)
"""
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
import torch

model_id = "facebook/nllb-200-distilled-1.3B"

print("모델 로딩 중...")
tokenizer = AutoTokenizer.from_pretrained(model_id)
model = AutoModelForSeq2SeqLM.from_pretrained(
    model_id,
    torch_dtype=torch.float16,
    device_map="cuda",
)
model.eval()
print("로딩 완료!")

# NLLB-200 언어 코드 (flores200 형식)
_TARGET_CODE = {
    "korean":     "kor_Hang",
    "english":    "eng_Latn",
    "japanese":   "jpn_Jpan",
    "chinese":    "zho_Hans",
    "french":     "fra_Latn",
    "german":     "deu_Latn",
    "spanish":    "spa_Latn",
    "portuguese": "por_Latn",
    "russian":    "rus_Cyrl",
    "italian":    "ita_Latn",
    "arabic":     "arb_Arab",
    "thai":       "tha_Thai",
    "vietnamese": "vie_Latn",
}

_SOURCE_CODE = {
    "ja": "jpn_Jpan",
    "ko": "kor_Hang",
    "zh": "zho_Hans",
    "en": "eng_Latn",
}


def _lang_name_to_code(lang: str) -> str:
    return _TARGET_CODE.get(lang.lower(), "kor_Hang")


def _detect_source_lang(text: str) -> str:
    if not text:
        return "eng_Latn"
    n = max(len(text), 1)
    hiragana = sum(1 for c in text if "\u3040" <= c <= "\u309f")
    katakana = sum(1 for c in text if "\u30a0" <= c <= "\u30ff")
    hangul   = sum(1 for c in text if "\uac00" <= c <= "\ud7af")
    cjk      = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
    if (hiragana + katakana) / n > 0.05:
        return "jpn_Jpan"
    if hangul / n > 0.2:
        return "kor_Hang"
    if cjk / n > 0.2:
        return "zho_Hans"
    return "eng_Latn"


def translate(text: str, target_lang: str = "Korean") -> str:
    src_flores = _detect_source_lang(text)
    tgt_flores = _lang_name_to_code(target_lang)

    # 소스 언어 토크나이저 설정
    tokenizer.src_lang = src_flores
    inputs = tokenizer(text.strip(), return_tensors="pt", padding=True).to("cuda")

    forced_bos = tokenizer.convert_tokens_to_ids(tgt_flores)
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            forced_bos_token_id=forced_bos,
            max_new_tokens=400,
            num_beams=4,
        )

    result = tokenizer.batch_decode(outputs, skip_special_tokens=True)[0]
    return result.strip()


# 테스트
if __name__ == "__main__":
    print(translate("The player character moves forward and attacks the enemy."))
    print(translate("ゲーム、ボイス・ASMR\nマンガ・CG、タテヨミ、ボイスコミック"))
