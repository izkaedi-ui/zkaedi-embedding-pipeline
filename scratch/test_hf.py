import sys
from transformers import AutoTokenizer, ClapModel, ClapProcessor

try:
    print("Attempting to load tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained("laion/clap-htsat-unfused")
    print("✅ Tokenizer loaded successfully!")
    
    print("Attempting to load processor...")
    processor = ClapProcessor.from_pretrained("laion/clap-htsat-unfused")
    print("✅ Processor loaded successfully!")
    
except Exception as e:
    print(f"❌ Error occurred: {e}")
    sys.exit(1)
