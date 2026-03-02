#!/usr/bin/env python3
"""
Test script for improved Bengali legal text summarization.
Tests the enhanced prompt and output cleaning.
"""

import subprocess
import sys

# Sample Bengali legal text from the user
SAMPLE_LEGAL_TEXT = """এই মর্মে ঘোষণা করা যাচ্ছে যে, উক্ত চুক্তিপত্রটি উভয় পক্ষের স্বেচ্ছায় ও সুস্থ মস্তিষ্কে সম্পাদিত হয়েছে এবং এর সকল শর্তাবলী পক্ষদ্বয়ের জন্য বাধ্যতামূলক হবে। চুক্তির কোনো ধারা লঙ্ঘিত হলে ক্ষতিগ্রস্ত পক্ষ প্রযোজ্য আইন অনুযায়ী প্রতিকার প্রার্থনা করার অধিকার সংরক্ষণ করবে। এই চুক্তি সংশ্লিষ্ট দেশের প্রচলিত আইন দ্বারা নিয়ন্ত্রিত ও ব্যাখ্যাত হবে। উভয় পক্ষ চুক্তির শর্তাবলী সম্পূর্ণরূপে পাঠ ও অনুধাবন করে স্বাক্ষর করেছে।"""

OLLAMA_MODEL = "llama3.2:3b-text-q3_K_S"

def test_ollama_availability():
    """Check if Ollama is running"""
    try:
        result = subprocess.run(
            ["pgrep", "-f", "ollama"],
            capture_output=True,
            timeout=5
        )
        if result.returncode == 0:
            print("✓ Ollama is running")
            return True
        else:
            print("✗ Ollama is not running")
            return False
    except Exception as e:
        print(f"✗ Could not check Ollama: {e}")
        return False


def test_improved_prompt():
    """Test the improved prompt for legal text summarization"""
    print("\n" + "="*60)
    print("TESTING IMPROVED OLLAMA PROMPT")
    print("="*60)
    
    prompt = f"""আপনি একজন অভিজ্ঞ বাংলা আইনজীবী এবং আইনি নথি বিশ্লেষক। আপনার দায়িত্ব হল আইনি নথির সংক্ষিপ্ত সার তৈরি করা যা সকল গুরুত্বপূর্ণ বিষয় ধরে রাখে।

---নথি---
{SAMPLE_LEGAL_TEXT}
---শেষ---

নির্দেশনা:
• শুধুমাত্র বাংলায় উত্তর দিন
• চুক্তির মূল শর্তাবলী, পক্ষগুলির নাম, তারিখ এবং আইনি অধিকার সবসময় অন্তর্ভুক্ত করুন
• দায়িত্ব, শাস্তি এবং পরিণতি স্পষ্টভাবে উল্লেখ করুন
• অপ্রয়োজনীয় বিস্তারিত এড়িয়ে চলুন
• প্রথম ব্যক্তি ব্যবহার করবেন না, তৃতীয় ব্যক্তিতে লিখুন
• কোনো ইংরেজি শব্দ বা অতিরিক্ত ব্যাখ্যা যোগ করবেন না

সংক্ষিপ্ত সার:
"""
    
    print("\n📝 Input Text:")
    print(f"Length: {len(SAMPLE_LEGAL_TEXT)} characters")
    
    print("\n🤖 Calling Ollama with improved prompt...")
    print("(This may take 30-60 seconds...)\n")
    
    try:
        result = subprocess.run(
            ["ollama", "run", OLLAMA_MODEL, prompt],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            summary = result.stdout.strip()
            print("✓ Ollama response received")
            print(f"Raw output length: {len(summary)} characters\n")
            print("RAW OUTPUT:")
            print("-" * 60)
            print(summary)
            print("-" * 60)
            
            # Test the cleaning function
            print("\n🧹 Testing improved output cleaning...\n")
            cleaned = clean_bengali_output(summary)
            print("CLEANED OUTPUT:")
            print("-" * 60)
            print(cleaned)
            print("-" * 60)
            print(f"Cleaned output length: {len(cleaned)} characters")
            
            if cleaned and len(cleaned) > 10:
                print("\n✓ Output cleaning successful!")
            else:
                print("\n⚠️  Output cleaning resulted in insufficient content")
        else:
            print(f"✗ Ollama error: {result.stderr}")
            
    except subprocess.TimeoutExpired:
        print("✗ Ollama timed out after 60 seconds")
    except Exception as e:
        print(f"✗ Error: {e}")


def clean_bengali_output(text: str) -> str:
    """Test the improved cleaning function"""
    if not text or not text.strip():
        return ""
    
    lines = text.split('\n')
    cleaned_lines = []
    
    for line in lines:
        line = line.strip()
        
        # Skip empty lines and common model artifacts
        if not line or line in ['---', '***', '###', '=====', '-----']:
            continue
        
        # Skip lines that are only English
        if line and not any(ord(c) >= 0x0980 and ord(c) <= 0x09FF for c in line):
            continue
        
        # Count character composition
        bengali_count = sum(1 for c in line if ord(c) >= 0x0980 and ord(c) <= 0x09FF)
        english_count = sum(1 for c in line if c.isalpha() and 0x41 <= ord(c) <= 0x7A)
        total_chars = len([c for c in line if c.isalnum() or (0x0980 <= ord(c) <= 0x09FF)])
        
        if total_chars == 0:
            continue
        
        bengali_ratio = bengali_count / total_chars if total_chars > 0 else 0
        english_ratio = english_count / total_chars if total_chars > 0 else 0
        
        # Accept lines with strong Bengali presence
        if bengali_ratio > 0.7 or (bengali_ratio > 0.5 and english_ratio < 0.15):
            cleaned_lines.append(line)
    
    result = ' '.join(cleaned_lines).strip()
    
    while '  ' in result:
        result = result.replace('  ', ' ')
    
    return result if len(result) > 10 else text


if __name__ == "__main__":
    print("\n" + "="*60)
    print("BENGALI LEGAL TEXT SUMMARIZATION TEST")
    print("="*60)
    
    if not test_ollama_availability():
        print("\n⚠️  Ollama is not available. Please start Ollama and try again.")
        sys.exit(1)
    
    test_improved_prompt()
    
    print("\n" + "="*60)
    print("TEST COMPLETE")
    print("="*60)
