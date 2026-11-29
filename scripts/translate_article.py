#!/usr/bin/env python
"""
Description : Translate post

cd ~/www/tbdev_site/
source env/bin/activate
python scripts/translate_article.py

Create API Key
https://platform.openai.com/login
"""

# Ellipsis …
# Bullet •

import mysql.connector
from openai import OpenAI

import os
from dotenv import load_dotenv

languages = {
    "fr": "français",
    "en": "anglais",
    "es": "espagnol",
}
columns = [
    "art_slug",
    "hero_title",
    "hero_subtitle",
    "art_title",
    "art_description",
    "art_text",
]

families = {
    "HOME_PAGE": {"fr": "Page d'accueil", "en": "Home page", "es": "Página de inicio"},
    "BLOG": {"fr": "Blog", "en": "Blog", "es": "Blog"},
    "TESTIMONY": {"fr": "Témoignage", "en": "Testimony", "es": "Testimonio"},
    "FEMINIZATION_2H": {
        "fr": "Féminisation 2 heures",
        "en": "Feminization 2 hours",
        "es": "Feminización 2 horas",
    },
    "FEMINIZATION_MAKEUP_3H": {
        "fr": "Féminisation et cours de maquillage 3 heures",
        "en": "Feminization and makeup lessons 3 hours",
        "es": "Feminización y cursos de maquillaje 3 horas",
    },
    "GROUP": {
        "fr": "Cours collectif de maquillage",
        "en": "Group makeup lesson",
        "es": "Clase grupal de maquillaje",
    },
    "EVENT_EVENING_OUTINGS": {
        "fr": "Sorties le soir",
        "en": "Evening outings",
        "es": "Salidas nocturnas",
    },
    "EVENT_WEEKEND_OUTINGS": {
        "fr": "Sorties le week-end",
        "en": "Weekend outings",
        "es": "Salidas de fin de semana",
    },
    "SELF_CONFIDENCE": {
        "fr": "Confiance en soi",
        "en": "Self-confidence",
        "es": "Confianza en sí mismo",
    },
    "BEAUTY_TIPS": {
        "fr": "Conseils beauté",
        "en": "Beauty tips",
        "es": "Consejos de belleza",
    },
    "CLOTHING_STORAGE": {
        "fr": "Gardiennage de vêtements",
        "en": "Clothing storage",
        "es": "Almacenamiento de ropa",
    },
    "SHOOTING": {"fr": "Séance photo", "en": "Shooting", "es": "Sesión de fotos"},
    "CLOTHING": {
        "fr": "Habillement",
        "en": "Clothing",
        "es": "Vestimenta",
    },
    "SOCIAL_LIFE_ADVICE": {
        "fr": "Conseils vie en société",
        "en": "Social life advice",
        "es": "Consejos para la vida social",
    },
    "CULTURE": {
        "fr": "Culture travestis",
        "en": "Culture about transvestites",
        "es": "Cultura sobre los travestis",
    },
    "TRANSGENDER_EVENT": {
        "fr": "Événement Transgenre",
        "en": "Transgender Event",
        "es": "Evento transgénero",
    },
    "RELOOKING": {"fr": "Relooking", "en": "Relooking", "es": "Cambio de imagen"},
}


def main():
    load_dotenv()  # load variables from .env

    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    connexion = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
    )
    cursor = connexion.cursor(dictionary=True)

    # Last post with is_ok=0
    sql_select = """
        SELECT * 
        FROM beautifuldata_transbeaute.article
        LEFT OUTER JOIN article_lg
          ON article.id = article_lg.id
        WHERE is_ok=0
        ORDER BY article.art_date DESC
        LIMIT 3
    """
    cursor.execute(sql_select)
    rows = cursor.fetchall()

    data = {
        "art_id": None,
        "art_family": None,
        "art_slug": {"fr": None, "en": None, "es": None},
        "hero_title": {"fr": None, "en": None, "es": None},
        "hero_subtitle": {"fr": None, "en": None, "es": None},
        "art_title": {"fr": None, "en": None, "es": None},
        "art_description": {"fr": None, "en": None, "es": None},
        "art_text": {"fr": None, "en": None, "es": None},
    }

    for row in rows:
        lg = row["language_code"]

        data["art_id"] = row["id"]
        data["art_family"] = row["art_family"]
        data["art_slug"][lg] = row["art_slug"]
        data["hero_title"][lg] = row["hero_title"]
        data["hero_subtitle"][lg] = row["hero_subtitle"]
        data["art_title"][lg] = row["art_title"]
        data["art_description"][lg] = row["art_description"]
        data["art_text"][lg] = row["art_text"]

    # ------------
    # Article Id
    # ------------
    print(f"Article id: {data['art_id']}")

    # ----------------
    # Translations
    # ----------------
    for column in columns:
        print(f"\n{column} FR: {data[column]['fr']}")

        if data[column]["fr"] == None:
            continue

        for lg in ["en", "es"]:
            if data[column][lg] != None:
                print(f"{column} {lg.upper()}: already translated")
                continue

            prompt = prompt_translation(column, data[column]["fr"], lg)

            response = client.chat.completions.create(
                model="gpt-4.1-mini", messages=[{"role": "user", "content": prompt}]
            )
            translated_slug = response.choices[0].message.content
            print(f"{column} {lg.upper()}: {translated_slug}")

            # Update
            sql_update = f"""
               UPDATE beautifuldata_transbeaute.article_lg
               SET {column}=%s
               WHERE id=%s AND language_code=%s
            """
            cursor.execute(sql_update, (translated_slug, data["art_id"], lg))

    # ----------------
    # Nav
    # ----------------
    print()
    art_family = data["art_family"]
    if art_family is None:
        print("ERROR: missing Nav !!")
    else:
        for lg in ["fr", "en", "es"]:
            # Update
            sql_update = """
               UPDATE beautifuldata_transbeaute.article_lg
               SET nav=%s
               WHERE id=%s AND language_code=%s
            """
            cursor.execute(sql_update, (families[art_family][lg], data["art_id"], lg))
            print(f"Nav {lg}: {families[art_family][lg]}")

    # ----------------
    # is_ok
    # ----------------
    print()
    sql_update = """
        UPDATE beautifuldata_transbeaute.article
        SET is_ok=1
        WHERE id=%s
    """
    cursor.execute(sql_update, (data["art_id"],))
    print("is_ok = 1")

    # Valider la transaction à la fin
    connexion.commit()

    cursor.close()
    connexion.close()

    print(f"\nArticle #{data['art_id']}: translation OK")
    print()


def prompt_translation(column, s, lg):
    if column == "art_slug":
        return slug_prompt_translation(s, lg)
    elif column == "hero_title":
        return title_prompt_translation(s, lg)
    elif column == "hero_subtitle":
        return title_prompt_translation(s, lg)
    elif column == "art_title":
        return title_prompt_translation(s, lg)
    elif column == "art_description":
        return description_prompt_translation(s, lg)
    elif column == "art_text":
        return text_prompt_translation(s, lg)
    else:
        print(f"ERROR: Unknown column '{column}' for prompt generation")
        quit()


def slug_prompt_translation(s, lg):
    prompt = f"""
       Traduis le slug suivant en {languages[lg]} en conservant les tirets '-' et en respectant le contexte du maquillage pour les personnes travesties et transgenres.
       Le slug doit rester fidèle, clair et concis.

       Consignes strictes :
       1. Le slug doit être en minuscules, sans espaces, sans caractères spéciaux, sans accents (remplace é par e, è par e, ó par o, etc.), et séparé par des tirets.
       1. Conserver les noms propres :
            'Jennifer', 'Perseverante' et 'Transbeaute' doivent rester en français, sans traduction.

       Voici le slug à traduire : '{s}'"""
    return prompt.strip()


def title_prompt_translation(s, lg):
    prompt = f"""
       Traduis le titre suivant en {languages[lg]}, en conservant le sens, le ton et l'intention du texte original.
       Le contexte est celui d'une page internet dédiée au maquillage pour les personnes travesties et transgenres.
       Le texte doit être fidèle, clair et concis.
 
       Consignes strictes :
       1. Conserver les noms propres :
            'Dîner de Charly', 'Jennifer Persévérante' et 'Transbeauté', uniquement s'ils sont présents, doivent rester en français, sans traduction.
       2. Utiliser la casse de phrase (sentence case) pour les titres : seule la première lettre du titre et les noms propres doivent être en majuscule. Éviter les titres en ‘Title Case’.
       
       Voici le titre à traduire : '{s}'"""
    return prompt.strip()


def description_prompt_translation(s, lg):
    prompt = f"""
       Traduis la description suivante en {languages[lg]}, en conservant le sens, le ton et l'intention du texte original.
       Le contexte est celui d'une page HTML dédiée au maquillage pour les personnes travestis et transgenres.
       La traduction doit être naturelle, inclusive et optimisée pour le référencement naturel (SEO).
       Intègre des mots-clés pertinents de manière organique, tout en restant fidèle au message initial.
       Consignes strictes :
       1. Conserver les noms propres :
            'Jennifer Persévérante' et 'Transbeauté' doivent rester en français, sans traduction.
       
       Voici la description à traduire : "{s}"."""
    return prompt.strip()


def text_prompt_translation(s, lg):
    prompt = f"""
       Traduis le contenu Markdown suivant en {languages[lg]}, en respectant scrupuleusement les consignes ci-dessous :
       
       Consignes strictes :

       1. Conserver le format Markdown : Tous les éléments de formatage (titres, listes, liens, gras, italique, etc.) doivent rester identiques.
       2. Conserver les URLs : Aucune URL ne doit être modifiée ou traduite.
       3. Conserver les notations spéciales :
            Les sections marquées comme [SECTION TEXT-IMAGE], [SECTION IMAGE-TEXT], [SECTION TEXT], [SECTION MAIN-TEXT], [SECTION IMAGE], [SECTION VIDEO] doivent rester inchangées.
            Les codes '  ', '__', '###' et '####' doivent restés inchangés.
            Les placeholders %%PHONE%%, %%EMAIL%%, %%FACEBOOK%%, %%INSTAGRAM%%, %%YOUTUBE%%, %%STAR45%%, %%STAR50%% doivent rester inchangés.
       4. Conserver les noms propres :
            'Jennifer Persévérante' et 'Transbeauté' doivent rester en français, sans traduction.
       5. Ne pas ajouter de caractères '---'

       Contexte : La page traite du maquillage pour les personnes travestis et transgenres. La traduction doit être naturelle, inclusive et optimisée pour le SEO, avec une intégration organique des mots-clés pertinents.
       Fidélité au texte original : Le sens, le ton et l'intention du texte doivent être préservés.

       Contenu à traduire :
       
       {s}
    """
    return prompt.strip()


if __name__ == "__main__":
    main()
