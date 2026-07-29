import streamlit as st
from virtual_mouse import run_virtual_mouse
from steering_wheel import run_steering

st.set_page_config(
    page_title="AI Gesture Control",
    page_icon="🎮",
    layout="wide"
)

option = st.sidebar.selectbox(
    "Select Project",
    ["Virtual Mouse", "Virtual Steering Wheel"]
)

if option == "Virtual Mouse":
    run_virtual_mouse()

elif option == "Virtual Steering Wheel":
    run_steering()