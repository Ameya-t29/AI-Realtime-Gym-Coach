from services.config.workout_config import PROMPT


class LLMCoach:
    def __init__(self, groq_client):
        self.client = groq_client
        self.history = []
        self.system_prompt = PROMPT

    def give_feedback(self, event, issue):  
        prompt = f"Event: {event}"  # get prompt

        if issue:  # add issues
            prompt += f" Form Issue: {issue}"

        messages = [
            {"role": "system", "content": self.system_prompt},
            *self.history[-10:],  # only pass last 10 messages
            {"role": "user", "content": prompt}
        ]

        try:
            response = self.client.chat.completions.create(
                model="openai/gpt-oss-120b",  # the llm model we using
                messages= messages,
                temperature=0.5  # balance between using new and same words
            )
            
        except Exception as e:
            print(f"Coach LLM unavailable: {e}")
            return "Keep good form and stay in view of the camera."

        text = response.choices[0].message.content.strip()   # remove any additional markdowns(#), or any extra spaces
        self.history.append({"role": "assistant", "content": text})

        return text