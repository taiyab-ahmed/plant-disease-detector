import json
import os
import numpy as np
import streamlit as st
import tensorflow as tf
from PIL import Image
from treatments import get_treatment

st.set_page_config(page_title="Plant Disease Detector", page_icon="🌿")

SURE = 70     # isse upar: bharosemand jawab
UNSURE = 50   # isse neeche: "pakka pata nahi"

SUPPORTED = (
    "Apple (seb), Blueberry, Cherry, Corn (makka), Grape (angoor), "
    "Orange (santra), Peach (aadu), Pepper (shimla mirch), Potato (aloo), "
    "Raspberry, Soybean, Squash, Strawberry, Tomato (tamatar)"
)


def find_file(name):
    """model/ folder me dhoondho, nahi mile to bahar (root) me."""
    for p in (os.path.join("model", name), name):
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"{name} nahi mili (model/ ya root folder me rakho)")


def build_model(n_classes):
    base = tf.keras.applications.MobileNetV2(
        input_shape=(224, 224, 3), include_top=False, weights=None)
    m = tf.keras.Sequential([
        tf.keras.layers.Rescaling(1./127.5, offset=-1),
        tf.keras.layers.RandomFlip("horizontal"),
        tf.keras.layers.RandomRotation(0.1),
        base,
        tf.keras.layers.GlobalAveragePooling2D(),
        tf.keras.layers.Dropout(0.2),
        tf.keras.layers.Dense(n_classes, activation="softmax"),
    ])
    m.build((None, 224, 224, 3))
    return m


@st.cache_resource
def load():
    with open(find_file("class_names.json")) as f:
        names = json.load(f)
    model = build_model(len(names))
    model.load_weights(find_file("plant_model.keras"))
    return model, names


try:
    model, class_names = load()
except Exception as e:
    st.error("Model load nahi hua. plant_model.keras aur class_names.json rakho.")
    st.caption(str(e)[:500])
    st.stop()

st.title("🌿 Plant Disease Detector")
st.write("Patte ki saaf photo upload karo (ek patta, simple background).")

with st.expander("Kaunse paudhe supported hain?"):
    st.write(SUPPORTED)
    st.caption("Baaki paudhe (neem, aam, tulsi, gehu, chawal aadi) abhi supported nahi hain.")

file = st.file_uploader("Photo chuno", type=["jpg", "jpeg", "png"])

if file:
    img = Image.open(file).convert("RGB")
    st.image(img, width="stretch")

    arr = np.expand_dims(np.array(img.resize((224, 224)), dtype="float32"), axis=0)
    pred = model.predict(arr)[0]

    top3 = np.argsort(pred)[::-1][:3]
    idx = int(top3[0])
    disease = class_names[idx]
    conf = float(pred[idx]) * 100
    name = disease.replace("___", " → ").replace("_", " ")

    if conf < UNSURE:
        st.warning("🤔 Is photo se pakka jawab nahi mil raha.")
        st.write(
            "Ho sakta hai ye paudha is app ki list me na ho, ya photo saaf na ho. "
            "Upar wali list dekho aur ek saaf photo (ek patta, simple background) try karo."
        )
        st.caption(f"Sabse milta-julta: {name} ({conf:.1f}%), par is par bharosa mat karo.")
    else:
        st.subheader(name)
        st.write(f"Confidence: **{conf:.1f}%**")

        if conf < SURE:
            st.warning("Bharosa kam hai. Dusri saaf photo se dobara check karo.")

        if "healthy" in disease.lower():
            if conf >= SURE:
                st.success("Paudha swasth lag raha hai ✅")
            else:
                st.info("Swasth ho sakta hai, par pakka nahi.")
        else:
            st.warning("Bimari mili ⚠️")
            st.info("**Ilaaj:** " + get_treatment(disease))

    with st.expander("Top 3 predictions"):
        for i in top3:
            st.write(f"{class_names[int(i)]}: {pred[int(i)] * 100:.1f}%")

st.caption("Yeh sirf guidance hai. Pakki salah ke liye krishi expert se milo.")
