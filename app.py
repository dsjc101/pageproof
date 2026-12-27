import streamlit as st

from answer import answer


def render_result(result: dict) -> None:
    st.subheader("Answer")
    st.write(result["answer"])

    cited_pages = result["cited_pages"]
    cited_text = ", ".join(str(page) for page in cited_pages) if cited_pages else "None"
    with st.container(horizontal=True):
        st.metric("Seconds taken", f"{result['seconds']:.2f}")
        st.metric("Cited page", cited_text)

    st.subheader("Retrieved passages")
    # Default expander behavior avoids triggering a rerun when toggling passages.
    for idx, passage in enumerate(result["passages"], start=1):
        label = f"Passage {idx} — page {passage['page']} (score {passage['score']:.2f})"
        with st.expander(label):
            st.write(passage["text"])


st.title("Campus Q&A")
question = st.text_input(
    "Question",
    placeholder="Ask a question about the document",
)

if question.strip():
    with st.spinner("Searching and generating answer..."):
        qa_result = answer(question.strip())
    render_result(qa_result)
