# L'école d'Athéna : guide de rédaction (source du livre)

Livre de culture de l'entraînement pour une lectrice adulte sportive (pas experte), qui prépare aussi un concours de police mais veut surtout COMPRENDRE l'entraînement en général. Le livre est lu dans l'appli (fiche par fiche, avec lecture à voix haute) et imprimé en PDF.

## Ton et règles absolues
- Français impeccable, tutoiement, au féminin (« tu es prête », « fatiguée »).
- Simple d'abord, précis ensuite : chaque notion technique est expliquée la première fois avec des mots de tous les jours et une image concrète.
- Exact : uniquement des connaissances consensuelles en sciences du sport. Quand la science est débattue, le dire (« les études ne sont pas d'accord », « on manque de preuves »). Jamais de chiffre inventé : si un chiffre varie selon les sources, donner une fourchette.
- Aucun nom de personne de l'entourage, aucune mention d'intelligence artificielle, d'appli de coaching IA, ou de qui a écrit le livre. Pas d'emoji.
- Pas de promesse santé, pas de régime extrême, pas de jugement sur le corps. Sécurité : signaler quand demander l'avis d'un médecin ou d'un kiné.
- Unités françaises : kg, km/h, min, s ; espace avant « : ; ! ? » comme en typographie française (« repos : 2 min »). Nombres décimaux avec virgule.
- Phrases courtes. Paragraphes de 2 à 4 phrases. Listes quand c'est plus clair.
- Longueur d'une fiche : 450 à 800 mots hors quiz (les fiches (A) peuvent aller à 1000).

## Sources
Ne citer QUE des références dont tu es certaine de l'existence, au niveau livre, prise de position officielle ou revue/méta-analyse célèbre, sans DOI ni numéro de page. Exemples fiables : NSCA « Essentials of Strength Training and Conditioning » ; ACSM « Progression models in resistance training » (2009) et « Guidelines for Exercise Testing and Prescription » ; Zatsiorsky & Kraemer « Science and Practice of Strength Training » ; Bompa & Haff « Periodization » ; Issurin « Block Periodization » ; Schoenfeld et coll. (méta-analyses sur le volume, la charge, la fréquence) ; Seiler (entraînement polarisé) ; Mujika (affûtage) ; Meeusen et coll. 2013 (consensus surentraînement ECSS/ACSM) ; ISSN (prises de position protéines, créatine, caféine) ; Behm et coll. (étirements) ; Billat (VMA) ; Cometti (méthodes de musculation, contraste) ; Gabbett (charge d'entraînement, en précisant que le ratio aigu/chronique est discuté). 1 à 4 sources par fiche.

## Format EXACT d'un fichier de chapitre (Markdown strict, lu par un programme)

```
# CHAPITRE: <numéro> | <Titre du chapitre>
> <Introduction du chapitre : 3 à 6 phrases, ce qu'on va apprendre et pourquoi ça compte.>

## FICHE: <id-court-sans-accent> | <Titre de la fiche> | <B ou I ou A>
### En une phrase
<une phrase>
### Ce qui se passe dans le corps
<texte>
### À quoi ça sert
<texte ; inclure aussi « à quoi ça ne sert pas » si utile>
### La recette
<charge, répétitions, séries, repos, vitesse, fréquence, durée d'un cycle ; liste à puces de préférence>
### Une séance type
<une séance concrète ; version salle ET version maison quand c'est pertinent>
### Pour qui, quand
<niveau, moment de la saison, précautions>
### Erreurs et sécurité
<liste>
### Ce que dit la science
<l'idée reçue puis ce qu'on sait ; nuances>
### Et pour toi
<OPTIONNEL, 1 à 3 phrases : lien avec ce qu'elle fait (courses d'endurance, fractionné, test Luc Léger, parcours d'habileté motrice avec sac de 25 kg, pompes, poutre, haies, slalom ; gym au club, krav maga, jujitsu/taïso, routine quotidienne suspensions + pompes + poignets, étirements Pliability après la course). Omettre la section si le lien est forcé.>
### Quiz
- Q: <question> | A) <choix> | B) <choix> | C) <choix> | bonne: <A, B ou C> | pourquoi: <une phrase>
- Q: ...
- Q: ...
### À retenir
<Terme> : <définition courte d'une ligne>
### Sources
- <référence>
```

Règles du format : exactement ces titres de section, dans cet ordre (« Et pour toi » peut manquer). 3 questions de quiz par fiche, sur une seule ligne chacune. Pas d'autre titre « # » ou « ## » que ceux du format. À l'intérieur des sections : paragraphes, listes « - », gras « **...** » autorisés ; pas de tableaux Markdown sauf dans « La recette » si vraiment utile.

Niveaux : (B) bases, tout le monde ; (I) intermédiaire ; (A) avancé, méthodes de préparateur physique.
