import torch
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
    global tokenizer, model, device
    
    print("Loading tokenizer and model...")
    try:
        tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
        model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_PATH)
        
        
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        model.to(device)
        
        print(f"Model loaded successfully on device: {device}")
    except Exception as e:
        print(f"Error loading model: {e}")
        raise


@app.get("/")
def root():
    return {"msg": "Backend is running", "model_loaded": model is not None}


def generate_summary(text: str, max_length: int = 256, min_length: int = 20, num_beams: int = 4) -> str:
    """Generate summary for the given text"""
    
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
        raise HTTPException(status_code=500, detail=f"Error generating summary: {str(e)}")