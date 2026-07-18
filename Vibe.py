import os
from google import genai
from google.genai import types
from dotenv import load_dotenv

# Load environment variables (ensures GEMINI_API_KEY is picked up)
load_dotenv()

# Initialize the standard google-genai client
client = genai.Client()
MODEL_ID = 'gemini-2.5-flash'

def gather_codebase_context():
    """
    Reads all relevant project files in the directory to give Gemini 
    complete awareness of the current architecture and variables.
    """
    context = []
    valid_extensions = ('.py', '.md', '.html', '.txt')
    
    for filename in os.listdir('.'):
        if filename.endswith(valid_extensions) and filename != 'vibe.py':
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    file_content = f.read()
                    context.append(f"\n--- BEGIN {filename} ---\n{file_content}\n--- END {filename} ---")
            except Exception as e:
                print(f"Skipped {filename} due to read error: {e}")
                
    return "\n".join(context)

def start_vibe_session():
    print("⚡ Booting Gemini Vibe Coder...")
    context_data = gather_codebase_context()
    
    # Configure the model to act as your local co-pilot
    system_instruction = f"""
    You are an expert algorithmic trading developer. You are helping the user build 
    a highly optimized Nifty Point & Figure straddle dashboard.
    
    Here is the exact state of the current codebase. Read it carefully so you know 
    exactly what functions exist, what imports to use, and what is missing:
    
    {context_data}
    
    When asked to generate missing files (like pf_engine.py, camarilla.py, strikes.py, etc.), 
    output ONLY production-ready code that perfectly interfaces with poller.py and server.py.
    """
    
    # Initialize the chat session with the configuration payload
    chat = client.chats.create(
        model=MODEL_ID,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.2 # Kept low for deterministic, accurate code generation
        )
    )

    print("🟢 System online. Workspace context loaded.")
    print("Type your request below (e.g., 'Write the complete pf_engine.py file based on my config').")
    print("Type 'exit' or 'quit' to close the session.\n")

    while True:
        try:
            user_prompt = input("\n[You]: ")
            if user_prompt.lower() in ['exit', 'quit']:
                print("Closing vibe session...")
                break
                
            if not user_prompt.strip():
                continue

            print("...")
            # Stream the response directly to the terminal for a fluid vibe experience
            response_stream = chat.send_message_stream(user_prompt)
            
            print(f"\n[Gemini]:\n", end="")
            for chunk in response_stream:
                print(chunk.text, end="", flush=True)
            print("\n")
            
        except KeyboardInterrupt:
            print("\nSession interrupted. Type 'exit' to quit.")
        except Exception as e:
            print(f"\nAPI Error: {e}")

if __name__ == "__main__":
    start_vibe_session()