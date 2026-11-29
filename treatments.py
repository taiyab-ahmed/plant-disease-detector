"""Disease naam -> ilaaj. Keys Kaggle dataset ke folder names se match karti hain."""

TREATMENTS = {
    "Apple___Apple_scab": "Girey hue patte saaf karo. Sulphur ya captan fungicide spray karo.",
    "Apple___Black_rot": "Infected daal aur fal kaat ke hatao. Captan ya thiophanate-methyl spray karo.",
    "Apple___Cedar_apple_rust": "Paas ke juniper/cedar ped hatao. Spring me myclobutanil fungicide spray karo.",
    "Cherry_(including_sour)___Powdery_mildew": "Sulphur ya potassium bicarbonate spray karo. Paudhe ke beech hawa aane do.",
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot": "Fasal rotation karo, fasal ke avshesh hatao. Zarurat par strobilurin fungicide use karo.",
    "Corn_(maize)___Common_rust_": "Resistant variety lagao. Shuruaat me mancozeb ya propiconazole spray karo.",
    "Corn_(maize)___Northern_Leaf_Blight": "Resistant hybrid lagao, fasal rotation karo. Zyada phailne par fungicide spray karo.",
    "Grape___Black_rot": "Infected fal aur patte hatao. Mancozeb ya myclobutanil spray karo.",
    "Grape___Esca_(Black_Measles)": "Infected bel kaat ke jalao. Koi pakka ilaaj nahi, rokthaam zaruri hai. Expert se milo.",
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)": "Infected patte hatao. Copper-based fungicide spray karo.",
    "Orange___Haunglongbing_(Citrus_greening)": "Is bimari ka ilaaj nahi hai. Infected ped hatao aur psyllid keede ko control karo. KVK se turant milo.",
    "Peach___Bacterial_spot": "Copper spray karo. Resistant variety lagao aur upar se paani dene se bacho.",
    "Pepper,_bell___Bacterial_spot": "Copper-based bactericide spray karo. Beej saaf lo, fasal rotation karo.",
    "Potato___Early_blight": "Mancozeb ya chlorothalonil spray karo. Fasal rotation follow karo.",
    "Potato___Late_blight": "Turant infected paudhe hatao. Metalaxyl+mancozeb ya copper fungicide spray karo.",
    "Squash___Powdery_mildew": "Sulphur ya neem oil spray karo. Infected patte hatao.",
    "Strawberry___Leaf_scorch": "Infected patte hatao. Paudhon me doori rakho, copper fungicide use karo.",
    "Tomato___Bacterial_spot": "Copper bactericide spray karo. Upar se paani mat do, saaf beej use karo.",
    "Tomato___Early_blight": "Mancozeb ya chlorothalonil spray karo. Neeche ke infected patte hatao.",
    "Tomato___Late_blight": "Copper-based fungicide use karo. Infected paudhe hatao, hawa ka flow rakho.",
    "Tomato___Leaf_Mold": "Hawa ka flow badhao, nami kam karo. Chlorothalonil ya copper spray karo.",
    "Tomato___Septoria_leaf_spot": "Infected neeche ke patte hatao. Chlorothalonil ya mancozeb spray karo.",
    "Tomato___Spider_mites Two-spotted_spider_mite": "Neem oil ya insecticidal soap spray karo. Zyada hone par miticide use karo.",
    "Tomato___Target_Spot": "Infected patte hatao. Chlorothalonil ya azoxystrobin spray karo.",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": "Virus ka ilaaj nahi. Safed makhi (whitefly) control karo, infected paudhe hatao.",
    "Tomato___Tomato_mosaic_virus": "Infected paudhe hatao aur jalao. Hath/auzaar saaf karo, resistant variety lagao.",
}

DEFAULT_TIP = "Is bimari ke liye apne najdiki Krishi Vigyan Kendra (KVK) se sampark karo."


def get_treatment(disease: str) -> str:
    if "healthy" in disease.lower():
        return "Paudha swasth hai, koi ilaaj nahi chahiye."
    return TREATMENTS.get(disease, DEFAULT_TIP)
