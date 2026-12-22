# Silent Mic v3 : dimensionnement acoustique (modèle 1D)

Statut : **estimation de modèle**, non mesurée. Le banc (étape 6) recale le modèle.

Commande : `python acoustics/tmm.py --sweep v3-A` (paramètres dans `acoustics/params.json`, contrôle analytique par `--selfcheck`).

## Résultat

| | v2-compact | v3-A |
|---|---|---|
| Atténuation voix, fuite nominale 0,2 x 30 mm | 6,6 dB(A) (6 à 14 selon le coussin) | **20,8 dB(A)** |
| Pire bande | 100 Hz, +2 dB | 100 Hz, 0 dB |
| Perte de charge à 0,2 / 0,3 L/s | 2 / 5 Pa | 46 / 80 Pa |
| Niveau au micro, voix normale, crête | 124 dB SPL | 154 dB SPL (limite DJI : 120) |

## Ce que le modèle dit

1. **Le v2 fuit surtout par la paroi souple du coussin** (30 mm de mousse à mémoire de forme). L'évent n'est pas son point faible. Son résultat dépend d'une raideur de coussin inconnue : la mesure du v2 sur banc est la meilleure donnée de recalage.
2. **Le v3 tient par trois choix** : cavité de 130 cm³, conduit de 48 mm² (4,5 x 10,7) sur 200 mm à extrémités évasées, joint ferme avec 3 mm de paroi souple exposée.
3. **Le joint visage décide de tout** :

   | Jeu du joint | Fuite locale 30 mm | Tout le périmètre |
   |---|---|---|
   | 0 | 23,0 dB(A) | 23,0 dB(A) |
   | 0,2 mm | 21,8 | 12,2 |
   | 0,5 mm | 9,4 | -5,0 |
   | 1,0 mm | -2,2 | -11,7 |

4. **Compromis confort / atténuation** : 42 mm² donne 21,8 dB(A) pour 67 Pa ; 54 mm² donne 19,8 dB(A) pour 40 Pa. 48 mm² est retenu (46 Pa).
5. **Volume** : 170 cm³ gagnerait 2,4 dB(A) mais agrandit l'objet. 90 cm³ en perd 3.

## Risque principal : saturation du micro

Plus la cavité est étanche, plus la pression y monte. Le modèle (source à débit constant, hypothèse pessimiste sous 300 Hz) prévoit plus de 140 dB SPL dans le v3, au-delà des 120 dB du DJI Mic Mini 2. Le chiffre réel est probablement plus bas (souplesse des joues, effort vocal réduit), mais l'écart est trop grand pour l'ignorer.

- Mesure à faire en premier : enregistrer dans le v2 à voix normale et douce, regarder l'écrêtage.
- Parade envisagée, absente de la CAO actuelle (vérifié le 21 décembre 2026) : un **pod tampon** (le DJI enfermé derrière une membrane rigide de 0,4 à 0,6 mm, -25 à -35 dB à plat sous sa résonance, estimation de plaque encastrée). Il ne s'imprime que si la mesure le justifie.


### Mesure du 21 décembre 2026 : la voix voisée sature, le chuchotement passe

Cinq prises de Clément sur l'appareil v17, DJI relié au Mac en Bluetooth mains libres (16 kHz), transcrites par Whisper large-v3-turbo. Copies dans `bench/sessions/2026-12-21-bluetooth/` (hors Git).

![Formes d'onde et spectres des prises](img/v3-prises-2026-12-21.png)

| Prise | Ce que Whisper comprend | Après filtre (coupe-bas 300 Hz, ou égalisation calée sur la prise à l'air libre) |
|---|---|---|
| Hors de l'appareil, voix normale | tout | sans objet |
| Dans l'appareil, chuchoté | presque tout (2 erreurs sur 19 mots) | tout |
| Dans l'appareil, voix normale | quelques mots, sens perdu | pas mieux |
| Dans l'appareil, voix forte | rien | rien |
| Dans l'appareil, voix normale, sans bonnette | rien | rien |

Faits mesurés : dans l'appareil, la bande 50-200 Hz dépasse la bande 3,2-6,4 kHz de 44 dB (10 dB à l'air libre ; le modèle annonçait 46). La voix voisée sort en onde presque carrée à la hauteur de la voix (environ 90 Hz), collée au maximum, formants disparus (kurtosis 2,2 à 2,9 contre 15,9 à l'air libre). Voix forte et voix normale ont le même niveau enregistré à 1,3 dB près : la chaîne limite. Plus la voix est forte, moins elle est comprise : signature d'une saturation. Un filtre appliqué après coup ne rattrape rien : l'information est détruite avant le Mac. La bonnette et le Bluetooth seul sont hors de cause (prise à l'air libre parfaite par le même lien).

Non établi : le maillon qui sature (capsule, limiteur du DJI ou codec Bluetooth privé de bits dans les aigus). Une prise par le récepteur USB-C, gain au minimum, tranche. Conséquence de conception : les graves doivent être retirés avant le micro, pas après. La direction de la sortie de l'évent n'y change rien (à 90 Hz la pression est la même partout dans la chambre) ; laisser sortir les graves soulagerait le micro mais les rendrait audibles dehors. Pistes : usage à voix basse (à mesurer), chaîne propre et filtre, atténuateur acoustique devant le micro (poche fermée derrière une paroi mince : environ 20 dB pour 20 mm de diamètre, 0,4 mm de PLA et 1 cm³ de poche, ordre de grandeur non prototypé).

### Capsule d'essai autour du micro (21 décembre 2026)

Décision de Clément : une solution matérielle d'abord, qui marche aussi en Bluetooth direct (pas de récepteur imposé). Son doute : l'enfermement créerait une réverbération, qu'une paroi devant le micro ne retirerait pas. Deux contrôles sur ses prises (`bench/sim_saturation.py`, autocontrôle `--selfcheck`).

**Aucun écho mesurable.** Temps équivalent pour qu'un son perde 60 dB, entre 1 et 4 kHz : 24 à 25 ms dans l'appareil (chuchoté, voix normale, voix forte), 41 ms à l'air libre, dans la pièce. La mesure ne descend pas sous une trentaine de millisecondes : les sons s'éteignent dans l'appareil au moins aussi vite que dehors. C'est attendu : la chambre fait 6 cm, un aller-retour du son y prend 0,3 ms, et une réverbération ne gêne la parole qu'au-delà de quelques dizaines de millisecondes. Ce que l'enfermement crée, c'est de la pression : la bouche pousse de l'air dans 0,2 litre fermé au lieu de l'air libre, et à 90 Hz cette pression est partout la même dans la chambre.

**La panne se rejoue sans écho.** On part de la prise à l'air libre, micro tenu près de la bouche. On y ajoute seulement la surpression des graves d'une petite cavité fermée (12 dB par octave sous 480 Hz, recalé sur les bandes 200 à 1 600 Hz mesurées), le plafond du micro, puis le codec de la liaison mains libres (mSBC).

| Chaîne simulée | Ce que Whisper comprend |
|---|---|
| Air libre, telle quelle | tout |
| Surpression et plafond, crêtes 17 dB trop hautes | phrase déformée |
| Crêtes 29 dB trop hautes | quelques mots, sens perdu : comme la vraie prise à voix normale |
| Crêtes 35 dB trop hautes | rien : comme la vraie prise à voix forte |
| 29 dB trop hautes, atténuateur de 10 ou 15 dB devant le micro | des erreurs restent |
| 29 dB trop hautes, atténuateur de 20 ou 30 dB devant le micro | tout, sans aucun filtre logiciel |
| Les deux couvercles de la capsule, résonance comprise (22 dB à 3,1 kHz, 30 dB à 4,3 kHz) | tout (une faute sur le plus mince, à 29 dB) |

La surpression et le plafond suffisent donc à reproduire la panne, niveau par niveau. Le chuchotement, compris dans la même chambre avec les mêmes parois, le disait déjà : un écho ne dépend pas de la force de la voix, une saturation si. Limites de ce rejeu : plafond modélisé par un écrêtage dur, gain du micro supposé fixe, surcharge réelle encadrée (25 à 35 dB) et non mesurée.

**Principe de l'atténuateur.** Le micro entier est enfermé dans une petite boîte étanche. Sa face avant, mince, est le seul chemin du son : elle cède un volume C_m par pascal, la poche d'air autour du micro C_p = V / (ρc²), et la pression dans la poche vaut celle de la chambre multipliée par C_m / (C_m + C_p), à toute fréquence sous la résonance de la paroi (`acoustics/capsule.py`, différences finies vérifiées sur les plaques carrées de Timoshenko). Paroi de 29,4 × 29,4 mm, poche de 2,4 cm³ :

| Paroi | Bords encastrés | Bords articulés | Résonance | Fuite qui annule tout à 90 Hz |
|---|---|---|---|---|
| 0,6 mm | 14 dB | 6 dB | 1,9 kHz | trou de 0,27 mm |
| 0,8 mm | 21 dB | 10 dB | 2,5 kHz | 0,22 mm |
| **1,0 mm** | 26 dB | 15 dB | 3,1 kHz | 0,18 mm |
| 1,2 mm | 31 dB | 19 dB | 3,7 kHz | 0,16 mm |
| **1,4 mm** | 35 dB | 22 dB | 4,3 kHz | 0,14 mm |

Les bords réels sont entre les deux (paroi de 2,4 mm, monobloc avec la face mince) : compter environ 22 dB pour 1,0 mm et 30 dB pour 1,4 mm, à recaler sur la première prise. Deux points durs : la résonance, qui limite les aigus au-dessus d'elle, et l'étanchéité. Une fuite entre la chambre et la poche laisse repasser les graves, ceux qu'on veut retirer : le joint doit être fermé à mieux qu'un trou de 0,15 mm, d'où le ruban adhésif, qu'aucun joint mousse ne remplace ici.

![Coupe de la capsule d'essai](img/v3-capsule-essai.png)

**Pièce** (`cad/capsule_essai.py`, plateau `cad/out/v3-galet/print/capsule-essai.3mf` : 37 min, 17 g, sans support, plein). Un dos, dont le fond de 0,6 mm laisse l'aimant du micro tenir l'ensemble sur le disque d'acier, et deux couvercles dont le fond est la paroi mince : 1,0 mm (un trou dans la semelle de la patte) et 1,4 mm (deux trous). Joint à mi-bois, affleurant dehors, fermé par un tour de ruban adhésif lisse. Fermée : 34,2 × 34,2 × 16,4 ou 16,8 mm. Pas de bonnette : aucun souffle n'atteint le micro. Contrôles (`fit`) dans le corps v17 : 1,4 mm au moins du capot et de la coque (les deux arêtes avant verticales sont biseautées, sans quoi elles touchaient de 0,6 mm les bossages de vis situés devant le micro), sortie droite par la bouche sans rien rencontrer. La patte se finit par un bloc de 12 × 8 × 14 mm au milieu de la bouche, à 30 mm sous la crête du col (la bonnette : 33,5) : pouce et index d'adulte simulés le pincent par ses flancs et sortent la capsule sans toucher aucune pièce rigide. La première patte (21 décembre), plate et dans le plan de la face mince, était trop en avant : les doigts butaient contre le capot. Corrigée le 22 décembre, avant toute impression. L'entaille des deux mousses du fond (30,6 mm de large, jusqu'à 7,3 mm devant le centre) est trop juste de 2 mm par côté et de 3 mm vers l'avant : à recouper aux ciseaux.

**Montage.** Micro allumé et relié, sans bonnette, dans le dos, face aimantée contre le fond. Couvercle à deux trous dessus, patte du côté du haut du micro. Un tour de ruban de 12 à 15 mm centré sur le joint, lissé à l'ongle, sans pli, fin recouvrant le début de 15 mm ; ne pas couvrir le centre de la face mince. Capsule posée contre le disque, par la bouche, patte vers soi.

**Essai.** Mêmes prises que le 21 décembre (chuchoté, voix basse, voix normale), d'abord avec le couvercle de 1,4 mm, puis celui de 1,0 mm. La différence de niveau du chuchotement avec et sans capsule, bande par bande, donne l'atténuation réelle ; si elle manque dans les graves seulement, le ruban fuit.

Non vérifié : la tenue de l'aimant à travers 0,6 mm de PLA (le micro est aussi 1,6 mm plus haut sur le disque), la raideur réelle de la paroi imprimée, la place réelle de la capsule du micro derrière son boîtier, le seuil de saturation du DJI. Cette capsule est une éprouvette, pas la forme du produit : si le principe est confirmé, la poche s'intègre à la coque arrière, avec un vrai joint.

**Entrer et sortir le micro.** La capsule entière sort par la bouche comme le micro aujourd'hui. Le micro, lui, glisse dans le dos avec 0,4 mm de jeu par côté et en dépasse de 5 mm une fois le couvercle ôté, mais il faut décoller le ruban et en remettre à chaque recharge : acceptable pour trois prises, pas pour l'usage quotidien. Le produit demandera une ouverture à joint réutilisable. Micro sans son clip, son aimant amovible ni sa façade : il reste 1,3 mm de profondeur libre.

**Aimant : utile, pas nécessaire pour l'essai** (Clément, 22 décembre : poser simplement la boîte au fond). La mousse du fond entoure les 20 mm du bas de la capsule, et le corps rigide l'arrête après 3 mm vers l'avant et 2 mm de chaque côté (contrôlé dans la CAO). Le ruban, lui, doit faire le tour complet du joint : deux morceaux laisseraient une fuite, et les graves repasseraient.

**Régler le gain à la place ? Peu probable que ça suffise, pas exclu.** Manuel DJI Mic Mini 2 v1.0 (avril 2026) : la molette du récepteur règle le volume du récepteur, donc après l'émetteur où le son est déjà écrêté ; en Bluetooth direct, l'émetteur se relie à l'application DJI Mimo pour « ajuster des paramètres », sans dire si le gain en fait partie ; deux appuis sur le bouton marche activent ou coupent la réduction de bruit (voyant jaune = active), et la FAQ DJI la donne bloquée au niveau fort et sans coupe-bas dans ce mode. Le volume d'entrée du Mac agit encore plus tard. Le plafond mesuré tombe vers 115 à 119 dB SPL si la voix à l'air libre valait 88 à 92 dB au micro (hypothèse) : c'est la limite acoustique annoncée par DJI (120 dB), et le modèle en prévoit 136 dans la chambre. Un gain réglable ne sauverait donc la prise que si l'écrêtage est électronique. Contrôle gratuit : regarder dans Mimo si un gain existe, le mettre au minimum, refaire la prise à voix normale.

## Limites du modèle

- Cavité supposée uniforme : faux au-dessus d'environ 2,5 kHz (modes internes).
- Chemins sommés en puissance, pas de rayonnement des tissus ni du nez : sur une vraie personne, compter 3 à 8 dB de moins.
- Bandes 100 et 125 Hz du spectre de voix estimées (ANSI S3.5 commence à 160 Hz).
