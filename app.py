import streamlit as st
import requests
import json
import base64
from PIL import Image
import io
import time

# --- CONFIG ---
st.set_page_config(
    page_title="RiceGuard Batch AI",
    page_icon="🌾",
    layout="wide"
)

# --- STYLES ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Inter:wght@300;400;600&display=swap');

    :root {
        --primary: #7dff6b;
        --bg-dark: #0a0f0a;
        --card-bg: #121a12;
        --border: rgba(125, 255, 107, 0.2);
    }

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        background-color: var(--bg-dark);
        color: #e8f5e2;
    }

    section[data-testid="stSidebar"] {
        background-color: #0d140d;
        border-right: 1px solid var(--border);
    }

    .main-header {
        background: linear-gradient(90deg, #121a12 0%, #0a0f0a 100%);
        padding: 1.5rem;
        border-radius: 15px;
        border-left: 5px solid var(--primary);
        margin-bottom: 2rem;
    }

    .analysis-card {
        background: var(--card-bg);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        transition: transform 0.2s;
    }

    .analysis-card:hover {
        border-color: var(--primary);
    }

    .stButton > button {
        background: var(--primary);
        color: #000;
        font-family: 'JetBrains Mono', monospace;
        font-weight: 700;
        border-radius: 8px;
        border: none;
        height: 3.5rem;
    }

    .class-pill {
        display: inline-block;
        background: rgba(125, 255, 107, 0.1);
        border: 1px solid var(--border);
        border-radius: 6px;
        padding: 2px 10px;
        margin: 3px;
        font-size: 0.7rem;
        font-family: 'JetBrains Mono', monospace;
    }
</style>
""", unsafe_allow_html=True)

CLASSES = [
    "Bacterial Leaf Blight", "Brown Spot", "Healthy Rice Leaf",
    "Leaf Blast", "Leaf scald", "Sheath Blight"
]

DISEASE_INFO = {
    "Bacterial Leaf Blight": {"type": "disease", "desc": "Wavy, yellow-to-white lesions along veins."},
    "Brown Spot": {"type": "disease", "desc": "Circular dark brown lesions with yellow halos."},
    "Healthy Rice Leaf": {"type": "healthy", "desc": "Uniform green pigmentation; no pathogens."},
    "Leaf Blast": {"type": "disease", "desc": "Diamond-shaped lesions with gray centers."},
    "Leaf scald": {"type": "disease", "desc": "Zonate lesions starting from tips or edges."},
    "Sheath Blight": {"type": "disease", "desc": "Grayish-white lesions with purple-brown borders."},
}

def predict_single(image_bytes, api_key):
    image_data = base64.b64encode(image_bytes).decode("utf-8")
    try:
        response = requests.post(
            url="https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            data=json.dumps({
                "model": "google/gemma-3-4b-it:free",
                "messages": [{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"SYSTEM: Respond with EXACTLY one: {', '.join(CLASSES)}."},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}},
                        {"type": "text", "text": "Classify this leaf."}
                    ]
                }],
                "max_tokens": 15,
            }),
            timeout=30
        )
        data = response.json()
        if 'choices' in data:
            pred_raw = data['choices'][0]['message']['content'].strip()
            for cls in CLASSES:
                if cls.lower() in pred_raw.lower(): return cls
            return "Unknown"
    except:
        return "Error"
    return "Rate Limited"

# --- SIDEBAR ---
with st.sidebar:
    st.title("🔬 Control Panel")
    api_key = st.text_input("OpenRouter API Key", type="password")
    st.info("Batch mode enabled. Upload up to 10 images at once.")

# --- MAIN ---
st.markdown('<div class="main-header"><h1>🌾 RiceGuard Batch Scan</h1><p>VLM Multi-Specimen Diagnostic Tool</p></div>', unsafe_allow_html=True)

uploaded_files = st.file_uploader("Upload Rice Leaf Images", type=["jpg", "png", "jpeg"], accept_multiple_files=True)

if uploaded_files:
    # Preview Grid
    cols = st.columns(min(len(uploaded_files), 4))
    for idx, file in enumerate(uploaded_files):
        with cols[idx % 4]:
            st.image(file, use_container_width=True, caption=f"Specimen {idx+1}")

    if st.button("🚀 RUN BATCH DIAGNOSTIC"):
        if not api_key:
            st.error("Please enter your API Key in the sidebar.")
        else:
            progress_bar = st.progress(0)
            results_container = st.container()
            
            for i, file in enumerate(uploaded_files):
                # UI Update
                status_text = st.empty()
                status_text.text(f"Analyzing Image {i+1} of {len(uploaded_files)}...")
                
                # Process Image
                img = Image.open(file).convert("RGB")
                buf = io.BytesIO()
                img.save(buf, format="JPEG")
                
                prediction = predict_single(buf.getvalue(), api_key)
                
                # Display Result
                with results_container:
                    info = DISEASE_INFO.get(prediction, {"type": "unknown", "desc": "Diagnosis unclear."})
                    color = "#7dff6b" if info["type"] == "healthy" else "#ff6b6b"
                    
                    st.markdown(f"""
                    <div class="analysis-card">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <span style="font-family:'JetBrains Mono'; font-size:0.8rem; color:{color};">● SPECIMEN {i+1}</span>
                            <span style="font-weight:bold; color:{color}; font-size:1.2rem;">{prediction}</span>
                        </div>
                        <p style="margin:10px 0 0 0; opacity:0.8; font-size:0.9rem;">{info['desc']}</p>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Progress & Rate Limiting (Small delay for free tier stability)
                progress_bar.progress((i + 1) / len(uploaded_files))
                time.sleep(1.5) 
            
            status_text.success("Batch Analysis Complete!")
else:
    st.write("---")
    st.caption("Awaiting specimens. Supported symptoms:")
    st.markdown(" ".join([f'<span class="class-pill">{c}</span>' for c in CLASSES]), unsafe_allow_html=True)