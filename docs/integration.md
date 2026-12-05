# L'intégration

[← Retour à l'accueil](../README.md) · [Installation](installation.md) · [Les cartes](cartes.md)

Little Monkey lit les données de votre assistant d'énergie ecojoko<sup>©️</sup> sur les serveurs d'ecojoko et les met à disposition de Home Assistant : des capteurs pour l'historique, le tableau de bord Énergie et les automatisations, des services pour lire les données détaillées à la demande, et le pilotage du chauffe-eau.

- [Les appareils](#les-appareils)
- [Les capteurs](#les-capteurs)
- [Le pilotage des équipements](#le-pilotage-des-équipements)
- [Les services](#les-services)
- [Ce qu'il faut savoir sur ecojoko](#ce-quil-faut-savoir-sur-ecojoko)

## Les appareils

| Appareil | Contenu |
|---|---|
| **Ecojoko** (le nom choisi à la configuration) | Tous les capteurs de l'installation. « Micrologiciel » donne la version de Little Monkey, « Matériel » celle de l'assistant ecojoko |
| **Un appareil par équipement piloté** (le chauffe-eau…), avec l'option Équipements pilotés | Ses capteurs, sa liste « Pilotage » et ses diagnostics, « connecté via » l'appareil Ecojoko. « Matériel » donne la version de l'équipement |

<img src="images/ha/appareil-ecojoko.png" alt="Page de l'appareil Ecojoko" width="560">

<img src="images/ha/appareil-chauffe-eau.png" alt="Page de l'appareil d'un chauffe-eau piloté" width="560">

## Les capteurs

### Capteurs de base

Toujours créés, ou selon les cases de la 1.2.8.

| Capteur | Unité | Création | Description |
|---|---|---|---|
| Consommation Temps Réel | W | toujours | Puissance consommée, lue à la fréquence de rafraîchissement ; négative en cas d'injection |
| Puissance Apparente | VA | si ecojoko la donne | Lue sur le compteur Linky |
| Consommation Réseau | kWh | toujours | Énergie consommée depuis minuit ; ne diminue jamais au cours d'une journée |
| Consommation d'une tranche tarifaire | kWh | une par tranche du contrat | Énergie de la tranche depuis minuit (Heures Creuses, HC Bleu, HP Semaine…), nommée à la configuration |
| Consommation HC Réseau, HP Réseau | kWh | case des totaux HC et HP | Somme des tranches de chaque catégorie |
| Période Tarifaire en Cours | — | totaux HC/HP ou contrat Tempo | Heures creuses ou pleines, et couleur du jour en Tempo ; la tranche en cours en attribut (`tariff_band`), avec sa couleur dans les cartes (`tariff_band_color`). Pour un contrat HP/HC simple (une tranche HC et une tranche HP), donnée par les heures creuses du contrat, à l'heure de Paris : juste dès le démarrage, même quand la maison consomme peu sur le réseau (batterie, panneaux solaires). Pour Tempo et les offres dont la tranche dépend du jour (week-end, jours spéciaux), déduite du compteur qui augmente : connue avec quelques minutes de retard au changement de période, davantage si la consommation du réseau est faible. Elle suit la catégorie de la tranche en cours : une tranche comptée ni en HC ni en HP (Heures Weekend d'une offre week-end) ne donne pas de période, l'état est inconnu et le cadran affiche le nom de la tranche. Pour compter le week-end en heures creuses, choisissez la catégorie HC pour cette tranche dans les options |
| Surplus de Production | kWh | case Production | Énergie injectée depuis minuit |
| Température Intérieure, Extérieure | °C | case Température et humidité | Mesures de la sonde ecojoko ; l'extérieure vient de la météo de votre commune |
| Humidité Intérieure, Extérieure | % | case Température et humidité | Idem |

### Activité du compte

| Capteur | Unité | Description |
|---|---|---|
| Écart sur 7 Jours | % | Écart de la consommation des 7 derniers jours avec votre consommation de référence, négatif pour une économie ; inconnu tant qu'ecojoko n'a pas de semaine de référence. Consommation de référence en attribut |
| Consommation sur 7 Jours | kWh | Celle de chaque jour en attribut, du plus ancien au plus récent |
| Coût sur 7 Jours | € | Selon le tarif renseigné dans ecojoko |
| Économies Cumulées | € | Depuis le début, négatives en cas de surconsommation |
| Puissance Max du Mois, de l'Année, Depuis le Début | W | |

Lus à part des autres capteurs, au démarrage de l'intégration puis une fois par jour, comme le demande ecojoko : à une heure tirée entre 6 h et 12 h, la même pour une installation d'un jour à l'autre, différente d'une installation à l'autre. Une panne de cette lecture ne touche jamais le temps réel ; la lecture suivante attend alors le lendemain, et les dernières valeurs sont gardées deux jours.

### Économies

| Capteur | Unité | Description |
|---|---|---|
| Coût de la Consommation sur 12 Mois | € | « Conso en cours » du résumé des économies d'ecojoko ; consommation en kWh en attribut |
| Coût de Référence sur 12 Mois | € | Consommation de référence en kWh en attribut |
| Économies sur 12 Mois | € | Différence des deux, négative en cas de surconsommation ; économies en kWh et niveau (1 à 5) en attribut |
| Économies de la Semaine, du Mois, de l'Année | € | Période en cours ; en attribut, les économies en kWh, les coûts et consommations réels et de référence, et le détail jour par jour, semaine par semaine ou mois par mois (`bars`, non historisé) |

Lus comme l'activité : au démarrage, puis une fois par jour à une heure tirée entre 6 h et 12 h, ecojoko ne les calculant qu'une fois par jour.


#### La référence des économies

Les économies comparent votre consommation à une consommation de référence. Par défaut, c'est celle de l'application ecojoko : un mois de référence choisi dans son profil (ou un mois personnalisé), complété l'hiver d'une part qui dépend de la température. Dans le dernier écran des options, « Consommation de référence des économies » propose aussi **la même période de l'année précédente**, de deux façons :

- **à prix égal** : l'énergie de l'année précédente est comptée aux prix d'aujourd'hui (saisis ou d'ecojoko), par tranche. L'économie mesure un changement d'habitudes, pas une hausse ou une baisse des tarifs. Après un changement de contrat (Tempo l'an dernier, HP/HC aujourd'hui), une tranche de l'ancien contrat prend le prix d'aujourd'hui de sa catégorie : HP Bleu le prix HP, HC Rouge le prix HC ;
- **aux prix payés** : l'énergie de l'année précédente garde le coût calculé alors par ecojoko, par tranche. L'économie compare ce que l'énergie a coûté : à consommation égale, une offre moins chère est une économie et une hausse des tarifs une surconsommation. La part du coût qui n'est pas de l'énergie (l'abonnement) reste celle d'aujourd'hui.

Dans les deux cas :


- chaque jour est comparé au même jour de la semaine 52 semaines plus tôt, chaque semaine à la même semaine, chaque mois au même mois, les 12 derniers mois aux 12 mois d'avant, et l'écart sur 7 jours (aiguille du cadran) aux mêmes 7 jours de l'année précédente. La période en cours s'arrête l'année précédente au même jour et à la même heure : le 22 novembre à 8 h, le mois de novembre est comparé au 1er novembre de l'an dernier jusqu'au 22 à 8 h ;
- il faut plus d'un an d'historique chez ecojoko : une période sans données l'année précédente garde la référence d'ecojoko. Le service `get_savings` le dit dans `reference_source` (`last_year`, `ecojoko` ou `mixed`) ;
- seuls les jours relevés les deux années sont comparés : un jour sans aucun relevé (assistant débranché ou parti en réparation) ne compte ni dans la consommation ni dans la référence, et un jour relevé cette année mais pas l'an dernier compte sans économie. Un mois sans aucun relevé n'a pas d'économie. Le service `get_savings` donne le nombre de jours laissés hors de la comparaison (`unmeasured_days`), la carte Économies en détail l'affiche, et le résumé sur 12 mois le donne en attribut ;
- l'année précédente garde sa propre météo : un hiver plus froid que le précédent paraît une surconsommation.

### Contrat

| Capteur | Description |
|---|---|
| Contrat (diagnostic) | Nom de l'offre ; en attribut, le fournisseur, le type d'offre, la puissance souscrite (kVA), l'abonnement mensuel, la date de début, les plages d'heures creuses et les tranches configurées, chacune avec le prix d'un kWh (`price`), s'il est exact (`price_exact`) et son origine (`price_source` : `entered` saisi dans les options, `ecojoko` ou `estimated`), et sa couleur dans les cartes (`color`, et `color_source` : `chosen` dans les options ou `default`), la période des prix saisis (`entered_prices`) quand ils s'appliquent, et le prix de rachat d'un kWh du surplus solaire (`resale_price`) quand le surplus est revendu |
| Prix du kWh en cours | Le prix d'un kWh de la tranche en cours (€/kWh) : celui saisi dans les options, sinon celui d'ecojoko, sinon estimé ; inconnu tant que la tranche en cours ne l'est pas. Dans le tableau Énergie (Paramètres › Tableaux de bord › Énergie), choisissez-le comme prix de chaque consommation réseau (« Utiliser une entité avec le prix actuel ») : les coûts suivent alors les prix de votre contrat |

Le contrat est lu au démarrage de l'intégration, comme le demande ecojoko, et relu une fois quand une tranche inconnue apparaît dans l'énergie du jour. Pour un autre changement de contrat dans ecojoko, rechargez l'intégration (Paramètres › Appareils et services › Little Monkey › menu ⋮ › Recharger) ou redémarrez Home Assistant.

Le prix d'un kWh est celui que vous avez saisi dans les options pendant sa période de validité ([voir comment](installation.md#les-prix-de-votre-contrat)), sinon celui d'ecojoko quand il le connaît : avec un chauffe-eau piloté, et pas pour toutes les offres. Sinon il est estimé d'après les coûts quotidiens que calcule ecojoko sur les deux dernières semaines, jours complets seulement (pas la journée en cours), part de l'abonnement écartée, au dixième de centime près.

### Équipements pilotés

Pour chaque équipement piloté par ecojoko (chauffe-eau, prise…), sur son appareil :

| Entité | Unité | Description |
|---|---|---|
| Pilotage (liste) | — | Voir [le pilotage](#le-pilotage-des-équipements) |
| Mode | — | Automatique, Forcé ou Absence (Allumé ou Éteint sans mode forcé) ; en attribut, l'état du contacteur tel qu'ecojoko l'écrit, depuis et jusqu'à quand, et l'origine du changement (commande, programmation, fin de durée) |
| Contacteur | — | Allumé ou Éteint, quel que soit le mode : en mode Automatique, ecojoko allume et éteint l'équipement sans que le mode change. En attribut, depuis quand et l'origine du changement. Seulement pour les équipements qui ont un mode Automatique (chauffe-eau) : pour les autres, le mode est déjà l'état du contacteur |
| Puissance | W | |
| Consommation du Jour, Coût du Jour | kWh, € | Si l'équipement mesure sa consommation |
| Tension, Puissance Max Mesurée | V, W | Si ecojoko les donne |
| Connexion à l'Assistant, Force de la Connexion, Connexion au WiFi, Batterie | —, % | Diagnostics, quand ecojoko les donne. La batterie est affichée comme dans l'application ecojoko, par paliers de 20 % |
| Tension des Piles, État de l'Installation | V, — | Diagnostics des équipements à piles : la tension des piles, et l'emplacement du capteur d'électricité tel qu'ecojoko le juge (« Bien placé ») |

Les équipements non pilotés (capteur d'électricité, sonde…) n'ont pas d'appareil : leurs diagnostics sont sur l'appareil Ecojoko, nommés d'après eux (« Capteur d'électricité : force de la connexion »).

<img src="images/ha/appareil-ecojoko-diagnostic.png" alt="Diagnostics de l'appareil Ecojoko" width="420">

Comme le demande ecojoko, l'état d'un équipement piloté est lu toutes les dix minutes, juste après une commande, et dix secondes après la fin prévue d'un forçage ou d'une absence ; ses changements d'état du jour sont lus avec lui. Sa courbe de puissance, son énergie et son coût du jour, coûteux à calculer pour ecojoko, sont lus une fois par heure au plus, et seulement si l'un de ses capteurs Énergie ou Coût du jour est activé ou si la carte Équipements a été affichée dans l'heure. À minuit, ces capteurs repartent de zéro jusqu'à la lecture suivante de la courbe, une heure au plus. Quand la carte Équipements s'ouvre alors que la courbe n'était plus lue, faute d'usage, elle l'indique : l'énergie, le coût et la courbe du jour s'affichent à la lecture suivante, dans 10 minutes au plus. L'intégration ne connaît pas les types d'équipements à l'avance : elle lit les commandes qu'ecojoko reconnaît à chacun, si bien qu'un équipement d'un type inconnu est pris en charge dès qu'il accepte les commandes de pilotage. Un équipement ajouté dans ecojoko apparaît après un rechargement de l'intégration ; l'appareil d'un équipement retiré est supprimé au démarrage suivant.

### Analyse de la conso et Mesures

Ces deux options n'ont pas de capteur : elles autorisent les services qui lisent leurs données à la demande, pour les cartes et les automatisations.

## Le pilotage des équipements

La liste **Pilotage** reprend les boutons de l'application ecojoko :

| Choix | Effet |
|---|---|
| Automatique | L'équipement suit de nouveau sa programmation dans ecojoko |
| Forcé | Allumé pendant une heure, puis retour en automatique |
| Absence | Éteint jusqu'à minuit, puis retour en automatique |
| Allumé, Éteint | Pour un équipement sans mode forcé |

Le service `little_monkey.set_equipment_mode` choisit la durée :

| Champ | Obligatoire | Description |
|---|---|---|
| `device_id` | oui | L'appareil de l'équipement |
| `mode` | oui | `auto`, `forced`, `absence`, ou `on` et `off` sans mode forcé |
| `duration` | non | Durée du forçage (une heure par défaut, 24 heures au plus) ou de l'absence, en minutes |
| `until` | non | Fin de l'absence (date et heure), à la place de la durée |

```yaml
# Forcer le chauffe-eau 90 minutes quand la production solaire dépasse 2 kW
automation:
  - alias: Chauffe-eau sur le surplus solaire
    trigger:
      - platform: numeric_state
        entity_id: sensor.ecojoko_consommation_temps_reel
        below: -2000
        for: "00:05:00"
    action:
      - action: little_monkey.set_equipment_mode
        data:
          device_id: 0123456789abcdef  # l'appareil du chauffe-eau
          mode: forced
          duration: 90
```

ecojoko accepte des durées que son application ne propose pas (un forçage de 30 minutes, une absence jusqu'à une heure précise). Comme il le demande, une commande n'est envoyée que si elle change le mode (pas de nouveau forçage pendant un forçage, même pour une autre durée) et au moins une minute après la précédente sur le même équipement, y compris depuis une automatisation : sinon le service renvoie une erreur qui l'explique, et rien n'est envoyé. Une commande qui a échoué n'est jamais renvoyée d'elle-même. Si ecojoko ne répond pas, le service renvoie une erreur, mais la commande a pu être appliquée : l'état relu juste après le dit.

## Les services

Les services renvoient une réponse : appelez-les depuis un script ou une automatisation avec `response_variable`, ou depuis Outils de développement › Actions. Les exemples de ce guide utilisent `action:` ; avec Home Assistant 2024.7, écrivez `service:` à la place. `config_entry_id` est facultatif s'il n'y a qu'une installation Little Monkey.

| Service | Option requise | Réponse |
|---|---|---|
| `little_monkey.get_savings` | Économies | Économies d'une semaine, d'un mois ou d'une année (`period`, `date`) : `savings`, `savings_kwh`, coûts et consommations, détail `bars` |
| `little_monkey.get_consumption_analysis` | Analyse de la conso | Répartition d'une semaine ou d'un mois par poste (`period` : `week` ou `month`, `date`) : `categories` avec `name`, `cost`, `consumption`, `percentage`, `trend` et sous-postes. Sans date, la dernière période analysée ; une période pas encore analysée renvoie `available: false` et le message d'ecojoko |
| `little_monkey.get_category_history` | Analyse de la conso | Consommation d'un poste (`category`) semaine par semaine sur une année |
| `little_monkey.get_activations` | Analyse de la conso | Démarrages d'appareils sur 48 heures (`page` 0 pour les dernières, 1 pour les précédentes…) : heures, puissance moyenne, énergie, forme |
| `little_monkey.get_measures` | Mesures | Mesures d'une période (`measure` : `electricity`, `temperature`, `humidity` ; `period` : `day`, `week`, `month`, `year` ; `date`). Électricité : puissance du jour avec sa tranche (`points`), ou énergie et coût des jours ou des mois par tranche (`bars`), surplus injecté (`production`) et montant de sa revente (`resale`), couleur de chaque tranche (`bands`, celle choisie dans les options ou par défaut). Température, humidité : intérieur et extérieur (`points`) |
| `little_monkey.get_equipments` | Équipements pilotés | Équipements de l'installation, leur état, leurs diagnostics, leurs entités et les mesures du jour des équipements pilotés (`day_pending` : vrai quand elles attendent la lecture suivante) ; immédiat, sans interroger ecojoko |
| `little_monkey.set_equipment_mode` | Équipements pilotés | Pilote un équipement ([voir plus haut](#le-pilotage-des-équipements)) |

Les réponses des services de lecture sont gardées un moment et partagées entre les cartes, les navigateurs et les automatisations : une même demande ne relit pas ecojoko, et des demandes identiques simultanées n'en font qu'une. Une période qui peut encore changer (la période en cours, ou une période terminée la veille, qu'ecojoko complète après minuit) est gardée 4 minutes pour les mesures, une journée pour la dernière analyse et l'historique d'un poste ; les économies de la période en cours, partagées avec leurs capteurs, sont relues une fois par jour, et les activations des dernières 48 heures une fois par jour à une heure tirée entre 10 h et 18 h, comme le demande ecojoko. Une période plus ancienne est gardée une journée ; les mesures de la carte Mesures (électricité, température, humidité), les mois passés qui servent aux prix d'ecojoko et aux économies sur l'année précédente, l'analyse et l'historique d'un poste sont lus une seule fois, et une page précédente des activations une fois par jour au plus, sa fenêtre suivant la date. Une période pas encore analysée est redemandée après une heure. Un échec n'est pas gardé. Les diagnostics en donnent le nombre (`client › service_cache`).

Comme le demande ecojoko, ce qui a été lu est gardé dans le stockage de Home Assistant (un fichier par installation dans `.storage`) et repris après un redémarrage ou un rechargement de l'intégration, tant que c'est encore valable : les réponses des services (les plus récentes, 500 Ko au plus), la semaine précédente qui sert au prix du kWh, et l'activité et les économies lues dans la journée. Le contrat et la liste des passerelles restent lus au démarrage. Le fichier est écrit dix minutes après une lecture et à l'arrêt de Home Assistant, et supprimé avec l'intégration.

Sans son option, un service de lecture répond `enabled: false` sans rien lire chez ecojoko. Pour le mois, `get_measures` donne le mois calendaire qui contient la date. Pour une date antérieure aux premières mesures, ecojoko répond avec sa première période : `start` indique la période réellement renvoyée, et `previous` est vide quand il n'y a rien avant. La semaine en cours est demandée à un autre jour de la même semaine : à la date du jour, que l'intégration interroge en continu, ecojoko répond sans la période ni ses totaux. S'il arrive malgré tout qu'ecojoko réponde sans les dates de la période : `start`, `previous` et `next` sont alors absents, et les totaux de la semaine, du mois ou de l'année sont la somme de ses barres.

```yaml
# Économies du mois dernier dans une notification
- action: little_monkey.get_savings
  data:
    period: month
    date: "{{ (now().replace(day=1) - timedelta(days=1)).date() }}"
  response_variable: economies
- action: notify.mobile_app_telephone
  data:
    message: "Économies du mois dernier : {{ economies.savings }} €"
```

## Ce qu'il faut savoir sur ecojoko

> [!IMPORTANT]
> Little Monkey est une intégration **non officielle**. Elle dépend des API d'ecojoko<sup>©️</sup>, qui ne sont pas documentées et peuvent changer ou être indisponibles.

- **Temps réel** : lu à la fréquence choisie (5 à 60 secondes). Hors de l'application ouverte, l'assistant ecojoko remonte ses mesures par paquets, une fois par minute.
- **Énergie du jour, température et humidité** : lues à part du temps réel, quelle que soit la fréquence choisie : l'énergie du jour toutes les cinq minutes, comme le demande ecojoko, son calcul étant coûteux ; la température et l'humidité toutes les cinq minutes, comme le demande ecojoko. La semaine précédente, qui sert à estimer le prix du kWh, n'est lue qu'une fois par semaine.
- **Compteurs d'énergie** : les compteurs ne diminuent jamais au cours d'une journée, même si ecojoko renvoie un instant une valeur plus basse. Ils repartent de zéro peu après minuit : ecojoko complète la journée écoulée avec un peu de retard, si bien que la veille est encore lue pendant 45 minutes, pour en compter les dernières minutes, avant le passage au nouveau jour. Quand ecojoko reclasse après coup de l'énergie d'une tranche dans une autre (des heures creuses vers les heures pleines, par exemple), elle n'est comptée qu'une fois : la somme des totaux HC et HP, comme celle des tranches, ne dépasse jamais la consommation réseau du jour.
- **Coupures** : une coupure de moins de deux minutes conserve les dernières valeurs ; au-delà, les capteurs passent à « indisponible ». Comme le demande ecojoko, après une erreur, la lecture suivante attend au moins son délai habituel, puis deux fois plus à chaque nouvelle erreur d'affilée : jusqu'à deux minutes pour le temps réel, 30 minutes pour l'énergie du jour, la température, l'humidité et les équipements, une heure pour le contrat et la semaine précédente. Le premier succès ramène le délai habituel. Les données lues à part (activité, économies, équipements) gardent leurs dernières valeurs une heure.
- **Liste des équipements** : lue au démarrage de l'intégration, avec la liste des passerelles ; un nouvel équipement apparaît au prochain démarrage ou rechargement. L'état d'un équipement piloté est lu directement, plus souvent.
- **Diagnostics** : téléchargeables depuis la page de l'intégration, sans vos identifiants ni le nom de l'installation. La partie `client › requests` compte, pour chaque API d'ecojoko depuis le dernier démarrage, les requêtes du sondage (`poll`) et des services appelés par les cartes ou les automatisations (`service`), leur nombre moyen par heure et les secondes entre les dernières requêtes (`seconds_between_requests`, juste dès la deuxième requête, contrairement à la moyenne).
