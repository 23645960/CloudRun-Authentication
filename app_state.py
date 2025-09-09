import streamlit as st

def get_user():
    return st.session_state.get("user")

def set_user(user_dict):
    st.session_state["user"] = user_dict

def sign_out():
    for k in ("user", "id_token"):
        if k in st.session_state:
            del st.session_state[k]
