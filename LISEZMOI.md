# re:bip – publication automatique sur Instagram

GitHub regarde `calendrier.json` deux fois par heure et publie ce qui est arrivé à l'heure. Ton PC peut rester éteint.

Rien ne part tant que `date_debut` vaut `null`.

## Installation, une seule fois

### 1. Instagram
Profil > menu > **Type de compte et outils > Passer à un compte professionnel > Entreprise**. Le compte doit être public.

### 2. Le portefeuille Meta
Sur https://business.facebook.com, crée un portefeuille nommé Rebip.
Puis **Paramètres > Comptes > Comptes Instagram > Ajouter** : connecte `re.bip`.

### 3. L'application et le jeton
1. https://developers.facebook.com/apps > **Create app**.
2. Cas d'usage : **Manage messaging & content on Instagram**. Choisis le portefeuille Rebip.
3. **Use cases > Customize > API setup with Unified login**.
4. **Configure your app > Create new configuration**. Garde les réglages proposés, dont `instagram_content_publish`.
5. **Generate access tokens > Add account** : saisis `re.bip`.
6. Accepte l'invitation sur instagram.com (sur ordinateur) : **Paramètres > Autorisations de site web > Applications et sites web > Invitations de testeurs**.
7. Reviens chez Meta, clique sur **Generate token** et copie le jeton. Il ne s'affiche qu'une fois.

Laisse l'application en mode développement : pour ton propre compte, ça suffit.
Ce jeton permet de publier à ta place : ne l'envoie à personne et ne le mets dans aucun fichier.

### 4. GitHub
1. Crée un compte GitHub avec `rebip.pro@gmail.com`. Le dépôt doit être public : avec ton compte perso, on ferait le lien avec toi.
2. https://github.com/new : dépôt **public** nommé `rebip-auto`.
3. **uploading an existing file** : glisse tout le contenu de ce dossier, y compris le dossier `.github`, puis **Commit changes**.
4. **Settings > Secrets and variables > Actions > New repository secret** : nom `IG_TOKEN`, valeur ton jeton.

### 5. Le test
Onglet **Actions > Instagram > Run workflow**, mode **verifier**. Il contrôle le jeton, le compte, les images et le calendrier sans rien publier.

### 6. Le départ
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

`type` : `image`, `carrousel` (2 à 10 images) ou `story` (sans légende). Pour un `reel`, mets la vidéo dans `videos/` et écris `"video": "ma-video.mp4", "couverture": "mon-image.jpg"` à la place de `images`. Le mode **essai** l'envoie à Instagram sans la publier. `jour` se compte depuis `date_debut`.

## Bon à savoir

- **Jeton :** avec Unified login, il n'expire normalement pas. Si une erreur parle de jeton, refais l'étape 3.7 et remplace le secret `IG_TOKEN`.
- **Horaire :** GitHub peut avoir du retard. Au-delà de 36 h, la publication est ignorée au lieu de partir en décalé.
- **Pause :** remets `date_debut` à `null`.
- **Stories :** les autocollants (question, lien, sondage) ne sont pas possibles par ce moyen.
- **Erreur :** le message exact est dans l'onglet Actions.
