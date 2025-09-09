
import streamlit as st

# setting page config
st.set_page_config(page_title="Home", page_icon="🏠", layout="centered")

# gating unauthenticated users
u = st.session_state.get("user")
if not u:
    st.switch_page("pages/Sign_in.py")

# showing profile
st.success("Login successful!")
st.markdown(f"**{u.get('name','')}**  \n{u.get('email','')}")
if u.get("picture"):
    st.image(u["picture"], width=96)

st.divider()

# signing out
if st.button("Sign out"):
    st.session_state.pop("user", None)
    st.switch_page("pages/Sign_in.py")

