from modules.memory import Memory
import os

# Make sure API key is available
if not os.getenv("OPENAI_API_KEY"):
    print("❌ OPENAI_API_KEY is not set.")
    exit()

print("✅ API key loaded")

# Initialize memory
try:
    mem = Memory()
    print("✅ Memory initialized")
except Exception as e:
    print(f"❌ Memory init error: {e}")
    exit()

# Add a test message
try:
    mem.add("user", "This is a test memory about my favorite color being blue.")
    print("✅ Test message added")
except Exception as e:
    print(f"❌ Add error: {e}")
    exit()

# Retrieve a test query
try:
    results = mem.retrieve("What is my favorite color?", k=3)
    print("✅ Retrieval complete")
    print("Results:", results)
except Exception as e:
    print(f"❌ Retrieval error: {e}")
    exit()
