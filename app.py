from gtts import gTTS
import os
import base64
import requests
import random
from flask import Flask, render_template, request, session, jsonify
from werkzeug.utils import secure_filename

# ---------------- Flask Setup ----------------

app = Flask(__name__)
app.secret_key = os.urandom(24)

UPLOAD_FOLDER = "uploads"
STATIC_FOLDER = "static"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(STATIC_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

# ---------------- Plant.id API ----------------

API_KEY = "NGXyzkclUtO7Lo1VPDHvVIMpXdlApf7tkF1RPGoOnzHsIfrYa6"

# ---------------- Helper Functions ----------------

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def analyze_plant(image_path):

    try:

        with open(image_path, "rb") as img:
            encoded = base64.b64encode(img.read()).decode("utf-8")

        url = "https://api.plant.id/v3/identification"

        headers = {
            "Api-Key": API_KEY,
            "Content-Type": "application/json"
        }

        payload = {
            "images": [encoded],
            "health": "only"
        }

        response = requests.post(url, headers=headers, json=payload, timeout=20)

        if response.status_code not in [200, 201]:
            return None

        return response.json()

    except Exception as e:
        print("API ERROR:", e)
        return None


# ---------------- Treatment Options ----------------

treatment_options = [

"Apply neem oil spray every 5 days to control infection.",
"Remove infected leaves immediately to prevent spread.",
"Use copper fungicide to treat fungal infections.",
"Improve air circulation around plants.",
"Reduce excess moisture around the plant area.",
"Use organic antifungal spray to control infection."

]

# ---------------- Fertilizer Options ----------------

fertilizer_options = [

"Apply balanced NPK fertilizer (10-10-10).",
"Use organic compost to strengthen plant immunity.",
"Apply potassium-rich fertilizer to improve plant resistance.",
"Use vermicompost to improve soil nutrients.",
"Add nitrogen fertilizer to support plant growth.",
"Use phosphorus-rich fertilizer to strengthen roots."

]

# ---------------- Disease Knowledge Base ----------------

disease_database = {

"powdery mildew":{
"treatment":"Spray neem oil or baking soda solution weekly and improve airflow.",
"fertilizer":"Use potassium rich fertilizer and compost."
},

"leaf spot":{
"treatment":"Remove infected leaves and apply copper fungicide.",
"fertilizer":"Use balanced organic NPK fertilizer."
},

"rust":{
"treatment":"Apply sulfur spray and prune infected parts.",
"fertilizer":"Use phosphorus rich fertilizer."
},

"blight":{
"treatment":"Apply copper fungicide and improve drainage.",
"fertilizer":"Use organic compost and bone meal."
},

"diplocarpon":{
"treatment":"Apply neem oil spray weekly.",
"fertilizer":"Use compost fertilizer."
}

}


def get_disease_solution(disease_name):

    name = disease_name.lower()

    for key in disease_database:

        if key in name:
            return disease_database[key]["treatment"], disease_database[key]["fertilizer"]

    return random.choice(treatment_options), random.choice(fertilizer_options)


# ---------------- Routes ----------------


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/guide")
def guide():
    return render_template("guide.html")


# ---------------- Disease Detection ----------------

@app.route("/predict", methods=["POST"])
def predict():

    file = request.files.get("image")

    if not file or file.filename == "":
        return "No image uploaded"

    if not allowed_file(file.filename):
        return "Upload JPG or PNG image"

    filename = secure_filename(file.filename)

    path = os.path.join(UPLOAD_FOLDER, filename)

    file.save(path)

    data = analyze_plant(path)

    if not data:

        return render_template(
            "result.html",
            disease="Connection Error",
            conf=0,
            desc="AI server unreachable",
            solution="Check internet connection",
            probs={}
        )

    try:

        result = data.get("result", {})

        # Healthy plant

        if result.get("is_healthy", {}).get("binary", False):

            return render_template(
                "result.html",
                disease="Healthy Plant",
                conf=100,
                desc="Your plant appears healthy.",
                solution="No treatment required.",
                fertilizer="Maintain compost fertilization.",
                probs={},
                health_score=95,
                recovery=95,
                recovery_status="Excellent plant health",
                crop_loss_risk=0,
                loss_status="No Risk"
            )

        diseases = result.get("disease", {}).get("suggestions", [])

        if len(diseases) == 0:

            return render_template(
                "result.html",
                disease="No Disease Found",
                conf=0,
                desc="AI could not detect disease.",
                solution="Upload clearer image.",
                probs={}
            )

        top = diseases[0]

        disease_name = top.get("name", "Unknown Disease")

        confidence = round(top.get("probability", 0) * 100, 2)

        health_score = 100 - confidence

        crop_loss_risk = int(confidence * 0.8)

        if crop_loss_risk < 30:
            loss_status = "Low Crop Loss Risk"

        elif crop_loss_risk < 60:
            loss_status = "Moderate Crop Loss Risk"

        else:
            loss_status = "High Crop Loss Risk"

        recovery_score = 100 - int(confidence * 0.3)

        if recovery_score > 80:
            recovery_status = "High Recovery Chance"

        elif recovery_score > 50:
            recovery_status = "Moderate Recovery"

        else:
            recovery_status = "Critical Condition"

        treatment, fertilizer = get_disease_solution(disease_name)

        probs = {

        d["name"]: round(d["probability"] * 100, 2)

        for d in diseases[:5]

        }

        return render_template(

            "result.html",

            disease=disease_name,

            conf=confidence,

            desc=f"AI detected symptoms of {disease_name}.",

            solution=treatment,

            fertilizer=fertilizer,

            probs=probs,

            recovery=recovery_score,

            recovery_status=recovery_status,

            health_score=health_score,

            crop_loss_risk=crop_loss_risk,

            loss_status=loss_status

        )

    except Exception as e:

        print("Parsing error:", e)

        return render_template(

            "result.html",

            disease="Detection Failed",

            conf=0,

            desc="AI analysis failed.",

            solution="Try another image.",

            probs={}

        )


# ---------------- AI Assistant ----------------

@app.route("/ask", methods=["POST"])
def ask_ai():

    question = request.form.get("question", "").lower()

    disease = request.form.get("disease", "")

    treatment, fertilizer = get_disease_solution(disease)

    if "fertilizer" in question:

        answer = fertilizer

    elif "treat" in question or "solution" in question:

        answer = treatment

    elif "prevent" in question:

        answer = "Remove infected leaves early and maintain airflow."

    else:

        answer = random.choice(treatment_options)

    return jsonify({"answer": answer})


# ---------------- Dashboard ----------------

@app.route("/dashboard")
def dashboard():

    mandi_data = {

    "Rice":{"price":random.randint(1900,2200)},

    "Cotton":{"price":random.randint(6500,7000)},

    "Wheat":{"price":random.randint(2100,2400)},

    "Tomato":{"price":random.randint(2800,3500)}

    }

    if "weather" not in session:

        session["weather"] = {

        "temperature":random.randint(28,35),

        "humidity":random.randint(55,80)

        }

    weather = session["weather"]

    risk_index = int((weather["temperature"]*0.4)+(weather["humidity"]*0.6))

    if risk_index > 70:

        risk_status = "High Disease Risk"

    elif risk_index > 50:

        risk_status = "Moderate Risk"

    else:

        risk_status = "Low Risk"

    return render_template(

    "dashboard.html",

    mandi=mandi_data,

    weather=weather,

    risk_index=risk_index,

    risk_status=risk_status

    )


# ---------------- Run Server ----------------

if __name__ == "__main__":
    app.run(debug=True)