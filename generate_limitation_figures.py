"""Generate the figures used in the limitations chapter.

Run from the repository root with:
    python3 generate_limitation_figures.py
"""

from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).resolve().parent / "img"
W, H = 1800, 1050
NAVY = "#17365D"
BLUE = "#2F75B5"
LIGHT_BLUE = "#D9EAF7"
ORANGE = "#ED7D31"
RED = "#C00000"
GREEN = "#548235"
GRAY = "#666666"
LIGHT_GRAY = "#F3F5F7"
DARK = "#1F1F1F"
WHITE = "#FFFFFF"


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}", size)


def canvas(title, subtitle):
    im = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 125), fill=NAVY)
    d.text((70, 25), title, font=font(45, True), fill=WHITE)
    d.text((72, 82), subtitle, font=font(23), fill="#DCE6F1")
    return im, d


def center_text(d, box, text, fnt, fill=DARK):
    x1, y1, x2, y2 = box
    b = d.textbbox((0, 0), text, font=fnt)
    d.text(((x1 + x2 - b[2]) / 2, (y1 + y2 - b[3]) / 2), text, font=fnt, fill=fill)


def arrow(d, start, end, color=GRAY, width=8, head=20):
    d.line((start, end), fill=color, width=width)
    angle = __import__("math").atan2(end[1] - start[1], end[0] - start[0])
    for delta in (2.55, -2.55):
        p = (end[0] + head * cos(angle + delta), end[1] + head * sin(angle + delta))
        d.line((end, p), fill=color, width=width)


def cell(d, x, y, radius, color, label):
    d.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color, outline=NAVY, width=4)
    d.polygon(((x, y - 30), (x - 23, y + 25), (x + 23, y + 25)), fill=NAVY)
    center_text(d, (x - radius, y + radius + 8, x + radius, y + radius + 55), label, font(23, True))


def geometry_figure():
    im, d = canvas("Limitation 1: Network Geometry", "Idealized layouts simplify candidate-cell selection")
    d.rounded_rectangle((55, 165, 855, 965), radius=24, fill=LIGHT_GRAY, outline="#B7C9DB", width=4)
    d.rounded_rectangle((945, 165, 1745, 965), radius=24, fill=LIGHT_GRAY, outline="#B7C9DB", width=4)
    center_text(d, (55, 175, 855, 235), "Controlled simulation geometry", font(30, True), NAVY)
    center_text(d, (945, 175, 1745, 235), "Representative real geometry", font(30, True), NAVY)

    for x, y in ((265, 410), (645, 410), (455, 730)):
        d.ellipse((x - 175, y - 175, x + 175, y + 175), fill="#DCEAF5", outline=BLUE, width=4)
        cell(d, x, y, 45, BLUE, "gNodeB")
    d.line((265, 410, 645, 410, 455, 730, 265, 410), fill=GREEN, width=6)
    center_text(d, (130, 875, 780, 935), "Uniform distance • fixed neighbors • smooth coverage", font(23), GRAY)

    d.polygon(((1020, 280), (1290, 240), (1270, 520), (1000, 560)), fill="#D7D7D7", outline=GRAY)
    d.polygon(((1390, 570), (1680, 520), (1700, 820), (1370, 850)), fill="#D7D7D7", outline=GRAY)
    for x, y, r, c, label in ((1120, 730, 120, BLUE, "Macro"), (1510, 330, 85, ORANGE, "Small cell"), (1370, 700, 105, GREEN, "Sector")):
        d.ellipse((x-r, y-r, x+r, y+r), fill=c + "35" if False else "#E4EEF6", outline=c, width=5)
        cell(d, x, y, 38, c, label)
    d.line((1120, 730, 1510, 330), fill=RED, width=5)
    d.line((1215, 630, 1320, 520), fill=WHITE, width=16)
    d.text((1190, 570), "blocked link", font=font(21, True), fill=RED)
    center_text(d, (985, 875, 1705, 940), "Obstacles • irregular distances • shadowing • coverage holes", font(23), GRAY)
    im.save(OUT / "limitation_network_geometry.png", dpi=(220, 220))


def sinr_figure():
    im, d = canvas("Limitation 2: SINR Drop During Offloading", "A less loaded target cell may require more PRBs because of a weaker radio link")
    cell(d, 250, 350, 58, RED, "Serving cell\nHigh load")
    cell(d, 1550, 350, 58, GREEN, "Target cell\nLow load")
    d.ellipse((780, 545, 860, 625), fill=ORANGE, outline=NAVY, width=4)
    d.text((757, 635), "Offloaded UE", font=font(24, True), fill=DARK)
    arrow(d, (340, 385), (785, 555), BLUE, 9, 28)
    arrow(d, (1500, 390), (860, 555), ORANGE, 9, 28)
    d.text((430, 415), "Before: stronger link", font=font(25, True), fill=BLUE)
    d.text((1080, 430), "After: weaker link", font=font(25, True), fill=ORANGE)

    steps = [
        (90, "Load-balancing\ndecision", LIGHT_BLUE, NAVY),
        (420, "Handover to a\nless loaded cell", "#E2F0D9", GREEN),
        (750, "SINR and spectral\nefficiency decrease", "#FCE4D6", ORANGE),
        (1080, "More PRBs needed\nfor equal traffic", "#F4CCCC", RED),
        (1410, "Expected load gain\nis reduced", "#EDEDED", GRAY),
    ]
    for x, text, fill, outline in steps:
        d.rounded_rectangle((x, 780, x + 265, 940), radius=20, fill=fill, outline=outline, width=4)
        center_text(d, (x, 790, x + 265, 925), text, font(23, True), DARK)
    for x in (365, 695, 1025, 1355):
        arrow(d, (x, 860), (x + 48, 860), GRAY, 6, 17)
    d.rounded_rectangle((665, 160, 1135, 255), radius=18, fill="#FFF2CC", outline=ORANGE, width=4)
    center_text(d, (665, 165, 1135, 248), "Safety threshold limits severe drops,\nbut does not guarantee an SINR improvement", font(24, True), DARK)
    im.save(OUT / "limitation_sinr_drop.png", dpi=(220, 220))


def joint_training_figure():
    im, d = canvas("Limitation 3: Complexity of Joint PPO–TD3 Training", "Two learning levels interact across different time scales and objectives")
    boxes = [
        (110, 250, 580, 500, "Upper-level PPO", "Slow decision window\nGlobal aggregated reward\nOn-policy rollouts", BLUE),
        (1220, 250, 1690, 500, "Shared lower TD3", "Fast local actions\nStep-level rewards\nOff-policy replay buffer", GREEN),
        (655, 650, 1145, 900, "Network simulator", "Mobility • SINR • queues\nA3 handovers • admission\nCell and slice loads", ORANGE),
    ]
    for x1, y1, x2, y2, title, body, color in boxes:
        d.rounded_rectangle((x1, y1, x2, y2), radius=25, fill=LIGHT_GRAY, outline=color, width=7)
        center_text(d, (x1, y1 + 15, x2, y1 + 80), title, font(31, True), color)
        center_text(d, (x1 + 15, y1 + 85, x2 - 15, y2 - 15), body, font(25), DARK)

    arrow(d, (585, 340), (1205, 340), NAVY, 9, 25)
    d.text((740, 290), "commands / policy shift", font=font(24, True), fill=NAVY)
    arrow(d, (1270, 510), (1110, 650), GREEN, 9, 25)
    d.text((1190, 570), "offsets", font=font(22, True), fill=GREEN)
    arrow(d, (690, 650), (525, 510), ORANGE, 9, 25)
    d.text((470, 570), "global state", font=font(22, True), fill=ORANGE)
    arrow(d, (1145, 775), (1210, 500), RED, 7, 22)
    arrow(d, (655, 775), (590, 500), RED, 7, 22)
    d.rounded_rectangle((650, 180, 1150, 260), radius=16, fill="#F4CCCC", outline=RED, width=4)
    center_text(d, (650, 185, 1150, 250), "Non-stationarity: updating one policy\nchanges the experience of the other", font(23, True), RED)

    labels = ("Alternating freeze/update", "Reward attribution", "Checkpoint & rollback", "Large hyperparameter space")
    for i, label in enumerate(labels):
        x = 105 + i * 425
        d.rounded_rectangle((x, 950, x + 365, 1020), radius=16, fill="#FFF2CC", outline="#BF9000", width=3)
        center_text(d, (x, 950, x + 365, 1020), label, font(21, True), DARK)
    im.save(OUT / "limitation_joint_training.png", dpi=(220, 220))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    geometry_figure()
    sinr_figure()
    joint_training_figure()
    print("Generated three limitation figures in", OUT)
