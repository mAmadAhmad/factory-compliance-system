# src/nlp/parser.py
import os
import json
from groq import Groq
from dotenv import load_dotenv
from src.nlp.extractor import PolicyExtractor
from src.nlp.validator import PolicySchema

load_dotenv()

class PolicyParser:
    """Orchestrates structured LLM analysis over the raw text to extract grounded rules."""
    def __init__(self, pdf_path: str, output_json_path: str):
        self.extractor = PolicyExtractor(pdf_path)
        self.output_json_path = output_json_path
        
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY environment variable is missing.")
        self.client = Groq(api_key=api_key)

    def parse_and_save(self):
        raw_policy_text = self.extractor.extract_clean_text()
        
        # Explicitly enforce the exact schema in the system prompt
        schema_instructions = PolicySchema.model_json_schema()
        system_prompt = (
            "You are a strict technical safety auditor extracting rules from a compliance document. "
            "You must output ONLY valid JSON that strictly adheres to this exact schema: \n"
            f"{json.dumps(schema_instructions)}\n\n"
            "Map sections containing 'WARNING' to HIGH severity, and 'CRITICAL SAFETY NOTICE' to CRITICAL. "
            "Do not include any extra root keys."
        )

        try: 
        
            chat_completion = self.client.chat.completions.create(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Extract the rules from this policy text:\n\n{raw_policy_text}"}
                ],
                model="llama-3.3-70b-versatile",
                response_format={"type": "json_object"},
                temperature=0.0
            )
            
            response_content = chat_completion.choices[0].message.content
            validated_data = PolicySchema.model_validate_json(response_content)

        except Exception as e:
            print(f"Error during LLM inference or schema validation: {e}")
            return
        
        os.makedirs(os.path.dirname(self.output_json_path), exist_ok=True)
        with open(self.output_json_path, "w", encoding="utf-8") as f:
            f.write(validated_data.model_dump_json(indent=2))
            
        print(f"Validation successful. JSON written to: {self.output_json_path}")

if __name__ == "__main__":
    parser = PolicyParser("compliance_policy.pdf", "outputs/compliance_rules.json")
    parser.parse_and_save()