
import streamlit as st
import pandas as pd
import plotly.express as px
import json
from datetime import datetime
from google import genai

st.set_page_config(
    page_title="PromptArena",
    page_icon="⚡",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: #090b12;
    color: #f4f4f5;
}
[data-testid="stSidebar"] {
    background: #111522;
}
h1, h2, h3 {
    color: #ffffff;
}
p, label {
    color: #c5c9d4;
}
div.stButton > button {
    background: #7657ff;
    color: white;
    border: none;
    border-radius: 9px;
    padding: 0.6rem 1.2rem;
    font-weight: 600;
}
div.stButton > button:hover {
    background: #927aff;
    color: white;
}
.arena-card {
    background: #151a29;
    border: 1px solid #292f43;
    border-radius: 14px;
    padding: 18px;
    margin-bottom: 12px;
}
.small-muted {
    color: #9ca3b8;
    font-size: 13px;
}
</style>
""", unsafe_allow_html=True)

if "history" not in st.session_state:
    st.session_state.history = []

if "results" not in st.session_state:
    st.session_state.results = None

st.title("⚡ PromptArena")
st.caption("Test prompts. Compare intelligence. Find the best result.")

with st.sidebar:
    st.markdown("## ⚙️ Workspace")
    api_key = st.text_input(
        "Gemini API Key",
        type="password",
        help="Your key is used for Gemini requests. Do not share it."
    )
    st.markdown("---")
    page = st.radio(
        "Navigate",
        [
            "Prompt Playground",
            "A/B Testing",
            "Prompt Optimizer",
            "Experiment History"
        ]
    )
    st.markdown("---")
    st.caption("Powered by Google Gemini")

def get_client():
    if not api_key.strip():
        st.error("Add your Gemini API key in the sidebar first.")
        return None
    try:
        return genai.Client(api_key=api_key.strip())
    except Exception as e:
        st.error(f"Could not initialize Gemini: {e}")
        return None

def generate(prompt):
    client = get_client()
    if client is None:
        return None
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        return response.text or "No text response received."
    except Exception as e:
        st.error(f"Gemini request failed: {e}")
        return None

def save_experiment(name, prompt, output, score=None):
    st.session_state.history.append({
        "Experiment": name,
        "Prompt": prompt,
        "Response": output,
        "Score": score,
        "Time": datetime.now().strftime("%d %b %Y, %I:%M %p")
    })

def evaluate_response(task, prompt, response):
    evaluation_prompt = f"""
You are a careful prompt evaluation assistant.

Evaluate the response against the original task.

Task:
{task}

Prompt:
{prompt}

Response:
{response}

Give a score from 1 to 10 for:
1. Relevance
2. Clarity
3. Completeness
4. Instruction Following

Return ONLY valid JSON in this format:
{{
  "relevance": 8,
  "clarity": 8,
  "completeness": 7,
  "instruction_following": 9,
  "overall": 8,
  "feedback": "Short explanation"
}}
Use integer scores from 1 to 10.
"""
    result = generate(evaluation_prompt)
    if not result:
        return None
    try:
        cleaned = result.replace("```json", "").replace("```", "").strip()
        return json.loads(cleaned)
    except Exception:
        st.warning("The evaluator returned an unexpected format. Try again.")
        return None

if page == "Prompt Playground":
    st.markdown("## 🧪 Prompt Playground")
    st.write("Run a prompt and inspect the response.")

    task = st.text_area(
        "What do you want the AI to accomplish?",
        placeholder="Example: Explain machine learning to a beginner.",
        height=100
    )
    prompt = st.text_area(
        "Your prompt",
        placeholder="Write your instructions for the AI...",
        height=180
    )

    if st.button("🚀 Run Prompt", use_container_width=True):
        if not task.strip() or not prompt.strip():
            st.warning("Enter both the task and prompt.")
        else:
            with st.spinner("Running your experiment..."):
                output = generate(prompt)
            if output:
                st.session_state.results = {
                    "task": task,
                    "prompt": prompt,
                    "output": output
                }
                save_experiment("Prompt Playground", prompt, output)

    if st.session_state.results:
        result = st.session_state.results
        st.markdown("### ✨ AI Response")
        st.markdown('<div class="arena-card">', unsafe_allow_html=True)
        st.write(result["output"])
        st.markdown('</div>', unsafe_allow_html=True)

        if st.button("📊 Evaluate This Response"):
            with st.spinner("Evaluating response..."):
                scores = evaluate_response(
                    result["task"],
                    result["prompt"],
                    result["output"]
                )
            if scores:
                st.session_state.last_evaluation = scores
                st.success("Evaluation complete!")

        if "last_evaluation" in st.session_state:
            scores = st.session_state.last_evaluation
            cols = st.columns(4)
            metrics = [
                ("Relevance", "relevance"),
                ("Clarity", "clarity"),
                ("Completeness", "completeness"),
                ("Instruction Following", "instruction_following")
            ]
            for col, (label, key) in zip(cols, metrics):
                col.metric(label, f'{scores.get(key, 0)}/10')
            st.metric("Overall Score", f'{scores.get("overall", 0)}/10')
            st.info(scores.get("feedback", ""))

elif page == "A/B Testing":
    st.markdown("## ⚔️ Prompt A/B Testing")
    st.write("Give the same task to two different prompts and compare their results.")

    task = st.text_area(
        "Shared task",
        placeholder="Example: Write a LinkedIn post about AI careers."
    )

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### 🔵 Prompt A")
        prompt_a = st.text_area(
            "Version A",
            placeholder="Write a simple prompt...",
            height=180,
            key="prompt_a"
        )
    with col2:
        st.markdown("### 🟣 Prompt B")
        prompt_b = st.text_area(
            "Version B",
            placeholder="Write a more detailed prompt...",
            height=180,
            key="prompt_b"
        )

    if st.button("⚡ Run A/B Experiment", use_container_width=True):
        if not task.strip() or not prompt_a.strip() or not prompt_b.strip():
            st.warning("Fill in the task and both prompts.")
        else:
            with st.spinner("Running both prompts..."):
                output_a = generate(f"Task: {task}\n\nInstructions: {prompt_a}")
                output_b = generate(f"Task: {task}\n\nInstructions: {prompt_b}")

            if output_a and output_b:
                st.session_state.ab_results = {
                    "task": task,
                    "prompt_a": prompt_a,
                    "prompt_b": prompt_b,
                    "output_a": output_a,
                    "output_b": output_b
                }

    if "ab_results" in st.session_state:
        data = st.session_state.ab_results
        left, right = st.columns(2)

        with left:
            st.markdown("### 🔵 Response A")
            st.markdown('<div class="arena-card">', unsafe_allow_html=True)
            st.write(data["output_a"])
            st.markdown('</div>', unsafe_allow_html=True)

        with right:
            st.markdown("### 🟣 Response B")
            st.markdown('<div class="arena-card">', unsafe_allow_html=True)
            st.write(data["output_b"])
            st.markdown('</div>', unsafe_allow_html=True)

        if st.button("📊 Evaluate Both Responses"):
            with st.spinner("Comparing both responses..."):
                eval_a = evaluate_response(
                    data["task"], data["prompt_a"], data["output_a"]
                )
                eval_b = evaluate_response(
                    data["task"], data["prompt_b"], data["output_b"]
                )

            if eval_a and eval_b:
                st.session_state.ab_scores = (eval_a, eval_b)
                save_experiment("A/B Test - Prompt A", data["prompt_a"], data["output_a"], eval_a["overall"])
                save_experiment("A/B Test - Prompt B", data["prompt_b"], data["output_b"], eval_b["overall"])

        if "ab_scores" in st.session_state:
            eval_a, eval_b = st.session_state.ab_scores
            st.markdown("### 🏆 Comparison")
            comparison = pd.DataFrame({
                "Metric": ["Relevance", "Clarity", "Completeness", "Instruction Following", "Overall"],
                "Prompt A": [
                    eval_a.get("relevance", 0),
                    eval_a.get("clarity", 0),
                    eval_a.get("completeness", 0),
                    eval_a.get("instruction_following", 0),
                    eval_a.get("overall", 0)
                ],
                "Prompt B": [
                    eval_b.get("relevance", 0),
                    eval_b.get("clarity", 0),
                    eval_b.get("completeness", 0),
                    eval_b.get("instruction_following", 0),
                    eval_b.get("overall", 0)
                ]
            })
            st.dataframe(comparison, use_container_width=True, hide_index=True)
            st.caption("Scores are AI-generated estimates, not objective benchmarks.")

            fig = px.bar(
                comparison,
                x="Metric",
                y=["Prompt A", "Prompt B"],
                barmode="group",
                title="Prompt Performance Comparison",
                range_y=[0, 10]
            )
            st.plotly_chart(fig, use_container_width=True)

            a_score = eval_a.get("overall", 0)
            b_score = eval_b.get("overall", 0)
            if a_score > b_score:
                st.success("Prompt A received the higher estimated score.")
            elif b_score > a_score:
                st.success("Prompt B received the higher estimated score.")
            else:
                st.info("Both prompts received the same estimated score.")

elif page == "Prompt Optimizer":
    st.markdown("## 🧠 Prompt Optimizer")
    st.write("Turn a basic prompt into a clearer, more detailed instruction.")

    original = st.text_area(
        "Enter your existing prompt",
        placeholder="Example: Explain Python."
    )

    if st.button("✨ Optimize My Prompt", use_container_width=True):
        if not original.strip():
            st.warning("Enter a prompt first.")
        else:
            with st.spinner("Improving your prompt..."):
                improved = generate(f"""
Improve the following AI prompt.

Make it:
- Clear and specific
- Well structured
- Detailed enough to guide a strong response
- Free from unnecessary instructions

Preserve the original goal.
Return the improved prompt only.

Original prompt:
{original}
""")
            if improved:
                st.session_state.optimized = improved

    if "optimized" in st.session_state:
        st.markdown("### 🚀 Optimized Prompt")
        st.code(st.session_state.optimized, language="text")
        st.download_button(
            "⬇️ Download Optimized Prompt",
            st.session_state.optimized,
            file_name="optimized_prompt.txt"
        )

elif page == "Experiment History":
    st.markdown("## 📚 Experiment History")
    st.write("Your experiments from this active session.")

    history = st.session_state.history

    if history:
        df = pd.DataFrame(history)
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.download_button(
            "⬇️ Export Experiment History",
            df.to_csv(index=False),
            file_name="promptarena_history.csv",
            mime="text/csv"
        )

        if st.button("🗑️ Clear History"):
            st.session_state.history = []
            st.rerun()
    else:
        st.info("No experiments yet. Run your first prompt!")
