# Poach Everything — Python + Pygame

A small, asset-free, pseudo-3D forest hunting game. It uses a ray-cast first-person view and procedural graphics; it does not need HTML, Godot, external art, or an internet connection while playing.

## Run

You need Python 3 and Pygame installed. Open a terminal in this folder and run:

```bash
python -m pip install pygame
python main.py
```

On some Windows computers, use `py -m pip install pygame` and `py main.py` instead. If the school laptop blocks software installs, ask school IT/your teacher or use a personal computer; this project does not bypass school restrictions.

## Controls

- **WASD** (or arrow keys) to move; **mouse** or left/right arrows to look
- **Left click** or **Space** to shoot; **R** reloads
- Return to the tent clearing and press **E** to open the camp shop
- In the shop: **S** sells pelts, **U** buys the next rifle, **A** refills ammo
- **Esc** exits

The game is a single Python source file and has no separate asset files. The forest, animals, interface, and weapon are drawn by the program.
