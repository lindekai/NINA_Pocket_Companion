<p align="right"><b>🇬🇧 English</b> · <a href="README.de.md">🇩🇪 Deutsch</a></p>

# 🧱 3D-printable case

Two-part case for the LilyGO T-Display (52 × 26 × 6 mm) with a 1100 mAh LiPo battery (47 × 29 × 8 mm) underneath.

| File | Part | Size (L × W × H) |
|---|---|---|
| [`gehaeuse_unterteil.stl`](gehaeuse_unterteil.stl) | Shell for battery and board, opening for USB-C | 57.3 × 32.8 × 16.3 mm |
| [`gehaeuse_deckel.stl`](gehaeuse_deckel.stl) | Snap-on lid with display window and two flexible keys | 57.3 × 32.8 × 6.4 mm |

(*Gehäuse* = case, *Unterteil* = shell, *Deckel* = lid.)

<p align="center">
  <img src="../../docs/images/case/turntable.gif" width="49%" alt="Rotating render of the assembled case">
  <img src="../../docs/images/case/exploded.png" width="49%" alt="Exploded view: shell, LiPo battery, T-Display, lid">
</p>
<p align="center">
  <img src="../../docs/images/case/drawing.png" width="100%" alt="Drawing with top, front and USB-side view, 57.3 × 32.8 × 17.7 mm">
</p>
<p align="center"><sub>Rendered from the STL files with <a href="../../tools/render_case.py"><code>tools/render_case.py</code></a>. Board, display and battery are simplified blocks.</sub></p>

## Layout

```
   ┌────────────── Lid: window · keys GPIO0/GPIO35 ────────────────┐
   │  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓ Display ▓▓▓▓▓▓▓▓▓▓▓▓▓▓       ▲ ▲              │
   │ ═══════════════════ T-Display ═══════════════════════         │ ← USB-C
   │      ░░ ESP32 module / battery plug (back side) ░░            │
   │      ▒ foam pad ▒                                             │
   │  free space ┌──────────────────── LiPo battery ────────────────┤
   └─────────────┴──────────────────────────────────────────────────┘
```

- The battery is wider than the board. The shell is sized for the battery; **guide rails on the lid** keep the board centred sideways (0.15 mm play per side, `FRAME_CLR`) and press it down at the edges. They run all the way to the end wall and reach 1.5 mm below the board (`GUIDE_DEPTH`). At the USB end, two **end stops** left and right of the socket hold the board edge; at the other end a cross bar does. For it, the inside is 1.5 mm longer there (`END_STOP`). The board is framed all round and sits firmly even in the loose lid: 0.15 mm play sideways (`FRAME_CLR`), 0.6 mm at the ends (`STOP_CLR`; with 0.15 mm it didn't fit lengthwise, 0.6 mm is tight but fits). If it won't go in, increase `FRAME_CLR` or `STOP_CLR`.
- The **USB-C socket** sits in a cut-out of the board: it reaches down to the underside of the board, 1.2 mm above its top side, and sticks out 2 mm past the board edge. The buttons are a bit taller at about 1.8 mm. Over the last `USB_LEN` + 0.5 mm towards the USB end the lid therefore does **not** press on the board and is recessed inside by up to 0.6 mm; there the board is held by the socket in the wall opening. Above the socket itself the lid is **cut away completely** for 10 mm, exactly as wide as the wall opening in the shell (`USB_W`). So the socket can't lift the lid, the lid lies flat on the display, and lid and shell end flush at the opening.
- The underside carries the project name **N.I.N.A. Pocket Companion** with "© 2026 by Kai Linde", engraved 0.5 mm deep and mirrored so it reads correctly after flipping the case over its long axis. Text, size and depth are `LABEL`, `LABEL_SIZE` and `LABEL_DEPTH`. The font comes from `matplotlib`; without that package the case is built without the label.
- The **keys** are flexible tongues in the lid (14 × 4.5 mm, `BTN_TONGUE_L`/`BTN_TONGUE_W`; the free end reaches `BTN_TONGUE_TIP` = 4.5 mm past the button centre), thinned from below to 1.0 mm (`BTN_TONGUE_T`). The longer and thinner the tongue, the lighter the key. Under each tongue sits a **pad** (Ø 3 mm) that comes within `BTN_GAP` = 0.15 mm of the button, keeping the travel before the click short. How exactly that fits depends on `BTN_H`. Small dimples on the top make the keys easy to find by touch.
- The lid **snaps** into a groove on the long sides with two 24 mm long beads. They reach 0.4 mm into the wall (`SNAP_DEPTH`); if the lid holds too tight or too loose, change this value in 0.1 mm steps.
- The battery is 5 mm shorter than the board with socket. This **free space** takes the battery cable that runs up to the plug on the back of the board.
- A 1 mm thick **foam pad** between battery and the back of the board cushions the stack and protects the battery.

## Dimensions

Measured are the board (52 × 26 × 6 mm, the 52 mm **including** the USB socket), the battery (47 × 29 × 8 mm), the USB-C socket and the position of the buttons. `FRONT_H`, `BACK_H`, `WIN_CX` and `BTN_H` are still **assumed or estimated from photos**. A test print with the current values fits; if you use a different board or battery, check them with calipers anyway. All values are at the top of [`gehaeuse.py`](gehaeuse.py).

Top view of the USB end (display up, schematic, not to scale). `[+]` is the **centre** of a button, measured parallel to the long edge:

```
  TTGO end                                USB end
  ┌─────────────────────────────────────────┐
  │                       button [+]        │
  │  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓  ┌───────────────┴─────┐
  │  ▓▓▓▓▓▓ Display ▓▓▓▓▓▓  │        USB-C socket │
  │  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓  └───────────────┬─────┘
  │                       button [+]        │
  └─────────────────────────────────────────┘
                            ┊     ┊         ┊     ┊
                                  ├───────────────┤ BTN_FROM_USB 7.0
                                            ├─────┤ USB_OUT 2.0
                            ├───────────────┤ USB_LEN 7.0
```

- The **socket tip** is the front face of the USB-C socket where the cable goes in.
- `BTN_FROM_USB` runs from there to the centre of the button, not to its edge. Easier to measure: from the socket tip to the far edge of the button, minus half the button width.
- Check: `BTN_FROM_USB` − `USB_OUT` is the distance of the button centre from the board edge.

| Parameter | Value | Source | What to measure |
|---|---|---|---|
| `PCB_L` | 50.0 mm | 52 − `USB_OUT` | Board length **without** the protruding socket |
| `USB_OUT` | 2.0 mm | measured | How far the socket sticks out past the board edge |
| `USB_LEN` | 7.0 mm | measured | How far the socket reaches into the board from its edge |
| `USB_TOP` | 1.2 mm | measured | Top of the socket above the board's top side |
| `FRONT_H` | 1.8 mm | assumed | Display surface above the board's top side |
| `BACK_H` | 2.6 mm | assumed | Tallest part on the back (with the 1.6 mm board and `FRONT_H` this makes 6 mm) |
| `WIN_CX` | 19.5 mm | photo | Centre of the visible display, measured from the board end **without** USB (TTGO end) |
| `WIN_W`, `WIN_L` | 16 × 27 mm | – | Window cut-out; visible area about 14.9 × 24.9 mm, the rest is clearance |
| `BTN_FROM_USB` | 7.0 mm | measured | Button centre, measured from the **tip of the USB socket** |
| `BTN_FROM_SIDE` | 4.0 mm | measured | Button centre, measured from the long edge |
| `BTN_H` | 1.8 mm | photo | Top of the buttons above the board's top side |

If the socket or the buttons are taller than the lid can take, the script stops with a message instead of producing a case that doesn't fit.

Then regenerate:

```bash
pip install manifold3d numpy matplotlib
python3 hardware/gehaeuse/gehaeuse.py
```

For very new Python versions there is often no prebuilt `manifold3d` package yet, and building from source fails (e.g. on a missing `tbb`). In that case create a separate environment with an older Python, for example the macOS system Python:

```bash
/usr/bin/python3 -m venv .venv-gehaeuse
.venv-gehaeuse/bin/pip install --only-binary=:all: manifold3d numpy matplotlib
.venv-gehaeuse/bin/python hardware/gehaeuse/gehaeuse.py
```

> [!TIP]
> Print only the lid first (about 15 min) and put it on the board: if window and keys sit right, the rest will fit too.

## Print settings

| | Recommendation |
|---|---|
| Material | PETG or PLA (PETG springs better for the keys) |
| Layer height | 0.2 mm (lid preferably 0.12–0.16 mm) |
| Walls | 3 perimeters |
| Infill | 20 % |
| Supports | not needed |
| Orientation | Shell with its bottom on the bed. The lid is already oriented correctly in the STL: top side on the bed. |

## Assembly

1. Stick the battery to the floor with double-sided tape, pushed against the wall with the USB opening. The cable points to the other end, where 5 mm stay free.
2. Put a foam pad about 1 mm thick on the battery, route the cable up through the free space and plug it into the back of the board.
3. Insert the board display side up, USB-C into the opening.
4. Press the lid on until it clicks.

## Notes

- The T-Display has **no power switch**. The firmware sends it into deep sleep after 10 minutes without a key press or with a long press on the right key, but even then it isn't fully off. For longer breaks, a slide switch in the battery cable helps. With `SWITCH = True` the shell gets an opening for it in the long wall; position and size are parameters.
- Don't squeeze LiPo batteries: if the lid is hard to close, increase `BAT_T` or `GAP` rather than forcing it.
