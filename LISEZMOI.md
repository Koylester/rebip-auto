# re:bip – publication automatique sur Instagram

GitHub regarde `calendrier.json` deux fois par heure et publie ce qui est arrivé à l'heure. Ton PC peut rester éteint.

Rien ne part tant que `date_debut` vaut `null`.

## Installation, une seule fois

### 1. Instagram
Dans l'appli : passe le compte `re.bip` en compte professionnel, type **Entreprise**.

### 2. Le jeton Meta
1. Va sur https://developers.facebook.com, connecte-toi et crée une app de type **Business**.
2. Ouvre **Instagram > API setup with Instagram business login**.
3. Clique sur **Generate token** à côté de `re.bip`, connecte-toi, accepte, puis copie le jeton.

Ce jeton permet de publier à ta place : ne l'envoie à personne et ne le mets dans aucun fichier.

### 3. GitHub
1. Crée un compte GitHub avec `rebip.pro@gmail.com`. Le dépôt doit être public : avec ton compte perso, on ferait le lien avec toi.
2. Crée un dépôt **public** nommé `rebip-auto`.
3. Envoie tout le contenu de ce dossier, y compris le dossier `.github`.
4. **Settings > Secrets and variables > Actions > New repository secret** : nom `IG_TOKEN`, valeur ton jeton.

### 4. Le test
Onglet **Actions > Instagram > Run workflow**, mode **verifier**. Il contrôle le jeton, les images et le calendrier sans rien publier.

### 5. Le départ
Dans `calendrier.json`, remplace `null` par ta date, avec les guillemets : `"date_debut": "2027-02-01"`.
Relance le mode **verifier** : il affiche les dates exactes.

## Ajouter une publication

Mets l'image dans `images/`, en JPEG (1080 x 1350, ou 1080 x 1920 pour une story), puis ajoute un bloc dans `calendrier.json` :

    {
      "id": "un-nom-unique",
      "jour": 14,
      "heure": "18:30",
      "type": "image",
      "images": ["mon-image.jpg"],
      "legende": "Mon texte"
    }

`type` : `image`, `carrousel` (2 à 10 images) ou `story` (sans légende). `jour` se compte depuis `date_debut`.

## Bon à savoir

- **Jeton :** il dure 60 jours. Ensuite, refais l'étape 2.3 et remplace le secret `IG_TOKEN`.
- **Horaire :** GitHub peut avoir du retard. Au-delà de 12 h, la publication est ignorée au lieu de partir en décalé.
- **Pause :** remets `date_debut` à `null`.
- **Stories :** les autocollants (question, lien, sondage) ne sont pas possibles par ce moyen.
- **Erreur :** le message exact est dans l'onglet Actions.
