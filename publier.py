"""Publie automatiquement sur Instagram ce qui est prévu dans calendrier.json.

  python publier.py --verifier   contrôle tout, ne publie rien
  python publier.py              publie la prochaine publication arrivée à l'heure

Interface officielle de Meta. Deux sortes de jeton marchent, le script reconnaît la bonne :
  EAA...  nouvelle méthode « Unified login »  -> graph.facebook.com
  IG...   ancienne méthode « Instagram login » -> graph.instagram.com
Le jeton se lit dans la variable IG_TOKEN. Ne l'écris jamais dans un fichier.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ICI = Path(__file__).resolve().parent
VERSION = "v26.0"
PARIS = ZoneInfo("Europe/Paris")
RETARD_MAX = timedelta(hours=12)  # au-delà, on ne publie plus : évite une rafale de vieux posts
PAUSE = float(os.environ.get("IG_PAUSE", "20"))
TYPES = {"image", "carrousel", "story"}


class Erreur(Exception):
    pass


def ancien_jeton():
    return os.environ.get("IG_TOKEN", "").startswith("IG")


def adresse():
    if os.environ.get("IG_API"):  # seulement pour les tests
        return os.environ["IG_API"]
    return f"https://graph.{'instagram' if ancien_jeton() else 'facebook'}.com/{VERSION}"


def appel(methode, chemin, **params):
    """Appelle Instagram. Le jeton part dans un en-tête, jamais dans l'adresse ni dans les journaux."""
    donnees = urllib.parse.urlencode(params)
    url = f"{adresse()}/{chemin}"
    corps = None
    if methode == "GET":
        url += f"?{donnees}" if donnees else ""
    else:
        corps = donnees.encode()
    req = urllib.request.Request(url, data=corps, method=methode)
    req.add_header("Authorization", f"Bearer {os.environ['IG_TOKEN']}")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            err = json.load(e)["error"]
            detail = f"{err.get('message')} (code {err.get('code')})"
        except Exception:
            detail = f"HTTP {e.code}"
        if e.code == 401 or "code 190" in detail:
            detail += " -> jeton expiré ou invalide : régénère-le chez Meta et remplace le secret IG_TOKEN"
        raise Erreur(f"Instagram a refusé {chemin} : {detail}") from None
    except urllib.error.URLError as e:
        raise Erreur(f"Instagram est injoignable : {e.reason}") from None


def base_images():
    if os.environ.get("IMAGE_BASE_URL"):
        return os.environ["IMAGE_BASE_URL"].rstrip("/")
    depot = os.environ.get("GITHUB_REPOSITORY")
    if not depot:
        raise Erreur("Adresse des images inconnue : lance le script depuis GitHub, ou définis IMAGE_BASE_URL")
    return f"https://raw.githubusercontent.com/{depot}/{os.environ.get('GITHUB_REF_NAME', 'main')}/images"


def lire():
    cal = json.loads((ICI / "calendrier.json").read_text(encoding="utf-8"))
    vus = set()
    for p in cal["publications"]:
        n = p.get("id", "?")
        if n in vus:
            raise Erreur(f"Deux publications ont le même id : {n}")
        vus.add(n)
        if p.get("type") not in TYPES:
            raise Erreur(f"{n} : type inconnu, choisis parmi {', '.join(sorted(TYPES))}")
        nb = len(p.get("images", []))
        if (p["type"] == "carrousel") != (nb > 1) or nb > 10 or nb == 0:
            raise Erreur(f"{n} : un carrousel a 2 à 10 images, les autres une seule")
        for i in p["images"]:
            f = ICI / "images" / i
            if not f.is_file():
                raise Erreur(f"{n} : image introuvable, images/{i}")
            if f.read_bytes()[:3] != b"\xff\xd8\xff":
                raise Erreur(f"{n} : {i} n'est pas un vrai JPEG, le seul format accepté")
            if f.stat().st_size > 8_000_000:
                raise Erreur(f"{n} : {i} dépasse 8 Mo")
        leg = p.get("legende", "")
        if len(leg) > 2200 or len(re.findall(r"#\w+", leg)) > 30:
            raise Erreur(f"{n} : légende trop longue ou plus de 30 hashtags")
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", p["heure"]) or p["jour"] < 1:
            raise Erreur(f"{n} : jour ou heure invalide")
    return cal


def quand(cal, p):
    d = date.fromisoformat(cal["date_debut"]) + timedelta(days=p["jour"] - 1)
    h, m = map(int, p["heure"].split(":"))
    return datetime(d.year, d.month, d.day, h, m, tzinfo=PARIS)


def attendre(conteneur):
    for _ in range(15):
        etat = appel("GET", conteneur, fields="status_code").get("status_code")
        if etat == "FINISHED":
            return
        if etat in ("ERROR", "EXPIRED"):
            raise Erreur(f"Instagram n'a pas pu préparer l'image (état {etat})")
        time.sleep(PAUSE)
    raise Erreur("Instagram met trop de temps à préparer l'image, nouvel essai à la prochaine heure")


def publier(p, ig):
    base = base_images()
    urls = [f"{base}/{urllib.parse.quote(i)}" for i in p["images"]]
    leg = p.get("legende", "")
    if p["type"] == "carrousel":
        enfants = [appel("POST", f"{ig}/media", image_url=u, is_carousel_item="true")["id"] for u in urls]
        for e in enfants:
            attendre(e)
        c = appel("POST", f"{ig}/media", media_type="CAROUSEL", children=",".join(enfants), caption=leg)["id"]
    elif p["type"] == "story":
        c = appel("POST", f"{ig}/media", media_type="STORIES", image_url=urls[0])["id"]
    else:
        c = appel("POST", f"{ig}/media", image_url=urls[0], caption=leg)["id"]
    attendre(c)
    return appel("POST", f"{ig}/media_publish", creation_id=c)["id"]


def deja_en_ligne(p, ig):
    """Filet de sécurité : si la légende est déjà sur le compte, on ne republie pas."""
    if not p.get("legende"):
        return None
    propre = lambda t: " ".join((t or "").split())
    for m in appel("GET", f"{ig}/media", fields="id,caption", limit="25").get("data", []):
        if propre(m.get("caption")) == propre(p["legende"]):
            return m["id"]
    return None


def mon_compte(cal):
    """Trouve l'identifiant du compte, et refuse de publier ailleurs que sur celui du calendrier."""
    if not os.environ.get("IG_TOKEN"):
        raise Erreur("Le secret IG_TOKEN est vide ou absent")
    if ancien_jeton():
        rep = appel("GET", "me", fields="user_id,username")
        rep = rep["data"][0] if "data" in rep else rep
        comptes = [{"id": rep["user_id"], "username": rep["username"]}]
    else:
        comptes = appel("GET", "me/assigned_instagram_accounts", fields="id,username").get("data", [])
    for c in comptes:
        if c["username"].lower() == cal["compte"].lower():
            return c["id"]
    noms = ", ".join("@" + c["username"] for c in comptes) or "aucun compte"
    raise Erreur(f"Ce jeton donne accès à {noms}, pas à @{cal['compte']}. Refais le jeton en choisissant le bon compte")


def verifier(cal):
    print(f"Calendrier correct : {len(cal['publications'])} publications")
    ig = mon_compte(cal)
    print(f"Jeton correct, compte @{cal['compte']} trouvé")
    appel("GET", f"{ig}/content_publishing_limit", fields="quota_usage")
    print("Droit de publier : correct")
    base = base_images()
    for i in sorted({i for p in cal["publications"] for i in p["images"]}):
        u = f"{base}/{urllib.parse.quote(i)}"
        try:
            with urllib.request.urlopen(u, timeout=30) as r:
                if "jpeg" not in r.headers.get("Content-Type", ""):
                    raise Erreur(f"{u} ne renvoie pas une image")
        except urllib.error.URLError:
            raise Erreur(f"Image non accessible publiquement : {u} (le dépôt est-il bien public ?)") from None
    print("Images accessibles")
    if not cal["date_debut"]:
        print("date_debut est vide : rien ne partira tant que tu ne l'as pas remplie")
    else:
        for p in cal["publications"]:
            print(f"  {quand(cal, p):%d/%m/%Y %H:%M}  {p['type']:<10} {p['id']}")


def main():
    cal = lire()
    if "--verifier" in sys.argv:
        verifier(cal)
        return 0
    if not cal["date_debut"]:
        print("date_debut est vide : rien à publier")
        return 0
    journal = ICI / "publie.json"
    fait = json.loads(journal.read_text(encoding="utf-8"))
    maintenant = datetime.fromisoformat(os.environ["MAINTENANT"]) if os.environ.get("MAINTENANT") else datetime.now(PARIS)
    for p in sorted(cal["publications"], key=lambda p: quand(cal, p)):
        t = quand(cal, p)
        if p["id"] in fait or t > maintenant:
            continue
        if maintenant - t > RETARD_MAX:
            print(f"Ignoré, trop en retard : {p['id']}, prévu le {t:%d/%m/%Y à %H:%M}. Change son jour pour le reprogrammer")
            continue
        ig = mon_compte(cal)
        ident = deja_en_ligne(p, ig) or publier(p, ig)
        fait[p["id"]] = {"instagram_id": ident, "le": maintenant.isoformat(timespec="seconds")}
        journal.write_text(json.dumps(fait, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"En ligne : {p['id']}")
        return 0  # une seule publication par passage
    print("Rien à publier pour le moment")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Erreur as e:
        print(f"ERREUR : {e}")
        sys.exit(1)
