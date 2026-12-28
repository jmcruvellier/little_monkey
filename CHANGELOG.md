# Changelog

## 2.0.5

Une correction : les compteurs d'énergie du jour ne restent plus figés sur le total de la veille après un redémarrage de Home Assistant juste après minuit. Et des diagnostics plus précis quand la puissance apparente (VA) manque.

> **Vous êtes encore en version 1.x (1.2.8 ou plus ancienne) ?** Cette mise à jour vous apporte toute la **version 2.0**, une version majeure : huit cartes pour vos tableaux de bord, tous les contrats d'électricité, de nouvelles fonctions et moins de requêtes envoyées à ecojoko. Avant de mettre à jour, lisez [les nouveautés de la 2.0.0 et ce qu'il faut savoir avant de mettre à jour](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#200), puis [les corrections de la 2.0.1](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#201), [les nouveautés de la 2.0.2](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#202), [la correction de sécurité de la 2.0.3](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#203) et [les corrections de la 2.0.4](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#204). En bref : faites une sauvegarde de Home Assistant ; la configuration est convertie sans perte d'historique ; les nouvelles fonctions sont décochées par défaut, à cocher dans les options de l'intégration ; rechargez la page sans son cache (Ctrl+F5) pour voir les cartes.
>
> **Vous êtes en 2.0.0, 2.0.1, 2.0.2 ou 2.0.3 ?** Cette version comprend aussi la [2.0.4](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#204), qui corrige l'énergie du jour (en retard, et parfois trop haute) et le suivi de l'assistant ecojoko, et la [2.0.3](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#203), une correction de sécurité conseillée à tous : les options de l'intégration renvoyaient au navigateur le mot de passe ecojoko enregistré.

<div align="center"><center>
  <a href="https://github.com/sponsors/jmcruvellier"><img src="https://raw.githubusercontent.com/jmcruvellier/little_monkey/main/docs/images/support-github-sponsors.svg" alt="Soutenir Little Monkey sur GitHub Sponsors" height="40"></a>
  &nbsp;
  <a href="https://ko-fi.com/jmcruvellier"><img src="https://raw.githubusercontent.com/jmcruvellier/little_monkey/main/docs/images/support-ko-fi.svg" alt="Soutenir Little Monkey sur Ko-fi" height="40"></a>
</center></div>

### Corrections
- Énergie du jour : après un redémarrage de Home Assistant ou un rechargement de l'intégration entre minuit et 0 h 45, les compteurs du jour (consommation réseau, HC/HP, tranches, surplus) pouvaient rester figés sur le total de la veille, jusqu'à ce que celui du jour le dépasse, et le tableau Énergie perdait tout ou partie de la journée. Pendant ces 45 minutes, le total de la veille est encore publié : il était repris au redémarrage comme celui du nouveau jour. Le jour de chaque total est désormais enregistré avec lui. Un compteur déjà figé au moment de la mise à jour repart au plus tard le lendemain ([#320](https://github.com/jmcruvellier/little_monkey/issues/320))

### Améliorations
- Diagnostics : quand la puissance apparente (VA) manque alors que la puissance en watts est donnée, les diagnostics de l'intégration indiquent désormais ce qu'ecojoko a renvoyé à la place (rien, zéro ou une valeur illisible), combien de fois depuis le démarrage, et depuis quand date le dernier cas ([D#323](https://github.com/jmcruvellier/little_monkey/discussions/323))

## 2.0.4

<div align="center"><center>

🎄 ❄️ 🎁 ⛄ ✨ 🎅 ✨ ⛄ 🎁 ❄️ 🎄

**Joyeuses fêtes de fin d'année !**

Merci à toutes et à tous pour votre confiance, et pour vos remontées de bugs et vos idées d'évolutions : c'est grâce à vous que Little Monkey progresse.<br>
Merci aussi à l'équipe d'ecojoko pour son écoute et nos échanges, qui ont permis d'améliorer l'intégration.<br>
Je vous souhaite de très belles fêtes de fin d'année !

❄️ 🎄 ❄️ 🎁 ❄️ 🔔 ❄️ 🎁 ❄️ 🎄 ❄️

</center></div>

Des corrections : l'énergie du jour, désormais à jour et juste, sans retard ni journées trop hautes dans le tableau Énergie, et le suivi de l'assistant ecojoko quand il est figé ou remplacé.

> **Vous êtes encore en version 1.x (1.2.8 ou plus ancienne) ?** Cette mise à jour vous apporte toute la **version 2.0**, une version majeure : huit cartes pour vos tableaux de bord, tous les contrats d'électricité, de nouvelles fonctions et moins de requêtes envoyées à ecojoko. Avant de mettre à jour, lisez [les nouveautés de la 2.0.0 et ce qu'il faut savoir avant de mettre à jour](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#200), puis [les corrections de la 2.0.1](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#201), [les nouveautés de la 2.0.2](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#202) et [la correction de sécurité de la 2.0.3](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#203). En bref : faites une sauvegarde de Home Assistant ; la configuration est convertie sans perte d'historique ; les nouvelles fonctions sont décochées par défaut, à cocher dans les options de l'intégration ; rechargez la page sans son cache (Ctrl+F5) pour voir les cartes.
>
> **Vous êtes en 2.0.0, 2.0.1 ou 2.0.2 ?** Cette version comprend aussi la [2.0.3](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#203), une correction de sécurité conseillée à tous : les options de l'intégration renvoyaient au navigateur le mot de passe ecojoko enregistré.

<div align="center"><center>
  <a href="https://github.com/sponsors/jmcruvellier"><img src="https://raw.githubusercontent.com/jmcruvellier/little_monkey/main/docs/images/support-github-sponsors.svg" alt="Soutenir Little Monkey sur GitHub Sponsors" height="40"></a>
  &nbsp;
  <a href="https://ko-fi.com/jmcruvellier"><img src="https://raw.githubusercontent.com/jmcruvellier/little_monkey/main/docs/images/support-ko-fi.svg" alt="Soutenir Little Monkey sur Ko-fi" height="40"></a>
</center></div>

### Corrections
- Énergie du jour : les capteurs d'énergie (consommation réseau, HC/HP, tranches, surplus) étaient en retard sur ecojoko, de quelques minutes à plusieurs heures, et certains jours trop hauts, ce que le tableau Énergie gardait (jusqu'à 12 kWh de trop sur une journée), alors que la carte Mesures et l'application ecojoko donnaient le bon total. L'intégration demandait à ecojoko la semaine à la date du jour, la seule date à laquelle il la sert ainsi. Elle la demande désormais à une autre date de la même semaine, comme la carte Mesures, sans requête de plus ([#293](https://github.com/jmcruvellier/little_monkey/issues/293))
- Changement d'assistant ecojoko : après le remplacement de l'assistant (par exemple par un assistant v2), l'intégration ne se chargeait plus (« API realtime_conso returned HTTP 404 ») et il fallait la supprimer puis la recréer, en perdant l'historique de ses capteurs. Quand le compte liste l'ancienne et la nouvelle passerelle, elle retient désormais celle dont le capteur d'électricité est connecté, et relit la liste dès qu'ecojoko ne reconnaît plus l'appareil (HTTP 404) : elle suit le nouvel assistant d'elle-même, en gardant ses capteurs. Un assistant pas encore associé à son capteur d'électricité est signalé clairement
- Assistant ecojoko figé : l'intégration ne se chargeait plus (« API realtime_conso returned HTTP 400 »), après deux heures d'une puissance figée sur la dernière valeur reçue, sans rien qui dise d'où venait le problème. Elle se charge désormais, l'énergie du jour continue d'être lue, les capteurs de puissance deviennent inconnus, et une réparation dans Home Assistant demande de débrancher et rebrancher l'assistant ; elle s'ouvre aussi quand la puissance reste identique 30 minutes ([#300](https://github.com/jmcruvellier/little_monkey/issues/300))
- Journal de Home Assistant : plus d'erreur « Task exception was never retrieved » quand une lecture de l'énergie ou de la température échouait pendant qu'un relevé échouait aussi (par exemple après un changement d'assistant) ou que l'intégration était rechargée. L'échec est noté comme les autres, une seule fois

## 2.0.3

Une correction de sécurité, conseillée à tous : les options de l'intégration renvoyaient au navigateur le mot de passe ecojoko enregistré. Et des corrections : les dernières minutes de chaque journée, désormais comptées dans l'énergie du jour, les économies au début de chaque mois, et les icônes de la carte Analyse de la conso.

> **Vous êtes encore en version 1.x (1.2.8 ou plus ancienne) ?** Cette mise à jour vous apporte toute la **version 2.0**, une version majeure : huit cartes pour vos tableaux de bord, tous les contrats d'électricité, de nouvelles fonctions et moins de requêtes envoyées à ecojoko. Avant de mettre à jour, lisez [les nouveautés de la 2.0.0 et ce qu'il faut savoir avant de mettre à jour](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#200), puis [les corrections de la 2.0.1](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#201) et [les nouveautés de la 2.0.2](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#202). En bref : faites une sauvegarde de Home Assistant ; la configuration est convertie sans perte d'historique ; les nouvelles fonctions sont décochées par défaut, à cocher dans les options de l'intégration ; rechargez la page sans son cache (Ctrl+F5) pour voir les cartes.
>
> **Vous êtes en 2.0.0 ou en 2.0.1 ?** Cette version comprend aussi la [2.0.1](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#201), qui corrigeait un plantage de Home Assistant au démarrage sur certaines machines virtuelles, et la [2.0.2](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#202), qui donne une couleur à chaque tranche tarifaire dans les cartes.

<div align="center"><center>
  <a href="https://github.com/sponsors/jmcruvellier"><img src="https://raw.githubusercontent.com/jmcruvellier/little_monkey/main/docs/images/support-github-sponsors.svg" alt="Soutenir Little Monkey sur GitHub Sponsors" height="40"></a>
  &nbsp;
  <a href="https://ko-fi.com/jmcruvellier"><img src="https://raw.githubusercontent.com/jmcruvellier/little_monkey/main/docs/images/support-ko-fi.svg" alt="Soutenir Little Monkey sur Ko-fi" height="40"></a>
</center></div>

### Sécurité
- Les options de l'intégration ne renvoient plus au navigateur le mot de passe ecojoko enregistré, qui y figurait en clair comme valeur par défaut du champ ([GHSA-hhjv-j8m2-8gj3](https://github.com/jmcruvellier/little_monkey/security/advisories/GHSA-hhjv-j8m2-8gj3)). Laissé vide, le champ garde le mot de passe actuel

### Corrections
- Énergie du jour : les dernières minutes de chaque journée n'étaient jamais comptées. ecojoko les ajoute à ses statistiques avec un peu de retard, alors que l'intégration passait au nouveau jour dès minuit et remettait ses compteurs à zéro : il manquait 0,14 à 0,30 kWh par jour sur une installation de test, dans les capteurs d'énergie, HC/HP, des tranches, et dans le tableau Énergie. La veille est désormais encore lue pendant 45 minutes après minuit, sans requête de plus, avant le passage au nouveau jour. Ces dernières minutes sont comptées dans la première heure du nouveau jour du tableau Énergie, et la consommation de minuit à 0 h 45 apparaît d'un bloc à ce moment-là ([#293](https://github.com/jmcruvellier/little_monkey/issues/293))
- Économies : au début de chaque mois, tous les capteurs d'économies (12 mois, semaine, mois, année) devenaient indisponibles. Tant qu'ecojoko n'a pas de données pour le nouveau mois, il répond sans contenu, ce que l'intégration prenait pour une erreur de toutes les économies. Le mois sans données est désormais vide (capteur « Économies du mois » inconnu), et la semaine, l'année et les 12 mois restent disponibles. De même, une période qui ne peut pas être lue ne rend plus les autres indisponibles
- Carte Analyse de la conso : les postes « Chauffage » et « Voiture électrique » avaient l'icône l'un de l'autre, et leurs noms en anglais étaient inversés ([#281](https://github.com/jmcruvellier/little_monkey/issues/281))
- Carte Analyse de la conso : plus d'erreur dans le journal de Home Assistant à l'ouverture de l'historique d'un poste, pendant sa lecture

## 2.0.2

Une couleur par tranche tarifaire, réglable dans les options et reprise par toutes les cartes, et une correction de la carte Analyse de la conso. Après la mise à jour, rechargez la page sans son cache (Ctrl+F5) pour voir les cartes en couleurs.

> **Vous êtes encore en version 1.x (1.2.8 ou plus ancienne) ?** Cette mise à jour vous apporte toute la **version 2.0**, une version majeure : huit cartes pour vos tableaux de bord, tous les contrats d'électricité, de nouvelles fonctions et moins de requêtes envoyées à ecojoko. Avant de mettre à jour, lisez [les nouveautés de la 2.0.0 et ce qu'il faut savoir avant de mettre à jour](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#200), puis [les corrections de la 2.0.1](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#201). En bref : faites une sauvegarde de Home Assistant ; la configuration est convertie sans perte d'historique ; les nouvelles fonctions sont décochées par défaut, à cocher dans les options de l'intégration ; rechargez la page sans son cache (Ctrl+F5) pour voir les cartes.
>
> **Vous êtes en 2.0.0 ?** La [2.0.1](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#201) corrigeait notamment un plantage de Home Assistant au démarrage sur certaines machines virtuelles : elle est comprise dans cette version.

<div align="center"><center>
  <a href="https://github.com/sponsors/jmcruvellier"><img src="https://raw.githubusercontent.com/jmcruvellier/little_monkey/main/docs/images/support-github-sponsors.svg" alt="Soutenir Little Monkey sur GitHub Sponsors" height="40"></a>
  &nbsp;
  <a href="https://ko-fi.com/jmcruvellier"><img src="https://raw.githubusercontent.com/jmcruvellier/little_monkey/main/docs/images/support-ko-fi.svg" alt="Soutenir Little Monkey sur Ko-fi" height="40"></a>
</center></div>

### Nouveautés
- Une couleur par tranche tarifaire, à choisir dans les options de l'intégration : cochez « Choisir les couleurs des tranches » sur l'écran des tranches tarifaires, un écran suivant propose la couleur de chaque tranche. Par défaut : les couleurs des jours Tempo et de la paire HC/HP de la carte Contrat, sinon celle que donne ecojoko, sinon une couleur selon la catégorie. Décocher la case rétablit les couleurs par défaut. Le capteur Contrat donne la couleur de chaque tranche (`color`, et `color_source` : `chosen` ou `default`), le capteur Période Tarifaire en Cours celle de la tranche en cours (`tariff_band_color`), et le service `get_measures` celle de chaque tranche des mesures ([#273](https://github.com/jmcruvellier/little_monkey/discussions/273))
- Les cartes affichent chaque tranche dans sa couleur ([#273](https://github.com/jmcruvellier/little_monkey/discussions/273)) :
  - **Contrat** : les pastilles HC/HP prennent la couleur de leur tranche (les six tranches Tempo ont chacune la leur), une tranche ni HC ni HP a une pastille de sa couleur ; le cadran prend les couleurs des tranches HC et HP du jour, et toute la couleur d'une tranche ni HC ni HP en cours (Heures Weekend)
  - **Mesures** : les barres et les courbes prennent la couleur de chaque tranche
  - **Cadran** : le disque prend la couleur de la tranche en cours, sauf avec une entité de couleur Tempo choisie dans la carte ; le texte du disque est foncé ou blanc selon la clarté de la couleur
- Les couleurs par défaut sont désormais les mêmes dans toutes les cartes, celles de la carte Contrat : le disque du cadran et les barres HP/HC de la carte Mesures changent légèrement de teinte (par exemple le bleu Tempo HP `#0000FF` devient `#2f6fe0`)

### Corrections
- Carte Analyse de la conso : après un retour à une période déjà affichée (flèche droite après la flèche gauche), le nom sous le graphique restait celui de la période précédente, alors que les données étaient les bonnes. Le nom suit désormais la période affichée, pour le mois, la semaine, l'année et l'historique d'une catégorie

## 2.0.1

Corrections de la 2.0.0, dont un plantage de Home Assistant au démarrage sur certaines machines virtuelles.

> **Vous êtes encore en version 1.x (1.2.8 ou plus ancienne) ?** Cette mise à jour vous apporte toute la **version 2.0**, une version majeure : huit cartes pour vos tableaux de bord, tous les contrats d'électricité, de nouvelles fonctions et moins de requêtes envoyées à ecojoko. Avant de mettre à jour, lisez [les nouveautés de la 2.0.0 et ce qu'il faut savoir avant de mettre à jour](https://github.com/jmcruvellier/little_monkey/blob/main/CHANGELOG.md#200). En bref : faites une sauvegarde de Home Assistant ; la configuration est convertie sans perte d'historique ; les nouvelles fonctions sont décochées par défaut, à cocher dans les options de l'intégration ; rechargez la page sans son cache (Ctrl+F5) pour voir les cartes.

### Corrections
- Home Assistant ne démarrait plus (signal 4, SIGILL) sur certaines machines virtuelles dont le processeur virtuel est minimal (Synology Virtual Machine Manager…), avec Python 3.14 : l'empreinte des réponses d'ecojoko, calculée pour les diagnostics, utilisait BLAKE2, dont le code vectorisé de Python y exécute une instruction inconnue. Ce calcul, qui ne servait qu'à mesurer pendant le développement le rythme de mise à jour d'ecojoko, est supprimé : les diagnostics (`client › requests`) ne disent plus combien de réponses ont changé, et gardent le nombre de requêtes de chaque API
- Contrat sans plages d'heures creuses chez ecojoko (EDF Zen Estival…) : le cadran de la carte Contrat était entièrement de la couleur des heures pleines, comme si toute la journée l'était. Il reste désormais neutre, et la période en cours, déduite des compteurs, s'affiche toujours au centre ([#266](https://github.com/jmcruvellier/little_monkey/issues/266))
- Une tranche dont le nom commence par « Super HC » (« Super HC hiver » d'EDF Zen Estival) est rangée en heures creuses lors de sa création, au lieu de n'être comptée ni en HC ni en HP. Les tranches déjà configurées gardent la catégorie choisie dans les options ([#266](https://github.com/jmcruvellier/little_monkey/issues/266))

## 2.0.0

La version 2.0 de Little Monkey. Si vous venez de la 1.2.8, elle regroupe les nouveautés des bêtas [2.0.0b1](#200b1) et [2.0.0b2](#200b2), détaillées plus bas, et celles de cette version.

**L'essentiel**
- **Huit cartes** pour vos tableaux de bord, fournies par l'intégration elle-même, sans ressource Lovelace à ajouter : le cadran ecojoko, les mesures, le résumé et le détail des économies, l'analyse de la conso, les activations des appareils, le contrat et les équipements
- **Tous les contrats d'électricité** renseignés dans ecojoko, et plus seulement Tarif Bleu et Tempo : chaque tranche tarifaire a son capteur et compte, à votre choix, en heures creuses, en heures pleines ou dans aucun des deux
- **Nouvelles fonctions à la demande** : activité du compte, économies, contrat et prix du kWh, équipements pilotés (chauffe-eau) avec leur pilotage, analyse de la conso et mesures détaillées, avec leurs services pour les scripts et les automatisations
- **Vos prix** quand ecojoko ne les connaît pas (une remise, par exemple), et une **référence des économies** au choix : celle d'ecojoko, ou la même période de l'année précédente, à prix égal ou aux prix payés
- **Moins de requêtes** envoyées à ecojoko, au rythme auquel il met réellement ses données à jour

**À savoir avant de mettre à jour**
- Faites une sauvegarde de Home Assistant. Home Assistant 2024.7.0 au minimum est nécessaire
- La configuration est convertie automatiquement, sans perte d'historique : les capteurs HC/HP et Tempo gardent leurs identifiants et leurs statistiques. Si ecojoko indique des tranches sans capteur, une réparation vous propose de les créer
- Les nouvelles fonctions sont **décochées par défaut** : cochez celles que vous voulez dans les options de l'intégration (Paramètres › Appareils et services › Little Monkey › Configurer), dernier écran
- Pour voir les nouvelles cartes, rechargez la page du navigateur sans son cache (**Ctrl+F5**, ou **Cmd+Maj+R** sur Mac) après le redémarrage de Home Assistant qui suit la mise à jour. Dans l'application mobile Home Assistant, fermez complètement l'application puis rouvrez-la
- Fréquence de rafraîchissement : 30 secondes par défaut. Un intervalle inférieur à 30 secondes est porté à 30 à la mise à jour depuis la 1.2.8. Les options permettent ensuite de 5 à 60 secondes, mais **il est recommandé de rester à 30 secondes au minimum** : les API actuelles d'ecojoko supportent mal un intervalle plus court
- Testeurs des bêtas : le capteur « Économies sur 7 Jours » de la 2.0.0b1 s'appelle « Écart sur 7 Jours » depuis la 2.0.0b2

### Depuis la 2.0.0b2

#### Changements importants
- Moins de requêtes envoyées à ecojoko, sans perte de fraîcheur : environ 35 % de requêtes de fond en moins sur une installation par défaut avec un chauffe-eau piloté (de 475 à 310 par heure environ). Les nouveaux rythmes suivent ceux auxquels ecojoko met réellement ses données à jour, mesurés pendant une heure sur deux installations :
  - énergie du jour : toutes les minutes, au lieu de toutes les 30 secondes ;
  - température et humidité : toutes les deux minutes, au lieu de toutes les 30 secondes ;
  - activité du compte : toutes les demi-heures, au lieu de toutes les dix minutes ;
  - équipement piloté : son état reste lu toutes les deux minutes ; sa courbe de puissance, son énergie et son coût le sont toutes les six minutes, ses changements d'état toutes les dix minutes, et les deux juste après une commande ou la fin d'un forçage.

  Ces lectures ne dépendent plus de la fréquence de rafraîchissement choisie, qui ne règle que le temps réel
- Les cartes interrogent beaucoup moins ecojoko : les réponses des services de lecture sont gardées et partagées entre les cartes, les navigateurs, les aperçus du sélecteur de cartes et les automatisations. Une période qui peut encore changer est gardée de 4 minutes (mesures, économies) à une heure (analyse), les activations 30 minutes, une période plus ancienne une journée ; des demandes identiques simultanées ne font qu'une requête. Recharger un tableau de bord ou l'ouvrir dans un deuxième onglet ne relit plus ecojoko
- Fréquence de rafraîchissement : 5 secondes au minimum, au lieu de 3. ecojoko ne change la puissance en temps réel que toutes les 5 à 10 secondes au mieux. À la mise à jour, un intervalle inférieur à 5 secondes est porté à 5

#### Nouveautés
- Saisie des prix de votre contrat, quand ecojoko ne les connaît pas (une remise pour les nouveaux clients, par exemple) : dans les options, cochez « Saisir les prix de mon contrat » et saisissez le prix TTC du kWh de chaque tranche, l'abonnement et la période de validité. Ils remplacent ceux d'ecojoko dans la carte Contrat et le capteur Contrat pendant cette période, avec la mention « Prix saisis dans les options de l'intégration »
- Coûts aux prix saisis : pendant leur période, la carte Mesures et le service `get_measures` (jours, mois, années, chaque tranche), le coût sur 7 jours et le coût du jour des équipements pilotés sont recalculés aux prix de votre contrat. Seul le prix du kWh change : la part d'abonnement comptée par ecojoko reste, un abonnement saisi ajoute son écart jour par jour, jusqu'à aujourd'hui. Le prix d'ecojoko remplacé est estimé mois par mois, d'après les jours complets de chaque mois
- Nouveau capteur « Prix du kWh en cours », avec l'option Contrat : le prix de la tranche en cours (saisi, sinon d'ecojoko, sinon estimé). Choisi comme prix dans le tableau Énergie de Home Assistant, il y rend les coûts justes
- Économies et analyse aux prix saisis : le coût de la consommation est recalculé, celui de la référence au prix moyen du kWh payé sur la période (comme ecojoko, qui la valorise à un prix unique), et l'économie suit, pour les capteurs d'économies, la carte « Détail des économies » et le service `get_savings`. Les postes de l'analyse de la conso changent dans la même proportion que le coût de la période
- Nouvelle option « Consommation de référence des économies » : celle de l'application ecojoko (par défaut), ou la même période de l'année précédente. Chaque jour est alors comparé au même jour de la semaine 52 semaines plus tôt, chaque mois au même mois. L'énergie de l'année précédente est comptée au choix à prix égal (aux prix d'aujourd'hui : l'économie mesure un changement d'habitudes) ou aux prix payés (le coût de l'époque : une offre moins chère compte comme une économie). La période en cours est comparée à la même partie de l'année précédente, jusqu'au même jour et à la même heure. Une période sans données l'année précédente garde la référence d'ecojoko. Seuls les jours relevés les deux années sont comparés : un jour sans relevé (assistant débranché ou parti en réparation) ne compte d'aucun côté, et la carte « Détail des économies » indique les jours laissés hors de la comparaison. Après un changement de contrat (Tempo l'an dernier, HP/HC aujourd'hui, par exemple), à prix égal, une tranche de l'ancien contrat est comptée au prix d'aujourd'hui de sa catégorie, HC ou HP
- Diagnostics : nombre de requêtes envoyées à ecojoko par API, en séparant le sondage des services appelés par les cartes, et fréquence à laquelle leurs réponses changent vraiment
- Les cartes apparaissent aussi quand on ajoute une carte à partir d'une entité (Home Assistant 2026.6 ou plus récent) : dans l'onglet **Par entité**, choisir une entité de Little Monkey propose les cartes de son appareil, dans la section **Communauté**. Il n'est plus nécessaire de chercher « Petit Singe » dans l'onglet **Par carte**. Avec deux appareils, chaque carte prend les capteurs de l'appareil de l'entité choisie

#### Corrections
- Période tarifaire en cours d'un contrat HP/HC simple : elle est maintenant donnée par les heures creuses du contrat, comme dans la carte Contrat. Elle est juste dès le démarrage, même quand la maison tire très peu sur le réseau (batterie, panneaux solaires), au lieu d'attendre que le compteur HC ou HP avance. Tempo et les offres dont la tranche dépend du jour gardent les compteurs
- Offre week-end (EDF Vert Électrique Week-End…) : la période tarifaire restait celle du vendredi tout le week-end, et la carte Contrat appliquait au week-end les heures creuses de la semaine ([#244](https://github.com/jmcruvellier/little_monkey/issues/244)). Une tranche comptée ni en HC ni en HP n'a plus de période : le cadran et la carte Contrat affichent son nom
- Carte Mesures et service `get_measures` : un mois sans aucun relevé (assistant parti en réparation, par exemple) s'affiche vide, au lieu d'une erreur
- Carte « Détail des économies » : le lundi matin, le 1er du mois ou le 1er janvier, tant qu'ecojoko n'a pas les données du jour, il répond encore avec la période précédente. La carte l'affiche maintenant sous son propre nom, et non sous celui de la nouvelle période

## 2.0.0b2

> [!WARNING]
> Version bêta : à installer pour tester, depuis le Marketplace (anciennement HACS) : menu ⋮ de Little Monkey › **Installer une autre version**, puis v2.0.0b2. Faites une sauvegarde avant. Signalez les problèmes dans les [issues](https://github.com/jmcruvellier/little_monkey/issues).

Cette version corrige les problèmes signalés par les testeurs de la 2.0.0b1 et complète les cartes.

### Changement important
- Fréquence de rafraîchissement : 30 secondes par défaut, au lieu de 5. ecojoko ne rafraîchit le temps réel de l'intégration que toutes les 30 secondes : un intervalle plus court relit la même valeur et charge ses serveurs. À la mise à jour, un intervalle inférieur à 30 secondes est porté à 30 ; un intervalle plus long que vous aviez choisi est conservé. Le minimum reste de 3 secondes dans les options

### Corrections
- Capteurs HC et HP : l'énergie qu'ecojoko reclasse après coup entre heures creuses et heures pleines n'est plus comptée deux fois dans le tableau Énergie (par exemple 2,21 kWh de la nuit passés des HC aux HP en cours de journée). Le défaut existait déjà en 1.2.8. Au redémarrage de Home Assistant, un capteur HC ou HP ne baisse plus et l'avertissement « state is not strictly increasing » ne revient pas
- Économies en kWh justes dans la carte « Détail des économies » et le service `get_savings` : elles valent désormais la consommation de référence moins la consommation, pour la période comme pour chaque barre, au lieu de la somme sans signe des écarts donnée par ecojoko (26,5 kWh au lieu de 7,8 sur une semaine)
- Le capteur « Économies sur 7 Jours » devient « Écart sur 7 Jours » : négatif pour une économie, comme l'aiguille du cadran ecojoko, il se confondait avec les économies en euros, positives pour une économie. Seul le nom affiché change : identifiant d'entité, valeur et historique restent les mêmes
- Les tranches d'un ancien contrat peuvent être retirées : l'écran « Tranches tarifaires » de la configuration et des options propose une liste « Tranches à supprimer ». Les capteurs des tranches supprimées sont retirés, les totaux HC et HP ne changent pas, et la réparation « tranches non configurées » ne les signale plus. Décocher une tranche la remet
- Carte Mesures et service `get_measures` : la semaine en cours se lit de nouveau, au lieu d'afficher « Mesures non lues » certains jours
- Carte Mesures : le coût d'un jour ou d'un mois comprend désormais le talon, comme sur ecojoko (1,12 € au lieu de 1,08 € par exemple)
- Carte Mesures : les courbes de température et d'humidité ne restent plus vides quand ecojoko ne donne que la mesure du moment. La carte affiche alors les statistiques de Home Assistant, même si elles ne couvrent qu'une partie de la période, par exemple sur une installation récente
- Les statistiques d'ecojoko (énergies du jour, température, humidité) ont désormais 15 secondes pour répondre, au lieu de 3, et sont lues en tâche de fond : le temps réel ne les attend plus, et les avertissements « timeout error » répétés sur `powerstat`, `tempstat` ou `humstat` disparaissent, quelle que soit la fréquence de sondage
- Plus d'avertissement de Home Assistant 2026.11 sur `DeviceEntry.config_entries`, qui devait cesser de fonctionner en 2027.10

### Nouveautés
- Nouveau capteur binaire « Contacteur » sur chaque équipement piloté qui a un mode Automatique, par exemple un chauffe-eau : allumé ou éteint, avec en attribut depuis quand et la cause (commande, programmation, fin de durée), comme l'application ecojoko ([#175](https://github.com/jmcruvellier/little_monkey/issues/175)). En mode Automatique, ecojoko allume et éteint l'équipement sans que son mode change : ce capteur le suit dans une automatisation
- Carte Contrat : le prix de rachat du surplus solaire, sur une ligne « Rachat du surplus », quand vous revendez votre surplus. Il est lu chez ecojoko toutes les six heures, et le capteur Contrat le donne en attribut (`resale_price`)
- Carte Mesures : la production injectée s'appelle désormais « Surplus », et le surplus apparaît dans les totaux, entre la consommation et le coût. Avec un contrat de revente, les totaux tiennent sur deux lignes, « Achat » et « Revente », avec le montant de la revente, aussi donné par le service `get_measures` (`resale`) et dans le détail d'une barre
- Toutes les cartes affichent les heures creuses en couleur foncée et les heures pleines en couleur claire, comme le cadran
- Les libellés des axes des cartes Mesures, Détail des économies et Analyse de la conso gardent la même taille quelle que soit la largeur de la carte
- Documentation : installation depuis le Marketplace (anciennement HACS)

## 2.0.0b1

> [!WARNING]
> Version bêta : à installer pour tester, depuis le Marketplace (anciennement HACS) : menu ⋮ de Little Monkey › **Installer une autre version**, puis v2.0.0b1. Signalez les problèmes dans les [issues](https://github.com/jmcruvellier/little_monkey/issues).

### Changements majeurs
- La configuration et les options tiennent sur trois écrans : identifiants, tranches tarifaires du contrat, autres capteurs. Les installations existantes sont converties automatiquement, sans perte d'historique
- Nouvelles options, chacune avec sa case dans le dernier écran des réglages, **décochée par défaut** : activité du compte, économies, contrat, équipements pilotés, analyse de la conso, mesures. Leurs capteurs ne sont créés, et leurs données lues chez ecojoko, que si la case est cochée ; les cartes qui en ont besoin invitent à l'activer
- Version minimale de Home Assistant : 2024.7.0

### Nouveautés et corrections
- Nouvelle carte « Little Monkey » pour les tableaux de bord, fournie par l'intégration elle-même : aucune ressource Lovelace à ajouter, elle est chargée automatiquement et suit toujours la version de l'intégration. Elle reprend le cadran du boîtier ecojoko : la puissance en temps réel sur un arc logarithmique, et dans le disque central la puissance, la puissance apparente (VA) quand elle est disponible et la courbe des dernières minutes. Avec l'option HC/HP ou Tempo, le disque prend la couleur de la période en cours, lue sur une entité de votre choix (couleur Tempo, heures creuses, période du compteur Linky...). Elle suit les thèmes clair et sombre de Home Assistant, en français et en anglais, et se configure avec un éditeur visuel qui choisit seul les capteurs de l'appareil Little Monkey
- Nouveau capteur « Période Tarifaire en Cours », créé avec l'option HC/HP ou Tempo : heures creuses ou pleines, et couleur du jour en Tempo. ecojoko ne donnant que l'énergie de chaque période, la période en cours est celle dont le compteur augmente : elle est connue avec quelques minutes de retard, et conservée quand la consommation est trop faible pour faire avancer un compteur. La carte l'utilise automatiquement pour colorer son disque
- Nouveaux capteurs tirés de l'activité du compte ecojoko : Économies sur 7 Jours (en % par rapport à la consommation de référence, la donnée de l'aiguille du bas du cadran ecojoko), Consommation (avec celle de chaque jour en attribut) et Coût sur 7 Jours, Économies Cumulées, Puissance Max du mois, de l'année et depuis le début. ecojoko calculant lentement ces valeurs, elles sont lues à part, toutes les dix minutes : une lenteur ou une panne de cette API ne touche jamais les capteurs temps réel, et leurs dernières valeurs sont conservées pendant une heure. Sur la carte, l'aiguille du bas indique désormais les économies sur 7 jours, et le disque central gagne, comme celui d'ecojoko, trois faces que l'on fait défiler en glissant ou avec les points : économies sur 7 jours, coût et consommation sur 7 jours avec l'histogramme des jours, puissance maximale. Il revient seul sur la puissance temps réel après 30 secondes, et titre « INJECTION RÉSEAU » pendant l'injection d'un surplus. Le cadran prend du relief et un fond tiré du thème, réglables dans l'éditeur (relief, fond du cadran : par défaut, transparent, palette de Home Assistant ou couleur libre)
- Nouveaux capteurs des économies, ceux de l'onglet « Économies » d'ecojoko : sur les 12 derniers mois, le coût de la consommation, celui de la consommation de référence et les économies ; pour la semaine, le mois et l'année en cours, les économies en euros avec leur détail jour par jour, semaine par semaine ou mois par mois en attribut. Ils sont lus à part, toutes les demi-heures, comme l'activité du compte : une panne de ces API ne touche jamais les autres capteurs
- Nouveau service « Lire les économies » (`little_monkey.get_savings`), avec l'option Économies : les économies de n'importe quelle semaine, mois ou année, avec leur détail, pour remonter dans le temps depuis un script, une automatisation ou la carte « Détail des économies »
- Nouvelle carte « Résumé des économies », chargée automatiquement comme celle du cadran : la consommation en cours, la consommation de référence et les économies des 12 derniers mois en trois barres, comme dans l'application ecojoko, en euros ou en kWh
- Nouvelle carte « Détail des économies » : les économies de la semaine, du mois ou de l'année en barres, jour par jour, semaine par semaine ou mois par mois, comme dans l'application ecojoko. On remonte dans le temps avec les flèches ou en glissant le doigt, et toucher une barre affiche son détail
- Nouveaux services de l'analyse de la consommation, ceux de la page « Analyse de votre conso » d'ecojoko : répartition de la consommation d'une semaine ou d'un mois par poste (`little_monkey.get_consumption_analysis`), historique d'un poste semaine par semaine (`little_monkey.get_category_history`) et activations des appareils (`little_monkey.get_activations`)
- Nouvelle carte « Analyse de la conso » : la consommation d'une semaine ou d'un mois par poste (talon, éclairage, froid, cuisson…), l'anneau à côté des principaux postes, avec le coût, la part et la tendance de chacun, comme dans l'application ecojoko. On remonte dans le temps avec les flèches ou en glissant le doigt, et toucher un poste affiche son historique semaine par semaine sur l'année
- Nouvelle carte « Mesures », celle de la page « Mesures » d'ecojoko : la courbe de puissance du jour colorée par tranche tarifaire au-dessus du talon, et les jours ou les mois d'une semaine, d'un mois ou d'une année en barres empilées par tranche, en kWh ou en euros, avec la production injectée ; et la température et l'humidité intérieures et extérieures en courbes, tirées des statistiques des capteurs de Home Assistant quand ils existent, d'ecojoko sinon
- Nouveau service « Lire les mesures » (`little_monkey.get_measures`), celui de la page « Mesures » d'ecojoko : la puissance d'un jour avec sa tranche tarifaire, l'énergie et le coût des jours ou des mois par tranche, la température et l'humidité intérieures et extérieures
- Nouvelle carte « Activations des appareils » : les démarrages d'appareils détectés par ecojoko, en une frise de 24 heures par jour où chaque activation est une impulsion à son heure ; toucher une impulsion affiche ses heures, sa durée, son énergie et sa puissance moyenne (affichage en liste possible)
- Nouveau capteur « Contrat » (diagnostic) : le nom de l'offre lue chez ecojoko, avec en attribut le fournisseur, la puissance souscrite, l'abonnement, la date de début, les plages d'heures creuses et les tranches tarifaires configurées. Les diagnostics continuent d'afficher le contrat sans son prix
- Nouvelle carte « Contrat » : le fournisseur et l'offre, un cadran des 24 heures avec les heures creuses, la période en cours et le prochain changement (aux couleurs du jour avec Tempo), les tranches tarifaires avec le prix d'un kWh et la tranche en cours en gras, et l'abonnement. Le prix est celui d'ecojoko quand il le connaît (avec un chauffe-eau piloté, et selon l'offre), estimé d'après ses coûts quotidiens sinon ; le capteur Contrat le donne aussi en attribut
- Nouveaux capteurs des équipements pilotés par ecojoko (chauffe-eau, prise pilotée…) : chacun devient un appareil de Home Assistant, rattaché à l'appareil Little Monkey, avec son mode (Automatique, Forcé, Absence), sa puissance, et sa consommation et son coût du jour. Ils sont lus toutes les deux minutes, à part des autres capteurs. Les équipements d'un type inconnu sont pris en charge d'après les commandes qu'ecojoko leur reconnaît
- Nouveaux capteurs de diagnostic des équipements de l'installation (capteur d'électricité, sonde, chauffe-eau…) : connexion à l'assistant, force de la connexion, connexion au WiFi, batterie, tension des piles et état de l'installation du capteur d'électricité (« Bien placé »), quand ecojoko les donne. La batterie est affichée comme dans l'application ecojoko, par paliers de 20 %. Ils sont sur l'appareil d'un équipement piloté, et sur l'appareil Little Monkey pour les autres, qui n'ont pas d'appareil à eux
- Pilotage des équipements, comme dans l'application ecojoko : une liste « Pilotage » sur chaque équipement piloté (Automatique, Forcé pendant une heure, Absence jusqu'à minuit, ou Allumé et Éteint pour un équipement sans mode forcé) et un service « Piloter un équipement » (`little_monkey.set_equipment_mode`) qui choisit la durée du forçage ou de l'absence, ou la fin de l'absence
- Nouvelle carte « Équipements », celle de l'écran « Équipements » d'ecojoko : pour chaque équipement piloté, son mode, sa puissance et les boutons d'ecojoko (Forcé 1 à 4 heures ou une autre durée, Absence jusqu'à une date, Automatique, ou Allumer et Éteindre), et ouvert, sa consommation, son coût et la frise de sa journée ; les autres équipements listés avec leurs mesures (température et humidité de la sonde, puissance du capteur d'électricité) et, sous leur nom, l'état de l'installation, la batterie, la tension des piles et le signal. Avec plusieurs équipements pilotés, un seul bloc est ouvert à la fois. Toucher une valeur ouvre ses détails, comme dans les autres cartes ; le chauffe-eau gagne pour cela les capteurs Tension et Puissance Max Mesurée. Ses boutons et ses mesures viennent de ce qu'ecojoko propose pour chaque équipement, quel que soit son type
- Nouveau service « Lire les équipements » (`little_monkey.get_equipments`) : les équipements de l'installation, leur état, et les mesures du jour des équipements pilotés
- Prise en charge de tous les contrats d'électricité renseignés dans ecojoko, et plus seulement EDF Tarif Bleu et Tempo ([#108](https://github.com/jmcruvellier/little_monkey/issues/108), [#109](https://github.com/jmcruvellier/little_monkey/issues/109), [#74](https://github.com/jmcruvellier/little_monkey/issues/74)) : la configuration et les options tiennent désormais sur trois écrans. Le premier vérifie vos identifiants et lit votre contrat ; le deuxième affiche ses tranches tarifaires (Heures Pleines/Creuses, Tempo, Semaine, Week-end, Jour Spécial…) et vous laisse choisir pour chacune le nom de son capteur et le total, HC ou HP, dans lequel elle compte ; le troisième reprend les autres capteurs. La case Tempo disparaît : un contrat Tempo n'est plus qu'un contrat parmi d'autres. Une tranche qu'ecojoko renomme garde son capteur et son nom
- Capteurs HC et HP corrects pour tous les contrats : ils additionnent désormais toutes les tranches de leur catégorie, au lieu de ne garder que la dernière lue. Les contrats Zen Week-End Plus, un jour Tempo qui change de couleur ou l'option HC/HP seule sur un contrat Tempo donnaient des valeurs fausses ; le samedi d'un contrat HC + Week-end, HC et HP valent désormais 0 au lieu de garder la valeur du vendredi
- Les installations existantes sont converties automatiquement : les capteurs HC/HP et Tempo gardent leurs identifiants, leur historique et leurs statistiques. Une réparation apparaît dans Home Assistant quand ecojoko indique des tranches sans capteur (changement de contrat, contrat Week-end ou Jour Spécial d'une installation convertie) : la valider crée leurs capteurs
- Le capteur « Période Tarifaire en Cours » indique en attribut la tranche en cours (par exemple « HP Jour Spécial » ou « Heures Weekend »), déduite du compteur qui augmente
- Les diagnostics indiquent le contrat lu chez ecojoko (sans prix) et les tranches tarifaires rencontrées
- Documentation entièrement revue, avec des captures d'écran : le README présente l'intégration et les cartes, et trois guides détaillent l'[installation](docs/installation.md), [l'intégration](docs/integration.md) et [les cartes](docs/cartes.md). Le lien d'aide de chaque carte mène à sa section
- Options : changer le nom d'utilisateur ecojoko ne touche à aucun capteur ; le titre de l'intégration suit le nouveau nom d'utilisateur, sauf s'il a été personnalisé, et un compte déjà utilisé par une autre installation est refusé
- Version minimale de Home Assistant relevée à 2024.7.0 (au lieu de 2024.6.0) : la carte est servie avec la fonction de Home Assistant prévue à cet effet depuis cette version, l'ancienne étant retirée de Home Assistant 2025.7

## 1.2.8
- Nouveau capteur « Puissance Apparente » (VA), créé quand ecojoko fournit cette mesure du compteur Linky ([#123](https://github.com/jmcruvellier/little_monkey/issues/123))
- Correction des données de consommation erronées (Consommation Réseau, HC/HP, Tempo, surplus de production) : l'API ecojoko renvoyait des valeurs dégradées au User-Agent par défaut de Home Assistant, l'intégration envoie désormais son propre User-Agent
- Les capteurs passent à l'état « indisponible » quand l'API ecojoko ne répond plus depuis deux minutes, au lieu de rester figés sur leur dernière valeur ; une coupure plus brève (délai dépassé, résolution DNS) conserve les dernières valeurs. Les erreurs sont désormais journalisées, celles des statistiques seulement si elles se répètent
- Données maintenues vivantes : ecojoko n'alimente ses APIs en direct que pendant dix minutes après la lecture de la liste des passerelles, puis sert des données périmées (temps réel figé, énergies en retard) sans aucune erreur. L'intégration relit désormais cette liste toutes les cinq minutes
- Demande de ré-authentification quand ecojoko refuse le mot de passe, et messages d'erreur précis (identifiants incorrects, connexion impossible) lors de la configuration
- Options : les nouveaux paramètres ne sont enregistrés qu'après validation par ecojoko, et l'intégration n'est rechargée qu'une seule fois
- Température et humidité : rafraîchissement désormais assuré quelle que soit la fréquence choisie (elles n'étaient plus mises à jour à partir de 15 secondes pour l'humidité et de 30 secondes pour la température), et plus aucun appel à ces APIs quand l'option est décochée
- Les données de consommation ne sont plus figées pendant une heure lors du passage à l'heure d'hiver
- Capteurs conformes aux pratiques de Home Assistant (valeur et unité natives) : la conversion d'unité fonctionne désormais, par exemple pour un système configuré en °F
- Les noms des capteurs utilisent désormais les traductions natives de Home Assistant : ils suivent la langue de l'instance (français, anglais, portugais) et l'option de langue de l'intégration disparaît. Les identifiants d'entité, l'historique et les statistiques ne changent pas ; seul le nom affiché perd son tiret (« Ecojoko Consommation Temps Réel » au lieu de « Ecojoko - Consommation Temps Réel »), sauf si vous l'avez personnalisé
- Changer le nom dans les options ne recrée plus les capteurs : entités et appareil sont désormais identifiés par l'entrée de configuration et non par le nom. Les installations existantes sont migrées automatiquement au premier démarrage, en conservant identifiants d'entité, historique et statistiques. Attention : après cette migration, revenir à une version antérieure à la 1.2.8 demande de restaurer une sauvegarde ou de reconfigurer l'intégration
- Un ancien appareil laissé par un renommage fait avec une version précédente peut maintenant être supprimé depuis sa page ([#126](https://github.com/jmcruvellier/little_monkey/issues/126)) ; l'appareil actif reste protégé
- Un même compte ecojoko ne peut plus être ajouté deux fois
- Le nom est désormais obligatoire à l'installation et dans les options
- Une erreur HTTP d'ecojoko (4xx, 5xx) est désormais traitée comme une erreur, y compris à la connexion, au lieu d'être prise pour une réponse valide ; le délai d'attente couvre toute la réponse et les connexions sont toujours libérées
- Ajout des diagnostics de l'intégration (téléchargeables depuis la page de l'appareil ou de l'intégration), identifiants ecojoko et nom de l'installation masqués, pour faciliter les rapports de bug ; ils indiquent aussi le code et les en-têtes de la dernière réponse de chaque API d'ecojoko
- Version minimale de Home Assistant relevée à 2024.6.0 (au lieu de 2023.9.0) : l'intégration s'appuie désormais sur des fonctions de Home Assistant apparues dans cette version, et elle est testée automatiquement sur cette version comme sur la plus récente
- Les capteurs d'énergie ne baissent plus en cours de journée : quand ecojoko corrige une valeur à la baisse, la dernière valeur est conservée jusqu'à ce que la mesure la rattrape. Home Assistant prenait ces baisses pour une remise à zéro du compteur et pouvait compter deux fois l'énergie dans le tableau Énergie ; l'avertissement « state is not strictly increasing » disparaît
- Au changement de jour, un capteur d'énergie dont ecojoko ne donne pas encore la valeur passe à « inconnu » au lieu de garder la valeur de la veille
- La connexion à ecojoko envoie désormais les identifiants par une requête POST, au lieu d'une requête GET avec corps
- Chaque compte ecojoko utilise sa propre session HTTP, au lieu de la session partagée de Home Assistant : ses cookies ne sont plus mélangés avec ceux d'un autre compte
- Les valeurs reçues d'ecojoko sont arrondies à deux décimales : une température comme 19.900000000000002 devient 19.9
- Suppression de deux dépendances non déclarées (`async_timeout`, `pytz`) au profit de la bibliothèque standard de Python

## 1.2.7
- Correction du bug [#118](https://github.com/jmcruvellier/little_monkey/issues/118) : Entités non affichées dans l'appareil Ecojoko

## 1.2.6
- Correction du bug [#116](https://github.com/jmcruvellier/little_monkey/issues/116) : Problème de reporting sur la page energie

## 1.2.5
- Correction du bug [#110](https://github.com/jmcruvellier/little_monkey/issues/110) : Surplus de production attendu en positif et plus en négatif
- Fix URL dans le json des traductions (nouvelle règle de validation de la qualité du code)

## 1.2.4
- Correction du bug [#101](https://github.com/jmcruvellier/little_monkey/issues/101)

## 1.2.3
- Correction du bug [#93](https://github.com/jmcruvellier/little_monkey/issues/93)
- Ajout du portugais à la liste des langues disponibles [#80](https://github.com/jmcruvellier/little_monkey/pull/80) [#88](https://github.com/jmcruvellier/little_monkey/pull/88) [#89](https://github.com/jmcruvellier/little_monkey/pull/89)

## 1.2.2
- Correction du bug [#74](https://github.com/jmcruvellier/little_monkey/issues/74)

## 1.2.1
- Correction du bug [#78](https://github.com/jmcruvellier/little_monkey/issues/78)

## 1.2.0
- Optimisation majeure du code et des performances
- Suppression des capteurs introduits en v1.1.0, basés sur les APIs Measurements d'ecojoko
- Correction du bug [#58](https://github.com/jmcruvellier/little_monkey/issues/58)

## 1.1.0
- Nouveaux capteurs basés sur les APIs Measurements d'ecojoko
- Améliorations de performance et corrections de bugs mineurs
- Correction du bug [#58](https://github.com/jmcruvellier/little_monkey/issues/58)
- Correction du bug [#71](https://github.com/jmcruvellier/little_monkey/issues/71)

## 1.0.1

- Correction du bug [#67](https://github.com/jmcruvellier/little_monkey/issues/67)
- Correction du bug [#68](https://github.com/jmcruvellier/little_monkey/issues/68)

## 1.0.0

- Pays HACS, par @jmcruvellier dans https://github.com/jmcruvellier/little_monkey/pull/66
- Prêt pour la publication dans le Home Assistant Community Store https://github.com/hacs/default/pull/2162

## 0.1.3

- Correction du bug [#63](https://github.com/jmcruvellier/little_monkey/issues/63)

## 0.1.2

- Correction du bug [#63](https://github.com/jmcruvellier/little_monkey/issues/63)

## 0.1.1

- Correction du bug [#59](https://github.com/jmcruvellier/little_monkey/issues/59)

## 0.1.0

- Version Beta

## 0.0.1

- Version Alpha
