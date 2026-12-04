import hashlib
import hmac
import io
import json
import os
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone

import numpy as np
import streamlit as st
from PIL import Image

st.set_page_config(page_title="Plant Disease Detector", page_icon="🌿")

# Sirf GitHub se jude hisse chhupao (GitHub icon, GitHub links, neeche ka profile photo).
# Baaki sab (3 dots menu, header, footer) jaisa tha waisa rehta hai.
st.markdown(
    """
    <style>
    a[href*="github.com"],
    [class*="profileContainer" i], [class*="profilePreview" i],
    a[href*="share.streamlit.io/user"] {display: none !important;}
    </style>
    """,
    unsafe_allow_html=True,
)

SURE = 70     # isse upar: bharosemand jawab
UNSURE = 50   # isse neeche: "pakka pata nahi"
DATA_DIR = "data"
DB_PATH = os.path.join(DATA_DIR, "app.db")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
IST = timezone(timedelta(hours=5, minutes=30))

LANGS = {"English": "en", "हिन्दी": "hi", "ಕನ್ನಡ": "kn"}

# ----------------------------------------------------------------------
# TRANSLATIONS
# ----------------------------------------------------------------------
UI = {
    "title": {"en": "Plant Disease Detector", "hi": "पौधा रोग पहचान", "kn": "ಸಸ್ಯ ರೋಗ ಪತ್ತೆ"},
    "login_tab": {"en": "Login", "hi": "लॉगिन", "kn": "ಲಾಗಿನ್"},
    "register_tab": {"en": "Register", "hi": "नया खाता", "kn": "ಹೊಸ ಖಾತೆ"},
    "username": {"en": "Username", "hi": "यूज़रनेम", "kn": "ಬಳಕೆದಾರ ಹೆಸರು"},
    "password": {"en": "Password", "hi": "पासवर्ड", "kn": "ಪಾಸ್‌ವರ್ಡ್"},
    "confirm_password": {"en": "Confirm password", "hi": "पासवर्ड दोबारा लिखें", "kn": "ಪಾಸ್‌ವರ್ಡ್ ಮತ್ತೊಮ್ಮೆ ನಮೂದಿಸಿ"},
    "login_btn": {"en": "Login", "hi": "लॉगिन करें", "kn": "ಲಾಗಿನ್ ಮಾಡಿ"},
    "register_btn": {"en": "Create account", "hi": "खाता बनाएं", "kn": "ಖಾತೆ ರಚಿಸಿ"},
    "bad_login": {"en": "Wrong username or password.", "hi": "यूज़रनेम या पासवर्ड गलत है।", "kn": "ಬಳಕೆದಾರ ಹೆಸರು ಅಥವಾ ಪಾಸ್‌ವರ್ಡ್ ತಪ್ಪಾಗಿದೆ."},
    "too_many": {"en": "Too many failed attempts. Please wait and try again later.", "hi": "बहुत ज़्यादा गलत प्रयास। कुछ देर बाद फिर कोशिश करें।", "kn": "ತುಂಬಾ ತಪ್ಪು ಪ್ರಯತ್ನಗಳು. ಸ್ವಲ್ಪ ಸಮಯದ ನಂತರ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."},
    "bad_username": {"en": "Username must be 3-20 characters: letters, numbers or underscore.", "hi": "यूज़रनेम 3-20 अक्षरों का हो: अक्षर, अंक या अंडरस्कोर।", "kn": "ಬಳಕೆದಾರ ಹೆಸರು 3-20 ಅಕ್ಷರಗಳು: ಅಕ್ಷರ, ಅಂಕೆ ಅಥವಾ ಅಂಡರ್‌ಸ್ಕೋರ್."},
    "short_password": {"en": "Password must be at least 6 characters.", "hi": "पासवर्ड कम से कम 6 अक्षर का हो।", "kn": "ಪಾಸ್‌ವರ್ಡ್ ಕನಿಷ್ಠ 6 ಅಕ್ಷರಗಳಿರಬೇಕು."},
    "pw_mismatch": {"en": "Passwords do not match.", "hi": "दोनों पासवर्ड एक जैसे नहीं हैं।", "kn": "ಎರಡೂ ಪಾಸ್‌ವರ್ಡ್‌ಗಳು ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ."},
    "user_exists": {"en": "This username is already taken.", "hi": "यह यूज़रनेम पहले से लिया हुआ है।", "kn": "ಈ ಬಳಕೆದಾರ ಹೆಸರು ಈಗಾಗಲೇ ಬಳಕೆಯಲ್ಲಿದೆ."},
    "registered": {"en": "Account created. Please log in.", "hi": "खाता बन गया। अब लॉगिन करें।", "kn": "ಖಾತೆ ರಚಿಸಲಾಗಿದೆ. ಈಗ ಲಾಗಿನ್ ಮಾಡಿ."},
    "hello": {"en": "Hello, {u}", "hi": "नमस्ते, {u}", "kn": "ನಮಸ್ಕಾರ, {u}"},
    "logout": {"en": "Logout", "hi": "लॉगआउट", "kn": "ಲಾಗ್‌ಔಟ್"},
    "tab_detect": {"en": "Detect", "hi": "जाँच करें", "kn": "ಪತ್ತೆ ಮಾಡಿ"},
    "tab_history": {"en": "My history", "hi": "मेरी हिस्ट्री", "kn": "ನನ್ನ ಇತಿಹಾಸ"},
    "instruction": {"en": "Upload a clear photo of a leaf (one leaf, plain background).", "hi": "पत्ते की साफ़ फ़ोटो अपलोड करें (एक पत्ता, सादा बैकग्राउंड)।", "kn": "ಎಲೆಯ ಸ್ಪಷ್ಟ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ (ಒಂದು ಎಲೆ, ಸರಳ ಹಿನ್ನೆಲೆ)."},
    "choose_photo": {"en": "Choose photo", "hi": "फ़ोटो चुनें", "kn": "ಫೋಟೋ ಆಯ್ಕೆಮಾಡಿ"},
    "supported_title": {"en": "Which plants are supported?", "hi": "कौन से पौधे सपोर्टेड हैं?", "kn": "ಯಾವ ಸಸ್ಯಗಳು ಬೆಂಬಲಿತವಾಗಿವೆ?"},
    "not_supported_note": {"en": "Other plants (neem, mango, tulsi, wheat, rice etc.) are not supported yet.", "hi": "बाकी पौधे (नीम, आम, तुलसी, गेहूँ, चावल आदि) अभी सपोर्टेड नहीं हैं।", "kn": "ಇತರ ಸಸ್ಯಗಳು (ಬೇವು, ಮಾವು, ತುಳಸಿ, ಗೋಧಿ, ಅಕ್ಕಿ ಇತ್ಯಾದಿ) ಇನ್ನೂ ಬೆಂಬಲಿತವಾಗಿಲ್ಲ."},
    "unsure_title": {"en": "🤔 Could not get a confident answer from this photo.", "hi": "🤔 इस फ़ोटो से पक्का जवाब नहीं मिल रहा।", "kn": "🤔 ಈ ಫೋಟೋದಿಂದ ಖಚಿತ ಉತ್ತರ ಸಿಗುತ್ತಿಲ್ಲ."},
    "unsure_body": {"en": "This plant may not be in the supported list, or the photo is not clear. Check the list above and try a clear photo (one leaf, plain background).", "hi": "हो सकता है यह पौधा लिस्ट में न हो, या फ़ोटो साफ़ न हो। ऊपर की लिस्ट देखें और एक साफ़ फ़ोटो (एक पत्ता, सादा बैकग्राउंड) आज़माएँ।", "kn": "ಈ ಸಸ್ಯ ಪಟ್ಟಿಯಲ್ಲಿ ಇಲ್ಲದಿರಬಹುದು, ಅಥವಾ ಫೋಟೋ ಸ್ಪಷ್ಟವಿಲ್ಲದಿರಬಹುದು. ಮೇಲಿನ ಪಟ್ಟಿ ನೋಡಿ ಮತ್ತು ಸ್ಪಷ್ಟ ಫೋಟೋ (ಒಂದು ಎಲೆ, ಸರಳ ಹಿನ್ನೆಲೆ) ಪ್ರಯತ್ನಿಸಿ."},
    "closest": {"en": "Closest match: {n} ({c:.1f}%), but do not rely on it.", "hi": "सबसे मिलता-जुलता: {n} ({c:.1f}%), पर इस पर भरोसा न करें।", "kn": "ಹೆಚ್ಚು ಹೋಲುವುದು: {n} ({c:.1f}%), ಆದರೆ ಇದನ್ನು ನಂಬಬೇಡಿ."},
    "confidence": {"en": "Confidence", "hi": "कॉन्फिडेंस", "kn": "ವಿಶ್ವಾಸ"},
    "low_conf": {"en": "Low confidence. Check again with another clear photo.", "hi": "भरोसा कम है। दूसरी साफ़ फ़ोटो से दोबारा जाँचें।", "kn": "ವಿಶ್ವಾಸ ಕಡಿಮೆ ಇದೆ. ಇನ್ನೊಂದು ಸ್ಪಷ್ಟ ಫೋಟೋದಿಂದ ಮತ್ತೆ ಪರಿಶೀಲಿಸಿ."},
    "healthy_sure": {"en": "The plant looks healthy ✅", "hi": "पौधा स्वस्थ लग रहा है ✅", "kn": "ಸಸ್ಯ ಆರೋಗ್ಯವಾಗಿ ಕಾಣುತ್ತಿದೆ ✅"},
    "healthy_maybe": {"en": "May be healthy, but not sure.", "hi": "स्वस्थ हो सकता है, पर पक्का नहीं।", "kn": "ಆರೋಗ್ಯವಾಗಿರಬಹುದು, ಆದರೆ ಖಚಿತವಿಲ್ಲ."},
    "disease_found": {"en": "Disease detected ⚠️", "hi": "बीमारी मिली ⚠️", "kn": "ರೋಗ ಪತ್ತೆಯಾಗಿದೆ ⚠️"},
    "treatment": {"en": "Treatment", "hi": "इलाज", "kn": "ಚಿಕಿತ್ಸೆ"},
    "top3": {"en": "Top 3 predictions", "hi": "टॉप 3 अनुमान", "kn": "ಮೊದಲ 3 ಊಹೆಗಳು"},
    "disclaimer": {"en": "This is only guidance. For sure advice, consult an agriculture expert (KVK).", "hi": "यह सिर्फ़ मार्गदर्शन है। पक्की सलाह के लिए कृषि विशेषज्ञ (KVK) से मिलें।", "kn": "ಇದು ಕೇವಲ ಮಾರ್ಗದರ್ಶನ. ಖಚಿತ ಸಲಹೆಗಾಗಿ ಕೃಷಿ ತಜ್ಞರನ್ನು (KVK) ಸಂಪರ್ಕಿಸಿ."},
    "saved_note": {"en": "Photo saved to your history.", "hi": "फ़ोटो आपकी हिस्ट्री में सेव हो गई।", "kn": "ಫೋಟೋ ನಿಮ್ಮ ಇತಿಹಾಸದಲ್ಲಿ ಉಳಿಸಲಾಗಿದೆ."},
    "already_saved": {"en": "This photo is already in your history.", "hi": "यह फ़ोटो पहले से हिस्ट्री में है।", "kn": "ಈ ಫೋಟೋ ಈಗಾಗಲೇ ನಿಮ್ಮ ಇತಿಹಾಸದಲ್ಲಿದೆ."},
    "no_history": {"en": "No photos yet. Upload one in the Detect tab.", "hi": "अभी कोई फ़ोटो नहीं है। 'जाँच करें' टैब में अपलोड करें।", "kn": "ಇನ್ನೂ ಯಾವುದೇ ಫೋಟೋ ಇಲ್ಲ. 'ಪತ್ತೆ ಮಾಡಿ' ಟ್ಯಾಬ್‌ನಲ್ಲಿ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ."},
    "delete": {"en": "Delete", "hi": "हटाएँ", "kn": "ಅಳಿಸಿ"},
    "not_sure_short": {"en": "Not sure", "hi": "पक्का नहीं", "kn": "ಖಚಿತವಿಲ್ಲ"},
    "privacy": {"en": "Your uploaded photos are stored with your account. Do not upload personal photos.", "hi": "आपकी अपलोड की गई फ़ोटो आपके खाते में सेव होती हैं। निजी फ़ोटो अपलोड न करें।", "kn": "ನೀವು ಅಪ್‌ಲೋಡ್ ಮಾಡಿದ ಫೋಟೋಗಳು ನಿಮ್ಮ ಖಾತೆಯಲ್ಲಿ ಉಳಿಯುತ್ತವೆ. ವೈಯಕ್ತಿಕ ಫೋಟೋಗಳನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಬೇಡಿ."},
    "storage_warning": {"en": "Note: on the free online version, saved data may be erased when the app restarts.", "hi": "ध्यान दें: फ़्री ऑनलाइन वर्शन पर ऐप रीस्टार्ट होने पर सेव किया डेटा मिट सकता है।", "kn": "ಗಮನಿಸಿ: ಉಚಿತ ಆನ್‌ಲೈನ್ ಆವೃತ್ತಿಯಲ್ಲಿ ಆ್ಯಪ್ ರೀಸ್ಟಾರ್ಟ್ ಆದಾಗ ಉಳಿಸಿದ ಡೇಟಾ ಅಳಿಸಿಹೋಗಬಹುದು."},
    "possible_title": {"en": "Possible matches (confirm with an expert)", "hi": "संभावित मिलान (विशेषज्ञ से पुष्टि करें)", "kn": "ಸಾಧ್ಯವಿರುವ ಹೋಲಿಕೆಗಳು (ತಜ್ಞರಿಂದ ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ)"},
    "most_likely": {"en": "Most likely", "hi": "सबसे संभावित", "kn": "ಹೆಚ್ಚು ಸಾಧ್ಯತೆ"},
    "history_locked_note": {"en": "Your history is private. Enter your password to view it.", "hi": "आपकी हिस्ट्री निजी है। देखने के लिए अपना पासवर्ड डालें।", "kn": "ನಿಮ್ಮ ಇತಿಹಾಸ ಖಾಸಗಿ. ನೋಡಲು ನಿಮ್ಮ ಪಾಸ್‌ವರ್ಡ್ ನಮೂದಿಸಿ."},
    "unlock_btn": {"en": "Unlock history", "hi": "हिस्ट्री अनलॉक करें", "kn": "ಇತಿಹಾಸ ಅನ್‌ಲಾಕ್ ಮಾಡಿ"},
    "lock_btn": {"en": "Lock history", "hi": "हिस्ट्री लॉक करें", "kn": "ಇತಿಹಾಸ ಲಾಕ್ ಮಾಡಿ"},
    "speak_btn": {"en": "🔊 Listen", "hi": "🔊 सुनें", "kn": "🔊 ಕೇಳಿ"},
    "voice_unavailable": {"en": "Voice is not available right now. Please try again.", "hi": "अभी आवाज़ उपलब्ध नहीं है। फिर कोशिश करें।", "kn": "ಈಗ ಧ್ವನಿ ಲಭ್ಯವಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."},
    "model_error": {"en": "Model could not be loaded.", "hi": "मॉडल लोड नहीं हो सका।", "kn": "ಮಾದರಿ ಲೋಡ್ ಆಗಲಿಲ್ಲ."},
}

CROPS = {
    "Apple": {"en": "Apple", "hi": "सेब", "kn": "ಸೇಬು"},
    "Blueberry": {"en": "Blueberry", "hi": "ब्लूबेरी", "kn": "ಬ್ಲೂಬೆರಿ"},
    "Cherry_(including_sour)": {"en": "Cherry", "hi": "चेरी", "kn": "ಚೆರಿ"},
    "Corn_(maize)": {"en": "Corn (maize)", "hi": "मक्का", "kn": "ಮೆಕ್ಕೆಜೋಳ"},
    "Grape": {"en": "Grape", "hi": "अंगूर", "kn": "ದ್ರಾಕ್ಷಿ"},
    "Orange": {"en": "Orange", "hi": "संतरा", "kn": "ಕಿತ್ತಳೆ"},
    "Peach": {"en": "Peach", "hi": "आड़ू", "kn": "ಪೀಚ್"},
    "Pepper,_bell": {"en": "Bell pepper", "hi": "शिमला मिर्च", "kn": "ದಪ್ಪ ಮೆಣಸಿನಕಾಯಿ"},
    "Potato": {"en": "Potato", "hi": "आलू", "kn": "ಆಲೂಗಡ್ಡೆ"},
    "Raspberry": {"en": "Raspberry", "hi": "रास्पबेरी", "kn": "ರಾಸ್ಪ್ಬೆರಿ"},
    "Soybean": {"en": "Soybean", "hi": "सोयाबीन", "kn": "ಸೋಯಾಬೀನ್"},
    "Squash": {"en": "Squash", "hi": "स्क्वैश (कद्दू वर्ग)", "kn": "ಸ್ಕ್ವಾಷ್ (ಕುಂಬಳ ವರ್ಗ)"},
    "Strawberry": {"en": "Strawberry", "hi": "स्ट्रॉबेरी", "kn": "ಸ್ಟ್ರಾಬೆರಿ"},
    "Tomato": {"en": "Tomato", "hi": "टमाटर", "kn": "ಟೊಮೇಟೊ"},
}

DISEASES = {
    "healthy": {"en": "Healthy", "hi": "स्वस्थ", "kn": "ಆರೋಗ್ಯಕರ"},
    "Apple_scab": {"en": "Apple scab", "hi": "एप्पल स्कैब (सेब की पपड़ी रोग)", "kn": "ಆಪಲ್ ಸ್ಕ್ಯಾಬ್"},
    "Black_rot": {"en": "Black rot", "hi": "ब्लैक रॉट (काला सड़न)", "kn": "ಕಪ್ಪು ಕೊಳೆ ರೋಗ"},
    "Cedar_apple_rust": {"en": "Cedar apple rust", "hi": "सीडर एप्पल रस्ट", "kn": "ಸೀಡರ್ ಆಪಲ್ ತುಕ್ಕು ರೋಗ"},
    "Powdery_mildew": {"en": "Powdery mildew", "hi": "पाउडरी मिल्ड्यू (चूर्णिल आसिता)", "kn": "ಬೂದಿ ರೋಗ (ಪೌಡರಿ ಮಿಲ್ಡ್ಯೂ)"},
    "Cercospora_leaf_spot Gray_leaf_spot": {"en": "Cercospora / Gray leaf spot", "hi": "सर्कोस्पोरा / ग्रे लीफ स्पॉट", "kn": "ಸರ್ಕೋಸ್ಪೋರಾ / ಬೂದು ಎಲೆ ಚುಕ್ಕೆ ರೋಗ"},
    "Common_rust_": {"en": "Common rust", "hi": "कॉमन रस्ट (सामान्य रतुआ)", "kn": "ಸಾಮಾನ್ಯ ತುಕ್ಕು ರೋಗ"},
    "Northern_Leaf_Blight": {"en": "Northern leaf blight", "hi": "नॉर्दर्न लीफ ब्लाइट", "kn": "ನಾರ್ತರ್ನ್ ಎಲೆ ಅಂಗಮಾರಿ"},
    "Esca_(Black_Measles)": {"en": "Esca (Black measles)", "hi": "एस्का (ब्लैक मीज़ल्स)", "kn": "ಎಸ್ಕಾ (ಕಪ್ಪು ದದ್ದು ರೋಗ)"},
    "Leaf_blight_(Isariopsis_Leaf_Spot)": {"en": "Leaf blight (Isariopsis leaf spot)", "hi": "लीफ ब्लाइट (आइसेरियोप्सिस पत्ती धब्बा)", "kn": "ಎಲೆ ಅಂಗಮಾರಿ (ಇಸಾರಿಯೋಪ್ಸಿಸ್ ಎಲೆ ಚುಕ್ಕೆ)"},
    "Haunglongbing_(Citrus_greening)": {"en": "Citrus greening (Huanglongbing)", "hi": "सिट्रस ग्रीनिंग (हुआंगलोंगबिंग)", "kn": "ಸಿಟ್ರಸ್ ಗ್ರೀನಿಂಗ್ (ಹುವಾಂಗ್‌ಲಾಂಗ್‌ಬಿಂಗ್)"},
    "Bacterial_spot": {"en": "Bacterial spot", "hi": "बैक्टीरियल स्पॉट (जीवाणु धब्बा)", "kn": "ಬ್ಯಾಕ್ಟೀರಿಯಲ್ ಚುಕ್ಕೆ ರೋಗ"},
    "Early_blight": {"en": "Early blight", "hi": "अर्ली ब्लाइट (अगेती झुलसा)", "kn": "ಆರಂಭಿಕ ಅಂಗಮಾರಿ (ಅರ್ಲಿ ಬ್ಲೈಟ್)"},
    "Late_blight": {"en": "Late blight", "hi": "लेट ब्लाइट (पछेती झुलसा)", "kn": "ತಡ ಅಂಗಮಾರಿ (ಲೇಟ್ ಬ್ಲೈಟ್)"},
    "Leaf_scorch": {"en": "Leaf scorch", "hi": "लीफ स्कॉर्च (पत्ती झुलसना)", "kn": "ಎಲೆ ಸುಡುವಿಕೆ"},
    "Leaf_Mold": {"en": "Leaf mold", "hi": "लीफ मोल्ड (पत्ती फफूंद)", "kn": "ಎಲೆ ಅಚ್ಚು ರೋಗ"},
    "Septoria_leaf_spot": {"en": "Septoria leaf spot", "hi": "सेप्टोरिया पत्ती धब्बा", "kn": "ಸೆಪ್ಟೋರಿಯಾ ಎಲೆ ಚುಕ್ಕೆ"},
    "Spider_mites Two-spotted_spider_mite": {"en": "Spider mites (two-spotted)", "hi": "स्पाइडर माइट (मकड़ी जैसा कीट)", "kn": "ಜೇಡ ಹುಳು (ಎರಡು ಚುಕ್ಕೆಯ ಜೇಡ ಹುಳು)"},
    "Target_Spot": {"en": "Target spot", "hi": "टारगेट स्पॉट", "kn": "ಟಾರ್ಗೆಟ್ ಸ್ಪಾಟ್ ಚುಕ್ಕೆ ರೋಗ"},
    "Tomato_Yellow_Leaf_Curl_Virus": {"en": "Yellow leaf curl virus", "hi": "पीला पत्ता मुड़न वायरस", "kn": "ಹಳದಿ ಎಲೆ ಸುರುಳಿ ವೈರಸ್"},
    "Tomato_mosaic_virus": {"en": "Mosaic virus", "hi": "मोज़ेक वायरस", "kn": "ಮೊಸಾಯಿಕ್ ವೈರಸ್"},
}

TREATMENTS = {
    "Apple___Apple_scab": {
        "en": "Clear fallen leaves. Spray sulphur or captan fungicide.",
        "hi": "गिरे हुए पत्ते साफ़ करें। सल्फर या कैप्टान फफूंदनाशक का छिड़काव करें।",
        "kn": "ಬಿದ್ದ ಎಲೆಗಳನ್ನು ಸ್ವಚ್ಛಗೊಳಿಸಿ. ಸಲ್ಫರ್ ಅಥವಾ ಕ್ಯಾಪ್ಟಾನ್ ಶಿಲೀಂಧ್ರನಾಶಕ ಸಿಂಪಡಿಸಿ."},
    "Apple___Black_rot": {
        "en": "Cut off and remove infected branches and fruit. Spray captan or thiophanate-methyl.",
        "hi": "संक्रमित डालियाँ और फल काटकर हटा दें। कैप्टान या थायोफैनेट-मिथाइल का छिड़काव करें।",
        "kn": "ಸೋಂಕಿತ ಕೊಂಬೆ ಮತ್ತು ಹಣ್ಣುಗಳನ್ನು ಕತ್ತರಿಸಿ ತೆಗೆದುಹಾಕಿ. ಕ್ಯಾಪ್ಟಾನ್ ಅಥವಾ ಥಿಯೋಫನೇಟ್-ಮೀಥೈಲ್ ಸಿಂಪಡಿಸಿ."},
    "Apple___Cedar_apple_rust": {
        "en": "Remove nearby juniper/cedar trees. Spray myclobutanil fungicide in spring.",
        "hi": "पास के जुनिपर/सीडर पेड़ हटाएँ। वसंत में माइक्लोब्यूटानिल फफूंदनाशक छिड़कें।",
        "kn": "ಹತ್ತಿರದ ಜೂನಿಪರ್/ಸೀಡರ್ ಮರಗಳನ್ನು ತೆಗೆಯಿರಿ. ವಸಂತ ಋತುವಿನಲ್ಲಿ ಮೈಕ್ಲೋಬ್ಯೂಟಾನಿಲ್ ಶಿಲೀಂಧ್ರನಾಶಕ ಸಿಂಪಡಿಸಿ."},
    "Cherry_(including_sour)___Powdery_mildew": {
        "en": "Spray sulphur or potassium bicarbonate. Keep good air flow between plants.",
        "hi": "सल्फर या पोटैशियम बाइकार्बोनेट छिड़कें। पौधों के बीच हवा का आवागमन बनाए रखें।",
        "kn": "ಸಲ್ಫರ್ ಅಥವಾ ಪೊಟ್ಯಾಸಿಯಂ ಬೈಕಾರ್ಬೊನೇಟ್ ಸಿಂಪಡಿಸಿ. ಗಿಡಗಳ ನಡುವೆ ಗಾಳಿ ಚೆನ್ನಾಗಿ ಹರಿಯುವಂತೆ ನೋಡಿಕೊಳ್ಳಿ."},
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot": {
        "en": "Rotate crops and remove crop residue. Use a strobilurin fungicide if needed.",
        "hi": "फसल चक्र अपनाएँ और फसल के अवशेष हटाएँ। ज़रूरत हो तो स्ट्रोबिलुरिन फफूंदनाशक इस्तेमाल करें।",
        "kn": "ಬೆಳೆ ಸರದಿ ಅನುಸರಿಸಿ ಮತ್ತು ಬೆಳೆಯ ಉಳಿಕೆಗಳನ್ನು ತೆಗೆಯಿರಿ. ಅಗತ್ಯವಿದ್ದರೆ ಸ್ಟ್ರೋಬಿಲುರಿನ್ ಶಿಲೀಂಧ್ರನಾಶಕ ಬಳಸಿ."},
    "Corn_(maize)___Common_rust_": {
        "en": "Plant resistant varieties. Spray mancozeb or propiconazole early.",
        "hi": "प्रतिरोधी किस्में लगाएँ। शुरुआत में मैंकोज़ेब या प्रोपिकोनाज़ोल छिड़कें।",
        "kn": "ರೋಗ ನಿರೋಧಕ ತಳಿಗಳನ್ನು ಬೆಳೆಸಿ. ಆರಂಭದಲ್ಲೇ ಮ್ಯಾಂಕೋಜೆಬ್ ಅಥವಾ ಪ್ರೊಪಿಕೊನಜೋಲ್ ಸಿಂಪಡಿಸಿ."},
    "Corn_(maize)___Northern_Leaf_Blight": {
        "en": "Plant resistant hybrids and rotate crops. Spray fungicide if it spreads.",
        "hi": "प्रतिरोधी हाइब्रिड लगाएँ और फसल चक्र अपनाएँ। ज़्यादा फैलने पर फफूंदनाशक छिड़कें।",
        "kn": "ರೋಗ ನಿರೋಧಕ ಹೈಬ್ರಿಡ್ ಬೆಳೆಸಿ, ಬೆಳೆ ಸರದಿ ಅನುಸರಿಸಿ. ರೋಗ ಹರಡಿದರೆ ಶಿಲೀಂಧ್ರನಾಶಕ ಸಿಂಪಡಿಸಿ."},
    "Grape___Black_rot": {
        "en": "Remove infected fruit and leaves. Spray mancozeb or myclobutanil.",
        "hi": "संक्रमित फल और पत्ते हटाएँ। मैंकोज़ेब या माइक्लोब्यूटानिल छिड़कें।",
        "kn": "ಸೋಂಕಿತ ಹಣ್ಣು ಮತ್ತು ಎಲೆಗಳನ್ನು ತೆಗೆಯಿರಿ. ಮ್ಯಾಂಕೋಜೆಬ್ ಅಥವಾ ಮೈಕ್ಲೋಬ್ಯೂಟಾನಿಲ್ ಸಿಂಪಡಿಸಿ."},
    "Grape___Esca_(Black_Measles)": {
        "en": "Cut and burn infected vines. There is no sure cure; prevention is important. Consult an expert.",
        "hi": "संक्रमित बेलें काटकर जला दें। कोई पक्का इलाज नहीं है, रोकथाम ज़रूरी है। विशेषज्ञ से मिलें।",
        "kn": "ಸೋಂಕಿತ ಬಳ್ಳಿಗಳನ್ನು ಕತ್ತರಿಸಿ ಸುಟ್ಟುಹಾಕಿ. ಖಚಿತ ಚಿಕಿತ್ಸೆ ಇಲ್ಲ; ತಡೆಗಟ್ಟುವಿಕೆ ಮುಖ್ಯ. ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ."},
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)": {
        "en": "Remove infected leaves. Spray a copper-based fungicide.",
        "hi": "संक्रमित पत्ते हटाएँ। कॉपर आधारित फफूंदनाशक छिड़कें।",
        "kn": "ಸೋಂಕಿತ ಎಲೆಗಳನ್ನು ತೆಗೆಯಿರಿ. ತಾಮ್ರ ಆಧಾರಿತ ಶಿಲೀಂಧ್ರನಾಶಕ ಸಿಂಪಡಿಸಿ."},
    "Orange___Haunglongbing_(Citrus_greening)": {
        "en": "There is no cure. Remove infected trees and control the psyllid insect. Contact your local KVK immediately.",
        "hi": "इसका कोई इलाज नहीं है। संक्रमित पेड़ हटाएँ और सिट्रस सिला कीट को नियंत्रित करें। तुरंत अपने नज़दीकी KVK से मिलें।",
        "kn": "ಇದಕ್ಕೆ ಚಿಕಿತ್ಸೆ ಇಲ್ಲ. ಸೋಂಕಿತ ಮರಗಳನ್ನು ತೆಗೆಯಿರಿ ಮತ್ತು ಸಿಲ್ಲಿಡ್ ಕೀಟವನ್ನು ನಿಯಂತ್ರಿಸಿ. ತಕ್ಷಣ ಹತ್ತಿರದ KVK ಸಂಪರ್ಕಿಸಿ."},
    "Peach___Bacterial_spot": {
        "en": "Spray copper. Plant resistant varieties and avoid watering from above.",
        "hi": "कॉपर का छिड़काव करें। प्रतिरोधी किस्में लगाएँ और ऊपर से पानी देने से बचें।",
        "kn": "ತಾಮ್ರದ ಸಿಂಪಡಣೆ ಮಾಡಿ. ರೋಗ ನಿರೋಧಕ ತಳಿಗಳನ್ನು ಬೆಳೆಸಿ, ಮೇಲಿನಿಂದ ನೀರು ಹಾಕುವುದನ್ನು ತಪ್ಪಿಸಿ."},
    "Pepper,_bell___Bacterial_spot": {
        "en": "Spray a copper-based bactericide. Use clean seed and rotate crops.",
        "hi": "कॉपर आधारित जीवाणुनाशक छिड़कें। साफ़ बीज इस्तेमाल करें और फसल चक्र अपनाएँ।",
        "kn": "ತಾಮ್ರ ಆಧಾರಿತ ಬ್ಯಾಕ್ಟೀರಿಯಾನಾಶಕ ಸಿಂಪಡಿಸಿ. ಸ್ವಚ್ಛ ಬೀಜ ಬಳಸಿ, ಬೆಳೆ ಸರದಿ ಅನುಸರಿಸಿ."},
    "Potato___Early_blight": {
        "en": "Spray mancozeb or chlorothalonil. Rotate crops.",
        "hi": "मैंकोज़ेब या क्लोरोथैलोनिल छिड़कें। फसल चक्र अपनाएँ।",
        "kn": "ಮ್ಯಾಂಕೋಜೆಬ್ ಅಥವಾ ಕ್ಲೋರೋಥಲೋನಿಲ್ ಸಿಂಪಡಿಸಿ. ಬೆಳೆ ಸರದಿ ಅನುಸರಿಸಿ."},
    "Potato___Late_blight": {
        "en": "Remove infected plants immediately. Spray metalaxyl + mancozeb or a copper fungicide.",
        "hi": "संक्रमित पौधे तुरंत हटाएँ। मेटालैक्सिल + मैंकोज़ेब या कॉपर फफूंदनाशक छिड़कें।",
        "kn": "ಸೋಂಕಿತ ಗಿಡಗಳನ್ನು ತಕ್ಷಣ ತೆಗೆಯಿರಿ. ಮೆಟಾಲಾಕ್ಸಿಲ್ + ಮ್ಯಾಂಕೋಜೆಬ್ ಅಥವಾ ತಾಮ್ರ ಶಿಲೀಂಧ್ರನಾಶಕ ಸಿಂಪಡಿಸಿ."},
    "Squash___Powdery_mildew": {
        "en": "Spray sulphur or neem oil. Remove infected leaves.",
        "hi": "सल्फर या नीम का तेल छिड़कें। संक्रमित पत्ते हटाएँ।",
        "kn": "ಸಲ್ಫರ್ ಅಥವಾ ಬೇವಿನ ಎಣ್ಣೆ ಸಿಂಪಡಿಸಿ. ಸೋಂಕಿತ ಎಲೆಗಳನ್ನು ತೆಗೆಯಿರಿ."},
    "Strawberry___Leaf_scorch": {
        "en": "Remove infected leaves. Keep spacing between plants and use a copper fungicide.",
        "hi": "संक्रमित पत्ते हटाएँ। पौधों के बीच दूरी रखें और कॉपर फफूंदनाशक इस्तेमाल करें।",
        "kn": "ಸೋಂಕಿತ ಎಲೆಗಳನ್ನು ತೆಗೆಯಿರಿ. ಗಿಡಗಳ ನಡುವೆ ಅಂತರ ಇರಲಿ, ತಾಮ್ರ ಶಿಲೀಂಧ್ರನಾಶಕ ಬಳಸಿ."},
    "Tomato___Bacterial_spot": {
        "en": "Spray a copper bactericide. Avoid overhead watering and use clean seed.",
        "hi": "कॉपर जीवाणुनाशक छिड़कें। ऊपर से पानी न दें और साफ़ बीज इस्तेमाल करें।",
        "kn": "ತಾಮ್ರ ಬ್ಯಾಕ್ಟೀರಿಯಾನಾಶಕ ಸಿಂಪಡಿಸಿ. ಮೇಲಿನಿಂದ ನೀರು ಹಾಕಬೇಡಿ, ಸ್ವಚ್ಛ ಬೀಜ ಬಳಸಿ."},
    "Tomato___Early_blight": {
        "en": "Spray mancozeb or chlorothalonil. Remove infected lower leaves.",
        "hi": "मैंकोज़ेब या क्लोरोथैलोनिल छिड़कें। नीचे के संक्रमित पत्ते हटाएँ।",
        "kn": "ಮ್ಯಾಂಕೋಜೆಬ್ ಅಥವಾ ಕ್ಲೋರೋಥಲೋನಿಲ್ ಸಿಂಪಡಿಸಿ. ಕೆಳಗಿನ ಸೋಂಕಿತ ಎಲೆಗಳನ್ನು ತೆಗೆಯಿರಿ."},
    "Tomato___Late_blight": {
        "en": "Use a copper-based fungicide. Remove infected plants and keep good air flow.",
        "hi": "कॉपर आधारित फफूंदनाशक इस्तेमाल करें। संक्रमित पौधे हटाएँ और हवा का आवागमन रखें।",
        "kn": "ತಾಮ್ರ ಆಧಾರಿತ ಶಿಲೀಂಧ್ರನಾಶಕ ಬಳಸಿ. ಸೋಂಕಿತ ಗಿಡಗಳನ್ನು ತೆಗೆಯಿರಿ, ಗಾಳಿ ಚೆನ್ನಾಗಿ ಹರಿಯಲಿ."},
    "Tomato___Leaf_Mold": {
        "en": "Improve air flow and reduce humidity. Spray chlorothalonil or copper.",
        "hi": "हवा का आवागमन बढ़ाएँ और नमी कम करें। क्लोरोथैलोनिल या कॉपर छिड़कें।",
        "kn": "ಗಾಳಿ ಹರಿವು ಹೆಚ್ಚಿಸಿ, ತೇವಾಂಶ ಕಡಿಮೆ ಮಾಡಿ. ಕ್ಲೋರೋಥಲೋನಿಲ್ ಅಥವಾ ತಾಮ್ರ ಸಿಂಪಡಿಸಿ."},
    "Tomato___Septoria_leaf_spot": {
        "en": "Remove infected lower leaves. Spray chlorothalonil or mancozeb.",
        "hi": "नीचे के संक्रमित पत्ते हटाएँ। क्लोरोथैलोनिल या मैंकोज़ेब छिड़कें।",
        "kn": "ಕೆಳಗಿನ ಸೋಂಕಿತ ಎಲೆಗಳನ್ನು ತೆಗೆಯಿರಿ. ಕ್ಲೋರೋಥಲೋನಿಲ್ ಅಥವಾ ಮ್ಯಾಂಕೋಜೆಬ್ ಸಿಂಪಡಿಸಿ."},
    "Tomato___Spider_mites Two-spotted_spider_mite": {
        "en": "Spray neem oil or insecticidal soap. Use a miticide if the attack is heavy.",
        "hi": "नीम का तेल या कीटनाशक साबुन छिड़कें। ज़्यादा प्रकोप में माइटनाशक इस्तेमाल करें।",
        "kn": "ಬೇವಿನ ಎಣ್ಣೆ ಅಥವಾ ಕೀಟನಾಶಕ ಸಾಬೂನು ಸಿಂಪಡಿಸಿ. ಹೆಚ್ಚು ಇದ್ದರೆ ಹುಳುನಾಶಕ (ಮೈಟಿಸೈಡ್) ಬಳಸಿ."},
    "Tomato___Target_Spot": {
        "en": "Remove infected leaves. Spray chlorothalonil or azoxystrobin.",
        "hi": "संक्रमित पत्ते हटाएँ। क्लोरोथैलोनिल या एज़ोक्सीस्ट्रोबिन छिड़कें।",
        "kn": "ಸೋಂಕಿತ ಎಲೆಗಳನ್ನು ತೆಗೆಯಿರಿ. ಕ್ಲೋರೋಥಲೋನಿಲ್ ಅಥವಾ ಅಜೋಕ್ಸಿಸ್ಟ್ರೋಬಿನ್ ಸಿಂಪಡಿಸಿ."},
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": {
        "en": "No cure for the virus. Control whiteflies and remove infected plants.",
        "hi": "वायरस का इलाज नहीं है। सफ़ेद मक्खी को नियंत्रित करें और संक्रमित पौधे हटाएँ।",
        "kn": "ವೈರಸ್‌ಗೆ ಚಿಕಿತ್ಸೆ ಇಲ್ಲ. ಬಿಳಿ ನೊಣವನ್ನು ನಿಯಂತ್ರಿಸಿ, ಸೋಂಕಿತ ಗಿಡಗಳನ್ನು ತೆಗೆಯಿರಿ."},
    "Tomato___Tomato_mosaic_virus": {
        "en": "Remove and burn infected plants. Keep hands and tools clean, plant resistant varieties.",
        "hi": "संक्रमित पौधे हटाकर जला दें। हाथ और औज़ार साफ़ रखें, प्रतिरोधी किस्में लगाएँ।",
        "kn": "ಸೋಂಕಿತ ಗಿಡಗಳನ್ನು ತೆಗೆದು ಸುಟ್ಟುಹಾಕಿ. ಕೈ ಮತ್ತು ಉಪಕರಣಗಳನ್ನು ಸ್ವಚ್ಛವಾಗಿಡಿ, ರೋಗ ನಿರೋಧಕ ತಳಿ ಬೆಳೆಸಿ."},
}

DEFAULT_TREATMENT = {
    "en": "Contact your nearest Krishi Vigyan Kendra (KVK).",
    "hi": "अपने नज़दीकी कृषि विज्ञान केंद्र (KVK) से संपर्क करें।",
    "kn": "ನಿಮ್ಮ ಹತ್ತಿರದ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರವನ್ನು (KVK) ಸಂಪರ್ಕಿಸಿ.",
}

SPEAK = {
    "disease": {
        "en": "{n}. Disease detected. Treatment: {tr} ",
        "hi": "{n}। बीमारी मिली है। इलाज: {tr} ",
        "kn": "{n}. ರೋಗ ಪತ್ತೆಯಾಗಿದೆ. ಚಿಕಿತ್ಸೆ: {tr} ",
    },
    "healthy": {
        "en": "{n}. The plant looks healthy. ",
        "hi": "{n}। पौधा स्वस्थ लग रहा है। ",
        "kn": "{n}. ಸಸ್ಯ ಆರೋಗ್ಯವಾಗಿ ಕಾಣುತ್ತಿದೆ. ",
    },
    "mid": {
        "en": "I am not fully sure. The most likely answer is {n}. Please try another clear photo, or ask an agriculture expert. ",
        "hi": "मुझे पूरा भरोसा नहीं है। सबसे संभावित जवाब है {n}। कृपया दूसरी साफ़ फ़ोटो लें, या कृषि विशेषज्ञ से पूछें। ",
        "kn": "ನನಗೆ ಪೂರ್ತಿ ಖಚಿತವಿಲ್ಲ. ಹೆಚ್ಚು ಸಾಧ್ಯತೆಯ ಉತ್ತರ {n}. ದಯವಿಟ್ಟು ಇನ್ನೊಂದು ಸ್ಪಷ್ಟ ಫೋಟೋ ತೆಗೆಯಿರಿ, ಅಥವಾ ಕೃಷಿ ತಜ್ಞರನ್ನು ಕೇಳಿ. ",
    },
    "unsure": {
        "en": "I could not get a sure answer from this photo. This plant may not be supported, or the photo is not clear. Please try a clear photo of one leaf, or ask an agriculture expert. ",
        "hi": "इस फ़ोटो से मुझे पक्का जवाब नहीं मिला। हो सकता है यह पौधा सपोर्टेड न हो, या फ़ोटो साफ़ न हो। कृपया एक पत्ते की साफ़ फ़ोटो लें, या कृषि विशेषज्ञ से पूछें। ",
        "kn": "ಈ ಫೋಟೋದಿಂದ ನನಗೆ ಖಚಿತ ಉತ್ತರ ಸಿಗಲಿಲ್ಲ. ಈ ಸಸ್ಯ ಬೆಂಬಲಿತವಲ್ಲದಿರಬಹುದು, ಅಥವಾ ಫೋಟೋ ಸ್ಪಷ್ಟವಿಲ್ಲದಿರಬಹುದು. ದಯವಿಟ್ಟು ಒಂದು ಎಲೆಯ ಸ್ಪಷ್ಟ ಫೋಟೋ ತೆಗೆಯಿರಿ, ಅಥವಾ ಕೃಷಿ ತಜ್ಞರನ್ನು ಕೇಳಿ. ",
    },
}


PLUS = {"en": " plus ", "hi": " और ", "kn": " ಮತ್ತು "}


def clean_for_speech(text, lang="en"):
    for a, b in (("→", ", "), ("(", ", "), (")", " "), ("/", " "), ("**", ""), ("+", PLUS[lang])):
        text = text.replace(a, b)
    return " ".join(text.split())


def speech_text(band, key, lang):
    n = clean_for_speech(name_of(key, lang), lang)
    if band == "unsure":
        return clean_for_speech(SPEAK["unsure"][lang], lang)
    if band == "mid":
        return clean_for_speech(SPEAK["mid"][lang].format(n=n), lang)
    if "healthy" in key.lower():
        msg = SPEAK["healthy"][lang].format(n=n)
    else:
        msg = SPEAK["disease"][lang].format(n=n, tr=treatment_of(key, lang))
    return clean_for_speech(msg + UI["disclaimer"][lang], lang)


@st.cache_data(show_spinner=False, max_entries=64)
def make_audio(text, lang_code):
    from gtts import gTTS  # internet chahiye; requirements.txt me gTTS hona chahiye
    buf = io.BytesIO()
    gTTS(text=text, lang=lang_code).write_to_fp(buf)
    return buf.getvalue()


def name_of(key, lang):
    """class key (jaise Tomato___Early_blight) ko chuni hui bhasha me naam do."""
    crop, _, dis = key.partition("___")
    c = CROPS.get(crop, {}).get(lang) or crop.replace("_", " ")
    d = DISEASES.get(dis, {}).get(lang) or dis.replace("_", " ")
    return f"{c} → {d}"


def treatment_of(key, lang):
    return TREATMENTS.get(key, DEFAULT_TREATMENT)[lang]


# ----------------------------------------------------------------------
# DATABASE + LOGIN
# ----------------------------------------------------------------------
def db():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS users ("
        "username TEXT PRIMARY KEY, salt BLOB NOT NULL, pwhash BLOB NOT NULL, created_at TEXT)")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS history ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL, file_hash TEXT NOT NULL, "
        "image_path TEXT NOT NULL, class_key TEXT NOT NULL, confidence REAL NOT NULL, "
        "created_at TEXT NOT NULL, UNIQUE(username, file_hash))")
    return conn


def _hash_pw(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)


def valid_username(u):
    return 3 <= len(u) <= 20 and all(ch.isalnum() and ch.isascii() or ch == "_" for ch in u)


def create_user(username, password):
    """True agar ban gaya, False agar username pehle se hai."""
    salt = secrets.token_bytes(16)
    conn = db()
    try:
        conn.execute("INSERT INTO users VALUES (?,?,?,?)",
                     (username, salt, _hash_pw(password, salt), now_str()))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def check_user(username, password):
    conn = db()
    try:
        row = conn.execute("SELECT salt, pwhash FROM users WHERE username=?", (username,)).fetchone()
    finally:
        conn.close()
    if not row:
        _hash_pw(password, b"0" * 16)  # timing barabar rakhne ke liye
        return False
    return hmac.compare_digest(_hash_pw(password, row[0]), row[1])


def now_str():
    return datetime.now(IST).strftime("%d-%m-%Y %I:%M %p")


def save_result(username, file_bytes, file_hash, class_key, conf):
    """True = naya save hua, False = ye photo pehle se hai."""
    conn = db()
    try:
        if conn.execute("SELECT 1 FROM history WHERE username=? AND file_hash=?",
                        (username, file_hash)).fetchone():
            return False
        folder = os.path.join(UPLOAD_DIR, username)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"{datetime.now(IST).strftime('%Y%m%d_%H%M%S')}_{file_hash[:8]}.jpg")
        img = Image.open(io.BytesIO(file_bytes)).convert("RGB")
        img.thumbnail((1024, 1024))
        img.save(path, "JPEG", quality=85)
        conn.execute(
            "INSERT INTO history (username, file_hash, image_path, class_key, confidence, created_at) "
            "VALUES (?,?,?,?,?,?)", (username, file_hash, path, class_key, conf, now_str()))
        conn.commit()
        return True
    finally:
        conn.close()


def list_history(username, limit=50):
    conn = db()
    try:
        return conn.execute(
            "SELECT id, image_path, class_key, confidence, created_at FROM history "
            "WHERE username=? ORDER BY id DESC LIMIT ?", (username, limit)).fetchall()
    finally:
        conn.close()


def delete_history(username, row_id):
    conn = db()
    try:
        row = conn.execute("SELECT image_path FROM history WHERE id=? AND username=?",
                           (row_id, username)).fetchone()
        if row:
            try:
                os.remove(row[0])
            except OSError:
                pass
            conn.execute("DELETE FROM history WHERE id=? AND username=?", (row_id, username))
            conn.commit()
    finally:
        conn.close()


# ===== UI =====
head_left, head_right = st.columns([2, 1])
with head_right:
    lang_label = st.selectbox("🌐 Language", list(LANGS), key="lang_label")
lang = LANGS[lang_label]


def t(key, **kw):
    s = UI[key][lang]
    return s.format(**kw) if kw else s


with head_left:
    st.title("🌿 " + t("title"))

# ---------------- LOGIN / REGISTER ----------------
if not st.session_state.get("user"):
    tab_login, tab_reg = st.tabs([t("login_tab"), t("register_tab")])

    with tab_login:
        with st.form("login_form"):
            lu = st.text_input(t("username"), key="lu")
            lp = st.text_input(t("password"), type="password", key="lp")
            go = st.form_submit_button(t("login_btn"))
        if go:
            if st.session_state.get("fails", 0) >= 5:
                st.error(t("too_many"))
            elif check_user(lu.strip(), lp):
                st.session_state["user"] = lu.strip()
                st.session_state["hist_ok"] = False
                st.session_state["fails"] = 0
                st.rerun()
            else:
                st.session_state["fails"] = st.session_state.get("fails", 0) + 1
                st.error(t("bad_login"))

    with tab_reg:
        with st.form("reg_form"):
            ru = st.text_input(t("username"), key="ru")
            rp = st.text_input(t("password"), type="password", key="rp")
            rp2 = st.text_input(t("confirm_password"), type="password", key="rp2")
            reg = st.form_submit_button(t("register_btn"))
        if reg:
            ru = ru.strip()
            if not valid_username(ru):
                st.error(t("bad_username"))
            elif len(rp) < 6:
                st.error(t("short_password"))
            elif rp != rp2:
                st.error(t("pw_mismatch"))
            elif create_user(ru, rp):
                st.success(t("registered"))
            else:
                st.error(t("user_exists"))

    st.caption(t("privacy"))
    st.caption(t("storage_warning"))
    st.stop()

# ---------------- LOGGED IN ----------------
user = st.session_state["user"]
c1, c2 = st.columns([3, 1])
c1.write(t("hello", u=user))
if c2.button(t("logout")):
    st.session_state.pop("user", None)
    st.session_state.pop("hist_ok", None)
    st.rerun()


@st.cache_resource
def load_model():
    import tensorflow as tf

    def find_file(name):
        for p in (os.path.join("model", name), name):
            if os.path.exists(p):
                return p
        raise FileNotFoundError(f"{name} not found")

    with open(find_file("class_names.json")) as f:
        names = json.load(f)
    base = tf.keras.applications.MobileNetV2(
        input_shape=(224, 224, 3), include_top=False, weights=None)
    m = tf.keras.Sequential([
        tf.keras.layers.Rescaling(1./127.5, offset=-1),
        tf.keras.layers.RandomFlip("horizontal"),
        tf.keras.layers.RandomRotation(0.1),
        base,
        tf.keras.layers.GlobalAveragePooling2D(),
        tf.keras.layers.Dropout(0.2),
        tf.keras.layers.Dense(len(names), activation="softmax"),
    ])
    m.build((None, 224, 224, 3))
    m.load_weights(find_file("plant_model.keras"))
    return m, names


try:
    model, class_names = load_model()
except Exception as e:
    st.error(t("model_error"))
    st.caption(str(e)[:500])
    st.stop()


@st.cache_data(show_spinner=False)
def predict(file_bytes):
    img = Image.open(io.BytesIO(file_bytes)).convert("RGB").resize((224, 224))
    arr = np.expand_dims(np.array(img, dtype="float32"), axis=0)
    return np.asarray(model.predict(arr, verbose=0)[0])


def show_possible(top3, pred, with_treatment):
    st.markdown(f"**{t('possible_title')}**")
    for i in top3:
        k = class_names[int(i)]
        label = f"{name_of(k, lang)}: {pred[int(i)] * 100:.1f}%"
        if with_treatment and "healthy" not in k.lower():
            with st.expander(label):
                st.write(f"**{t('treatment')}:** {treatment_of(k, lang)}")
        else:
            st.write("• " + label)


tab_detect, tab_hist = st.tabs([t("tab_detect"), t("tab_history")])

with tab_detect:
    st.write(t("instruction"))
    with st.expander(t("supported_title")):
        st.write(", ".join(c[lang] for c in CROPS.values()))
        st.caption(t("not_supported_note"))

    file = st.file_uploader(t("choose_photo"), type=["jpg", "jpeg", "png"])
    if file:
        data = file.getvalue()
        fhash = hashlib.md5(data).hexdigest()
        img = Image.open(io.BytesIO(data)).convert("RGB")
        st.image(img, width="stretch")

        pred = predict(data)
        top3 = np.argsort(pred)[::-1][:3]
        key = class_names[int(top3[0])]
        conf = float(pred[int(top3[0])]) * 100
        nm = name_of(key, lang)

        band = "unsure" if conf < UNSURE else ("sure" if conf >= SURE else "mid")
        if st.button(t("speak_btn"), key="speak"):
            try:
                audio = make_audio(speech_text(band, key, lang), lang)
                st.audio(audio, format="audio/mp3", autoplay=True)
            except Exception:
                st.warning(t("voice_unavailable"))

        if conf < UNSURE:
            st.warning(t("unsure_title"))
            st.write(t("unsure_body"))
            st.caption(t("closest", n=nm, c=conf))
            show_possible(top3, pred, with_treatment=False)
        elif conf >= SURE:
            st.subheader(nm)
            st.write(f"{t('confidence')}: **{conf:.1f}%**")
            if "healthy" in key.lower():
                st.success(t("healthy_sure"))
            else:
                st.warning(t("disease_found"))
                st.info(f"**{t('treatment')}:** {treatment_of(key, lang)}")
            with st.expander(t("top3")):
                for i in top3:
                    st.write(f"{name_of(class_names[int(i)], lang)}: {pred[int(i)] * 100:.1f}%")
        else:
            st.warning(t("low_conf"))
            st.write(f"**{t('most_likely')}:** {nm}")
            st.write(f"{t('confidence')}: **{conf:.1f}%**")
            show_possible(top3, pred, with_treatment=True)

        if save_result(user, data, fhash, key, conf):
            st.caption("💾 " + t("saved_note"))
        else:
            st.caption("💾 " + t("already_saved"))

with tab_hist:
    if not st.session_state.get("hist_ok"):
        st.info(t("history_locked_note"))
        with st.form("unlock_form"):
            up = st.text_input(t("password"), type="password", key="up")
            ub = st.form_submit_button(t("unlock_btn"))
        if ub:
            if st.session_state.get("fails", 0) >= 5:
                st.error(t("too_many"))
            elif check_user(user, up):
                st.session_state["hist_ok"] = True
                st.session_state["fails"] = 0
                st.rerun()
            else:
                st.session_state["fails"] = st.session_state.get("fails", 0) + 1
                st.error(t("bad_login"))
    else:
        if st.button(t("lock_btn")):
            st.session_state["hist_ok"] = False
            st.rerun()
        rows = list_history(user)
        if not rows:
            st.info(t("no_history"))
        for rid, path, ckey, cval, when in rows:
            a_col, b_col = st.columns([1, 3])
            if os.path.exists(path):
                a_col.image(path, width=110)
            with b_col:
                if cval < UNSURE:
                    st.write(f"**{t('not_sure_short')}**")
                    st.caption(t("closest", n=name_of(ckey, lang), c=cval))
                else:
                    st.write(f"**{name_of(ckey, lang)}**")
                    st.caption(f"{t('confidence')}: {cval:.1f}%")
                st.caption(when)
                if st.button(t("delete"), key=f"del_{rid}"):
                    delete_history(user, rid)
                    st.rerun()
        st.caption(t("storage_warning"))

st.caption(t("disclaimer"))
