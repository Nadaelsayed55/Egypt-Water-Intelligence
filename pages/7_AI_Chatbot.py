import csv,io,json
import streamlit as st
from src.visualization.ui import setup_page, warn
from src.chatbot import gemini as G
from src.chatbot.tools import TOOLS, call_tool

setup_page("AI Chatbot", "Gemini assistant that answers only from the project data and validated models")
warn("Answers are labelled HISTORICAL ACTUAL, MODEL PREDICTION or HYPOTHETICAL SCENARIO. The assistant calls approved data/model functions and cannot run code.")
key = G.get_api_key()
if not key:
    st.info("Gemini is not configured. Add `GEMINI_API_KEY` to `.streamlit/secrets.toml` (local) or Secrets (Streamlit Cloud). "
            "The rest of the app works without it, and you can use the direct tools below.")
model = G.get_model_name()

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
for role, text in st.session_state.chat_history:
    with st.chat_message(role):
        st.markdown(text)
examples = ["What was Egypt's agricultural water withdrawal in 2020?", "What is the expected wheat yield?",
            "What happens to predicted wheat yield if water availability decreases by 10%?",
            "What are the most important features in the crop yield model?",
            "What is the historical trend in hydroelectric generation?"]
with st.expander("Example questions"):
    for e in examples:
        st.write("• " + e)
q = st.chat_input("Ask about water, crops, electricity, climate or the models", disabled=not key)
if q and key:
    st.session_state.chat_history.append(("user", q))
    with st.chat_message("user"):
        st.markdown(q)
    # Rebuild the chat if GEMINI_MODEL changed, so a new model name is actually used.
    if st.session_state.get("gemini_model") not in (None, model):
        st.session_state.pop("gemini_session", None)
    with st.chat_message("assistant"):
        try:
            if "gemini_session" not in st.session_state:
                st.session_state.gemini_session = G.ChatSession()
                st.session_state.gemini_model = model
            with st.spinner("Thinking..."):
                ans = st.session_state.gemini_session.ask(q)
            st.markdown(ans)
            st.session_state.chat_history.append(("assistant", ans))
        except G.ChatbotUnavailable as e:
            # Show the real reason (finish reason, safety block, tool loop, API error) instead of a blank reply.
            st.error(str(e))
            st.session_state.chat_history.append(("assistant", f"⚠️ {e}"))
        except Exception as e:  # anything unexpected must still be visible, never a silent empty answer
            st.error(f"Unexpected chatbot error: {e}")
            st.session_state.chat_history.append(("assistant", f"⚠️ Unexpected chatbot error: {e}"))
if st.button("Clear conversation"):
    st.session_state.chat_history = []
    st.session_state.pop("gemini_session", None)
    st.session_state.pop("gemini_model", None)
    st.rerun()

TOOL_LABELS = {
    "search_indicators": "Find an indicator (search by name)",
    "get_indicator_value": "Get one value for a year",
    "get_indicator_series": "Get the yearly series of an indicator",
    "compare_years": "Compare an indicator between two years",
    "list_crops": "List the crops in the data",
    "get_crop_data": "Get area, yield and production for a crop",
    "predict_crop_value": "Predict 2024 yield or production for a crop",
    "predict_electricity_generation": "Predict 2024 electricity generation",
    "run_scenario_simulation": "Run a what-if scenario",
    "get_model_info": "Show a model's evaluation results",
    "get_feature_importance": "Show which inputs matter most in a model",
    "relationship_between": "Correlation between two indicators",
    "crop_vs_water": "Crop yield vs agricultural water use",
    "get_crop_clusters": "Group crops by productivity and scale",
    "get_water_efficiency_ranking": "Rank crops by water efficiency (proxy)",
    "project_water_gap": "Project the water gap to a future year",
    "get_year_anomalies": "Find unusual years in the data",
}


def _as_table(result):
    """Turn a tool result into rows a table can show: a list of dicts stays as it is, a single named list
    (e.g. the crop catalogue) becomes one row per item, anything else becomes one row."""
    if isinstance(result, list):
        rows = result
    elif isinstance(result, dict):
        nested = {k: v for k, v in result.items() if isinstance(v, list) and v and isinstance(v[0], dict)}
        plain = {k: v for k, v in result.items() if isinstance(v, list) and v and not isinstance(v[0], (dict, list))}
        if len(nested) == 1:
            rows = next(iter(nested.values()))
        elif len(plain) == 1:
            key, vals = next(iter(plain.items()))
            rows = [{key: v} for v in vals]
        else:
            rows = [result]
    else:
        rows = [{"result": result}]
    if rows and isinstance(rows[0], dict):
        return rows
    return [{"result": result}]


with st.expander("Direct tools (no Gemini needed)"):
    st.caption("Run one of the assistant's data functions yourself, then download the result as a table.")
    name = st.selectbox("What do you want to do?", list(TOOLS), format_func=lambda n: TOOL_LABELS.get(n, n.replace("_", " ").capitalize()))
    st.caption((TOOLS[name].__doc__ or "").strip())
    args = st.text_area("Arguments (JSON)", value='{"indicator": "Agricultural water withdrawal", "year": 2020}' if name == "get_indicator_value" else "{}")
    if st.button("Run tool"):
        try:
            st.session_state["tool_result"] = (name, call_tool(name, **json.loads(args)))
        except Exception as e:
            st.error(f"Invalid arguments: {e}")
    res = st.session_state.get("tool_result")
    if res and res[0] == name:
        rows = _as_table(res[1])
        st.dataframe(rows, hide_index=True, width="stretch")
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k) for k in writer.fieldnames})
        st.download_button("Download as table (CSV)", buf.getvalue().encode("utf-8-sig"), file_name=f"{name}.csv", mime="text/csv")
            st.error(f"Invalid arguments: {e}")
