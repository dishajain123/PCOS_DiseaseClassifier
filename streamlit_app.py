import streamlit as st
import os
import asyncio
from PIL import Image
from typing import Optional
import streamlit.components.v1 as components

# --- User-Provided Data Structures (Assuming these are in the correct files) ---
from models import ResponseType, Tone, Language, ResponseFormat, ImageStyle, UserRequest
from agent_system import AIAgentSystem
# --- End of Data Structures and Mock System ---


# --- Page Configuration ---
st.set_page_config(page_title="AI Response Generator", layout="wide", initial_sidebar_state="collapsed")

# --- CUSTOM DROPDOWN JAVASCRIPT SOLUTION ---
dropdown_fix_js = """
<script>
function fixDropdowns() {
    // Wait for DOM to be ready
    setTimeout(function() {
        // Find all selectbox elements
        const selectboxes = document.querySelectorAll('[data-baseweb="select"]');
        
        selectboxes.forEach(function(selectbox) {
            // Create custom positioning logic
            const observer = new MutationObserver(function(mutations) {
                mutations.forEach(function(mutation) {
                    if (mutation.type === 'childList') {
                        // Find any popover that was added
                        const popovers = document.querySelectorAll('[data-baseweb="popover"]');
                        popovers.forEach(function(popover) {
                            if (popover.style.position === 'fixed' || popover.hasAttribute('data-positioned')) {
                                return; // Already processed
                            }
                            
                            // Mark as processed
                            popover.setAttribute('data-positioned', 'true');
                            
                            // Find the parent selectbox
                            const parentSelectbox = popover.closest('.stSelectbox') || 
                                                  document.querySelector('.stSelectbox:focus-within');
                            
                            if (parentSelectbox) {
                                const selectInput = parentSelectbox.querySelector('[data-baseweb="select"]');
                                if (selectInput) {
                                    const rect = selectInput.getBoundingClientRect();
                                    
                                    // Check if we're in the bottom section (image generation)
                                    const isBottomSection = parentSelectbox.closest('.image-generation-section') !== null ||
                                                          rect.bottom > window.innerHeight * 0.7;
                                    
                                    // Apply custom positioning
                                    popover.style.position = 'fixed';
                                    popover.style.left = rect.left + 'px';
                                    popover.style.width = rect.width + 'px';
                                    popover.style.zIndex = '999999';
                                    popover.style.transform = 'none';
                                    
                                    if (isBottomSection) {
                                        // Open upward for bottom sections
                                        popover.style.top = 'auto';
                                        popover.style.bottom = (window.innerHeight - rect.top + 2) + 'px';
                                    } else {
                                        // Open downward normally
                                        popover.style.top = (rect.bottom + 2) + 'px';
                                        popover.style.bottom = 'auto';
                                    }
                                }
                            }
                        });
                    }
                });
            });
            
            // Start observing
            observer.observe(document.body, { childList: true, subtree: true });
        });
    }, 500);
}

// Run initially and on various events
document.addEventListener('DOMContentLoaded', fixDropdowns);
window.addEventListener('resize', fixDropdowns);
const stApp = parent.document.querySelector('.stApp');
if (stApp) {
    new MutationObserver(fixDropdowns).observe(stApp, { childList: true, subtree: true });
}
</script>
"""

# --- REFINED CSS ---
st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');
    
    :root {{ 
        --primary: #667eea; --secondary: #764ba2; --accent: #f093fb; --yellow: #facc15;
        --success: #4facfe; --bg-dark: #0a0e27; --bg-card: rgba(255,255,255,0.12); 
        --text-primary: #ffffff; --text-secondary: #b8c5d1; --border: rgba(255,255,255,0.15); 
    }}
    
    /* BASE LAYOUT */
    .block-container {{ padding: 1rem 3rem !important; max-width: 100% !important; overflow: visible !important; }}
    #MainMenu, footer, header {{ display: none !important; }}
    .stApp {{
        background: radial-gradient(ellipse at top, #1e3a8a 0%, #0a0e27 50%, #000000 100%);
        font-family: 'Inter', sans-serif; min-height: 100vh;
    }}
    
    /* MODIFIED: MAIN HEADER CONTAINER RESTORED */
    .main-header {{
        background: linear-gradient(135deg, var(--primary) 0%, var(--secondary) 50%, var(--accent) 100%);
        color: white;
        text-align: center;
        padding: 2rem;
        border-radius: 32px;
        margin-bottom: 2rem;
        box-shadow: 0 25px 50px rgba(0,0,0,0.25);
        border: 1px solid rgba(255,255,255,0.2);
    }}
    .main-header h1 {{ 
        font-size: 3rem; font-weight: 700; background: linear-gradient(45deg, #fff, #f0f9ff); 
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }}
    
    /* NEW SECTION HEADER STYLE */
    .h2-section-header {{
        color: var(--yellow) !important;
        font-size: 1.75rem !important;
        font-weight: 700 !important;
        text-transform: uppercase;
        margin: 3rem 0 2rem 0;
        padding-bottom: 0.5rem;
        border-bottom: 1px solid var(--border);
    }}
    
    /* CUSTOM LABELS FOR INPUTS */
    .custom-label {{
        color: var(--text-primary) !important;
        font-size: 1.2rem !important;
        font-weight: 700 !important;
        text-transform: uppercase !important;
        margin: 0 0 0.8rem 0 !important;
    }}

    /* RADIO BUTTON STYLE */
    .stRadio > div {{ display: flex; flex-wrap: wrap; gap: 10px; }}
    .stRadio label {{
        background-color: rgba(255, 255, 255, 0.9) !important;
        border: 2px solid transparent !important;
        padding: 8px 22px;
        border-radius: 12px;
        transition: all 0.2s ease-in-out;
        color: #000000 !important;
        font-weight: 800 !important;
        font-size: 1.1rem !important;
    }}
    .stRadio label:hover {{
        border-color: var(--secondary) !important;
        transform: translateY(-2px);
    }}
    .stRadio label:has(input[type="radio"]:checked) {{
        background: linear-gradient(135deg, var(--primary), var(--secondary)) !important;
        color: white !important;
        border-color: var(--accent) !important;
        box-shadow: 0 4px 20px rgba(118, 75, 162, 0.4);
        transform: translateY(-2px);
    }}
    
    /* OTHER INPUT STYLES */
    .stSelectbox {{ margin-bottom: 2rem !important; }}
    .stSelectbox > div > div[data-baseweb="select"] {{
        background: rgba(255,255,255,0.95) !important;
        border-radius: 16px !important;
        border: 2px solid rgba(203,213,225,0.3) !important;
    }}
    [data-baseweb="select"] div {{ color: #1a1a1a !important; font-weight: 600 !important; font-size: 1.1rem !important; }}
    .stTextInput input, .stTextArea textarea {{
        background: rgba(10, 14, 39, 0.8) !important; color: var(--text-primary) !important; 
        border: 2px solid var(--border) !important; border-radius: 16px !important;
    }}
    .stFileUploader > div {{
        background: rgba(10, 14, 39, 0.8) !important; border: 2px dashed var(--primary) !important;
        border-radius: 16px !important;
    }}

    /* BUTTONS & RESULTS */
    .stButton > button {{
        background: linear-gradient(135deg, var(--primary), var(--secondary)) !important; color: white !important;
        border: none !important; border-radius: 20px !important; padding: 1rem 2.5rem !important;
        font-weight: 600 !important; font-size: 1.1rem !important; width: 100% !important; margin-top: 2rem;
    }}
    
    /* UPDATED: RESULTS HEADER - BOLD WHITE TEXT */
    .results-header {{
        background: linear-gradient(135deg, var(--success), #00b4db); 
        color: #ffffff !important; 
        padding: 1.5rem 2rem;
        border-radius: 20px; 
        text-align: center; 
        font-weight: 900 !important; 
        font-size: 2rem !important; 
        margin-top: 3rem;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }}
    
    /* UPDATED: RESPONSE TEXT BLOCK - BOLD WHITE TEXT WITH LARGER FONT */
    .response-text-block {{
        background: rgba(10, 14, 39, 0.9); 
        border: 1px solid var(--primary);
        border-radius: 20px; 
        padding: 2rem; 
        margin: 2rem 0;
        color: #ffffff !important;
        font-weight: 900 !important;
        font-size: 1.4rem !important;
        line-height: 1.6 !important;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.5);
    }}
    
    /* UPDATED: RESPONSE IMAGE BLOCK - WHITE BORDER AND TEXT */
    .response-image-block {{
        background: rgba(10, 14, 39, 0.9); 
        border: 3px solid #ffffff !important;
        border-radius: 20px; 
        padding: 2rem; 
        margin: 2rem 0;
        box-shadow: 0 4px 20px rgba(255,255,255,0.2);
    }}
    
    /* ADDITIONAL: Make sure any text inside response blocks is white and bold */
    .response-text-block *, 
    .response-image-block * {{
        color: #ffffff !important;
        font-weight: bold !important;
    }}
    
    /* ADDITIONAL: Style for any markdown content in response */
    .response-text-block p, 
    .response-text-block div,
    .response-text-block span {{
        color: #ffffff !important;
        font-weight: 900 !important;
        font-size: 1.4rem !important;
    }}
    
    /* FORCE WHITE TEXT FOR GENERATED IMAGE SECTION */
    .generated-image-header {{
        color: #ffffff !important;
        font-weight: 900 !important;
        font-size: 1.5rem !important;
        margin: 2rem 0 1rem 0 !important;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.8) !important;
    }}
    
    /* Override any Streamlit default heading styles */
    .main .block-container h1,
    .main .block-container h2, 
    .main .block-container h3,
    .main .block-container h4,
    .main .block-container h5,
    .main .block-container h6 {{
        color: #ffffff !important;
    }}
    
    /* Specifically target any div with generated image content */
    div:contains("Generated Image") {{
        color: #ffffff !important;
        font-weight: 900 !important;
    }}
    
    /* SPINNER/LOADING TEXT STYLING */
    .stSpinner > div {{
        color: #ffffff !important;
        font-weight: 900 !important;
        font-size: 1.3rem !important;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
    }}
    
    /* Additional spinner text styling */
    div[data-testid="stSpinner"] {{
        color: #ffffff !important;
    }}
    
    /* Spinner container styling */
    .stSpinner {{
        color: #ffffff !important;
        font-weight: bold !important;
    }}
    
    /* Any text that might be in the spinner area */
    .stSpinner * {{
        color: #ffffff !important;
        font-weight: 900 !important;
    }}
</style>
{dropdown_fix_js}
""", unsafe_allow_html=True)

def run_agent_system(user_request: UserRequest, gemini_key: str, hf_key: Optional[str] = None):
    """Synchronously runs the agent system using asyncio.run()."""
    try:
        os.makedirs("generated_images", exist_ok=True)
        system = AIAgentSystem(gemini_key, hf_key)
        return asyncio.run(system.process_request(user_request))
    except Exception as e:
        st.error(f"An error occurred during generation: {str(e)}")
        return None

def main_app():
    """Main function to render the Streamlit application."""
    st.markdown('<div class="main-header"><h1>AI Response Generator</h1></div>', unsafe_allow_html=True)
    
    if "result" not in st.session_state:
        st.session_state.result = None

    # --- Section Headers are now H2 tags with a custom class ---
    st.markdown('<h2 class="h2-section-header">🔑 API Configuration</h2>', unsafe_allow_html=True)
    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown('<h3 class="custom-label">Gemini API Key *</h3>', unsafe_allow_html=True)
        gemini_key = st.text_input("Gemini API Key", type="password", value=st.session_state.get("gemini_key", ""), 
                                  label_visibility="collapsed", key="gemini_api_key_input")
    with col2:
        st.markdown('<h3 class="custom-label">Hugging Face API Key</h3>', unsafe_allow_html=True)
        hf_key = st.text_input("Hugging Face API Key", type="password", value=st.session_state.get("hf_key", ""), 
                              label_visibility="collapsed", key="hf_api_key_input")

    st.markdown('<h2 class="h2-section-header">📝 Content Input</h2>', unsafe_allow_html=True)
    st.markdown('<h3 class="custom-label">Content Type</h3>', unsafe_allow_html=True)
    content_type = st.radio("Content Type", ("Text", "PDF", "Image"), horizontal=True, label_visibility="collapsed", key="content_type_radio")
    
    content, file_type = None, None
    if content_type == "Text":
        st.markdown('<h3 class="custom-label">Enter Your Text</h3>', unsafe_allow_html=True)
        content = st.text_area("Text Content", height=150, label_visibility="collapsed", key="text_content_input")
        file_type = "text"
    else:
        st.markdown(f'<h3 class="custom-label">Upload {content_type} File</h3>', unsafe_allow_html=True)
        file_types = ["pdf"] if content_type == "PDF" else ["png", "jpg", "jpeg"]
        uploaded_file = st.file_uploader(f"Upload {content_type} File", type=file_types, 
                                        label_visibility="collapsed", key="file_uploader")
        if uploaded_file:
            content = uploaded_file.read()
            file_type = content_type.lower()

    with st.form("ai_form"):
        st.markdown('<h2 class="h2-section-header">⚙ Response Configuration</h2>', unsafe_allow_html=True)
        col1, col2 = st.columns(2, gap="large")
        format_func = lambda x: x.value.replace('_', ' ').title()

        with col1:
            st.markdown('<h3 class="custom-label">Response Type</h3>', unsafe_allow_html=True)
            response_type = st.selectbox("Response Type", options=list(ResponseType), format_func=format_func, 
                                       label_visibility="collapsed", index=None, placeholder="Choose response type...")
            st.markdown('<h3 class="custom-label">Language</h3>', unsafe_allow_html=True)
            language = st.selectbox("Language", options=list(Language), format_func=format_func, 
                                   label_visibility="collapsed", index=None, placeholder="Select language...")
        with col2:
            st.markdown('<h3 class="custom-label">Tone Style</h3>', unsafe_allow_html=True)
            tone = st.selectbox("Tone Style", options=list(Tone), format_func=format_func, 
                               label_visibility="collapsed", index=None, placeholder="Pick a tone...")
            st.markdown('<h3 class="custom-label">Platform</h3>', unsafe_allow_html=True)
            response_format = st.selectbox("Platform", options=list(ResponseFormat), format_func=format_func, 
                                         label_visibility="collapsed", index=None, placeholder="Target platform...")
        
        st.markdown('<h2 class="h2-section-header">🎨 Image Generation</h2>', unsafe_allow_html=True)
        st.markdown('<h3 class="custom-label">Image Style *</h3>', unsafe_allow_html=True)
        image_style = st.selectbox("Image Style", options=list(ImageStyle), format_func=format_func, 
                                  label_visibility="collapsed", index=None, placeholder="Choose your preferred style...")

        submitted = st.form_submit_button("🚀 Generate Response", use_container_width=True)
        
        if submitted:
            errors = []
            if not gemini_key: errors.append("🔑 Gemini API key is required")
            if not content: errors.append(f"📝 Please provide {content_type.lower()} content")
            if not all([response_type, tone, language, response_format, image_style]):
                errors.append("⚙ Please complete all configuration and image style fields")

            if errors:
                for error in errors: st.warning(error)
            else:
                st.session_state.gemini_key, st.session_state.hf_key = gemini_key, hf_key
                user_request = UserRequest(
                    fact_content=content, 
                    fact_type=file_type, 
                    response_type=response_type, 
                    tone=tone, 
                    language=language, 
                    response_format=response_format, 
                    generate_image=True, 
                    image_style=image_style
                )
                with st.spinner("🔮 Crafting your perfect response..."):
                    st.session_state.result = run_agent_system(user_request, gemini_key, hf_key)
                if st.session_state.result:
                    st.rerun()

    if st.session_state.result:
        st.markdown('<div class="results-header">✨ Your AI Response is Ready!</div>', unsafe_allow_html=True)
        result: dict = st.session_state.result
        
        if result.get("response"):
            st.markdown(f'<div class="response-text-block">{result["response"]}</div>', unsafe_allow_html=True)
        
        if result.get("image_path") and os.path.exists(result["image_path"]):
            st.markdown('''
            <div class="generated-image-header">
                🖼️ Generated Image
            </div>
            ''', unsafe_allow_html=True)
            try:
                # FIXED: Apply the image sizing from the first code
                image_style_display = image_style.value.replace('_', ' ').title() if image_style else "Default"
                st.image(Image.open(result["image_path"]),
                        caption=f"Style: {image_style_display}",
                        width=400)  # Fixed width of 400px with auto height
            except Exception as e:
                st.error(f"Error displaying image: {str(e)}")
        elif st.session_state.result and st.session_state.result.get("generate_image"):
            st.warning("⚠️ Image could not be generated due to policy restrictions or model limitations.")

        if st.button("🔄 Create Another Response", use_container_width=True):
            st.session_state.result = None
            st.rerun()

    components.html(dropdown_fix_js, height=0)

if __name__ == "__main__":
    main_app()