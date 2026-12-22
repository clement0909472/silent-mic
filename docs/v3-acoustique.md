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

### Baisser la pression devant le micro : capuchon et boîte d'essai (21 et 22 décembre 2026)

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
| Deux parois avec leur résonance (22 dB à 3,1 kHz, 30 dB à 4,3 kHz) | tout (une faute sur le plus mince, à 29 dB) |

La surpression et le plafond suffisent donc à reproduire la panne, niveau par niveau. Le chuchotement, compris dans la même chambre avec les mêmes parois, le disait déjà : un écho ne dépend pas de la force de la voix, une saturation si. Limites de ce rejeu : plafond modélisé par un écrêtage dur, gain du micro supposé fixe, surcharge réelle encadrée (25 à 35 dB) et non mesurée.

**Principe de l'atténuateur.** Une paroi mince enferme un peu d'air devant le micro. Elle cède un volume C_m par pascal, la poche d'air C_p = V / (ρc²), et la pression dans la poche vaut celle de la chambre multipliée par C_m / (C_m + C_p), à toute fréquence sous la résonance de la paroi (`acoustics/capsule.py`, différences finies vérifiées sur les plaques carrées de Timoshenko). Une fuite laisse repasser les graves, ceux qu'on veut retirer : le joint se ferme au ruban, sur tout le tour.

**Capuchon : idée de Clément (22 décembre).** Le manuel DJI (v1.0, p. 5 et 10) ne montre qu'une entrée de son : dix trous sur 8 mm environ, au milieu de la tranche du haut, entre les deux trous où se clipse la bonnette ; en bas, seulement les contacts de charge. Le capuchon coiffe donc le haut du boîtier à la place de la bonnette et y enferme 1,1 cm³ d'air sous un toit mince de 21 × 12 mm. La boîte autour du micro entier ne sert plus que de témoin.

| Pièce | Bords encastrés | Bords articulés | Fuite qui annule tout à 90 Hz |
|---|---|---|---|
| **Capuchon, toit de 0,6 mm** (un trou dans la poignée) | 41 dB | 28 dB | trou de 0,10 mm |
| Capuchon, toit de 1,0 mm (deux trous) | 54 dB | 41 dB | 0,07 mm |
| Boîte v2, face de 2,4 mm et dos de 2,0 mm (v1 : 1,4 et 1,6 mm, 28 et 17 dB, jamais imprimée) | 38 dB | 25 dB | 0,12 mm |

La baisse réelle est entre les deux colonnes ; il en faut 20 à 30. Le petit toit résonne plus haut que la grande face (3,1 à 6,9 kHz contre 2,4 à 4,3 kHz), il colore donc moins la voix. En échange, sa poche est plus petite et supporte moins de fuite.

![Capuchon et boîte d'essai](img/v3-capuchon-essai.png)

**Pièces** (`cad/capsule_essai.py`, pleines, sans support). `print/essai-capuchon.3mf` : les deux capuchons et l'étrier, 40 min, 13 g (le remplissage ne change presque rien, les murs sont déjà pleins). `print/essai-boite.3mf` : la boîte en deux coques bord à bord, 20 min, 9 g, épaissie le 22 décembre après l'échec du capuchon et du scotch. Contrôles dans le corps v17 (`fit`) : capuchon et étrier passent à 1,1 mm du capot, à 0,36 mm de la plaque, et compriment la mousse du fond de 0,4 cm³ sans découpe ; pouce et index d'adulte simulés prennent le bloc et sortent le micro sans rien toucher. La boîte v2 passe à 3,4 mm du capot et 0,2 mm de la coque (0,4 mm dans le corps client), et comprime la mousse du fond (2,0 cm³, 0,2 dans le corps client), sans découpe. Toit imprimé en pont de 12 mm : couverture relue dans le G-code, 96 % sur la couche de pont puis 100 % sur chacune des suivantes.

**Dans la variante client aussi** (contrôle du 22 décembre, `SILENT_MIC_VARIANT=client ... fit`) : mêmes pièces, 3 mm de jeu au bloc avant et à la coque, sortie par la bouche libre, doigts compris. Le capuchon ne demande donc aucune modification du corps client.

**Version 2 (22 décembre), après le premier montage de Clément.** La première s'ajustait mal : capuchon imprécis, patte qui glisse, micro libre d'avant en arrière, rien pour l'ouvrir. Cause : la fiche DJI (28,58 × 28,04 × 13,52 mm, réf. DMMT02, bien le Mic Mini 2) ne donne que l'encombrement, et la forme avait été estimée sur un dessin en perspective (corps de 27,4 mm, coins de 8 mm). DJI ne publie pas de plan coté pour accessoires (page de téléchargement du produit relue le 22 décembre). La page 17 du manuel montre le micro exactement de face : contour relevé au trait et calé sur les cotes de la fiche, à 0,1 mm près environ. Le corps fait en fait 28,0 mm de large, ses coins sont plus carrés, la grille dépasse de 0,5 mm et les boutons aussi.

- **Capuchon** : intérieur au vrai contour, 0,2 mm de jeu, quatre nervures fines qui s'écrasent et suppriment le jeu d'avant en arrière.
- **Étrier** : berceau à 0,25 mm du micro, crochets de 1,6 mm à dessous en pente de 20° qui rattrapent 0,25 mm de jeu et serrent, languettes à écarter pour ouvrir. Maintien d'avant en arrière (demande de Clément) : lèvre de 1,2 mm devant, bourrelet de 0,3 à 0,5 mm derrière (le disque d'acier touche le dos du micro, une vraie lèvre l'en éloignerait), et quatre nervures qui pincent les flancs de 0,2 mm, franchies en poussant le micro. Fenêtre sur les deux boutons, au fond d'un creux de 7,5 mm de rayon : ils ne sont plus qu'à 0,5 mm sous le bord.
- **Tenue** (poutre lue sur les vraies sections, `arms()` ; le premier calcul supposait le bras plein et surestimait celui des boutons) : 5 à 6,5 N pour ouvrir un bras, 25 à 33 MPa dans le PLA à ce moment, 22 N de traction avant décrochage. DJI donne 10 N pour l'aimant de sa pince. Imprimé à plat, sans support (la bande devant la fenêtre est un pont de 17 mm). Il remonte le micro de 0,8 mm sur les nervures de la v17, de rien dans la variante client.
- **Encore supposé** : l'arrondi des arêtes d'avant en arrière, invisible de face (au moins 1 mm).

**Montage.** Régler l'anti-bruit d'abord : son voyant sera caché (commande et limites en Bluetooth plus bas). Enfoncer le capuchon jusqu'à la butée ; s'il force dans l'épaisseur, retirer la façade aimantée du micro. Un tour complet de ruban de 10 à 12 mm sur le bas du capuchon et le boîtier, sans pli, arrêté juste avant les boutons. Glisser l'étrier par-dessous, fenêtre côté boutons, jusqu'aux deux clics ; pour l'ouvrir, écarter les deux languettes du haut. Pas de bonnette. Contrôle d'étanchéité avant montage : le capuchon posé sur la paume et aspiré doit coller à la peau.

**Support final, d'un seul bloc, en PLA (22 décembre, `cad/support_micro.py`) : suspendu, ne pas l'imprimer.** L'essai au scotch, plus bas, montre que fermer la grille ne suffit pas. Clément veut la version finale tout de suite, sans acheter de PETG, pour une pièce manipulée chaque jour : il n'a pas de boîtier de charge et allume le micro par un appui de 2 à 3 secondes. Rien n'y plie : le néoprène adhésif de 1,5 mm qu'il a déjà fait le ressort et l'étanchéité, plus de ruban ni de pièce à clipser.

![Support d'un seul bloc](img/v3-support-micro.png)

- **Geste** : pincer le micro par ses deux faces, le poser sur la cale (4,5 mm de néoprène), l'enfoncer de 1,2 mm, le glisser droit jusqu'au ras du dos, relâcher. Il remonte derrière une lèvre de 1,1 mm, contre une butée dure, et presse l'anneau autour des dix trous. L'anneau n'est jamais frotté. Pour le ressortir, enfoncer et tirer. Une entrée en basculant, comme une pile, a été simulée et écartée : le micro est trop épais (13,5 mm) pour pivoter dans un cadre de 27,5 mm.
- **Boutons** : le flanc est ouvert, on les presse directement.
- **Son** : poche de 2,7 cm³, membrane de 20 × 12 × 0,6 mm imprimée contre le plateau. Baisse calculée de 25 à 36 dB, flancs du joint compris. Une butée dure est nécessaire : tenu par la mousse seule, le micro ferait piston et ne gagnerait que 17 dB environ.
- **Contrôles** (`support_micro.py`, `fit`) : entrée du micro sans toucher le plastique, sortie par la bouche libre, deux doigts d'adulte sans contact rigide. Dans le corps client : 2,8 mm de la coque, 5,1 mm du bloc avant, micro à sa place nominale. Dans la v17, les nervures du fond le remontent de 4,2 mm : l'aimant y prend moins bien.
- **Impression** : `print/support-micro.3mf`, façade contre le plateau, sans support, 27 min, 8 g, avec le gabarit du néoprène. Le montant derrière les boutons est un pont.
- **Néoprène** : suivre le gabarit au cutter trois fois ; un anneau collé dans la gorge du haut, les trois chutes centrales empilées dans le logement du bas (un bout de ruban lisse dessus aide le micro à glisser).

Non vérifié : force réelle du néoprène (l'effort pour enfoncer le micro et la pression sur l'anneau en dépendent), sa tenue dans le temps, l'étanchéité de l'anneau, le geste en main.

**Essai.** Mêmes phrases que le 21 décembre : chuchoté, voix basse, voix normale, anti-bruit coupé, puis voix normale anti-bruit actif. La différence de niveau du chuchotement avec et sans capuchon, bande par bande, donne l'atténuation réelle ; si elle manque dans les graves seulement, le ruban fuit.

**Prises du 22 décembre avec le capuchon version 1 : aucun effet, mais l'essai ne juge pas le principe.** Quatre prises de 8 s (`bench/sessions/2026-12-22-capuchon/`, non versionné).

| Prise | Crête | Graves (50-400 Hz) moins aigus (800-6400 Hz) | Whisper |
| --- | --- | --- | --- |
| Bluetooth, capuchon, voix normale | 0 dBFS | 26 dB | incompréhensible |
| Bluetooth, capuchon, voix basse | 0 dBFS | 19 dB | presque toute la phrase |
| USB-C, anti-bruit actif, sans capuchon, voix normale | 0 dBFS | 29 dB | l'essentiel de la phrase |
| USB-C, anti-bruit actif, capuchon, voix normale | 0 dBFS | 29 dB | rien |
| Rappel du 21, Bluetooth, voix normale, bonnette | 0 dBFS | 28 dB | incompréhensible |
| Rappel du 21, à l'air libre | -7 dBFS | 10 dB | tout |

Avec les 28 dB calculés, les crêtes seraient tombées une dizaine de dB sous le plafond (`sim_saturation.py`, excès de 17 dB) ; elles y sont encore, et les graves sont au même niveau à 2 dB près. Le capuchon n'a donc presque rien retiré. Clément l'explique par son mauvais ajustement, et c'est cohérent : une fuite de 0,1 à 0,2 mm suffit à tout annuler. Une autre entrée de son dans le micro donnerait le même résultat, l'essai ne les sépare pas. L'anti-bruit n'enlève pas la saturation ; il nettoie surtout les silences (-61 à -69 dBFS contre -43 à -55 en Bluetooth). Son effet propre n'est pas isolé : les deux prises USB-C l'avaient, aucune ne l'avait coupé.

**Essai suivant, avant d'imprimer le support final : trois couches de ruban d'électricien collées directement sur les dix trous.** Pas de fuite possible sur un ajustement, et le ruban ne fléchit que sur des trous d'environ 1,4 mm : 27 à 67 dB calculés pour trois couches selon le volume intérieur du micro, inconnu (`capsule.py`). Clément n'a pas de ruban d'électricien : du scotch ou du ruban d'emballage fait aussi bien (26 dB au moins pour trois couches, même calcul). À défaut, le néoprène adhésif : étanche, mais assez mou pour s'enfoncer dans les trous (6 à 35 dB selon sa raideur et le volume intérieur), donc un échec avec lui ne prouverait rien. Pas le VHB 5952 du coussin : 15 à 49 dB calculés, mais collage prévu pour être définitif, sa gomme peut rester dans la grille. Si la voix redevient claire, le principe est prouvé et un simple autocollant peut remplacer le support. Si la saturation reste, le son entre ailleurs que par la grille et le support final ne servirait à rien.

**Essai fait le 22 décembre à 16 h 13 : cinq couches de scotch, aucun effet.** USB-C, anti-bruit actif, dans l'appareil (`bench/sessions/2026-12-22-scotch/`, non versionné). Voix normale : bandes de 50 Hz à 6,4 kHz à 3 dB près de la prise du 21 sans bonnette, voyelles aplaties en créneaux à 100 Hz, rien de compris. Voix faible : elle touche encore le plafond, phrase à moitié comprise. Le calcul promettait 21 dB au moins, aigus compris ; aucune bande n'a baissé. Le son atteint donc la capsule autrement que par la grille (jointures du boîtier, dans une chambre où la pression est la même partout), ou le micro compense seul le niveau ; les prises ne départagent pas. Bonnette, capuchon et scotch : trois écrans sur la grille, trois fois rien. Piste abandonnée, support final compris.

**Piste suivante : mettre le micro là où la pression est déjà faible, dehors, contre la sortie de l'évent.** L'évent est déjà l'atténuateur voulu, sans joint à réussir, et il baisse la pression tout autour du micro, quelle que soit l'entrée du son. Modèle (`bench/sim_dehors.py`, non mesuré) : 137 dB SPL dans la chambre en voix normale, 82 dehors à 2 cm de la sortie (88 à 1 cm, 74 à 5 cm), pour un micro limité à 120. La prise à l'air libre du 21, filtrée comme à la sortie, avec 40 dB(A) de bureau et le codec Bluetooth, est transcrite presque sans faute jusqu'à 20 dB sous la voix normale. Non modélisé : souffle sur la grille (garder la bonnette, se décaler du jet), voix des voisins. Essai sans impression : micro tenu à la main ou au ruban, à 1 ou 2 cm de la sortie, voix normale puis basse. Si ça marche, le produit gagne une niche extérieure à la sortie : micro accessible pour l'allumer et le charger, sans passer par la bouche.

**Micro à la sortie d'air : refusé par Clément le 22 décembre** (écouter là où l'on veut justement ne rien laisser sortir). Il demande de comparer les causes possibles : micro inadapté ou gain, pression, forme.

| Cause possible | Ce qu'on sait | Effet calculé ou annoncé |
| --- | --- | --- |
| Sortie d'air trop petite | non : la pression vient des graves dans un petit volume fermé | sortie ×2 : 139 dB SPL au lieu de 137, isolation 20 dB(A) au lieu de 26 |
| Forme, caisse de résonance | non pour la forme (onde de 3,4 m à 100 Hz, extinction de 25 ms mesurée), oui pour le volume | volume ×2 : 130 dB SPL, isolation 32 dB(A) |
| Micro inadapté | cause la plus probable : 120 dB SPL au plus pour le DJI Mic Mini 2 | DJI Mic 3 : 126 dB à 1 % de distorsion, 130 à 10 %, et gain, coupe-bas et anti-bruit réglables en Bluetooth direct avec un téléphone (fiche et FAQ DJI) ; RØDE Wireless Micro : 135 dB, avec récepteur (fiche RØDE) |
| Micro mal isolé | ouvert : le scotch ne fermait que la grille | boîte complète (`print/essai-boite.3mf`, 20 min), 25 à 38 dB |

L'objectif est la voix basse, et elle est proche du but : 4 à 5 % des trames touchent le plafond contre 28 à 49 % en voix normale. Précédent : les masques de sténotypiste (Stenomask), micro dans une enceinte fermée sur la bouche, servent à la reconnaissance vocale ; le Steno SR Pro-1 a un volume de micro réglable. Avant la boîte ou l'achat, un essai départage : un son connu joué par le Mac à trois niveaux, DJI posé devant, avec puis sans scotch. Il dit si le DJI remonte seul son volume (alors isoler ne sert à rien) et si le son entre par le boîtier (alors la boîte a un sens).

**Décision de Clément le 22 décembre : essayer la boîte fermée d'abord, et chercher un micro tolérant mais abordable (le DJI Mic 3 est trop cher).** Deux marchés : 1) MVP, être compris par un agent IA, prix le plus bas ; 2) plus tard, voix assez bonne pour des réunions sans bruit autour. Le DJI devant le Mac n'est plus un préalable.

| Micro | Niveau maximal annoncé | Prix relevé | Verdict |
| --- | --- | --- | --- |
| BOYA mini 2, Hollyland LARK A1, DJI Mic Mini 2 | 120 dB SPL (LARK A1 : 128 dans un tableau du blog, 120 sur la fiche produit) | entrée de gamme | même plafond, rien à gagner seul |
| Sennheiser XS Lav USB-C (filaire) | 110 dB | 57 € | pire |
| Hollyland LARK MAX | 120 dB, 128 au gain minimum | 148 € le kit | trop cher |
| RØDE Wireless Micro | 135 dB | 118 à 152 €, deux émetteurs et récepteur | tolérant, trop cher, récepteur requis |
| Composant nu SPH8878LR5H-1 | 134 dB | environ 2 $ pièce, 9 $ sur carte SparkFun | piste du produit : exige notre propre électronique |

Conséquence : si la boîte marche, elle rend utilisable n'importe quel micro à 120 dB, pour 9 g de plastique ; sinon, le composant nu est la voie abordable. Le logiciel ne remplace ni l'un ni l'autre : coupe-bas et égalisation n'ont rien rattrapé en voix normale (tableau du 21 décembre), ils aident seulement quand la prise ne sature pas (chuchoté : de 2 erreurs à 0).

**Idée de Clément pour une V2 (22 décembre), pas maintenant : notre propre micro.** Un composant nu tolérant et notre électronique, spécialisés pour les niveaux élevés. L'appareil autorise des concessions ailleurs : il isole du bruit extérieur, et la bouche est toujours en face, à environ 2 cm. La voix piloterait aussi les LED. Point à garder : la tolérance vient du composant et d'un gain réglé bas avant la numérisation, le traitement ne fait que l'égalisation ensuite. La boîte scotchée est l'étape d'avant.

**Boucher les trous au doigt, hors de l'appareil : utile pour une seule question.** Si la voix devient très faible, le son n'entre que par là et le capuchon a un sens. Le doigt ne prédit pas la baisse : la chair est souple et laisse passer une partie des graves (3 à 25 dB de baisse selon sa raideur et le volume derrière les trous, ordre de grandeur), et hors de l'appareil le micro ne sature pas.

**Anti-bruit du DJI.** Il traite le son après le micro : il ne peut pas rendre ce que la saturation a détruit. Une fois la pression baissée, il peut aider ou au contraire prendre une voix faible pour du bruit, d'où la quatrième prise. Commande : le bouton marche (un appui selon la FAQ, deux selon le manuel p. 6), que la FAQ ne décrit qu'avec le récepteur DJI Mic Mini ; aucune source DJI ne dit qu'il marche en Bluetooth direct, et l'essai de Clément du 22 décembre n'a rien montré sur le voyant bleu. Ce voyant bleu ou vert, côté boutons, indique la liaison ; celui de l'anti-bruit est l'autre, au coin haut opposé (jaune = actif). Deux appuis sur le bouton d'appairage font passer du mode Bluetooth (bleu) au mode récepteur (vert) : refaire deux appuis pour revenir. Avec le récepteur mobile USB-C, seul son curseur O, L, H commande.

Non vérifié : la raideur réelle du toit, l'étanchéité du ruban, l'ajustement réel de la version 2 et l'absence d'autre entrée de son. Si le capuchon marche, le produit gagnerait à être d'un seul bloc (question de Clément) : capuchon et bras ensemble, imprimés couchés pour rester élastiques, crochets sous le micro, et un joint de néoprène autour des dix trous à la place du ruban. Le ruban interdit ce bloc aujourd'hui, il doit faire le tour. À imprimer alors en PETG, moins cassant que le PLA à force d'ouvertures.

**Régler le gain à la place ? Peu probable que ça suffise, pas exclu.** Manuel DJI Mic Mini 2 v1.0 (avril 2026) : la molette du récepteur règle le volume du récepteur, donc après l'émetteur où le son est déjà écrêté ; en Bluetooth direct, l'émetteur se relie à l'application DJI Mimo pour « ajuster des paramètres », sans dire si le gain en fait partie ; la FAQ DJI y donne la réduction de bruit bloquée au niveau fort et sans coupe-bas. Le volume d'entrée du Mac agit encore plus tard. Le plafond mesuré tombe vers 115 à 119 dB SPL si la voix à l'air libre valait 88 à 92 dB au micro (hypothèse) : c'est la limite acoustique annoncée par DJI (120 dB), et le modèle en prévoit 136 dans la chambre. Un gain réglable ne sauverait donc la prise que si l'écrêtage est électronique. Contrôle gratuit : regarder dans Mimo si un gain existe, le mettre au minimum, refaire la prise à voix normale.

## Limites du modèle

- Cavité supposée uniforme : faux au-dessus d'environ 2,5 kHz (modes internes).
- Chemins sommés en puissance, pas de rayonnement des tissus ni du nez : sur une vraie personne, compter 3 à 8 dB de moins.
- Bandes 100 et 125 Hz du spectre de voix estimées (ANSI S3.5 commence à 160 Hz).
