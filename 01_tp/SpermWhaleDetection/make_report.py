# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Pt, Inches
import os

doc = Document()
style = doc.styles['Normal']
style.font.name = 'Calibri'
style.font.size = Pt(11)

def h(text, level=1):
    doc.add_heading(text, level=level)

def p(text):
    doc.add_paragraph(text)

def bullet(text):
    doc.add_paragraph(text, style='List Bullet')

doc.add_paragraph('Rapport - Detection de clics de cachalot', style='Title')
p('Enregistrements : HYDRO7.wav et HYDRO8.wav (hydrophones, 48 kHz, 300 s).')
p('Projet pratique partie A. Date : 14 decembre 2026.')

h('1. Objectif', 1)
p("Concevoir un systeme robotise de surveillance de la vie marine. Il doit detecter et localiser des cachalots a partir de leurs clics caracteristiques, dans un milieu sous-marin bruite, avec reflexions multiples et conditions variables.")

h('2. Methode', 1)
p('Le traitement suit les etapes du plan de projet :')
bullet('Chargement des fichiers WAV. Les enregistrements multi-canaux sont moyennes pour obtenir un signal mono.')
bullet('Filtrage passe-haut a 5 kHz (Butterworth, ordre 4) pour attenuer le bruit basse frequence. Les clics de cachalot se situent plutot entre 5 et 30 kHz.')
bullet('Normalisation de l amplitude (valeur maximale = 1).')
bullet('Detection de pics au-dessus d un seuil (0.35), avec intervalle minimal de 20 ms entre deux clics pour ecarter les echos.')
bullet('Selection des 5 clics les plus forts (par amplitude absolue).')
bullet('Analyse temporelle et frequentielle : forme d onde, FFT, spectrogramme.')
bullet('Seuil adaptatif base sur le RMS local (fenetre de 1 s) pour les enregistrements a bruit variable.')
bullet('Cross-correlation entre clics et entre hydrophones pour verifier qu il s agit du meme evenement.')
bullet('Localisation par difference de temps d arrivee (TDOA) entre deux hydrophones.')
bullet('Clustering des clics (KMeans, k=3) sur le temps, l amplitude et la frequence dominante.')
bullet('Classification automatique clic direct vs echo (RandomForest) a partir de 6 caracteristiques du signal.')

h('3. Resultats', 1)
p('Apres filtrage passe-haut et seuil a 0.35 :')
tbl = doc.add_table(rows=3, cols=4)
tbl.style = 'Light Grid Accent 1'
hdr = tbl.rows[0].cells
for i, t in enumerate(['Fichier', 'Frequence', 'Clics directs', 'Echos']):
    hdr[i].text = t
row = tbl.rows[1].cells
row[0].text = 'HYDRO7.wav'; row[1].text = '48 kHz'; row[2].text = '136'; row[3].text = '227'
row = tbl.rows[2].cells
row[0].text = 'HYDRO8.wav'; row[1].text = '48 kHz'; row[2].text = '9'; row[3].text = '12'

p('')
p('Les 5 clics les plus forts de HYDRO7 se situent aux temps : 219.85 s, 249.67 s, 10.02 s, 200.71 s, 199.75 s.')
p('Les 5 clics les plus forts de HYDRO8 se situent aux temps : 186.46 s, 89.16 s, 187.20 s, 115.41 s, 88.72 s.')

for f in ['HYDRO7.wav_raw.png', 'HYDRO7.wav_classified.png', 'HYDRO7.wav_top5.png',
          'HYDRO7.wav_click1.png', 'HYDRO7.wav_filter.png', 'HYDRO7.wav_clusters.png',
          'HYDRO8.wav_classified.png', 'HYDRO8.wav_clusters.png']:
    path = os.path.join('outputs', f)
    if os.path.exists(path):
        doc.add_picture(path, width=Inches(6.2))
        doc.add_paragraph(f, style='Caption')

h('4. Discussion', 1)

h('4.1 Filtres', 2)
p("Un seuil fixe sur l amplitude supprime le bruit faible mais laisse passer les reflexions (echos) qui depassent le seuil. Le filtrage passe-haut a 5 kHz retire le bruit basse frequence (vagues, moteurs) sans toucher aux clics, qui sont larges bandes. Pour mieux separer clic direct et echo, on peut aussi comparer plusieurs seuils et plusieurs filtres (passe-bande 5-30 kHz) et garder celui qui donne le moins de faux positifs sur un extrait annote.")

h('4.2 Seuil adaptatif', 2)
p("Sur un enregistrement de 5 minutes, le bruit de fond varie (passage de bateau, vagues). Un seuil fixe manque des clics dans les passages bruyants ou cree des faux positifs dans les passages calmes. Le seuil adaptatif (RMS local multiplie par 3, plancher a 0.35) suit le bruit et rend la detection plus robuste. C est utile pour des deploiements longue duree sans recalibrage manuel.")

h('4.3 Localisation par TDOA avec 2 hydrophones', 2)
p("Deux hydrophones separes d une distance connue d enregistrent le meme clic avec un delai delta_t. La difference de distance parcourue est v * delta_t (v = 1500 m/s dans l eau). Cela definit une hyperbole de positions possibles. Avec 2 hydrophones on obtient seulement une ligne de position. Il faut 3 hydrophones (ou plus) pour obtenir une position 2D, et 4 pour une position 3D. Il faut aussi une synchronisation d horloge precise et une frequence d echantillonnage suffisante pour resoudre le delai.")

h('4.4 Trains de clics et clustering', 2)
p("Les clics d un meme cachalot forment des trains reguliers. L intervalle entre clics (ICI) est lie a la taille et a la profondeur de l animal. Le clustering sur le temps, l amplitude et la frequence dominante regroupe les clics par evenement ou par individu. On peut ensuite calculer l ICI moyen par train et chercher des motifs (regularite, amplitude, contenu frequentiel).")

h('4.5 Classification automatique', 2)
p("Un classifieur RandomForest distingue clic direct et echo a partir de 6 caracteristiques : RMS, taux de passage par zero, pic, frequence dominante, centre spectral, largeur de bande. Sur HYDRO7 le rapport de classification est sauvegarde dans outputs/HYDRO7.wav_classification.txt. On peut etendre a la classification par espece ou par individu en ajoutant des donnees annotees.")

h('5. Conclusion', 1)
p("La chaine de traitement detecte et analyse les clics de cachalot de bout en bout : filtrage, normalisation, detection, filtrage des echos, selection des clics forts, analyse temps-frequence, seuil adaptatif, cross-correlation, TDOA, clustering et classification. HYDRO8 presente moins de clics (9 apres filtrage), ce qui limite la localisation croisee. Pour ameliorer, il faudrait utiliser un seul canal de HYDRO8 (canal 1, plus riche) ou revoir le placement des hydrophones.")

h('6. Code', 1)
p("Le module sperm_whale.py contient toutes les fonctions. Le notebook analysis.ipynb reproduit l analyse pas a pas. Lancer : python sperm_whale.py")

doc.save('rapport.docx')
print('rapport.docx written')
