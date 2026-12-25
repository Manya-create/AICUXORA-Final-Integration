"""Display security analysis results and AI-generated responses."""
import streamlit as st
import config


def module_card(key, result):
    name, description = config.MODULES[key]
    with st.container(border=True):
        st.subheader(name)
        st.caption(description)

        if result is None:
            st.info("Not analyzed yet.")
        elif result["status"] == "review":
            st.warning("Review required. This module identified a suspicious signal.")
            st.progress(
                int(result["risk_score"]),
                text=f"Risk score: {result['risk_score']:.0f}/100"
            )
            st.text(f"Category: {result['category']}\n{result['explanation']}")
        elif result["status"] != "ok":
            st.warning("Unavailable. This input was not checked by this module.")
            st.text(result["explanation"])
        else:
            (st.error if result["detected"] else st.success)(
                "Threat detected" if result["detected"] else "No threat detected"
            )
            st.progress(
                int(result["risk_score"]),
                text=f"Risk score: {result['risk_score']:.0f}/100"
            )
            st.text(f"Category: {result['category']}\n{result['explanation']}")


def decision_banner(record):
    risk = record["risk"]

    if not risk:
        st.error("No policy decision available. Do not treat this input as safe.")
        st.text(record["risk_error"])
        return

    show = {"ALLOW": st.success, "BLOCK": st.error}.get(
        risk["decision"], st.warning
    )
    show(
        f"Decision: {risk['decision']}. "
        f"Risk {risk['risk_score']:.0f}/100 ({risk['risk_level']})."
    )

    if risk.get("redacted_text"):
        st.text_area(
            "Redacted content from backend",
            risk["redacted_text"],
            disabled=True
        )


def analysis_summary(record):
    decision_banner(record)

    # Display the AI-generated response.
    st.subheader("AI-Generated Response")

    response = record.get("response")
    if response:
        st.success("AI response generated successfully.")
        st.markdown(response)

        provider = record.get("provider")
        model = record.get("model")

        if provider or model:
            st.caption(
                f"Provider: {provider or 'Not specified'} | "
                f"Model: {model or 'Not specified'}"
            )
    else:
        st.info(
            "No AI response was generated. "
            "The request may have been held for review or blocked."
        )

    # Display redaction status.
    if record.get("redaction_applied"):
        st.warning(
            "Sensitive information was detected and redacted "
            "before AI processing."
        )
    else:
        st.caption("No redaction was applied.")

    names = [
        config.MODULES[k][0]
        for k, v in record["modules"].items()
        if v.get("detected")
    ]

    st.write(
        "Threats detected by: "
        + (", ".join(names) or "no responding module")
    )

    cols = st.columns(2)

    for i, (key, result) in enumerate(record["modules"].items()):
        with cols[i % 2]:
            module_card(key, result)
