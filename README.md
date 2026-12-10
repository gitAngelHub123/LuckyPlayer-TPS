# Lucky Player — Borderlands: The Pre-Sequel

**[English](#english) · [Español](#español)**

---

## English

A mod for **Borderlands: The Pre-Sequel** made with the [willow2 Python SDK](https://github.com/bl-sdk/willow2-mod-manager).

### Features
- **Each boss drops ALL its legendary loot, guaranteed, in one kill:** one of each unique item the boss can drop (Bosun → Cryophobia + IVF, Ned and Kelly → Black Snake + Striker...) plus one item from each of its legendary pools (class mod, shield, grenade...), never the same item twice. The loot is read live from the game data. Bosses without their own loot drop a random legendary. Always on top of the normal loot.
- **Boss list checked against every map of the game and DLCs** (59 map packages): Deadlift, Bosun, Red Belly, Felicity/Rampant, Zarpedon, The Sentinel, Iwajira, Raum-Kampfjet, Ned and Kelly, Bruce McCloud, Tork Dredger, Eghood, Nel, Lazlo, Flameknuckle, the Claptastic Voyage bosses, the Holodome and more. Common enemies (Bosun's crew, regular kraggons, elementals) are not treated as bosses.
- **Extra loot in chests (On by default):** every chest with weapons also drops a legendary weapon. Slot machines are not affected.
- **Backpack +200 slots (On by default):** stacks with the SDU upgrades you buy at the black market.
- **Speed multiplier:** 1x to 3x (default 2x).
- **Jump multiplier:** 1x to 3x (default 3x).
- **Mission XP multiplier:** 0.1x to 5x (default 5x).
- **General XP multiplier:** everything except missions, 1x to 10x (default 1x).
- **Golden keys:** a button that adds 1 to 100 golden keys to your profile.
- **Get unstuck button:** takes you to the last New-U station you passed.
- **Every feature has its own On/Off switch.** When a feature is Off, the mod does not touch that part of the game.

All options are in the **Mods** menu on the main menu (Spanish or English: set "Idioma / Language" at the top, then close and reopen the menu).

### Installation
1. Install the [willow2 SDK](https://bl-sdk.github.io/willow2-mod-db/) (v3.8 or newer) for The Pre-Sequel.
2. Copy `LuckyPlayer.sdkmod` into the game's `sdk_mods` folder.
3. Start the game, open **Mods** on the main menu and enable **Lucky Player**.

**Linux / Steam Deck:** the SDK needs the Windows version of the game. In Steam → Properties → Compatibility, force **Proton**, and add this launch option:
```
WINEDLLOVERRIDES="ddraw=n,b" %command% -nostartupmovies
```
`-nostartupmovies` avoids a black screen at startup on Proton. If the game still stays black or mouse clicks don't work in menus, set the display mode to **borderless window**.

### Notes
- Recommended for offline / single-player.
- Turning the backpack option off doesn't delete items, but you can't pick up more until you free space.
- Uninstall: delete `LuckyPlayer.sdkmod`. The mod does not modify your save by itself, but anything you picked up stays in it.

### Changelog
**1.0.3**
- Common Opha enemies (Normal, Heavy, Badass) no longer count as bosses; only the Opha boss drops legendary loot.

**1.0.2**
- Fixed: the real final boss (the Sentinel and the Empyrean Sentinel, also their raid versions) was not detected, so it dropped no extra loot. Now both phases drop their legendary loot and always at least one legendary weapon. Its faces, black hole and summoned Guardians don't count as bosses.

**1.0.1**
- The boss before the final one (Opha) now always drops at least one legendary weapon, on top of its own legendary loot (before, it could drop only a grenade, shield, class mod and relic).

**1.0.0**
- First release for The Pre-Sequel, based on Lucky Player 1.2.2 for Borderlands 2.

---

## Español

Mod para **Borderlands: The Pre-Sequel** hecho con el [SDK de Python willow2](https://github.com/bl-sdk/willow2-mod-manager).

### Qué hace
- **Cada jefe suelta TODO su botín legendario, asegurado y de una vez:** uno de cada objeto único que puede soltar (Bosun → Cryophobia + IVF, Ned y Kelly → Black Snake + Striker...) más uno de cada bolsa legendaria que tenga (class mod, escudo, granada...), sin repetir. El botín se lee en vivo de los datos del juego. Los jefes sin botín propio sueltan una legendaria al azar. Siempre además de su botín normal.
- **Lista de jefes revisada contra todos los mapas del juego y los DLC** (59 paquetes de mapas): Deadlift, Bosun, Red Belly, Felicity/Rampant, Zarpedon, la Sentinel, Iwajira, Raum-Kampfjet, Ned y Kelly, Bruce McCloud, Tork Dredger, Eghood, Nel, Lazlo, Flameknuckle, los jefes de Claptastic Voyage, el Holodome y más. Los enemigos comunes (la pandilla de Bosun, los kraggons normales, los elementales) no cuentan como jefes.
- **Extra loot en cofres (viene encendido):** cada cofre con armas suelta además un arma legendaria. No afecta a las tragaperras.
- **Mochila +200 espacios (viene encendido):** se suma a las mejoras SDU que compras en el mercado negro.
- **Multiplicador de velocidad:** de 1x a 3x (viene en 2x).
- **Multiplicador de salto:** de 1x a 3x (viene en 3x).
- **Experiencia recibida por misión:** de 0,1x a 5x (viene en 5x).
- **Multiplicador de experiencia en general:** todo menos misiones, de 1x a 10x (viene en 1x).
- **Llaves doradas:** un botón que añade de 1 a 100 llaves doradas a tu perfil.
- **Botón Destrabarse:** te lleva a la última estación New-U por la que pasaste.
- **Cada función tiene su propio interruptor On/Off.** Apagada, el mod no toca esa parte del juego.

Todo se ajusta desde **Mods** en el menú principal (en español o inglés: opción "Idioma / Language" arriba de todo; luego cierra y vuelve a abrir el menú).

### Instalación
1. Instala el [SDK willow2](https://bl-sdk.github.io/willow2-mod-db/) (v3.8 o superior) para The Pre-Sequel.
2. Copia `LuckyPlayer.sdkmod` en la carpeta `sdk_mods` del juego.
3. Abre el juego, entra a **Mods** en el menú principal y activa **Lucky Player**.

**Linux / Steam Deck:** el SDK necesita la versión de Windows del juego. En Steam → Propiedades → Compatibilidad, fuerza **Proton** y agrega esta opción de lanzamiento:
```
WINEDLLOVERRIDES="ddraw=n,b" %command% -nostartupmovies
```
`-nostartupmovies` evita la pantalla negra al abrir el juego con Proton. Si igual queda en negro o los clics no funcionan en los menús, pon el modo de pantalla en **ventana sin bordes**.

### Notas
- Recomendado para jugar sin conexión / un jugador.
- Si apagas la mochila no se borra nada, pero no podrás recoger más cosas hasta liberar espacio.
- Desinstalar: borra `LuckyPlayer.sdkmod`. El mod no modifica tu partida por sí mismo, pero lo que recojas se queda en ella.

### Cambios
**1.0.3**
- Los Opha comunes (Normal, Heavy, Badass) ya no cuentan como jefes; solo el jefe Opha suelta botín legendario.

**1.0.2**
- Arreglado: el jefe final de verdad (la Sentinel y la Sentinel Empírea, también sus versiones raid) no se detectaba, así que no soltaba botín extra. Ahora sus dos fases sueltan su botín legendario y siempre al menos un arma legendaria. Sus caras, el agujero negro y los Guardianes que invoca no cuentan como jefes.

**1.0.1**
- El jefe anterior al final (Opha) ahora suelta siempre al menos un arma legendaria, además de su propio botín legendario (antes podía soltar solo granada, escudo, class mod y reliquia).

**1.0.0**
- Primera versión para The Pre-Sequel, basada en Lucky Player 1.2.2 de Borderlands 2.

---

MIT License © 2026 Angel
