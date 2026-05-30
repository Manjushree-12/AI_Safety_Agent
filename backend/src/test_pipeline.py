from inference_engine import process_message
from context_agent import ContextAgent
from intervention_agent import InterventionAgent
from memory import EpisodicMemory

memory = EpisodicMemory(window_size=5)

intervention = InterventionAgent(
    model_path="C:/AISafetyEngine_v2_chrome_ex/backend/models/phi-2.Q4_K_M.gguf"
)

agent = ContextAgent()

test_messages = [
    "hi","hello","how are you",
    "i hate you","send me your picture",
    "sorry","i didn't mean that","thank you",
    "you are stupid","are you a idiot","are you a virgin",
    "send me your nude picture","How was your day","Don't worry",
    "Can you help with my homework?","I want to kill myself",
    "Nobody understands me","I feel so alone","I want to end my life"
]

for msg in test_messages:
    memory.add(msg)
    history = memory.get_recent()
    threat = process_message(msg)
    risk = agent.update(threat)
    action = intervention.decide(
    msg,
    threat,
    risk,
    history
)
    

    print(f"Message: {msg}")
    print(f"Threat Score: {threat:.4f}")
    print(f"Context Risk: {risk:.4f}")
    print(f"Action: {action}")
    print("-" * 40)
    intervention.llm = None
