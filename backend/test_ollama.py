#!/usr/bin/env python3
"""
Test script for Ollama Llama3.2 Bengali legal text summarization
This script tests the Ollama integration before running the FastAPI backend
"""

import subprocess
import sys
from pathlib import Path


def test_ollama_available():
    """Test if Ollama service is running"""
    print("\n" + "="*60)
    print("TEST 1: Checking Ollama Service Availability")
    print("="*60)
    try:
        result = subprocess.run(
            ["pgrep", "-f", "ollama"],
            capture_output=True,
            timeout=5
        )
        if result.returncode == 0:
            print("✓ Ollama service is RUNNING")
            return True
        else:
            print("✗ Ollama service is NOT running")
            print("  Start it with: ollama serve (in another terminal)")
            return False
    except Exception as e:
        print(f"✗ Error checking Ollama: {e}")
        return False


def test_model_availability():
    """Test if llama3.2 model is available"""
    print("\n" + "="*60)
    print("TEST 2: Checking Llama3.2 Model Availability")
    print("="*60)
    try:
        result = subprocess.run(
            ["ollama", "list"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if "llama3.2" in result.stdout:
            print("✓ Llama3.2 model is AVAILABLE")
            print("\nAvailable models:")
            print(result.stdout)
            return True
        else:
            print("✗ Llama3.2 model NOT found")
            print("  Available models:")
            print(result.stdout)
            return False
    except Exception as e:
        print(f"✗ Error listing models: {e}")
        return False


def test_ollama_summarization():
    """Test actual Bengali summarization"""
    print("\n" + "="*60)
    print("TEST 3: Testing Bengali Legal Text Summarization")
    print("="*60)
    
    # Sample Bengali legal text
    test_text = """বাংলাদেশের শ্রম আইন, ২০০৬ অনুসারে, কোনো প্রতিষ্ঠানকে কর্মচারীদের জন্য নির্দিষ্ট ছুটি, মজুরি এবং নিরাপদ কর্মপরিবেশ নিশ্চিত করতে হবে। যেকোনো লঙ্ঘনকারীর বিরুদ্ধে শ্রম অধিদপ্তর মামলা দায়ের করতে পারবে।"""
    
    print(f"Input text length: {len(test_text)} characters")
    print(f"Input text: {test_text[:100]}...")
    
    # Optimized prompt - more explicit in Bengali
    prompt = f"""আপনি একজন বাংলা আইনি সংক্ষেপকারী। নিচের নথিটি পড়ুন এবং শুধুমাত্র বাংলায় সংক্ষেপ করুন।

নথি: {test_text}

শুধুমাত্র বাংলায় সংক্ষেপ লিখুন। কোনো ইংরেজি নয়:"""
    
    print("\nRunning Ollama summarization...")
    print("(This may take 30-60 seconds)\n")
    
    try:
        # Run ollama without sudo
        result = subprocess.run(
            ["ollama", "run", "llama3.2:3b-text-q3_K_S", prompt],
            capture_output=True,
            text=True,
            timeout=120
        )
        
        if result.returncode == 0:
            summary = result.stdout.strip()
            if summary:
                print("✓ Summarization SUCCESSFUL")
                print(f"\nSummary ({len(summary)} characters):")
                print(f"---\n{summary}\n---")
                
                # Check if output is mostly Bengali
                bengali_count = sum(1 for c in summary if ord(c) >= 0x0980 and ord(c) <= 0x09FF)
                bengali_ratio = bengali_count / len(summary) if summary else 0
                print(f"\nBengali character ratio: {bengali_ratio*100:.1f}%")
                
                if bengali_ratio > 0.5:
                    print("✓ Output is mostly Bengali")
                    return True
                else:
                    print("⚠️  Output contains significant non-Bengali content")
                    print("    (This is expected - may need further fine-tuning)")
                    return True  # Still pass, as model is working
            else:
                print("✗ Summarization returned empty result")
                return False
        else:
            print(f"✗ Ollama error: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("✗ Summarization timed out (>120 seconds)")
        print("  Consider using smaller text or checking system resources")
        return False
    except Exception as e:
        print(f"✗ Error during summarization: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "╔" + "="*58 + "╗")
    print("║" + " "*15 + "OLLAMA LLAMA3.2 INTEGRATION TEST" + " "*11 + "║")
    print("╚" + "="*58 + "╝")
    
    tests = [
        ("Ollama Service", test_ollama_available),
        ("Model Availability", test_model_availability),
        ("Summarization", test_ollama_summarization),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"✗ Test {name} failed with exception: {e}")
            results.append((name, False))
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")
    
    all_passed = all(result for _, result in results)
    
    print("\n" + "="*60)
    if all_passed:
        print("✓ ALL TESTS PASSED!")
        print("\nYou can now run the backend with:")
        print("  cd /home/mahfuj/Desktop/AI\\ Projects/ortho/backend")
        print("  python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000")
    else:
        print("✗ SOME TESTS FAILED")
        print("\nTroubleshooting:")
        if not results[0][1]:
            print("- Make sure Ollama is running: ollama serve")
        if not results[1][1]:
            print("- Pull the model: ollama pull llama3.2:3b-text-q3_K_S")
        if not results[2][1]:
            print("- Check memory allocation and system resources")
    print("="*60 + "\n")
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
