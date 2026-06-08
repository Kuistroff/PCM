#!/usr/bin/env python3
"""
Process Communication Model (PCM) – Questionnaire & Analyse
Source des 6 questions : "Process Com Coaching" (Dunod)
Serveur Flask léger. Lance avec : python processcom_server.py
Puis ouvre http://localhost:5000 dans ton navigateur.
Ou en mode terminal : python processcom_server.py --cli
"""

from flask import Flask, request, jsonify, send_from_directory
from collections import defaultdict
import json, os, datetime

app = Flask(__name__, static_folder=".")

# ─────────────────────────────────────────────
#  PROFILS
# ─────────────────────────────────────────────

PROFILS = {
    "PE": {"nom": "Penseur",       "couleur": "#3b5e8c", "emoji": "🔵"},
    "EM": {"nom": "Empathique",    "couleur": "#7a9e5f", "emoji": "🟢"},
    "TR": {"nom": "Travaillomane", "couleur": "#c47d2b", "emoji": "🟠"},
    "RE": {"nom": "Rebelle",       "couleur": "#b5451b", "emoji": "🔴"},
    "PR": {"nom": "Promoteur",     "couleur": "#6b3d6b", "emoji": "🟣"},
    "RV": {"nom": "Rêveur",        "couleur": "#4a7a8a", "emoji": "🩵"},
}

# ─────────────────────────────────────────────
#  6 QUESTIONS OFFICIELLES (source : livre PCM)
# ─────────────────────────────────────────────

QUESTIONS = [
    {
        "id": 1,
        "theme": "Points forts perçus par l'entourage",
        "interpretation": "Révèle la BASE de personnalité",
        "question": "Quels sont les trois principaux points forts que votre entourage professionnel et personnel vous attribue le plus souvent ?",
        "hint": "Pensez à ce que vos collègues, amis et proches disent spontanément de vous.",
        "choix": [
            {"texte": "Logique, précis(e), organisé(e) — rigoureux/se et fiable",                        "profil": "PE", "poids": 2},
            {"texte": "Chaleureux/se, à l'écoute, bienveillant(e) — sensible et empathique",             "profil": "EM", "poids": 2},
            {"texte": "Travailleur/se, fiable, sérieux/se — on compte sur moi pour tenir les engagements","profil": "TR", "poids": 2},
            {"texte": "Créatif/ve, spontané(e), drôle — je mets de la vie et de l'énergie dans le groupe","profil": "RE", "poids": 2},
            {"texte": "Décisif/ve, ambitieux/se, efficace — je fais avancer les choses",                 "profil": "PR", "poids": 2},
            {"texte": "Imaginatif/ve, calme, réfléchi(e) — profondeur et vision intérieure",             "profil": "RV", "poids": 2},
        ]
    },
    {
        "id": 2,
        "theme": "Difficultés de communication",
        "interpretation": "Révèle les 5e / 6e étages (besoins peu nourris)",
        "question": "Avec quel(s) type(s) de personnes avez-vous le plus de difficulté à communiquer ?",
        "hint": "Ces difficultés révèlent vos étages hauts — ceux dont les besoins sont peu nourris.",
        "choix": [
            {"texte": "Les gens froids, trop dans leur tête, qui ne s'engagent pas émotionnellement",      "profil": "PE", "poids": 2},
            {"texte": "Les gens trop émotifs, qui se vexent pour rien ou cherchent l'approbation",         "profil": "EM", "poids": 2},
            {"texte": "Les perfectionnistes qui n'en finissent jamais et croulent sous le travail",        "profil": "TR", "poids": 2},
            {"texte": "Les rebelles, les baratiners, les agitateurs qui ne tiennent pas leurs engagements","profil": "RE", "poids": 2},
            {"texte": "Les manipulateurs, les opportunistes sans scrupules qui jouent sur les gens",       "profil": "PR", "poids": 2},
            {"texte": "Les personnes passives, absentes, qui n'expriment pas leurs besoins",              "profil": "RV", "poids": 2},
        ]
    },
    {
        "id": 3,
        "theme": "Environnement idéal de motivation",
        "interpretation": "Révèle la PHASE actuelle",
        "question": "Dans quel type d'environnement vous sentez-vous le plus à l'aise et le plus motivé(e) ?",
        "hint": "Cet environnement reflète votre PHASE actuelle — le type dont les besoins sont prioritaires aujourd'hui.",
        "choix": [
            {"texte": "Un cadre structuré, calme, avec des règles claires et de l'espace pour réfléchir seul(e)","profil": "PE", "poids": 2},
            {"texte": "Un environnement chaleureux, harmonieux, avec des relations humaines authentiques",  "profil": "EM", "poids": 2},
            {"texte": "Un environnement organisé et productif, centré sur les résultats et les objectifs", "profil": "TR", "poids": 2},
            {"texte": "Un contexte varié, stimulant et créatif, avec liberté et bonne humeur",             "profil": "RE", "poids": 2},
            {"texte": "Un milieu compétitif, à fort enjeu, où je peux agir librement et relever des défis","profil": "PR", "poids": 2},
            {"texte": "Un espace calme et peu stimulant, offrant solitude et liberté intérieure",          "profil": "RV", "poids": 2},
        ]
    },
    {
        "id": 4,
        "theme": "Réaction sous pression (1er degré)",
        "interpretation": "Révèle la mécommunication de la phase actuelle",
        "question": "Qu'est-ce qui crée de la pression chez vous, et comment se manifeste-t-elle concrètement ?",
        "hint": "Ces réactions sous pression légère indiquent votre processus de mécommunication lié à la phase actuelle.",
        "choix": [
            {"texte": "Je commence à tout vérifier et contrôler dans les moindres détails, je sur-procédure","profil": "PE", "poids": 2},
            {"texte": "Je m'oublie, cherche l'approbation de tout le monde ou je me mets à pleurer",       "profil": "EM", "poids": 2},
            {"texte": "Je ne peux pas travailler avec des gens déloyaux qui ne tiennent pas leurs engagements","profil": "TR", "poids": 2},
            {"texte": "Je supporte mal la routine ou les contraintes — je me sens étouffé(e) et démotivé(e)","profil": "RE", "poids": 2},
            {"texte": "Je ne supporte pas qu'on me mente ou ne tienne pas ses engagements — je perds confiance","profil": "PR", "poids": 2},
            {"texte": "Je me replie sur moi-même, attends en silence sans rien exprimer ni demander",      "profil": "RV", "poids": 2},
        ]
    },
    {
        "id": 5,
        "theme": "Réaction sous stress intense (2e degré)",
        "interpretation": "Révèle le mécanisme d'échec du 2e degré / la base",
        "question": "Quand la pression et le stress sont très intenses, avez-vous une autre réaction, plus profonde ?",
        "hint": "Ces réactions de stress profond pointent vers le mécanisme d'échec du 2e degré, souvent lié à la base.",
        "choix": [
            {"texte": "Je craque face à la hiérarchie, je m'effondre moralement, je me sens nul(le) et honteux/se","profil": "EM", "poids": 2},
            {"texte": "Je deviens tellement perfectionniste que je me bloque et ne produis plus rien d'acceptable","profil": "PE", "poids": 2},
            {"texte": "Je n'en fais jamais assez, me culpabilise en permanence et travaille jusqu'à l'épuisement","profil": "TR", "poids": 2},
            {"texte": "Je blame tout le monde, me plains sans agir, résiste passivement à tout changement","profil": "RE", "poids": 2},
            {"texte": "Je prends des risques excessifs, ignore les autres et leur ressenti, je manipule",  "profil": "PR", "poids": 2},
            {"texte": "Je disparais complètement, suis absent(e) mentalement et ne réagis plus à rien",   "profil": "RV", "poids": 2},
        ]
    },
    {
        "id": 6,
        "theme": "Qualité idéale à développer",
        "interpretation": "Révèle l'étage au-dessus de la phase actuelle",
        "question": "Dans votre idéal, quelle est la nouvelle qualité que vous souhaiteriez développer prochainement dans votre vie ?",
        "hint": "Cette aspiration pointe vers l'étage juste au-dessus de votre phase — le prochain besoin à nourrir.",
        "choix": [
            {"texte": "Davantage de rigueur, de méthode et d'organisation dans ma pensée et mes actions",  "profil": "PE", "poids": 2},
            {"texte": "Plus d'ouverture aux autres, d'empathie et de chaleur humaine dans mes relations",  "profil": "EM", "poids": 2},
            {"texte": "Plus de sérieux dans mon travail, d'engagement et de constance dans mes projets",   "profil": "TR", "poids": 2},
            {"texte": "Plus de spontanéité, de légèreté, de créativité et de capacité à m'amuser",        "profil": "RE", "poids": 2},
            {"texte": "Plus d'audace, d'ambition et de capacité à aller de l'avant et prendre des risques","profil": "PR", "poids": 2},
            {"texte": "Plus de recul, de calme intérieur, d'espace de réflexion et de vision à long terme","profil": "RV", "poids": 2},
        ]
    },
]

# ─────────────────────────────────────────────
#  DESCRIPTIONS + LOGIQUE D'INTERPRÉTATION
# ─────────────────────────────────────────────

DESCRIPTIONS = {
    "PE": {
        "titre": "Penseur",
        "force": "Logique, précis, organisé, rigoureux, fiable",
        "besoin": "Reconnaissance de sa pensée et de sa compétence intellectuelle",
        "stress": "Sur-contrôle, procédurisation excessive, isolement relationnel",
        "canal":  "Requestif — pose des questions factuelles, demande des données précises",
        "conseil": "Donnez-lui des faits, du temps pour réfléchir et des règles claires. Évitez toute ambiguïté.",
    },
    "EM": {
        "titre": "Empathique",
        "force": "Chaleureux, à l'écoute, empathique, créatif, intuitif",
        "besoin": "Reconnaissance de sa personne, être aimé(e) et apprécié(e)",
        "stress": "S'oublie, dépendance à l'approbation, erreurs 'stupides', effondrement moral",
        "canal":  "Nourricier — s'occupe des autres, cherche l'harmonie relationnelle",
        "conseil": "Créez un lien personnel avant de parler business. Soyez chaleureux et sincère.",
    },
    "TR": {
        "titre": "Travaillomane",
        "force": "Responsable, fiable, organisé, travailleur, consciencieux",
        "besoin": "Reconnaissance de son travail et de sa contribution concrète",
        "stress": "Sur-travail, perfectionnisme paralysant, culpabilité, ne délègue pas",
        "canal":  "Requestif / Directif — orienté tâche, efficacité et résultats mesurables",
        "conseil": "Soyez factuel, concret et allez droit au but. Respectez ses engagements et son temps.",
    },
    "RE": {
        "titre": "Rebelle",
        "force": "Créatif, spontané, drôle, enthousiaste, adaptable",
        "besoin": "Contact ludique, excitation, stimulation et liberté créative",
        "stress": "Blaming, résistance passive, critique systématique, ne passe plus à l'action",
        "canal":  "Emotif — réactions spontanées, humour, jeu, interaction vive",
        "conseil": "Soyez ludique et énergique. Impliquez-le par la créativité et l'enthousiasme.",
    },
    "PR": {
        "titre": "Promoteur",
        "force": "Charismatique, adaptable, décisif, ambitieux, performant",
        "besoin": "Défi, risque, pouvoir d'action et résultats immédiats",
        "stress": "Manipulation, prise de risque excessive, mépris ou ignorance des autres",
        "canal":  "Directif — direct, affirmatif, court, orienté résultat et défi",
        "conseil": "Soyez bref et percutant. Mettez en avant les enjeux et le défi. Pas de détails inutiles.",
    },
    "RV": {
        "titre": "Rêveur",
        "force": "Imaginatif, calme, indépendant, perspicace, profond",
        "besoin": "Solitude, espace, calme intérieur et temps de réflexion",
        "stress": "Passivité, retrait, absence mentale, procrastination",
        "canal":  "Requestif indirect — réfléchi, doit être sollicité explicitement pour agir",
        "conseil": "Donnez des consignes directes et claires. Laissez-lui du temps. Invitez-le explicitement.",
    },
}

INTERPRETATION = {
    "q1": {"label": "Base probable",                   "detail": "Les points forts attribués par l'entourage révèlent la BASE — le type le plus ancré, le plus visible."},
    "q2": {"label": "5e / 6e étage probable",          "detail": "Les difficultés de communication révèlent les étages hauts de l'immeuble, là où résident les besoins peu nourris."},
    "q3": {"label": "Phase actuelle",                  "detail": "L'environnement motivant reflète la PHASE — le type dont les besoins psychologiques sont prioritaires aujourd'hui."},
    "q4": {"label": "Mécommunication 1er degré",       "detail": "La réaction sous pression légère indique le processus de mécommunication de la phase actuelle."},
    "q5": {"label": "Mécommunication 2e degré / Base", "detail": "La réaction sous stress intense renvoie au mécanisme d'échec du 2e degré, ancré dans la base."},
    "q6": {"label": "Étage au-dessus de la phase",     "detail": "La qualité idéale à développer pointe vers l'étage immédiatement au-dessus de la phase."},
}

# ─────────────────────────────────────────────
#  LOGIQUE D'ANALYSE
# ─────────────────────────────────────────────

def analyser_reponses(reponses: dict) -> dict:
    scores = defaultdict(int)
    total_points = 0

    for q_id, profil_ids in reponses.items():
        q_num = int(q_id.replace("q", ""))
        question = next((q for q in QUESTIONS if q["id"] == q_num), None)
        if not question:
            continue
        for choix in question["choix"]:
            if choix["profil"] in profil_ids:
                scores[choix["profil"]] += choix["poids"]
                total_points += choix["poids"]

    for p in PROFILS:
        if p not in scores:
            scores[p] = 0

    classement = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    pourcentages = {}
    for p, s in scores.items():
        pourcentages[p] = round((s / total_points * 100), 1) if total_points else 0

    profil_dominant   = classement[0][0] if classement else "PE"
    profil_secondaire = classement[1][0] if len(classement) > 1 else None

    # Lecture par question
    lecture = {}
    for q in QUESTIONS:
        qkey = f"q{q['id']}"
        sel  = reponses.get(qkey, [])
        interp = INTERPRETATION.get(qkey, {})
        lecture[qkey] = {
            "theme":         q["theme"],
            "interpretation":interp.get("label", ""),
            "detail":        interp.get("detail", ""),
            "profils_choisis":[{"code": p, "nom": PROFILS[p]["nom"]} for p in sel],
        }

    return {
        "scores":            dict(scores),
        "pourcentages":      pourcentages,
        "classement":        classement,
        "profil_dominant":   profil_dominant,
        "profil_secondaire": profil_secondaire,
        "total_points":      total_points,
        "lecture_par_question": lecture,
        "descriptions": {
            "dominant":   DESCRIPTIONS[profil_dominant],
            "secondaire": DESCRIPTIONS[profil_secondaire] if profil_secondaire else None,
        },
        "timestamp": datetime.datetime.now().isoformat(),
    }

# ─────────────────────────────────────────────
#  ROUTES FLASK
# ─────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory(".", "processcom_quiz.html")

@app.route("/api/questions")
def get_questions():
    return jsonify({"questions": QUESTIONS, "profils": PROFILS, "interpretation": INTERPRETATION})

@app.route("/api/analyser", methods=["POST"])
def analyser():
    data = request.get_json()
    if not data or "reponses" not in data:
        return jsonify({"erreur": "Données manquantes"}), 400
    try:
        resultat = analyser_reponses(data["reponses"])
        return jsonify(resultat)
    except Exception as e:
        return jsonify({"erreur": str(e)}), 500

@app.route("/api/export", methods=["POST"])
def export_json():
    data    = request.get_json()
    nom     = data.get("nom", "anonyme").replace(" ", "_")
    resultat = analyser_reponses(data["reponses"])
    resultat["nom"] = data.get("nom", "Anonyme")
    filename = f"pcm_{nom}_{datetime.date.today()}.json"
    filepath = os.path.join("/tmp", filename)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(resultat, f, ensure_ascii=False, indent=2)
    return jsonify({"message": f"Export sauvegardé : {filepath}", "data": resultat})

# ─────────────────────────────────────────────
#  MODE CLI
# ─────────────────────────────────────────────

def mode_terminal():
    print("\n" + "="*65)
    print("  PROCESS COM — Identification de profil (questions officielles)")
    print("="*65)
    nom = input("\nVotre prénom (optionnel) : ").strip() or "Anonyme"
    reponses = {}

    for q in QUESTIONS:
        print(f"\n── Q{q['id']}/6 · {q['theme']} ──")
        print(f"  → {q['interpretation']}")
        print(f"\n  {q['question']}\n")
        for i, c in enumerate(q["choix"], 1):
            print(f"  {i}. {c['texte']}")
        while True:
            rep = input("\n  Votre choix (numéro, ou plusieurs séparés par virgule) : ").strip()
            try:
                indices = [int(x.strip()) for x in rep.split(",")]
                if all(1 <= idx <= len(q["choix"]) for idx in indices):
                    reponses[f"q{q['id']}"] = [q["choix"][i-1]["profil"] for i in indices]
                    break
            except ValueError:
                pass
            print("  ❌ Saisie invalide, réessayez.")

    print("\n" + "="*65)
    print("  RÉSULTATS")
    print("="*65)
    r = analyser_reponses(reponses)
    print(f"\n  👤 {nom}")
    print(f"\n  🏆 Profil dominant   : {PROFILS[r['profil_dominant']]['emoji']} {DESCRIPTIONS[r['profil_dominant']]['titre']}")
    if r["profil_secondaire"]:
        print(f"  🥈 Profil secondaire : {PROFILS[r['profil_secondaire']]['emoji']} {DESCRIPTIONS[r['profil_secondaire']]['titre']}")

    print("\n  Scores détaillés :")
    for p, s in r["classement"]:
        bar = "█" * s + "░" * (12 - s)
        print(f"    {PROFILS[p]['emoji']} {PROFILS[p]['nom']:15s} {bar}  {r['pourcentages'][p]:5.1f}%")

    print("\n  Lecture par question :")
    for qkey, lec in r["lecture_par_question"].items():
        profils_str = ", ".join([x["nom"] for x in lec["profils_choisis"]]) or "—"
        print(f"    {qkey.upper()} · {lec['theme']}")
        print(f"         → {lec['interpretation']} : {profils_str}")

    dom = r["descriptions"]["dominant"]
    print(f"\n  📋 {dom['titre']} :")
    print(f"     Forces      : {dom['force']}")
    print(f"     Besoin      : {dom['besoin']}")
    print(f"     Sous stress : {dom['stress']}")
    print(f"     Conseil     : {dom['conseil']}")
    print("\n" + "="*65 + "\n")


if __name__ == "__main__":
    import sys
    if "--cli" in sys.argv:
        mode_terminal()
    else:
        print("🚀 Serveur Process Com démarré sur http://localhost:5000")
        print("   (utilisez --cli pour le mode terminal)\n")
        app.run(debug=True, port=5000)
