import csv,inspect,io,json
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


def _tables(result):
    if isinstance(result, list):
        return [("", [r if isinstance(r, dict) else {"value": r} for r in result])]
    if not isinstance(result, dict):
        return [("", [{"value": result}])]

    def flat(x):
        return not isinstance(x, (list, dict))

    tables = []
    scalars = {k: v for k, v in result.items() if flat(v)}
    if scalars:
        tables.append(("", [scalars]))
    for key, value in result.items():
        if isinstance(value, dict) and value and all(flat(x) for x in value.values()):
            tables.append((key, [{"key": a, "value": b} for a, b in value.items()]))
        elif isinstance(value, list) and value:
            tables.append((key, [i if isinstance(i, dict) else {"value": i} for i in value]))
    return tables or [("", [result])]


def _to_csv(tables):
    rows = []
    for section, part in tables:
        for row in part:
            rows.append(row if len(tables) == 1 else {"section": section or "result", **row})
    if not rows:
        return ""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


CHOICES = {
    "target": ["", "yield", "production", "electricity_total", "electricity_hydro", "water_stress", "irrigation_demand"],
    "dataset": ["", "water", "economic", "electricity_sources", "electricity_export", "climate"],
    "task": ["yield", "production", "electricity_total", "electricity_hydro", "water_stress", "irrigation_demand"],
    "model_role": ["selected", "challenger"],
    "direction": ["", "increase", "decrease"],
}


def _tool_inputs(tool):
    values = {}
    for p in inspect.signature(TOOLS[tool]).parameters.values():
        if p.kind in (p.VAR_KEYWORD, p.VAR_POSITIONAL):
            continue
        label = p.name.replace("_", " ").capitalize()
        choices = CHOICES.get(p.name)
        if p.name == "target" and tool == "predict_electricity_generation":
            choices = ["", "total", "hydro"]
        if p.name == "task" and tool == "predict_crop_value":
            choices = ["yield", "production"]
        decimals = p.name.endswith(("_pct", "_c")) or p.name == "min_area_share_pct"
        numeric = decimals or "year" in p.name or p.name in ("top", "n", "n_clusters") or isinstance(p.default, (int, float))
        if choices:
            value = st.selectbox(label, choices, key=tool + p.name)
        elif numeric:
            value = st.number_input(label, value=None, step=0.1 if decimals else 1, key=tool + p.name)
            if value is not None and float(value).is_integer():
                value = int(value)
        else:
            default = "" if p.default in (None, inspect.Parameter.empty) else str(p.default)
            value = st.text_input(label, value=default, key=tool + p.name).strip()
        if value is None or value == "":
            if p.default is inspect.Parameter.empty:
                st.info(f"Fill in {label.lower()} to run this tool.")
                st.stop()
            continue
        values[p.name] = value
    return values


name = st.selectbox("What do you want to do?", list(TOOLS), format_func=lambda n: TOOL_LABELS.get(n, n.replace("_", " ").capitalize()))
st.caption((TOOLS[name].__doc__ or "").strip())
kwargs = _tool_inputs(name)
if st.button("Run tool", type="primary"):
    try:
        st.session_state["tool_result"] = (name, call_tool(name, **kwargs))
    except Exception as e:
        st.error(f"That did not run: {e}")
res = st.session_state.get("tool_result")
if res and res[0] == name:
    tables = _tables(res[1])
    st.dataframe(tables[0][1], hide_index=True, width="stretch")
    for section, part in tables[1:]:
        with st.expander(section.replace("_", " ").capitalize()):
            st.dataframe(part, hide_index=True, width="stretch")
    st.download_button("Download as table (CSV)", _to_csv(tables).encode("utf-8-sig"),
                       file_name=f"{name}.csv", mime="text/csv")
