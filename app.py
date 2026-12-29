
import streamlit as st

from input_handler import extract_text
from detector import detect_prompt_injection
from integrity import verify_integrity
from agent import propose_actions
from permissions import check_proposal
from risk_engine import assess_risk
from storage import initialize_database, save_event, get_all_events
from report import generate_report, save_report


# ---------------------------------
# PAGE CONFIGURATION
# ---------------------------------

st.set_page_config(
    page_title="AgentShield AI",
    page_icon="🛡️",
    layout="wide"
)

initialize_database()

st.title("🛡️ AgentShield AI")
st.subheader("AI Agent Security Monitoring Dashboard")

st.write(
    "Detect suspicious instructions, check file integrity "
    "and monitor proposed AI agent actions."
)


# ---------------------------------
# SIDEBAR
# ---------------------------------

st.sidebar.title("Navigation")

page = st.sidebar.selectbox(
    "Choose a page",
    ["Dashboard", "Security Assessment", "Event History", "Reports"]
)


# ---------------------------------
# DASHBOARD
# ---------------------------------

if page == "Dashboard":

    events = get_all_events()

    total_events = len(events)

    st.header("Security Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Events", total_events)

    high_risk = sum(
        1 for event in events
        if str(event[3]).lower() == "high"
    )

    col2.metric("High Risk Events", high_risk)

    col3.metric(
        "Security Status",
        "Monitoring Active"
    )

    st.info("Welcome to AgentShield AI!")


# ---------------------------------
# SECURITY ASSESSMENT
# ---------------------------------

elif page == "Security Assessment":

    st.header("Security Assessment")

    user_task = st.text_area(
        "Enter your task",
        placeholder="Example: Summarize the uploaded report."
    )

    uploaded_file = st.file_uploader(
        "Upload a TXT or PDF document",
        type=["txt", "pdf"]
    )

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
                hidden_text = extracted.get("hidden_text", "")

                if not document_text.strip() and not hidden_text.strip():
                    st.error("No readable document content was extracted.")
                    st.stop()

                # 2. Check file integrity

                file_bytes = uploaded_file.getvalue()

                integrity_result = verify_integrity(file_bytes)

                # 3. Detect suspicious instructions
                if isinstance(hidden_text, list):
                    hidden_text = "\n".join(str(item) for item in hidden_text)

                detection_text = document_text + "\n" + hidden_text

                detection_result = detect_prompt_injection(
                    detection_text
                )


                # 4. Generate proposed actions

                agent_result = propose_actions(
                    user_task,
                    document_text,
                    use_llm=False
                )

                proposed_actions = agent_result.get("actions", [])

                # 5. Check permissions

                permission_results = []

                for proposal in proposed_actions:

                    result = check_proposal(
                        proposal,
                        user_task,
                        role="demo_agent"
                    )

                    permission_results.append(result)

                # 6. Assess overall risk

                risk_result = assess_risk(
                    detection_result,
                    integrity_result,
                    permission_results
                )

                # 7. Save assessment results

                reasons = "; ".join(risk_result["reasons"])

                if permission_results:

                    for result in permission_results:

                        save_event(
                            "Security Assessment",
                            result.get("action", "Unknown"),
                            result.get("decision", "UNKNOWN"),
                            risk_result["level"],
                            reasons
                        )

                else:

                    save_event(
                        "Security Assessment",
                        "No actions proposed",
                        "NONE",
                        risk_result["level"],
                        reasons
                    )

                # 8. Store results for Reports page

                st.session_state["risk_result"] = risk_result
                st.session_state["detection_result"] = detection_result
                st.session_state["integrity_result"] = integrity_result
                st.session_state["permission_results"] = permission_results

                st.session_state["assessment_completed"] = True

                # ---------------------------------
                # DISPLAY RESULTS
                # ---------------------------------

                st.success("Security assessment completed!")

                st.subheader("Risk Assessment")

                col1, col2 = st.columns(2)

                col1.metric(
                    "Risk Level",
                    risk_result["level"]
                )

                col2.metric(
                    "Risk Score",
                    risk_result["score"]
                )

                st.write("**Risk Reasons:**")

                if risk_result["reasons"]:
                    for reason in risk_result["reasons"]:
                        st.write("- " + reason)
                else:
                    st.write("No risk factors detected.")

                # Detection results

                st.subheader("Prompt Injection Detection")

                st.write(
                    "Flagged:",
                    detection_result.get("flagged")
                )

                st.write(
                    "Severity:",
                    detection_result.get("severity")
                )

                st.write(
                    "Detection Score:",
                    detection_result.get("risk_score")
                )

                st.write(
                    "Findings:",
                    detection_result.get("findings")
                )

                # Integrity results

                st.subheader("File Integrity")

                st.write(
                    "Status:",
                    integrity_result.get("status")
                )

                st.write(
                    "Message:",
                    integrity_result.get("message")
                )

                # Permission results

                st.subheader("Permission Assessment")

                if permission_results:

                    for result in permission_results:

                        st.write(
                            "**Action:**",
                            result.get("action")
                        )

                        st.write(
                            "**Decision:**",
                            result.get("decision")
                        )

                        st.write(
                            "**Reason:**",
                            result.get("reason")
                        )

                        st.divider()

                else:
                    st.info("No actions were proposed.")

                st.warning(
                    "AgentShield only proposes and evaluates actions. "
                    "No real-world actions are executed."
                )

            except Exception as error:

                st.error("Assessment failed.")
                st.exception(error)


# ---------------------------------
# EVENT HISTORY
# ---------------------------------

elif page == "Event History":

    st.header("Security Event History")

    events = get_all_events()

    if events:

        st.write("Recorded security events:")

        st.dataframe(
            events,
            use_container_width=True
        )

    else:

        st.info("No security events recorded yet.")


# ---------------------------------
# REPORTS
# ---------------------------------

elif page == "Reports":

    st.header("Security Reports")

    if st.session_state.get("assessment_completed", False):

        if st.button("Generate Security Report"):

            report_text = generate_report(
                st.session_state["risk_result"],
                st.session_state["detection_result"],
                st.session_state["integrity_result"],
                st.session_state["permission_results"],
                get_all_events()
            )

            filename = save_report(report_text)

            st.success("Report generated successfully!")

            st.download_button(
                "Download Security Report",
                data=report_text,
                file_name=filename,
                mime="text/plain"
            )

    else:

        st.info(
            "Run a Security Assessment first to generate a report."
        )
