import torch
import subprocess
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from pathlib import Path

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MODEL_PATH = str(Path(__file__).parent.parent / "mt5_legal_finetuned_best-ver2")

# Ollama configuration
OLLAMA_MODEL = "llama3.2:3b-text-q3_K_S"
USE_OLLAMA = True  # Flag to track if Ollama is available

tokenizer = None
model = None
device = None


class SummarizeRequest(BaseModel):
    text: str
    max_length: int = 256
    min_length: int = 20
    num_beams: int = 4


@app.on_event("startup")
async def load_model():
    """Load the model and tokenizer on startup"""
    global tokenizer, model, device, USE_OLLAMA
    
    # Check if Ollama is available
    if not check_ollama_availability():
        print("⚠️  Ollama not available. Falling back to MT5 model.")
        USE_OLLAMA = False
    else:
        print("✓ Ollama detected. Using Llama3.2 for summarization.")
    
    print("Loading MT5 tokenizer and model as fallback...")
    try:
        tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
        model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_PATH)
        
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        model.to(device)
        
        print(f"✓ MT5 Model loaded successfully on device: {device}")
    except Exception as e:
        print(f"✗ Error loading MT5 model: {e}")
        raise


def check_ollama_availability() -> bool:
    """Check if Ollama service is running"""
    try:
        result = subprocess.run(
            ["pgrep", "-f", "ollama"],
            capture_output=True,
            timeout=5
        )
        return result.returncode == 0
    except Exception as e:
        print(f"Could not check Ollama status: {e}")
        return False


def summarize_with_ollama(text: str) -> str:
    """
    Summarize Bengali legal text using Ollama Llama model.
    Uses system + user prompt split for better Bengali output.
    """

    # Combined prompt with system instructions and user task
    prompt = (
        "তুমি একজন বাংলাদেশী আইন বিশেষজ্ঞ। "
        "তোমার কাজ হলো জটিল আইনি বাংলা লেখাকে সাধারণ মানুষের বোধগম্য সহজ বাংলায় সংক্ষেপ করা। "
        "শুধুমাত্র বাংলায় উত্তর দাও। ইংরেজি শব্দ ব্যবহার করো না। "
        "উত্তরে কোনো ব্যাখ্যা বা ভূমিকা লেখো না — সরাসরি সারসংক্ষেপ লেখো।\n\n"
        "নিচের আইনি দলিলটি পড়ো এবং সাধারণ মানুষের ভাষায় সহজ বাংলায় সারসংক্ষেপ লেখো।\n\n"
        "সারসংক্ষেপে অবশ্যই থাকবে:\n"
        "१. এই দলিলে কী বিষয়ে চুক্তি বা ঘোষণা করা হয়েছে\n"
        "२. কে কার সাথে চুক্তি করছে (পক্ষগুলো)\n"
        "३. মূল শর্ত বা অধিকারগুলো কী কী\n"
        "४. কোনো লঙ্ঘন হলে কী হবে\n\n"
        f"আইনি দলিল:\n{text}\n\n"
        "সারসংক্ষেপ:"
    )

    try:
        # Use subprocess to call ollama without --system flag
        result = subprocess.run(
            [
                "ollama", "run", OLLAMA_MODEL,
                prompt,
            ],
            capture_output=True,
            text=True,
            timeout=None,
        )

        if result.returncode == 0:
            summary = result.stdout.strip()
            summary = clean_bengali_output(summary)
            if summary and len(summary.strip()) > 10:
                return summary
            else:
                print("⚠️  Ollama generated insufficient output")
                return ""
        else:
            print(f"Ollama error: {result.stderr}")
            return ""

    except Exception as e:
        print(f"Error calling Ollama: {e}")
        return ""


def clean_bengali_output(text: str) -> str:
    """
    Post-process Ollama output:
    - Strip the "সারসংক্ষেপ:" anchor if the model echoed it back
    - Remove lines with too little Bengali content
    - Remove boilerplate noise lines
    """
    if not text or not text.strip():
        return ""

    # Strip leading anchor text if model repeated the label
    for anchor in ["সারসংক্ষেপ:", "উত্তর:", "Summary:"]:
        if text.startswith(anchor):
            text = text[len(anchor):].strip()

    NOISE_LINES = {"---", "***", "###", "=====", "-----", "।।।", "..."}

    cleaned_lines = []
    for line in text.split("\n"):
        line = line.strip()

        if not line or len(line) < 3:
            continue
        if line in NOISE_LINES:
            continue

        bengali_chars = sum(1 for c in line if 0x0980 <= ord(c) <= 0x09FF)
        if bengali_chars < 3:
            continue

        # Reject lines that are predominantly English
        english_letters = sum(1 for c in line if c.isalpha() and ord(c) < 128)
        if english_letters > len(line) * 0.4:
            continue

        cleaned_lines.append(line)

    result = " ".join(cleaned_lines).strip()

    # Collapse multiple spaces
    while "  " in result:
        result = result.replace("  ", " ")

    return result


@app.get("/")
def root():
    return {"msg": "Backend is running", "model_loaded": model is not None}


def generate_summary(text: str, max_length: int = 256, min_length: int = 20, num_beams: int = 4) -> str:
    """
    Generate summary using available model (Ollama preferred, MT5 fallback).
    
    Args:
        text (str): The Bengali text to summarize
        max_length (int): Maximum length for MT5 output
        min_length (int): Minimum length for MT5 output
        num_beams (int): Beam search parameter for MT5
        
    Returns:
        str: Summarized text
    """
    
    # Try Ollama first if available
    if USE_OLLAMA:
        print("Using Ollama Llama3.2 model for summarization...")
        summary = summarize_with_ollama(text)
        if summary and len(summary.strip()) > 0:
            print("✓ Ollama summarization successful")
            return summary
        else:
            print("⚠️  Ollama returned empty result, falling back to MT5")
    
    # Fallback to MT5
    print("Using MT5 model for summarization...")
    input_text = "summarize: " + text
    input_ids = tokenizer.encode(input_text, return_tensors="pt", max_length=512, truncation=True)
    input_ids = input_ids.to(device)
    
    with torch.no_grad():
        outputs = model.generate(
            input_ids,
            max_length=max_length,
            min_length=min_length,
            num_beams=num_beams,
            early_stopping=True,
            length_penalty=1.5,
            no_repeat_ngram_size=2,
            do_sample=False,
            eos_token_id=tokenizer.eos_token_id
        )
    
    summary = tokenizer.decode(outputs[0], skip_special_tokens=True)
    return summary


@app.post("/summarize")
def summarize(payload: SummarizeRequest):
    """Endpoint to generate legal text summary"""
    if model is None or tokenizer is None:
        raise HTTPException(
            status_code=500,
            detail="Model not loaded. Please restart the server.",
        )

    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text is required")

    try:
        summary = generate_summary(
            text,
            max_length=payload.max_length,
            min_length=payload.min_length,
            num_beams=payload.num_beams,
        )
        return {"summary": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Summarization failed: {str(e)}")


@app.get("/status")
def status():
    """Get server status and available models"""
    return {
        "status": "running",
        "models": {
            "ollama": USE_OLLAMA,
            "ollama_model": OLLAMA_MODEL if USE_OLLAMA else "not available",
            "mt5": model is not None,
            "device": str(device)
        }
    }
