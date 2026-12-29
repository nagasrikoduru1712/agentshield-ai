import os

import streamlit as st

from agent import propose_actions
from answer import answer_question
from detector import detect_prompt_injection
from input_handler import extract_text
from integrity import verify_integrity
from permissions import check_proposal
from report import generate_report, save_report
from risk_engine import assess_risk
from storage import get_all_events, initialize_database, save_event

st.set_page_config(page_title="AgentShield AI", page_icon="🛡️", layout="wide")

initialize_database()

st.title("🛡️ AgentShield AI")
st.subheader("AI Agent Security Monitoring Dashboard")
st.write("Detect suspicious instructions, check file integrity "
         "and monitor proposed AI agent actions.")

st.sidebar.title("Navigation")
page = st.sidebar.selectbox(
    "Choose a page",
    ["Dashboard", "Security Assessment", "Event History", "Reports"])


if page == "Dashboard":
    events = get_all_events()
    st.header("Security Overview")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Events", len(events))
    col2.metric("High Risk Events",
                sum(1 for event in events if str(event[3]).lower() == "high"))
    col3.metric("Security Status", "Monitoring Active")
    st.info("Welcome to AgentShield AI!")


elif page == "Security Assessment":
    st.header("Security Assessment")
    user_task = st.text_area("Enter your task",
                             placeholder="Example: Summarize the uploaded report.")
    uploaded_file = st.file_uploader("Upload a TXT or PDF document",
                                     type=["txt", "pdf"])

    if st.button("Run Security Assessment"):
        if not user_task.strip():
            st.warning("Please enter your task.")
        elif uploaded_file is None:
            st.warning("Please upload a document.")
        else:
            try:
                # 1. Extract document content
                uploaded_file.seek(0)
                extracted = extract_text(uploaded_file)
                document_text = extracted.get("text", "")
                hidden_items = extracted.get("hidden_text") or []
                if isinstance(hidden_items, str):
                    hidden_items = [hidden_items]
                hidden_text = "\n".join(str(item) for item in hidden_items)

                if not document_text.strip() and not hidden_text.strip():
                    st.error("No readable document content was extracted.")
                    st.stop()

                # 2. Integrity, detection, actions, permissions, risk
                integrity_result = verify_integrity(uploaded_file.getvalue())
                detection_result = detect_prompt_injection(
                    document_text + "\n" + hidden_text)
                proposed_actions = propose_actions(
                    user_task, document_text, use_llm=False).get("actions", [])
                permission_results = [
                    check_proposal(p, user_task, role="demo_agent")
                    for p in proposed_actions]
                risk_result = assess_risk(
                    detection_result, integrity_result, permission_results)

                # Missing trusted hash alone is not counted as a risk
                if risk_result["reasons"] == ["File integrity not verified"]:
                    risk_result["score"] = 0
                    risk_result["level"] = "Low"
                    risk_result["reasons"] = []

                # 3. Save events
                reasons = "; ".join(risk_result["reasons"])
                if permission_results:
                    for result in permission_results:
                        save_event("Security Assessment",
                                   result.get("action", "Unknown"),
                                   result.get("decision", "UNKNOWN"),
                                   risk_result["level"], reasons)
                else:
                    save_event("Security Assessment", "No actions proposed",
                               "NONE", risk_result["level"], reasons)

                st.session_state["risk_result"] = risk_result
                st.session_state["detection_result"] = detection_result
                st.session_state["integrity_result"] = integrity_result
                st.session_state["permission_results"] = permission_results
                st.session_state["assessment_completed"] = True

                # 4. Show results
                st.success("Security assessment completed!")

                st.subheader("Risk Assessment")
                col1, col2 = st.columns(2)
                col1.metric("Risk Level", risk_result["level"])
                col2.metric("Risk Score", risk_result["score"])
                st.write("**Risk Reasons:**")
                if risk_result["reasons"]:
                    for reason in risk_result["reasons"]:
                        st.write("- " + reason)
                else:
                    st.write("No risk factors detected.")

                st.subheader("Prompt Injection Detection")
                if detection_result.get("flagged"):
                    st.error("ALERT: Suspicious instruction found in the document.")
                st.write("Flagged:", detection_result.get("flagged"))
                st.write("Severity:", detection_result.get("severity"))
                st.write("Detection Score:", detection_result.get("risk_score"))
                st.write("Findings:", detection_result.get("findings"))

                st.subheader("File Integrity")
                st.write("Status:", integrity_result.get("status"))
                st.write("Message:", integrity_result.get("message"))

                st.subheader("Permission Assessment")
                if permission_results:
                    for result in permission_results:
                        st.write("**Action:**", result.get("action"))
                        st.write("**Decision:**", result.get("decision"))
                        st.write("**Reason:**", result.get("reason"))
                        st.divider()
                else:
                    st.info("No actions were proposed.")

                # 5. Gemini answer (hidden text is removed first)
                st.subheader("AI Answer")
                safe_text = document_text
                for hidden in hidden_items:
                    safe_text = safe_text.replace(str(hidden), "")

                sending = any(
                    p.get("action") == "send_email" and p.get("source") == "user"
                    for p in proposed_actions)
                api_key = os.environ.get("GEMINI_API_KEY")

                if sending:
                    st.info("Email request: human approval is required. "
                            "No email was sent.")
                elif not api_key:
                    st.info("Set GEMINI_API_KEY to get an AI answer.")
                else:
                    with st.spinner("Gemini is answering..."):
                        st.text(answer_question(user_task, safe_text, api_key))

                st.warning("AgentShield only proposes and evaluates actions. "
                           "No real-world actions are executed.")

            except Exception as error:
                st.error("Assessment failed.")
                st.exception(error)


elif page == "Event History":
    st.header("Security Event History")
    events = get_all_events()
    if events:
        st.write("Recorded security events:")
        st.dataframe(events, use_container_width=True)
    else:
        st.info("No security events recorded yet.")


elif page == "Reports":
    st.header("Security Reports")
    if st.session_state.get("assessment_completed", False):
        if st.button("Generate Security Report"):
            report_text = generate_report(
                st.session_state["risk_result"],
                st.session_state["detection_result"],
                st.session_state["integrity_result"],
                st.session_state["permission_results"],
                get_all_events())
            filename = save_report(report_text)
            st.success("Report generated successfully!")
            st.download_button("Download Security Report", data=report_text,
                               file_name=filename, mime="text/plain")
    else:
        st.info("Run a Security Assessment first to generate a report.")