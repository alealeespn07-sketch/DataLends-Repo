
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR=Path(__file__).resolve().parent.parent
INSTANCE_DIR=BASE_DIR/"instance"
UPLOAD_FOLDER=INSTANCE_DIR/"uploads"
DATABASE_PATH=INSTANCE_DIR/"datalends.db"

load_dotenv(BASE_DIR/".env")

def env_bool(name,default=False):
    value=os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1","true","yes","on","si","sí"}

AI_PROVIDER=os.getenv(
    "AI_PROVIDER","openai_compatible"
).strip().lower().replace("-","_")

if AI_PROVIDER=="anthropic":
    DEFAULT_AI_URL="https://api.anthropic.com/v1/messages"
elif AI_PROVIDER in {"gemini","google","google_gemini"}:
    DEFAULT_AI_URL=(
        "https://generativelanguage.googleapis.com/v1beta/"
        "models/{model}:generateContent"
    )
else:
    DEFAULT_AI_URL="https://api.openai.com/v1/chat/completions"

OPENAI_COMPATIBLE_NAMES={
    "openai",
    "openai_compatible",
    "compatible",
    "custom"
}

legacy_key=(
    os.getenv("OPENAI_API_KEY","")
    if AI_PROVIDER in OPENAI_COMPATIBLE_NAMES
    else ""
)

legacy_model=(
    os.getenv("OPENAI_MODEL","")
    if AI_PROVIDER in OPENAI_COMPATIBLE_NAMES
    else ""
)

AI_API_KEY=(
    os.getenv("AI_API_KEY") or legacy_key or ""
).strip()

AI_MODEL=(
    os.getenv("AI_MODEL") or legacy_model or ""
).strip()

if os.getenv("AI_API_URL"):
    AI_API_URL=os.getenv("AI_API_URL").strip()
elif (
    AI_PROVIDER in OPENAI_COMPATIBLE_NAMES
    and os.getenv("OPENAI_API_URL")
):
    AI_API_URL=os.getenv("OPENAI_API_URL").strip()
else:
    AI_API_URL=DEFAULT_AI_URL

class Config:
    INSTANCE_DIR=str(INSTANCE_DIR)
    UPLOAD_FOLDER=str(UPLOAD_FOLDER)
    DATABASE_PATH=str(DATABASE_PATH)
    MAX_CONTENT_LENGTH=50*1024*1024
    ALLOWED_EXTENSIONS={"csv","xlsx"}

    AI_PROVIDER=AI_PROVIDER
    AI_API_KEY=AI_API_KEY
    AI_MODEL=AI_MODEL
    AI_API_URL=AI_API_URL

    AI_TIMEOUT_SECONDS=int(
        os.getenv("AI_TIMEOUT_SECONDS","75")
    )

    AI_MAX_OUTPUT_TOKENS=int(
        os.getenv("AI_MAX_OUTPUT_TOKENS","1800")
    )

    AI_TOKEN_PARAMETER=os.getenv(
        "AI_TOKEN_PARAMETER",
        "max_completion_tokens"
    ).strip()

    AI_JSON_MODE=env_bool("AI_JSON_MODE",True)

    AI_ANTHROPIC_VERSION=os.getenv(
        "AI_ANTHROPIC_VERSION",
        "2023-06-01"
    ).strip()
