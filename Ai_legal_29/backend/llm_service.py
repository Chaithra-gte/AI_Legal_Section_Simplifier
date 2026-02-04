import os
from groq import Groq
from dotenv import load_dotenv
import json

load_dotenv()

class LLMService:
    def __init__(self):
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        self.model = "llama-3.3-70b-versatile" # Using a high-performance Llama 3 model on Groq

    async def simplify_legal_text(self, text: str):
        # Retrieve relevant context
        try:
            from rag_service import rag_service
            retrieved_docs = rag_service.retrieve(text, k=2)
            context_text = "\n\n".join([f"Source: {doc['section']}\nContent: {doc['text']}" for doc in retrieved_docs])
        except Exception as e:
            print(f"RAG Retrieval failed: {e}")
            context_text = "No additional context available."

        prompt = f"""
        You are a legal expert specializing in making the law accessible to common people.
        Your task is to analyze the user's input, which could be a specific legal section OR a description of a situation (scenario).
        
        Using the provided retrieved legal context, identify the most relevant law/section and provide a simplified breakdown.
        
        Retrieved Legal Context:
        ---
        {context_text}
        ---

        User Input (Legal Section or Situation):
        {text}
        
        Please structure your response in the following JSON format:
        {{
            "section_name": "Exact Name and Number of the legal section (e.g., 'Section 302 IPC'). If multiple apply, list the most relevant one.",
            "simplified_explanation": "A very simple, clear, and jargon-free explanation of what this law means in the context of the input.",
            "real_life_example": "A relatable scenario where this specific law applies.",
            "punishment": "Details about imprisonment terms or other penalties for this section.",
            "bail_status": "Mention if the offense is Bailable or Non-Bailable.",
            "fine_amount": "Details about the fine amount if applicable.",
            "consequences": "A broader summary of the impact (legal record, reputation, etc.).",
            "advice": "General educational guidance on when to consult a lawyer for this specific matter."
        }}
        
        If the user described a situation, explicitly state which section of the law applies to that situation in the "section_name" field.
        Ensure the tone is helpful, educational, and reassuring. Avoid complex legal terms.
        Your response must ONLY be the JSON object.
        """
        
        try:
            chat_completion = self.client.chat.completions.create(
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                model=self.model,
                response_format={"type": "json_object"}
            )
            
            content = chat_completion.choices[0].message.content
            return json.loads(content)
        except Exception as e:
            print(f"Error in LLM service (Groq): {e}")
            return {
                "error": "Failed to simplify text. Please try again later.",
                "details": str(e)
            }

llm_service = LLMService()
