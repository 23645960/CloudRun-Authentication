
import os, time, hmac, hashlib, secrets, base64, urllib.parse, requests
import streamlit as st
from google.oauth2 import id_token
from google.auth.transport import requests as grequests

# setting page config
st.set_page_config(page_title="Sign in", page_icon="🔐", layout="centered")

# reading config from env/secrets (preferring env for Cloud Run)
def cfg(k):
    v = os.getenv(k)
    if v: return v
    try:  return st.secrets[k]
    except Exception: return None

CLIENT_ID     = cfg("GOOGLE_CLIENT_ID")
CLIENT_SECRET = cfg("GOOGLE_CLIENT_SECRET")
REDIRECT_URI  = cfg("REDIRECT_URI")
STATE_SECRET  = cfg("STATE_SECRET") or CLIENT_SECRET  # falling back to secret for HMAC

if not (CLIENT_ID and CLIENT_SECRET and REDIRECT_URI):
    st.error("Missing GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET / REDIRECT_URI.")
    st.stop()

# making signed state (10m TTL)
def _b64u(b): return base64.urlsafe_b64encode(b).decode().rstrip("=")
def make_state():
    s = f"{secrets.token_urlsafe(12)}.{int(time.time())}"
    sig = hmac.new(STATE_SECRET.encode(), s.encode(), hashlib.sha256).digest()
    return f"{_b64u(sig)}.{s}"
def verify_state(s):
    try:
        sig, nonce, ts = s.split(".")
        expect = _b64u(hmac.new(STATE_SECRET.encode(), f"{nonce}.{ts}".encode(), hashlib.sha256).digest())
        return hmac.compare_digest(sig, expect) and (time.time() - int(ts) <= 600)
    except Exception:
        return False

AUTH_URL  = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"

# building Google auth URL
STATE = make_state()
auth_link = AUTH_URL + "?" + urllib.parse.urlencode({
    "client_id": CLIENT_ID,
    "redirect_uri": REDIRECT_URI,   # matching Authorized redirect URI (with trailing /)
    "response_type": "code",
    "scope": "openid email profile",
    "access_type": "offline",
    "prompt": "consent",
    "state": STATE,
})

# handling redirect back
code  = st.query_params.get("code")
err   = st.query_params.get("error")
rstat = st.query_params.get("state")

if err:
    st.error(f"OAuth error: {err}")
elif code:
    if not (rstat and verify_state(rstat)):
        st.error("Login failed (state mismatch).")
    else:
        # exchanging code for tokens
        data = {
            "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET,
            "code": code, "redirect_uri": REDIRECT_URI, "grant_type": "authorization_code",
        }
        resp = requests.post(TOKEN_URL, data=data, timeout=20)
        if not resp.ok:
            st.error(f"Token exchange failed: {resp.text}")
        else:
            idtok = resp.json().get("id_token")
            if not idtok:
                st.error("No ID token returned.")
            else:
                try:
                    # verifying ID token and storing session
                    p = id_token.verify_oauth2_token(idtok, grequests.Request(), CLIENT_ID)
                    st.session_state["user"] = {
                        "uid": p.get("sub"),
                        "email": p.get("email"),
                        "email_verified": p.get("email_verified"),
                        "name": p.get("name"),
                        "picture": p.get("picture"),
                    }
                    # cleaning URL and jumping to Home
                    for q in ("code","state","scope","authuser","prompt"):
                        if q in st.query_params: del st.query_params[q]
                    st.switch_page("pages/Home.py")
                except Exception as e:
                    st.error("Login failed.")
                    st.caption(str(e))

# sending signed-in users to Home
if "user" in st.session_state:
    st.switch_page("pages/Home.py")

# showing sign-in link
st.title("Sign in with Google")
st.markdown(
    f"""
    <a href="{auth_link}" style="
        display:inline-block;padding:10px 16px;border-radius:8px;
        border:1px solid #ccc;text-decoration:none;font-size:15px;">
        Continue with Google
    </a>
    """,
    unsafe_allow_html=True,
)
st.caption("You’ll be redirected to Google, then back here.")
