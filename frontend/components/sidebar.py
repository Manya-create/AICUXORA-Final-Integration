import streamlit as st
import config
from services import api_client


def render_sidebar():
    with st.sidebar:
        st.markdown("### 🛡️ Zero-Trust AI Guardrail")

        if config.MOCK_MODE:
            st.warning("Mock mode: results are simulated.")
            return True

        token = st.session_state.get("access_token")
        user = st.session_state.get("current_user")

        if token and user:
            st.success("Live API mode")
            st.write(f"Logged in: {user.get('name', user.get('email', 'User'))}")

            if st.button("Logout", use_container_width=True):
                st.session_state.pop("access_token", None)
                st.session_state.pop("current_user", None)
                st.session_state.history = []
                st.rerun()

            return True

        st.info("Please log in to access the security dashboard.")

        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", use_container_width=True)

        if submitted:
            if not email.strip() or not password:
                st.error("Enter your email and password.")
            else:
                try:
                    with st.spinner("Authenticating..."):
                        new_token = api_client.login(email.strip(), password)
                        profile = api_client.get_me(new_token)

                    st.session_state.access_token = new_token
                    st.session_state.current_user = profile
                    st.session_state.history = []
                    st.success("Login successful!")
                    st.rerun()

                except api_client.APIError as error:
                    st.error(str(error))

        return False
