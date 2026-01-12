"""
Research Agent
---------------
This agent analyzes the user question and decides
what kind of information should be retrieved.
"""

def research_agent(user_question: str) -> dict:
    """
    Takes a user question and returns a refined search plan.
    """

    # Very simple logic for now (we will improve later)
    search_query = user_question.strip()

    plan = {
        "search_query": search_query,
        "top_k": 3
    }

    return plan

if __name__ == "__main__":
    question = "What is this document about?"
    plan = research_agent(question)
    print(plan)
