"""
Question Generator & Interactive Quiz module — grounded in uploaded PDFs.
Implements the Diagnostic & Quiz Generation specification from bankSKILL.md:
- Supports MCQs, Short-answer / Conceptual, Viva-style, and Coding / Worked-problem questions
- Grounded in retrieved document chunks & image descriptions with source citations
- Deterministic scoring for MCQs and rubric-based AI evaluation for free-text answers
- Stores attempt history with timestamps and supports JSON / Markdown export
"""

import os
import json
import re
from datetime import datetime
import streamlit as st
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage

import config
import ingest


ATTEMPTS_FILE = os.path.join(os.path.dirname(__file__), "quiz_attempts.json")


def _get_indexed_sources() -> list[str]:
    if os.path.exists(ingest.CACHE_FILE):
        try:
            with open(ingest.CACHE_FILE, "r") as f:
                return list(json.load(f).keys())
        except Exception:
            pass
    return []


def _retrieve_context_chunks(topic_focus: str = "", selected_doc: str = "All Documents", k: int = 10) -> list[dict]:
    """Retrieve grounded text & image-description chunks from ChromaDB + docstore."""
    retriever = ingest.get_retriever()
    vectorstore = retriever.vectorstore

    try:
        total_count = vectorstore._collection.count()
    except Exception:
        total_count = 0

    if total_count == 0:
        return []

    where_filter = {"source": selected_doc} if selected_doc != "All Documents" else None

    if topic_focus.strip():
        docs = vectorstore.similarity_search(
            topic_focus.strip(),
            k=min(k, total_count),
            filter=where_filter,
        )
    else:
        # Fetch a representative spread of chunks when no specific topic is typed
        raw = vectorstore.get(
            where=where_filter,
            limit=min(k, total_count),
            include=["documents", "metadatas"],
        )
        docs_list = raw.get("documents", []) or []
        metas_list = raw.get("metadatas", []) or []
        results = []
        for content, meta in zip(docs_list, metas_list):
            if not content or not meta:
                continue
            results.append({
                "source": meta.get("source", "Unknown"),
                "page": meta.get("page", "?"),
                "type": meta.get("type", "text"),
                "content": content,
            })
        return results

    # Resolve raw text from byte_store if available
    doc_ids = [d.metadata.get("doc_id") for d in docs if d.metadata.get("doc_id")]
    raw_bytes_list = retriever.byte_store.mget(doc_ids) if doc_ids else []
    raw_map = {did: rb for did, rb in zip(doc_ids, raw_bytes_list) if rb}

    results = []
    for d in docs:
        meta = d.metadata or {}
        doc_type = meta.get("type", "text")
        did = meta.get("doc_id")
        if doc_type == "text" and did in raw_map:
            text_val = raw_map[did].decode("utf-8", errors="ignore")
        else:
            text_val = d.page_content

        results.append({
            "source": meta.get("source", "Unknown"),
            "page": meta.get("page", "?"),
            "type": doc_type,
            "content": text_val,
        })
    return results


def _extract_json_array(raw_text: str) -> list[dict]:
    """Extract JSON array from LLM output, stripping markdown fences if present."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    start = cleaned.find("[")
    end = cleaned.rfind("]")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


def _extract_json_object(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


def generate_questions(
    context_items: list[dict],
    num_questions: int = 5,
    question_types: list[str] | None = None,
    difficulty: str = "Mixed",
    topic_focus: str = "",
) -> list[dict]:
    """Generate grounded questions with rubrics & source citations via Groq."""
    if not question_types:
        question_types = ["MCQ", "Short-Answer", "Viva-Style"]

    context_block = ""
    for idx, item in enumerate(context_items, 1):
        label = "Image Description" if item["type"] == "image" else "Text"
        context_block += (
            f"[Chunk {idx} | Source: {item['source']} | Page {item['page']} | {label}]\n"
            f"{item['content'][:1500]}\n\n"
        )

    focus_line = f"Focus specifically on the topic: '{topic_focus}'." if topic_focus.strip() else "Cover diverse key concepts from the material."

    prompt = f"""You are an expert academic assessment designer.
Generate exactly {num_questions} unique, non-repetitive questions grounded STRICTLY in the provided course material below.
Do NOT invent facts not supported by the chunks.

Allowed question types: {", ".join(question_types)}
Target difficulty: {difficulty} (use Easy, Medium, or Hard per question)
{focus_line}

Return ONLY a valid JSON array of objects. Each object MUST have these exact keys:
- "id": integer (1, 2, ...)
- "type": one of {json.dumps(question_types)}
- "difficulty": "Easy" | "Medium" | "Hard"
- "topic": short topic name covered by the question
- "question": clear question text
- "options": for "MCQ" ONLY, a list of 4 distinct option strings (e.g. ["A) ...", "B) ...", "C) ...", "D) ..."]); for non-MCQ types, an empty list []
- "correct_answer": for "MCQ", the exact matching option string from "options"; for other types, the expected model answer
- "rubric": concise grading rubric (key points required for full credit)
- "explanation": brief explanation referencing the concept
- "source_citation": document name and page number from the chunks (e.g. "notes.pdf, Page 4")

Course Material:
{context_block}
"""

    model = ChatGroq(
        model=config.ANSWER_MODEL,
        api_key=config.GROQ_API_KEY,
        max_tokens=4096,
        temperature=0.4,
    )
    response = model.invoke([HumanMessage(content=prompt)])
    questions = _extract_json_array(response.content)
    return questions


def evaluate_free_text_answer(question_obj: dict, user_answer: str) -> dict:
    """Rubric-based evaluation of a free-text answer using Groq."""
    if not user_answer.strip():
        return {"score": 0, "feedback": "No answer provided.", "met_criteria": []}

    prompt = f"""Evaluate the student's answer against the expected answer and rubric.
Be fair, constructive, and strictly grounded in the rubric.

Question ({question_obj.get('type', 'Short-Answer')}): {question_obj.get('question')}
Expected Answer: {question_obj.get('correct_answer')}
Grading Rubric: {question_obj.get('rubric')}

Student Answer:
{user_answer}

Return ONLY a valid JSON object with keys:
- "score": integer from 0 to 100
- "feedback": 2-3 sentences explaining what was correct and what was missing
- "met_criteria": list of short strings describing rubric points satisfied
"""
    model = ChatGroq(
        model=config.ANSWER_MODEL,
        api_key=config.GROQ_API_KEY,
        max_tokens=512,
        temperature=0.1,
    )
    response = model.invoke([HumanMessage(content=prompt)])
    return _extract_json_object(response.content)


def _load_attempts() -> list[dict]:
    if os.path.exists(ATTEMPTS_FILE):
        try:
            with open(ATTEMPTS_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return []


def _save_attempt(attempt: dict) -> None:
    attempts = _load_attempts()
    attempts.insert(0, attempt)
    with open(ATTEMPTS_FILE, "w") as f:
        json.dump(attempts[:50], f, indent=2)


def _questions_to_markdown(questions: list[dict]) -> str:
    lines = ["# Generated Question Bank\n"]
    for q in questions:
        lines.append(f"## Q{q.get('id')}. [{q.get('type')} · {q.get('difficulty')}] {q.get('topic', '')}")
        lines.append(f"{q.get('question')}\n")
        if q.get("options"):
            for opt in q["options"]:
                lines.append(f"- {opt}")
            lines.append("")
        lines.append(f"**Answer:** {q.get('correct_answer')}")
        lines.append(f"**Rubric:** {q.get('rubric')}")
        lines.append(f"**Source:** {q.get('source_citation')}\n")
        lines.append("---\n")
    return "\n".join(lines)


def render_question_generator():
    """Render the Question Generator & Diagnostic Quiz UI."""
    if "qg_questions" not in st.session_state:
        st.session_state.qg_questions = []
    if "qg_eval_results" not in st.session_state:
        st.session_state.qg_eval_results = None

    st.markdown(
        """
    <div style="text-align:center; padding: 2rem 0 1rem;">
        <h1 style="font-size:2.8rem; font-weight:700; color:white; letter-spacing:-0.02em;">
            📝 Question <span style="color:#a78bfa;">Generator</span>
        </h1>
        <p style="color:#94a3b8; font-size:1rem;">
            Generate grounded MCQs, Short-Answer, Viva, and Worked-Problem questions
            with rubrics, source citations, and interactive grading.
        </p>
    </div>
    """,
        unsafe_allow_html=True,
    )

    indexed_sources = _get_indexed_sources()
    if not indexed_sources:
        st.warning("⚠️ No PDFs indexed yet. Switch to **🔮 RAG Chat** (or upload a PDF in the sidebar) and process at least one document first.")
        return

    # ── Configuration Controls ────────────────────────────────────────────────
    with st.container():
        c1, c2, c3 = st.columns([1.4, 1, 1])
        with c1:
            selected_doc = st.selectbox(
                "Source Document",
                ["All Documents"] + indexed_sources,
                key="qg_doc_select",
            )
        with c2:
            difficulty = st.selectbox(
                "Difficulty Level",
                ["Mixed", "Easy", "Medium", "Hard"],
                key="qg_diff",
            )
        with c3:
            num_questions = st.slider(
                "Number of Questions",
                min_value=2,
                max_value=12,
                value=5,
                key="qg_num",
            )

        c4, c5 = st.columns([1.4, 1.6])
        with c4:
            question_types = st.multiselect(
                "Question Types",
                ["MCQ", "Short-Answer", "Viva-Style", "Coding / Worked-Problem"],
                default=["MCQ", "Short-Answer", "Viva-Style"],
                key="qg_types",
            )
        with c5:
            topic_focus = st.text_input(
                "Topic / Focus Area (optional)",
                placeholder="e.g., Dynamic Programming, Chart in Section 3, Methodology...",
                key="qg_topic",
            )

    if st.button("✨ Generate Questions", type="primary", use_container_width=True, key="qg_generate_btn"):
        if not question_types:
            st.error("Please select at least one question type.")
        elif not config.GROQ_API_KEY:
            st.error("GROQ_API_KEY is missing in your .env file.")
        else:
            with st.spinner("🔍 Retrieving grounded context and generating questions..."):
                try:
                    chunks = _retrieve_context_chunks(topic_focus=topic_focus, selected_doc=selected_doc, k=10)
                    if not chunks:
                        st.error("No indexed chunks found for the selected document.")
                    else:
                        questions = generate_questions(
                            context_items=chunks,
                            num_questions=num_questions,
                            question_types=question_types,
                            difficulty=difficulty,
                            topic_focus=topic_focus,
                        )
                        st.session_state.qg_questions = questions
                        st.session_state.qg_eval_results = None
                        st.success(f"✅ Generated {len(questions)} grounded questions!")
                except Exception as e:
                    st.error(f"❌ Failed to generate questions: {str(e)}")

    # ── Display Generated Questions ───────────────────────────────────────────
    questions = st.session_state.qg_questions
    if not questions:
        return

    st.markdown("---")

    tab_quiz, tab_bank, tab_history = st.tabs([
        "🎯 Interactive Quiz & Grading",
        "📖 Study Bank & Rubrics",
        "🕒 Attempt History",
    ])

    # ── Tab 1: Interactive Quiz ───────────────────────────────────────────────
    with tab_quiz:
        user_answers = {}
        for idx, q in enumerate(questions):
            qid = q.get("id", idx + 1)
            qtype = q.get("type", "Short-Answer")
            diff = q.get("difficulty", "Medium")
            topic = q.get("topic", "General")

            st.markdown(f"#### Q{qid}. {q.get('question', '')}")
            st.caption(f"Type: **{qtype}** · Difficulty: **{diff}** · Topic: **{topic}** · Source: `{q.get('source_citation', 'N/A')}`")

            if qtype == "MCQ" and q.get("options"):
                user_answers[idx] = st.radio(
                    f"Select answer for Q{qid}",
                    q["options"],
                    index=None,
                    key=f"qg_ans_{idx}",
                    label_visibility="collapsed",
                )
            else:
                user_answers[idx] = st.text_area(
                    f"Your answer for Q{qid}",
                    placeholder="Type your answer here...",
                    key=f"qg_ans_{idx}",
                    height=100,
                    label_visibility="collapsed",
                )
            st.markdown("")

        if st.button("✅ Submit & Evaluate Quiz", type="primary", key="qg_submit_quiz"):
            eval_results = []
            total_score = 0.0
            with st.spinner("Evaluating answers (deterministic for MCQs, rubric-based for free-text)..."):
                for idx, q in enumerate(questions):
                    ans = user_answers.get(idx)
                    qtype = q.get("type", "Short-Answer")
                    if qtype == "MCQ" and q.get("options"):
                        correct = q.get("correct_answer", "")
                        is_correct = (ans == correct)
                        score = 100 if is_correct else 0
                        feedback = (
                            f"Correct! {q.get('explanation', '')}"
                            if is_correct
                            else f"Incorrect. Expected: **{correct}**. {q.get('explanation', '')}"
                        )
                        eval_results.append({
                            "id": q.get("id", idx + 1),
                            "type": qtype,
                            "topic": q.get("topic", ""),
                            "score": score,
                            "feedback": feedback,
                            "rubric": q.get("rubric", ""),
                            "user_answer": ans or "(No selection)",
                        })
                    else:
                        try:
                            res = evaluate_free_text_answer(q, ans or "")
                            score = int(res.get("score", 0))
                            feedback = res.get("feedback", "")
                        except Exception as e:
                            score = 0
                            feedback = f"Evaluation error: {str(e)}"
                        eval_results.append({
                            "id": q.get("id", idx + 1),
                            "type": qtype,
                            "topic": q.get("topic", ""),
                            "score": score,
                            "feedback": feedback,
                            "rubric": q.get("rubric", ""),
                            "user_answer": ans or "(No answer)",
                        })
                    total_score += score

            avg_score = round(total_score / len(questions), 1) if questions else 0.0
            st.session_state.qg_eval_results = {
                "overall_score": avg_score,
                "details": eval_results,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            _save_attempt({
                "timestamp": st.session_state.qg_eval_results["timestamp"],
                "document": selected_doc,
                "topic_focus": topic_focus or "General",
                "num_questions": len(questions),
                "overall_score": avg_score,
            })

        if st.session_state.qg_eval_results:
            res = st.session_state.qg_eval_results
            st.markdown("---")
            st.metric("🎯 Overall Quiz Score", f"{res['overall_score']} / 100")
            for item in res["details"]:
                badge = "🟢" if item["score"] >= 70 else ("🟡" if item["score"] >= 40 else "🔴")
                with st.expander(f"{badge} Q{item['id']} ({item['type']}) — Score: {item['score']}/100", expanded=True):
                    st.write(f"**Your Answer:** {item['user_answer']}")
                    st.write(f"**Feedback:** {item['feedback']}")
                    if item.get("rubric"):
                        st.caption(f"📋 **Rubric:** {item['rubric']}")

    # ── Tab 2: Study Bank & Export ────────────────────────────────────────────
    with tab_bank:
        col_ex1, col_ex2 = st.columns(2)
        with col_ex1:
            st.download_button(
                "📥 Download JSON",
                data=json.dumps(questions, indent=2),
                file_name="question_bank.json",
                mime="application/json",
                use_container_width=True,
            )
        with col_ex2:
            st.download_button(
                "📥 Download Markdown",
                data=_questions_to_markdown(questions),
                file_name="question_bank.md",
                mime="text/markdown",
                use_container_width=True,
            )

        st.markdown("")
        for idx, q in enumerate(questions):
            with st.expander(
                f"Q{q.get('id', idx + 1)} · [{q.get('type')} | {q.get('difficulty')}] {q.get('topic', '')}",
                expanded=False,
            ):
                st.markdown(f"**{q.get('question')}**")
                if q.get("options"):
                    for opt in q["options"]:
                        st.write(f"- {opt}")
                st.success(f"**Expected Answer:** {q.get('correct_answer')}")
                st.info(f"**Rubric:** {q.get('rubric')}")
                if q.get("explanation"):
                    st.write(f"**Explanation:** {q.get('explanation')}")
                st.caption(f"📎 Source Evidence: `{q.get('source_citation', 'N/A')}`")

    # ── Tab 3: Attempt History ────────────────────────────────────────────────
    with tab_history:
        attempts = _load_attempts()
        if not attempts:
            st.info("No quiz attempts recorded yet.")
        else:
            st.dataframe(attempts, use_container_width=True)
