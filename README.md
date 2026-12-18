# Whalze - Le Waze des baleines

Maquette (prototype) d'un GPS anticollision pour cetaces. Les hydrophones detectent les baleines et les cachalots, l'IA embarquee classe les clics, et la station envoie une alerte courte aux bateaux du coin : « baleine a 2 km, ralentissez ».

## Equipe

Colin Chevalier, Lea Pouilleux, Manon Reny, Adam Beloucif. (Les Croustillants)

## Contenu du dossier

- `00_docs/` : documents de reference (voir ci-dessous).
- `01_tp/` : TP detection de clics de cachalot (Python) - code source uniquement, les fichiers wav sont dans le repo dedie.
- `02_prototype/` : prototype Rust (code source).
- `assets/` : icones, images et son d'alerte (domaine public).
- `docs/` : documents convertis en Markdown (hackathon, portfolio).

## Documents

- `docs/Hackathon_Observatoire_GBR.md` : sujet du hackathon "Concevoir l'Observatoire Marin du Futur", Grande Barriere de Corail, 16-18 decembre 2026.
- `docs/Portfolio_Open_Badge_Module_16.md` : portfolio Open Badge Module 16.

## Lancer la maquette (Rust)

```bash
cd 02_prototype/whalze
cargo build --release
cargo run
```

## TP detection de clics (Python)

Le TP complet (avec fichiers wav) est publie separement : https://github.com/Adam-Blf/sperm-whale-click-detection

Pour lancer le code localement :

```bash
cd 01_tp/SpermWhaleDetection
pip install -r requirements.txt
python sperm_whale.py
```

## Lien avec le projet LXP

Ce projet fait partie de la serie LXP (Learning eXperience Platform) :

- Part 1 - Maritime Autonomy and Underwater Vehicles : https://github.com/Adam-Blf/lxp-part-1
- Part 2 - Environmental Monitoring and Disaster Management : https://github.com/Adam-Blf/lxp-part-2
- Part 3 - Marine Environmental Pressures and Machine Learning : https://github.com/Adam-Blf/lxp-part-3
- Whalze - Le Waze des baleines (ce repo)

## License

MIT. See LICENSE.
