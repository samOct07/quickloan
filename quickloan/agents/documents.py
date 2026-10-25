"""Document-grounded response node."""

from ..state import QuickLoanState
from .common import generate_answer, response_update
from .policy import is_general_product_question


def documents_agent(state: QuickLoanState) -> QuickLoanState:
    """Answer from retrieved source documents, refusing unsupported specifics."""
    message = state["customer_message"]
    if is_general_product_question(message):
        response, usage = generate_answer(state, "Answer only general product questions.")
        return response_update(
            state, response, retrieved_documents=[], token_usage=usage
        )

    from ..retrieval import retrieve_documents

    matches = retrieve_documents(message)
    if not matches:
        response = (
            "I could not find a relevant FastFinance document to verify that. "
            "Please contact FastFinance for the current information."
        )
        return response_update(state, response, retrieved_documents=[])

    context = "\n\n".join(
        f"[{match['source']}]\n{match['text']}" for match in matches
    )
    prompt = (
        "Answer the applicant using only the retrieved source excerpts below. "
        "If an answer is not present, say so. Cite the source filename. Do not "
        "state interest rates, processing fees, or calculate an EMI.\n\n"
        f"Retrieved excerpts:\n{context}"
    )
    response, usage = generate_answer(state, prompt)
    sources = sorted({item["source"] for item in matches})
    response += "\n\nSources: " + ", ".join(sources)
    return response_update(
        state,
        response,
        retrieved_documents=sources,
        token_usage=usage,
    )
