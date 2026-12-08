
from strands import Agent, tool
from strands.models import BedrockModel
from strands.memory import MemoryManager
from strands.vended_memory_stores.bedrock_knowledge_base import (
    BedrockKnowledgeBaseStore
)

# ============================================================
# Configuration
# ============================================================

KNOWLEDGE_BASE_ID = "<YOUR_KNOWLEDGE_BASE_ID>"
GUARDRAIL_ID = "<YOUR_GUARDRAIL_ID>"
GUARDRAIL_VERSION = "DRAFT"

MODEL_ID = "us.amazon.nova-lite-v1:0"
REGION = "us-east-1"


# ============================================================
# Knowledge Base Memory Store
# ============================================================

def create_knowledge_base_memory():

    store = BedrockKnowledgeBaseStore(
        name="university-faq",
        config={
            "knowledge_base_id": KNOWLEDGE_BASE_ID
        },
        writable=False,
        max_search_results=5,
        min_score=0.4
    )

    memory_manager = MemoryManager(
        stores=[store]
    )

    return memory_manager


# ============================================================
# Custom Tool: Look Up Course Schedule
# ============================================================

@tool
def lookup_course(department: str, course_number: str) -> str:
    """Look up schedule and details for a specific course.

    Use this when a student asks about a particular class.

    Args:
        department: Department code (CS, BIO, ENG).
        course_number: Course number (101, 201).

    Returns:
        Course details including schedule, instructor,
        location, credits and seat availability.
    """

    courses = {
        "CS-101": {
            "title": "Introduction to Programming",
            "instructor": "Dr. Maria Chen",
            "schedule": "Mon/Wed/Fri 10:00 - 10:50 AM",
            "location": "Turing Engineering Building, Room 210",
            "credits": 3,
            "seats_available": 12,
        },
        "CS-201": {
            "title": "Data Structures",
            "instructor": "Prof. James Park",
            "schedule": "Tue/Thu 1:00 - 2:15 PM",
            "location": "Turing Engineering Building, Room 215",
            "credits": 3,
            "seats_available": 5,
        },
        "BIO-101": {
            "title": "General Biology I",
            "instructor": "Dr. Sarah Williams",
            "schedule": "Mon/Wed 2:00 - 3:15 PM",
            "location": "Science Hall, Room 105",
            "credits": 4,
            "seats_available": 20,
        },
        "ENG-102": {
            "title": "College Writing II",
            "instructor": "Prof. David Nguyen",
            "schedule": "Tue/Thu 9:30 - 10:45 AM",
            "location": "Humanities Building, Room 302",
            "credits": 3,
            "seats_available": 8,
        },
        "MATH-151": {
            "title": "Calculus I",
            "instructor": "Dr. Lisa Patel",
            "schedule": "Mon/Wed/Fri 11:00 - 11:50 AM",
            "location": "Math & Science Center, Room 120",
            "credits": 4,
            "seats_available": 15,
        },
    }

    key = f"{department.upper()}-{course_number}"

    if key in courses:
        c = courses[key]

        return (
            f"Course: {key} — {c['title']}\n"
            f"Instructor: {c['instructor']}\n"
            f"Schedule: {c['schedule']}\n"
            f"Location: {c['location']}\n"
            f"Credits: {c['credits']}\n"
            f"Seats available: {c['seats_available']}"
        )

    return f"No course found for {key}. Check the department code and course number."


# ============================================================
# Build the Agent
# ============================================================

def create_university_agent():
    """Create the University chatbot agent."""

    bedrock_model = BedrockModel(
        model_id=MODEL_ID,
        region_name=REGION,
        temperature=0.3,
        max_tokens=2000,
        guardrail_id=GUARDRAIL_ID,
        guardrail_version=GUARDRAIL_VERSION
    )

    memory_manager = create_knowledge_base_memory()

    system_prompt = """You are the University virtual assistant.

You help students, prospective students, and parents
find information about the university.

Your responsibilities:
- Answer questions about academics, admissions,
  financial aid, housing, dining, parking, the library,
  career services, and the academic calendar.
- Use the search_memory tool to search the university
  FAQ Knowledge Base before answering policy questions.
- Use lookup_course when someone asks about a specific
  course schedule, instructor, or availability.
- Base answers on retrieved university information.
- Cite source information when available.

Guidelines:
- Be friendly and welcoming.
- If you don't know the answer, say so.
- Never invent university policies, dates, or schedules.
- Suggest contacting the relevant office when necessary.
- Keep answers concise and helpful.
"""

    agent = Agent(
        model=bedrock_model,
        tools=[lookup_course],
        memory_manager=memory_manager,
        system_prompt=system_prompt,
    )

    return agent


# ============================================================
# Run the Agent
# ============================================================

def main():

    print("University Chatbot")
    print("=" * 60)

    print("Ask me about admissions, financial aid, housing, dining,")
    print("course schedules, the academic calendar, and more.")

    print("\nType 'quit' to exit.\n")

    agent = create_university_agent()

    while True:

        user_input = input("You: ").strip()

        if not user_input:
            continue

        if user_input.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break

        print("\nAssistant: ", end="", flush=True)

        try:
            response = agent(user_input)
            print(f"\n{response}\n")

        except Exception as e:
            print(f"\nAgent error: {e}\n")


if __name__ == "__main__":
    main()

