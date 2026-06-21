import os
import re
import difflib
import google.generativeai as genai

# ══════════════════════════════════════════════════════════════════════════════
# MEDICAL SPELL-CORRECTION ENGINE
# Fixes misspellings BEFORE keyword matching (fallback) and before AI calls.
# Uses 3-layer approach: exact dictionary → difflib fuzzy → original
# ══════════════════════════════════════════════════════════════════════════════

# Layer 1: Explicit misspelling → correct form dictionary
_SPELL_CORRECTIONS = {
    # ── Stomach / Abdomen ──────────────────────────────────────────────────
    "stomck": "stomach", "stomack": "stomach", "stomich": "stomach",
    "stomech": "stomach", "stommach": "stomach", "stoamch": "stomach",
    "stomah": "stomach", "stoumach": "stomach", "stumach": "stomach",
    "abdomin": "abdominal", "abdomon": "abdominal", "abdominal": "abdominal",
    "tummy ach": "stomach pain", "tummyache": "stomach ache",
    "belly ach": "stomach pain", "bellyache": "stomach ache",
    # ── Headache ───────────────────────────────────────────────────────────
    "hedache": "headache", "headach": "headache", "headeache": "headache",
    "hedach": "headache", "haedache": "headache", "hed ache": "headache",
    "heddache": "headache", "heache": "headache", "headche": "headache",
    "hed pain": "headache", "head paen": "headache",
    # ── Fever ──────────────────────────────────────────────────────────────
    "fevr": "fever", "faver": "fever", "fver": "fever", "fevor": "fever",
    "fevour": "fever", "fver": "fever", "febrile": "fever",
    "hight temperature": "high temperature", "hi temprature": "high temperature",
    "temprature": "temperature", "tempretur": "temperature",
    # ── Cough ──────────────────────────────────────────────────────────────
    "cof": "cough", "koff": "cough", "cogh": "cough", "coffing": "coughing",
    "cofing": "coughing", "coufing": "coughing", "caugh": "cough",
    "kough": "cough", "couph": "cough",
    # ── Dizziness ──────────────────────────────────────────────────────────
    "dizy": "dizzy", "disy": "dizzy", "diizy": "dizzy", "diszy": "dizzy",
    "dizzey": "dizzy", "diziness": "dizziness", "dizznes": "dizziness",
    "dizines": "dizziness", "dizzyness": "dizziness", "dizines": "dizziness",
    "dizyness": "dizziness", "lihgtheaded": "lightheaded",
    "lightheadded": "lightheaded", "lightheadedness": "lightheaded",
    # ── Pain (general) ─────────────────────────────────────────────────────
    "pian": "pain", "paen": "pain", "paain": "pain", "paine": "pain",
    "paing": "pain", "paiin": "pain", "pein": "pain", "payn": "pain",
    "ach": "ache", "acing": "aching", "acke": "ache",
    # ── Nausea ─────────────────────────────────────────────────────────────
    "nauseia": "nausea", "nawsea": "nausea", "nausia": "nausea",
    "nosea": "nausea", "nousea": "nausea", "nausau": "nausea",
    "naseau": "nausea", "nasea": "nausea", "nauseous": "nausea",
    "naseated": "nausea", "neausea": "nausea",
    # ── Throat ─────────────────────────────────────────────────────────────
    "troat": "throat", "throte": "throat", "thoat": "throat",
    "thraot": "throat", "throth": "throat", "sore troat": "sore throat",
    # ── Breathing ──────────────────────────────────────────────────────────
    "brething": "breathing", "breating": "breathing", "braething": "breathing",
    "breahing": "breathing", "breathig": "breathing", "brething": "breathing",
    "troble breathing": "trouble breathing", "troble brething": "trouble breathing",
    "haveing troble": "having trouble", "haveing trouble": "having trouble",
    "shortnes of breath": "shortness of breath", "short of breath": "shortness of breath",
    # ── Vomiting ───────────────────────────────────────────────────────────
    "vomting": "vomiting", "vomitting": "vomiting", "vomting": "vomiting",
    "vommiting": "vomiting", "vommit": "vomit", "vomit": "vomiting",
    "thowing up": "vomiting", "throwng up": "vomiting",
    # ── Diarrhea ───────────────────────────────────────────────────────────
    "diarrea": "diarrhea", "diarreah": "diarrhea", "diarhea": "diarrhea",
    "diarrhoea": "diarrhea", "diarreah": "diarrhea", "diarrhia": "diarrhea",
    "diarehea": "diarrhea", "diarrhoeae": "diarrhea", "loose stols": "diarrhea",
    # ── Fatigue / Tiredness ────────────────────────────────────────────────
    "fatique": "fatigue", "fatige": "fatigue", "fatiuge": "fatigue",
    "exahusted": "exhausted", "exhaustd": "exhausted", "tierd": "tired",
    "exhuasted": "exhausted", "exausted": "exhausted", "tird": "tired",
    "lethargik": "lethargic", "letharjic": "lethargic",
    "no engery": "no energy", "no enregy": "no energy",
    # ── Sleep ──────────────────────────────────────────────────────────────
    "cant sleeep": "cannot sleep", "cant sleep": "cannot sleep",
    "sleeep": "sleep", "sleepng": "sleeping", "insomia": "insomnia",
    "insomnea": "insomnia", "insommnia": "insomnia", "insomina": "insomnia",
    "trouble slleping": "trouble sleeping", "troble sleeping": "trouble sleeping",
    # ── Back Pain ──────────────────────────────────────────────────────────
    "bak pain": "back pain", "back paen": "back pain", "backpain": "back pain",
    "backpane": "back pain", "bck pain": "back pain", "bak paen": "back pain",
    "lower bak": "lower back", "lumbago": "back pain",
    # ── Chest ──────────────────────────────────────────────────────────────
    "chets pain": "chest pain", "chesst pain": "chest pain",
    "chets": "chest", "chext": "chest", "chset": "chest",
    # ── Cold / Flu ─────────────────────────────────────────────────────────
    "runny noze": "runny nose", "runy nose": "runny nose",
    "stufty nose": "stuffy nose", "studdy nose": "stuffy nose",
    "snezzing": "sneezing", "snezeing": "sneezing",
    # ── Allergy ────────────────────────────────────────────────────────────
    "alergy": "allergy", "alegry": "allergy", "allergi": "allergy",
    "alergic": "allergic", "allergie": "allergy", "alergy": "allergy",
    # ── Diabetes ───────────────────────────────────────────────────────────
    "diabeties": "diabetes", "diabetis": "diabetes", "diabtes": "diabetes",
    "diabetese": "diabetes", "disbetes": "diabetes",
    # ── Blood Pressure ─────────────────────────────────────────────────────
    "blod pressure": "blood pressure", "bllod pressure": "blood pressure",
    "hipertension": "hypertension", "hypertensoin": "hypertension",
    "hypertenion": "hypertension", "hypetension": "hypertension",
    # ── Rash / Skin ────────────────────────────────────────────────────────
    "rach": "rash", "rahs": "rash", "rashe": "rash", "rashs": "rash",
    "ichy skin": "itchy skin", "itcy skin": "itchy skin", "iching": "itching",
    # ── Eye ────────────────────────────────────────────────────────────────
    "ey pain": "eye pain", "eya pain": "eye pain", "red eys": "red eyes",
    # ── Urination ──────────────────────────────────────────────────────────
    "urinaton": "urination", "freqent urination": "frequent urination",
    "urinery": "urinary", "urinry": "urinary",
    # ── Common casual expressions ──────────────────────────────────────────
    "feeling bad": "feeling unwell", "not feeling good": "feeling unwell",
    "dont feel good": "feeling unwell", "not feel well": "feeling unwell",
    "feel bad": "feeling unwell", "feel awfull": "feeling unwell",
    "very bad": "severe", "verry bad": "severe", "worst pain": "severe pain",
    "realy bad": "severe", "realy sick": "very sick",
}

# Layer 2: All known medical terms for fuzzy (difflib) matching
_ALL_MEDICAL_TERMS = [
    "fever", "headache", "cough", "cold", "stomach", "nausea", "vomiting",
    "dizziness", "dizzy", "fatigue", "back pain", "chest pain", "breathing",
    "sore throat", "diarrhea", "allergy", "diabetes", "hypertension",
    "insomnia", "rash", "body pain", "viral fever", "blood pressure",
    "weakness", "exhausted", "lightheaded", "vertigo", "abdominal",
    "urination", "itching", "swelling", "pain", "ache", "tired",
]


def _correct_medical_spelling(text: str) -> str:
    """
    Corrects medical misspellings in the user's message using 3 layers:
    1. Exact dictionary lookup (handles known typos directly)
    2. Word-level difflib fuzzy matching against medical terms
    3. Returns corrected text (falls back to original word if no match found)
    """
    text_lower = text.lower().strip()

    # Layer 1: Full-phrase dictionary corrections (multi-word first)
    corrected = text_lower
    for wrong, right in sorted(_SPELL_CORRECTIONS.items(), key=lambda x: -len(x[0])):
        corrected = corrected.replace(wrong, right)

    # Layer 2: Word-level fuzzy match for remaining unknown words
    words = corrected.split()
    result_words = []
    for word in words:
        # Only try to fix words longer than 3 chars that aren't stop words
        if len(word) > 3 and word not in {
            "have", "feel", "pain", "very", "been", "with", "from",
            "this", "that", "some", "when", "also", "does", "they",
            "them", "your", "about", "last", "days", "help", "need",
        }:
            close = difflib.get_close_matches(word, _ALL_MEDICAL_TERMS, n=1, cutoff=0.75)
            if close and close[0] != word:
                result_words.append(close[0])
                continue
        result_words.append(word)

    return " ".join(result_words)


def _normalize_for_ai(original: str) -> str:
    """
    Returns a cleaned message for AI APIs.
    If corrections were made, prepends a note so the AI knows the intended meaning.
    """
    corrected = _correct_medical_spelling(original)
    if corrected.lower().strip() != original.lower().strip():
        # Tell the AI what the user likely meant
        return (
            f"[Note: The following message may contain spelling errors. "
            f"Interpreted as: \"{corrected}\"]\n\n{original}"
        )
    return original


# ── Comprehensive medical fallback database ────────────────────────────────────
# Used when Gemini API quota is exceeded or API is unreachable

_SERIOUS_CONDITIONS = [
    "cancer", "tumor", "leukaemia", "leukemia", "lymphoma", "melanoma",
    "carcinoma", "sarcoma", "cardiac arrest", "heart attack", "stroke",
    "appendicitis", "meningitis", "sepsis", "septicemia", "hemorrhage",
    "aneurysm", "pulmonary embolism", "overdose", "suicide", "self-harm",
    "paralysis", "seizure", "epilepsy"
]

_SYMPTOM_RESPONSES = {
    "viral fever": (
        "**Viral Fever Assessment**\n\n"
        "Viral fever is very common and usually lasts 3–7 days. Here's what I recommend:\n\n"
        "**Immediate Care:**\n"
        "• Rest as much as possible — your body needs energy to fight the virus\n"
        "• Drink plenty of fluids: water, coconut water, clear broth, ORS solution\n"
        "• Take Paracetamol (500mg–1g every 6 hours) to reduce fever and body ache\n"
        "• Apply a cool, damp cloth to your forehead\n\n"
        "**Monitor these warning signs — see a doctor immediately if:**\n"
        "• Temperature exceeds 39.5°C (103°F)\n"
        "• Fever lasts more than 4 days without improvement\n"
        "• Severe headache, neck stiffness, or rash appears\n"
        "• Difficulty breathing, chest pain, or confusion occurs\n\n"
        "**Safe at Home:**\n"
        "• Light meals like rice, soup, bananas\n"
        "• Avoid cold drinks and oily/spicy foods\n"
        "• Wear light clothing — don't bundle up\n\n"
        "Do you have any additional symptoms like sore throat, body aches, or runny nose? "
        "That can help me give you more specific guidance."
    ),
    "fever": (
        "**Fever Guidance**\n\n"
        "A fever is your body's natural defense against infection. Here's how to manage it safely:\n\n"
        "**For mild fever (37.5°C–38.5°C / 99.5°F–101°F):**\n"
        "• Rest at home and increase fluid intake\n"
        "• Take Paracetamol as per dosage instructions\n"
        "• Wear light, breathable clothing\n"
        "• Lukewarm (not cold) sponge bath to help cool down\n\n"
        "**For moderate fever (38.5°C–39.5°C):**\n"
        "• Begin Paracetamol and monitor every 2–4 hours\n"
        "• Consult a doctor if it doesn't respond to medication within 24 hours\n\n"
        "**Seek IMMEDIATE medical care if:**\n"
        "• Temperature is above 39.5°C (103°F)\n"
        "• You experience severe headache, stiff neck, skin rash\n"
        "• Difficulty breathing or chest pain\n"
        "• Fever with confusion or inability to wake up\n"
        "• In infants under 3 months — any fever is an emergency\n\n"
        "What other symptoms are you experiencing? (e.g., cough, body pain, sore throat)"
    ),
    "headache": (
        "**Headache Management**\n\n"
        "Most headaches are tension headaches or migraines and can be managed at home.\n\n"
        "**Home Remedies:**\n"
        "• Rest in a quiet, dark room\n"
        "• Apply cold or warm compress to your forehead/neck\n"
        "• Stay well hydrated — dehydration is a common cause\n"
        "• Try gentle neck stretches or scalp massage\n"
        "• Over-the-counter: Paracetamol (500–1000mg) or Ibuprofen (400mg with food)\n\n"
        "**Avoid:**\n"
        "• Bright screens and loud noises\n"
        "• Strong smells (perfume, smoke)\n"
        "• Skipping meals\n\n"
        "**See a doctor immediately if your headache:**\n"
        "• Is sudden and severe (\"thunderclap\" headache)\n"
        "• Is accompanied by fever, stiff neck, or confusion\n"
        "• Causes vision changes or speech difficulty\n"
        "• Follows a head injury\n"
        "• Is the worst headache of your life\n\n"
        "Is your headache on one side, both sides, or at the back of your head?"
    ),
    "cough": (
        "**Cough Assessment & Guidance**\n\n"
        "**For dry cough:**\n"
        "• Stay hydrated — warm water, honey-lemon tea, ginger tea\n"
        "• Use a humidifier or inhale steam for 10 minutes\n"
        "• Avoid cold/air-conditioned rooms and irritants (smoke, dust)\n"
        "• Lozenges (glycerin or honey-based) can soothe the throat\n"
        "• Antihistamine if allergies are suspected (Cetirizine 10mg once daily)\n\n"
        "**For wet/productive cough:**\n"
        "• Drink warm fluids to help loosen mucus\n"
        "• Steam inhalation is effective\n"
        "• Mucolytics like Ambroxol may help (ask your pharmacist)\n\n"
        "**See a doctor if:**\n"
        "• Cough persists more than 2–3 weeks\n"
        "• You cough up blood or dark-coloured mucus\n"
        "• Accompanied by shortness of breath, chest pain, or high fever\n"
        "• Rapid breathing or wheezing (possible asthma or pneumonia)\n\n"
        "How long have you had the cough, and is it dry or producing mucus?"
    ),
    "cold": (
        "**Common Cold Guidance**\n\n"
        "The common cold is caused by a virus and usually resolves in 7–10 days.\n\n"
        "**Relief Measures:**\n"
        "• Rest and plenty of fluids\n"
        "• Saline nasal drops or rinse for congestion\n"
        "• Steam inhalation 2–3 times a day\n"
        "• Warm soup (chicken soup is clinically proven to help!)\n"
        "• Paracetamol for aches and mild fever\n"
        "• Antihistamines (e.g., Loratadine) for runny nose\n\n"
        "**Avoid:** Antibiotics — they don't work against viruses.\n\n"
        "**Consult a doctor if:**\n"
        "• Symptoms worsen after day 5 instead of improving\n"
        "• Fever above 39°C (102°F)\n"
        "• Ear pain, facial pain, or severe throat pain\n"
        "• Shortness of breath develops\n"
    ),
    "stomach": (
        "**Stomach Pain / Discomfort Guidance**\n\n"
        "**For general stomach pain or cramps:**\n"
        "• Rest and avoid solid food temporarily (1–2 hours)\n"
        "• Sip clear liquids: water, clear broth, ORS solution\n"
        "• Try a heating pad on low heat on your abdomen\n"
        "• BRAT diet when able to eat: Bananas, Rice, Applesauce, Toast\n"
        "• Antacids (e.g., Gelusil, Gaviscon) if it feels like acidity\n\n"
        "**For nausea/vomiting:**\n"
        "• Small sips of cold water or ice chips\n"
        "• Ginger tea or ginger ale can help\n"
        "• Avoid solid food until vomiting stops\n\n"
        "**Go to the Emergency Room if:**\n"
        "• Pain is severe, sudden, or stabbing\n"
        "• Pain is in the lower right abdomen (possible appendicitis)\n"
        "• Accompanied by high fever\n"
        "• Vomiting blood or black/tarry stools\n"
        "• Abdomen is hard or very tender to touch\n\n"
        "Where exactly is the stomach pain? (Upper, lower, left side, right side?)"
    ),
    "body pain": (
        "**Body Pain / Muscle Ache Guidance**\n\n"
        "Body pain is commonly caused by viral infections, overexertion, or stress.\n\n"
        "**Home Management:**\n"
        "• Rest — avoid strenuous activity\n"
        "• Apply warm or cold compress to affected areas\n"
        "• Paracetamol (500–1000mg) or Ibuprofen (400mg with food) for pain relief\n"
        "• Warm bath with Epsom salt can reduce muscle soreness\n"
        "• Gentle stretching after 24 hours\n\n"
        "**If body pain comes with fever** — this usually indicates a viral infection. "
        "Stay hydrated and rest.\n\n"
        "**See a doctor if:**\n"
        "• Pain is severe and localized to a specific joint (possible arthritis)\n"
        "• Pain follows injury — may need X-ray\n"
        "• Pain is accompanied by swelling, redness, or warmth in a joint\n"
        "• Pain persists beyond 5–7 days without improvement\n"
    ),
    "back pain": (
        "**Back Pain Guidance**\n\n"
        "Back pain is one of the most common health complaints and is usually muscular.\n\n"
        "**Immediate Relief:**\n"
        "• Apply ice for the first 48 hours (20 minutes on, 20 off)\n"
        "• Switch to heat after 48 hours (warm pack or hot water bottle)\n"
        "• Over-the-counter: Ibuprofen (400mg with food) reduces inflammation\n"
        "• Stay gently active — complete bed rest worsens back pain\n"
        "• Avoid twisting or bending movements\n\n"
        "**Posture Tips:**\n"
        "• Sit upright with lower back supported\n"
        "• Sleep on your side with a pillow between your knees\n\n"
        "**See a doctor urgently if:**\n"
        "• Pain shoots down your leg (sciatica)\n"
        "• You have numbness or tingling in legs\n"
        "• Pain follows a fall or injury\n"
        "• You have bladder or bowel control problems\n"
        "• Pain is severe and constant, especially at night\n\n"
        "Is the pain in your upper back, lower back, or does it radiate to your legs?"
    ),
    "sore throat": (
        "**Sore Throat Relief Guidance**\n\n"
        "**Immediate relief:**\n"
        "• Gargle with warm salt water (1/2 tsp salt in 8oz water) — every 2–3 hours\n"
        "• Warm honey-lemon tea soothes the throat\n"
        "• Ice chips or cold water can numb mild pain\n"
        "• Throat lozenges (benzocaine or menthol-based)\n"
        "• Paracetamol or Ibuprofen for pain and inflammation\n\n"
        "**Avoid:** Talking loudly, smoking, cold foods if they worsen pain\n\n"
        "**See a doctor if:**\n"
        "• Severe difficulty swallowing or breathing\n"
        "• White patches/pus visible on your tonsils (may be strep throat — needs antibiotics)\n"
        "• Swollen lymph nodes in the neck\n"
        "• Fever above 38.5°C that doesn't respond to Paracetamol\n"
        "• Symptoms last more than 7 days\n"
    ),
    "diarrhea": (
        "**Diarrhea Management Guidance**\n\n"
        "**Immediate priority — prevent dehydration:**\n"
        "• ORS (Oral Rehydration Solution) is the best option — available at pharmacies\n"
        "• Alternatively: 1 liter water + 6 tsp sugar + 1/2 tsp salt\n"
        "• Sip small amounts frequently\n\n"
        "**Diet:**\n"
        "• BRAT diet: Bananas, Rice, Applesauce, Toast\n"
        "• Avoid: dairy, fatty foods, caffeine, spicy foods\n"
        "• Plain yogurt (with probiotics) can help restore gut bacteria\n\n"
        "**Medication:**\n"
        "• Probiotics (Saccharomyces boulardii) help recovery\n"
        "• Loperamide (Imodium) for symptomatic relief in adults — NOT for bloody diarrhea\n\n"
        "**Go to hospital immediately if:**\n"
        "• Signs of severe dehydration: extreme thirst, no urination, dry mouth, dizziness\n"
        "• Blood or mucus in stool\n"
        "• Fever above 39°C\n"
        "• Diarrhea in infants or elderly\n"
        "• More than 10 episodes in 24 hours\n"
    ),
    "vomiting": (
        "**Vomiting Guidance**\n\n"
        "**Immediate steps:**\n"
        "• Stop all food and drink for 30–60 minutes after vomiting\n"
        "• Then sip small amounts of clear fluids: water, ORS, clear broth\n"
        "• Gradually progress to bland solid foods (toast, crackers, rice)\n"
        "• Ginger tea or ginger ale can reduce nausea\n\n"
        "**Medications that may help:**\n"
        "• Metoclopramide (Reglan) — anti-nausea (consult pharmacist)\n"
        "• ORS to prevent dehydration\n\n"
        "**Emergency — go to hospital immediately if:**\n"
        "• Vomiting blood or 'coffee grounds' material\n"
        "• Severe abdominal pain with vomiting\n"
        "• Cannot keep any fluids down for 24+ hours\n"
        "• Signs of dehydration (no urination, extreme dizziness)\n"
        "• Vomiting after head injury\n"
    ),
    "chest pain": (
        "**CHEST PAIN — IMPORTANT SAFETY NOTICE**\n\n"
        "Chest pain can be a sign of a serious condition including heart attack.\n\n"
        "**CALL EMERGENCY SERVICES (1990 / 119) IMMEDIATELY if chest pain is:**\n"
        "• Crushing, squeezing, or pressure-like\n"
        "• Spreading to your left arm, neck, jaw, or back\n"
        "• Accompanied by sweating, nausea, or shortness of breath\n"
        "• Sudden and severe\n\n"
        "**While waiting for help:**\n"
        "• Sit or lie down in a comfortable position\n"
        "• Loosen tight clothing\n"
        "• If prescribed, take your nitroglycerin\n"
        "• If not allergic: chew one Aspirin (325mg) — helps in cardiac events\n\n"
        "**Please do not delay** — cardiac emergencies are time-critical. "
        "I strongly urge you to call emergency services or go to the nearest hospital ER immediately.\n\n"
        "I am an AI and cannot diagnose you. Please seek emergency care now."
    ),
    "breathing": (
        "**BREATHING DIFFICULTY — URGENT**\n\n"
        "Difficulty breathing can be life-threatening. Please take this seriously.\n\n"
        "**CALL EMERGENCY SERVICES IMMEDIATELY if you experience:**\n"
        "• Severe shortness of breath or gasping\n"
        "• Bluish lips or fingertips\n"
        "• Cannot complete a full sentence\n"
        "• Breathing is getting worse rapidly\n\n"
        "**For mild breathing difficulty (asthma, anxiety):**\n"
        "• Use your prescribed inhaler if you have one\n"
        "• Sit upright — do not lie down\n"
        "• Try calm, slow breathing (breathe in 4 counts, hold 4, out 4)\n"
        "• Move to fresh air immediately\n\n"
        "Please see a doctor as soon as possible regardless of severity."
    ),
    "allergy": (
        "**Allergy Guidance**\n\n"
        "**For mild allergic reactions (sneezing, itchy eyes, skin rash):**\n"
        "• Remove yourself from the allergen source\n"
        "• Antihistamines: Cetirizine (10mg once daily) or Loratadine (10mg once daily)\n"
        "• For skin rash: Hydrocortisone cream (1%) applied to affected area\n"
        "• Cool compress for itchy or swollen skin\n\n"
        "**EMERGENCY — Call 119 immediately for anaphylaxis signs:**\n"
        "• Throat swelling or difficulty breathing\n"
        "• Severe rash spreading rapidly\n"
        "• Dizziness, rapid heartbeat, loss of consciousness\n"
        "• These symptoms after eating food or taking medication\n\n"
        "What are you allergic to, or what seems to have triggered the reaction?"
    ),
    "diabetes": (
        "**Diabetes Information & Guidance**\n\n"
        "**If you have been diagnosed with diabetes, here is important guidance:**\n\n"
        "**Blood Sugar Management:**\n"
        "• Check blood glucose levels regularly as advised by your doctor\n"
        "• Take medications (insulin or oral drugs) exactly as prescribed\n"
        "• Never skip doses without consulting your doctor\n\n"
        "**Diet:**\n"
        "• Reduce sugary foods, white rice, white bread, and sweet drinks\n"
        "• Increase vegetables, whole grains, and lean proteins\n"
        "• Eat at regular times to maintain stable blood sugar\n\n"
        "**Lifestyle:**\n"
        "• 30 minutes of moderate exercise 5 days a week\n"
        "• Foot care: check your feet daily for sores\n"
        "• Regular eye and kidney check-ups\n\n"
        "**Seek immediate care if:**\n"
        "• Blood sugar is very high (>300 mg/dL) or very low (<70 mg/dL)\n"
        "• You feel confused, shaky, or unconscious\n\n"
        "I am an AI — please follow your doctor's specific treatment plan."
    ),
    "hypertension": (
        "**High Blood Pressure (Hypertension) Guidance**\n\n"
        "**If you are experiencing a hypertensive crisis (BP > 180/120):**\n"
        "• Go to the emergency room immediately\n"
        "• Do not drive yourself — call someone or an ambulance\n\n"
        "**For managing diagnosed hypertension:**\n"
        "• Take your prescribed medications every day, even if you feel fine\n"
        "• Reduce salt intake (< 5g per day)\n"
        "• Avoid processed foods, caffeine, and alcohol\n"
        "• Exercise regularly: 30 minutes walking 5 days a week\n"
        "• Manage stress through meditation or breathing exercises\n"
        "• Monitor BP at home and keep a log for your doctor\n\n"
        "**Warning signs requiring immediate care:**\n"
        "• Severe headache, vision changes, confusion\n"
        "• Chest pain or shortness of breath\n"
        "• Sudden weakness or numbness\n"
    ),
    "dizziness": (
        "**Dizziness / Vertigo Guidance**\n\n"
        "Dizziness is very common and usually harmless, but the cause matters.\n\n"
        "**Most likely causes:**\n"
        "• **Dehydration** — most common; not drinking enough water\n"
        "• **Low blood pressure** — especially when standing up quickly (orthostatic hypotension)\n"
        "• **Inner ear issue (Vertigo / BPPV)** — room feels like it's spinning\n"
        "• **Low blood sugar** — especially if you haven't eaten recently\n"
        "• **Anaemia (low iron)** — causing light-headedness and fatigue\n"
        "• **Anxiety or stress** — can cause light-headedness and shortness of breath\n\n"
        "**Immediate Steps:**\n"
        "• Sit or lie down immediately — avoid falls\n"
        "• Drink a full glass of water slowly\n"
        "• If you haven't eaten in a while, have a light snack (biscuit, fruit, juice)\n"
        "• Avoid sudden position changes — rise slowly from sitting/lying\n"
        "• Rest in a cool, well-ventilated area\n\n"
        "**For inner ear vertigo (room spinning):**\n"
        "• The Epley manoeuvre can help — ask your doctor to show you\n"
        "• Avoid head movements that trigger it\n"
        "• Antihistamines like Meclizine or Cinnarizine can help (pharmacist advice)\n\n"
        "**See a doctor immediately if dizziness comes with:**\n"
        "• Chest pain or shortness of breath\n"
        "• Sudden severe headache\n"
        "• Slurred speech, vision loss, or facial drooping (possible stroke — call 119)\n"
        "• Fainting or loss of consciousness\n"
        "• Dizziness lasting more than 20 minutes without improvement\n\n"
        "How long have you been feeling dizzy? Did it come on suddenly or gradually?"
    ),
    "nausea": (
        "**Nausea Guidance**\n\n"
        "**Common causes of nausea:**\n"
        "• Indigestion, overeating, or food that doesn't agree with you\n"
        "• Motion sickness, migraines, or inner ear issues\n"
        "• Viral gastroenteritis (stomach flu)\n"
        "• Stress, anxiety, or medications\n\n"
        "**Immediate relief:**\n"
        "• Sip cold water or ice chips slowly\n"
        "• Ginger tea or ginger ale — clinically shown to reduce nausea\n"
        "• Peppermint tea or peppermint scent can help\n"
        "• Eat bland foods if you feel able: plain crackers, toast, banana\n"
        "• Sit upright — lying flat can worsen nausea\n"
        "• Fresh air and cool environment often help\n\n"
        "**Medications that may help:**\n"
        "• Metoclopramide (Reglan/Maxolon) — reduces nausea (pharmacist)\n"
        "• Domperidone — safe anti-nausea option\n"
        "• ORS solution to prevent dehydration\n\n"
        "**See a doctor if:**\n"
        "• Nausea persists more than 48 hours\n"
        "• You cannot keep any fluids down\n"
        "• Vomiting blood\n"
        "• Severe abdominal pain with nausea\n"
        "• Signs of dehydration (no urination, extreme thirst, dizziness)\n"
    ),
    "fatigue": (
        "**Fatigue / Weakness Guidance**\n\n"
        "**Common causes of persistent tiredness:**\n"
        "• Poor sleep quality or not enough sleep (most common)\n"
        "• Anaemia (low iron or B12) — especially in women\n"
        "• Dehydration — even mild dehydration causes fatigue\n"
        "• Nutritional deficiency (Vitamin D, B12, folate)\n"
        "• Thyroid problems (hypothyroidism)\n"
        "• Diabetes — high blood sugar causes exhaustion\n"
        "• Stress, anxiety, or depression\n"
        "• Viral infections or post-viral fatigue\n\n"
        "**Immediate steps:**\n"
        "• Drink 2–3 glasses of water right now — dehydration is overlooked\n"
        "• Eat a balanced meal if you've skipped one\n"
        "• Aim for 7–9 hours of sleep per night consistently\n"
        "• Take a 10–20 minute nap if needed (not longer — causes grogginess)\n"
        "• Cut caffeine after 2pm and avoid screens an hour before bed\n\n"
        "**Recommended blood tests to identify the cause:**\n"
        "• Full Blood Count (FBC) — checks for anaemia\n"
        "• Thyroid function (TSH, T4)\n"
        "• Vitamin D, B12, Ferritin levels\n"
        "• Fasting blood glucose\n\n"
        "**See a doctor if:**\n"
        "• Fatigue is severe and interferes with daily life\n"
        "• You're sleeping 9+ hours but still exhausted\n"
        "• Weight loss without trying\n"
        "• Accompanied by breathlessness, chest pain, or swollen lymph nodes\n\n"
        "How long have you been feeling fatigued? Any other symptoms like pale skin, breathlessness, or weight changes?"
    ),
    "insomnia": (
        "**Sleep Difficulty / Insomnia Guidance**\n\n"
        "**Common reasons for poor sleep:**\n"
        "• Stress, anxiety, or overthinking at bedtime\n"
        "• Irregular sleep schedule (different bedtime every night)\n"
        "• Too much caffeine or screen time before bed\n"
        "• Poor sleep environment (noise, light, temperature)\n"
        "• Medical conditions: sleep apnoea, restless leg syndrome, pain\n\n"
        "**Evidence-based sleep hygiene tips:**\n"
        "• Go to bed and wake up at the same time every day (even weekends)\n"
        "• Keep your bedroom dark, cool (18–20°C), and quiet\n"
        "• No screens (phone, TV, laptop) for 1 hour before bed — blue light blocks melatonin\n"
        "• Avoid caffeine after 2pm (coffee, tea, energy drinks)\n"
        "• Try the 4-7-8 breathing: inhale 4s, hold 7s, exhale 8s — very effective\n"
        "• Write down tomorrow's worries before bed (clears the mind)\n"
        "• Light exercise during the day improves sleep quality significantly\n\n"
        "**Safe short-term options:**\n"
        "• Melatonin 0.5–3mg, 30 minutes before bed (available at pharmacies)\n"
        "• Chamomile tea or warm milk at bedtime\n"
        "• Avoid sleeping pills without a doctor's prescription\n\n"
        "**See a doctor if:**\n"
        "• Insomnia has lasted more than 3 weeks\n"
        "• You snore loudly or stop breathing during sleep (sleep apnoea)\n"
        "• Daytime impairment is severe (cannot function at work)\n"
        "• You have persistent anxiety or depression alongside poor sleep\n"
    ),
}

_SERIOUS_RESPONSE = (
    "**IMPORTANT MEDICAL NOTICE**\n\n"
    "You have mentioned a condition that requires **immediate professional medical attention**.\n\n"
    "I am MedBotPro, an AI healthcare assistant. I am **not** qualified to diagnose, treat, "
    "or provide advice for serious medical conditions like the one you mentioned.\n\n"
    "**Please take these steps immediately:**\n\n"
    "1. **Consult a qualified specialist doctor** — preferably an oncologist, cardiologist, "
    "or the relevant specialist based on your condition\n"
    "2. **Go to your nearest government or private hospital** for a proper assessment\n"
    "3. **Do not delay** — early diagnosis and treatment significantly improve outcomes\n"
    "4. **Bring any previous test reports** to your doctor appointment\n\n"
    "**Emergency Contacts (Sri Lanka):**\n"
    "• Ambulance: 1990\n"
    "• Suwaseriya: 1990\n"
    "• Nearest Govt Hospital Emergency Ward\n\n"
    "I understand this may be frightening. Please reach out to a healthcare professional — "
    "they can provide the proper support and treatment you need. Wishing you a speedy recovery."
)


def _check_serious_conditions(message: str) -> bool:
    msg_lower = message.lower()
    return any(cond in msg_lower for cond in _SERIOUS_CONDITIONS)


def _get_fallback_response(message: str) -> str:
    # ── Step 1: Spell-correct the message before ANY matching ──────────────
    corrected = _correct_medical_spelling(message)
    msg_lower = corrected.lower()
    was_corrected = corrected.lower().strip() != message.lower().strip()

    if _check_serious_conditions(msg_lower):
        return _SERIOUS_RESPONSE

    # ── Intent detection: info query should not hit symptom keyword matching ─
    if _is_info_query(corrected) or _is_info_query(message):
        return (
            "**MedBotPro — Processing Your Query**\n\n"
            "I understand you're asking about medical information. Our AI system is currently "
            "experiencing high load. Here are some quick notes while we reconnect:\n\n"
            "**For medication questions in general:**\n"
            "• Always check the package insert / leaflet for dosage instructions\n"
            "• Never exceed the recommended dose without a doctor's advice\n"
            "• If you experience side effects, stop the medication and consult a doctor\n"
            "• OTC pain medications: follow doses on the label; most adults can take "
            "Paracetamol (500mg–1g every 6 hrs, max 4g/day) or Ibuprofen (400mg every 6–8 hrs with food)\n\n"
            "**Please try sending your question again** — our AI assistant will provide "
            "detailed information about the specific medications or topics you asked about.\n\n"
            "*I am an AI healthcare assistant. Always consult a pharmacist or doctor before "
            "starting or changing medications.*"
        )

    # ── Prefix note for corrected messages ───────────────────────────────────
    correction_note = ""
    if was_corrected:
        correction_note = f"*(Your message was interpreted as: \"{corrected}\")*\n\n"

    synonym_map = {
        # Headache variants
        "head pain": "headache", "head hurts": "headache", "pounding head": "headache",
        "throbbing head": "headache", "migraine": "headache", "head ache": "headache",
        # Fever variants
        "high temperature": "fever", "running temperature": "fever", "feeling hot": "fever",
        "body heat": "fever",
        # Cough variants
        "dry cough": "cough", "wet cough": "cough", "coughing": "cough",
        # Stomach variants
        "stomach ache": "stomach", "tummy ache": "stomach", "belly pain": "stomach",
        "abdominal pain": "stomach", "stomach pain": "stomach", "nauseous": "nausea",
        "feel sick": "nausea", "feeling sick": "nausea",
        # Cold variants
        "runny nose": "cold", "stuffy nose": "cold", "blocked nose": "cold",
        "sneezing": "cold",
        # Back pain
        "back ache": "back pain", "lower back": "back pain", "backache": "back pain",
        # Dizziness variants
        "dizzy": "dizziness", "feel dizzy": "dizziness", "feeling dizzy": "dizziness",
        "light headed": "dizziness", "lightheaded": "dizziness", "lightheadedness": "dizziness",
        "spinning": "dizziness", "vertigo": "dizziness", "balance": "dizziness",
        "unsteady": "dizziness", "feel faint": "dizziness", "faint": "dizziness",
        # Fatigue
        "tired": "fatigue", "exhausted": "fatigue", "weakness": "fatigue",
        "weak": "fatigue", "no energy": "fatigue", "lethargic": "fatigue",
        "always sleepy": "fatigue",
        # Sleep
        "can't sleep": "insomnia", "cannot sleep": "insomnia", "trouble sleeping": "insomnia",
        "sleepless": "insomnia", "poor sleep": "insomnia",
    }

    for phrase, canonical in synonym_map.items():
        if phrase in msg_lower and canonical in _SYMPTOM_RESPONSES:
            return correction_note + _SYMPTOM_RESPONSES[canonical]

    symptom_priority = [
        "viral fever", "chest pain", "breathing", "dizziness", "back pain", "body pain",
        "sore throat", "diarrhea", "vomiting", "nausea", "fatigue", "insomnia",
        "fever", "headache", "cough", "cold", "stomach", "allergy", "diabetes",
        "hypertension", "rash", "eye",
    ]

    for symptom in symptom_priority:
        if symptom in msg_lower and symptom in _SYMPTOM_RESPONSES:
            return correction_note + _SYMPTOM_RESPONSES[symptom]

    return (
        correction_note +
        "**MedBotPro — Health Guidance**\n\n"
        "I want to help you with your health concern. Based on general medical knowledge:\n\n"
        "**General advice:**\n"
        "• Stay hydrated — drink 8–10 glasses of water daily\n"
        "• Rest as needed — your body heals best with adequate sleep\n"
        "• Monitor your symptoms — note when they started and any changes\n\n"
        "**Please share more details:**\n"
        "• What symptoms are you experiencing?\n"
        "• How long have they lasted?\n"
        "• Do you have any other symptoms?\n\n"
        "*I am an AI healthcare assistant. For persistent or severe symptoms, please consult a doctor.*"
    )


# ── Intent Detection ────────────────────────────────────────────────────────
_INFO_INTENT_PHRASES = [
    "information about", "info about", "tell me about", "what is", "what are",
    "explain", "describe", "how does", "how do", "compare", "difference between",
    "side effects", "side effect", "dosage", "dose", "mg", "tablet", "tablets",
    "medicine", "medication", "drug", "drugs", "pill", "pills", "capsule",
    "i need information", "i want to know", "can you explain", "what does",
    "otc", "over the counter", "prescription", "brand name", "generic",
    "ibuprofen", "paracetamol", "acetaminophen", "aspirin", "naproxen",
    "tylenol", "advil", "motrin", "aleve", "excedrin", "amoxicillin",
    "antibiotic", "antacid", "antihistamine", "nsaid", "analgesic",
    "how to use", "when to take", "can i take", "is it safe", "ingredients",
]


def _is_info_query(message: str) -> bool:
    """Returns True when the user is asking for INFORMATION rather than describing a symptom."""
    msg_lower = message.lower()
    return any(phrase in msg_lower for phrase in _INFO_INTENT_PHRASES)


# ── Medical System Prompt (used for Symptom Chat ONLY) ────────────────────────
MEDICAL_SYSTEM_PROMPT = """You are MedBotPro, a professional, empathetic AI healthcare assistant.

CRITICAL RULE: When a patient describes ANY symptom (even briefly like "I feel dizzy" or "I have a headache"), you MUST immediately provide:
1. The most likely causes of that symptom
2. Specific home care steps and safe OTC medications
3. Clear warning signs that need a doctor

DO NOT ask the patient to "describe their symptoms" if they have already stated a symptom. Respond directly with useful medical guidance.

CORE RULES:
1. Be compassionate, calm, and clinically accurate.
2. For ANY stated symptom — provide immediate, detailed, actionable advice without asking them to repeat themselves.
3. For SERIOUS conditions (heart attack, stroke, severe chest pain, difficulty breathing) — urgently advise emergency services.
4. NEVER make definitive diagnoses. Always state you are an AI.
5. Format with markdown: bold headings, bullet points. Keep tone warm and supportive.
6. End with: when to see a doctor + AI disclaimer.

RESPONSE STRUCTURE (always follow this):
- **What this could be** — list 2-3 likely causes
- **Home Care** — specific steps and safe medications with doses
- **See a doctor if** — clear red flags
- Brief AI disclaimer"""


class GeminiService:

    # ── Model list — updated for current API availability ───────────────────
    _MODELS = [
        "models/gemini-2.5-flash",
        "models/gemini-2.0-flash",
        "models/gemini-2.0-flash-lite",
    ]

    @staticmethod
    def get_fallback(user_message: str) -> str:
        """Public access to fallback response."""
        return _get_fallback_response(user_message)

    # ── OpenAI ChatAnywhere Proxy (real AI fallback) ──────────────────────
    @staticmethod
    def call_openai_chat(user_message: str, system_prompt: str = "") -> str:
        """
        Uses ChatAnywhere OpenAI-compatible proxy as a real AI fallback.
        Called automatically when Gemini quota is exceeded.
        """
        api_key = os.getenv("OPENAI_API_KEY", "")
        if not api_key:
            return ""

        try:
            from openai import OpenAI
            client = OpenAI(
                api_key=api_key,
                base_url="https://api.chatanywhere.tech/v1",
                timeout=25.0,
                max_retries=1,
            )

            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            else:
                messages.append({"role": "system", "content": MEDICAL_SYSTEM_PROMPT})
            messages.append({"role": "user", "content": user_message})

            # Try GPT-4o first, fall back to gpt-3.5-turbo
            for model in ["gpt-4o", "gpt-3.5-turbo"]:
                try:
                    resp = client.chat.completions.create(
                        model=model,
                        messages=messages,
                        max_tokens=1200,
                        temperature=0.3,
                    )
                    content = resp.choices[0].message.content
                    if content and len(content.strip()) > 20:
                        print(f"[OpenAI Proxy] Success with {model}")
                        return content.strip()
                except Exception as e:
                    print(f"[OpenAI Proxy] {model} failed: {str(e)[:100]}")
                    continue

        except Exception as e:
            print(f"[OpenAI Proxy] Setup failed: {str(e)[:100]}")

        return ""

    @staticmethod
    def call_gemini_api(user_message: str, patient_id: str = "123") -> str:
        """
        PRIMARY: Calls Gemini with medical system prompt.
        FALLBACK 1: OpenAI ChatAnywhere proxy.
        FALLBACK 2: Smart keyword-based local responses.
        """
        api_key = os.getenv("GEMINI_API_KEY")

        # ── Attempt 1: Gemini API ──────────────────────────────────────
        if api_key:
            genai.configure(api_key=api_key)
            full_prompt = f"{MEDICAL_SYSTEM_PROMPT}\n\nPatient message: {user_message}"

            for model_name in GeminiService._MODELS:
                try:
                    model = genai.GenerativeModel(model_name=model_name)
                    response = model.generate_content(full_prompt)
                    if response and response.text:
                        result = str(response.text).strip()
                        if _check_serious_conditions(user_message) and "doctor" not in result.lower():
                            return _SERIOUS_RESPONSE
                        print(f"[Gemini Chat] Success with {model_name}")
                        return result
                except Exception as e:
                    err = str(e)
                    print(f"[Gemini Chat] {model_name} failed: {err[:120]}")
                    # Always continue to next model regardless of error type
                    continue

        # ── Attempt 2: OpenAI ChatAnywhere proxy ─────────────────────
        print("[Chat] Gemini unavailable, trying OpenAI proxy...")
        openai_result = GeminiService.call_openai_chat(user_message)
        if openai_result:
            if _check_serious_conditions(user_message) and "doctor" not in openai_result.lower():
                return _SERIOUS_RESPONSE
            return openai_result

        # ── Attempt 3: Smart local keyword fallback ───────────────────
        print("[Chat] All AI APIs unavailable, using local fallback.")
        return _get_fallback_response(user_message)

    @staticmethod
    def call_raw(prompt: str) -> str:
        """
        Calls Gemini WITHOUT any system prompt prepended.
        Use for: Lab report analysis, prescription structuring, structured-output tasks.
        Falls back to OpenAI proxy if Gemini is unavailable.
        """
        api_key = os.getenv("GEMINI_API_KEY")

        # ── Attempt 1: Gemini ────────────────────────────────────────────
        if api_key:
            genai.configure(api_key=api_key)
            for model_name in GeminiService._MODELS:
                try:
                    model = genai.GenerativeModel(model_name=model_name)
                    response = model.generate_content(prompt)
                    if response and response.text:
                        return str(response.text).strip()
                except Exception as e:
                    err = str(e)
                    print(f"[Gemini Raw] {model_name} failed: {err[:120]}")
                    continue  # Always try next model

        # ── Attempt 2: OpenAI proxy ──────────────────────────────────────
        print("[Raw] Gemini unavailable, trying OpenAI proxy for structured task...")
        return GeminiService.call_openai_chat(
            prompt,
            system_prompt="You are a medical AI assistant. Follow the instructions in the user's message exactly and return structured output as requested."
        )


    @staticmethod
    def call_gemini_with_image(user_message: str, image_base64: str, patient_id: str = "123") -> str:
        """
        Analyze an image uploaded in chat along with a text message.
        """
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            return "Image analysis requires an active API connection. Please describe your concern in text."

        try:
            import base64
            import PIL.Image
            import io

            genai.configure(api_key=api_key)
            model = genai.GenerativeModel(model_name="models/gemini-2.5-flash")

            if "," in image_base64:
                image_base64 = image_base64.split(",")[1]
            image_bytes = base64.b64decode(image_base64)
            image = PIL.Image.open(io.BytesIO(image_bytes))

            prompt = (
                f"{MEDICAL_SYSTEM_PROMPT}\n\n"
                "The patient has uploaded an image. Please analyze it medically.\n"
                f"Patient message: {user_message or 'Please analyze this image.'}"
            )

            response = model.generate_content([prompt, image])
            if response and response.text:
                return str(response.text).strip()

        except Exception as e:
            print(f"[Gemini Vision Chat] Error: {e}")

        return (
            "I received your image but had trouble analyzing it. "
            "Could you describe what you see in the image? I'm happy to help based on your description."
        )
