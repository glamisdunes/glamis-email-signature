#!/usr/bin/env python3
"""Build the Glamis Dunes Rentals email signature in the Golden Hour look
(the look of glamisrent.com since Nov 30, 2026).

Same idea and the same slice layout as make_card.py: the card is drawn as
images, because dark mode in email apps recolors HTML but not images, and it is
cut into slices so the phone, email and website lines keep their own links.

Two styles:
  night  dark card like the site's glass panels: white logo, white BRP mark, cream text, amber labels, amber bar
  paper  cream card for a light look: navy logo, black BRP mark, ink text, dark bar with amber words

Usage:
  python3 tools/make_card_golden.py --style night --name "Matt Gordon" --email matt@glamisrent.com

Writes shared slices to golden/<style>/common/ and the person's slices plus
signature.html to golden/<style>/people/<slug>/.
Fonts: Archivo (variable, SIL Open Font License). It is not kept in this repo: take fonts/archivo.woff2
from the Glamis Golden Hour brand guide, save it as TTF with fontTools
(TTFont(path).flavor = None, then save) and point ARCHIVO_TTF at it.
Logos: golden/logos/ (white logo, navy logo, BRP Experiences mark).
Matt picked the paper (light) card on Nov 30, 2026: every teammate's card is in golden/paper/.
The old sand cards (common/, people/) stay where they are, because emails already sent load them.
"""
import argparse
import os
import re
from PIL import Image, ImageDraw, ImageFont

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "https://raw.githubusercontent.com/glamisdunes/glamis-email-signature/main"
K = 2  # stored at 2x, shown at 1x

FONT = os.environ.get("ARCHIVO_TTF", os.path.join(REPO, "golden/fonts/Archivo.ttf"))
LOGOS = {
    "white": os.path.join(REPO, "golden/logos/glamis-logo-white.png"),
    "navy": os.path.join(REPO, "golden/logos/glamis-logo-navy.png"),
    "brp": os.path.join(REPO, "golden/logos/brp-experiences-mark.png"),
}

# Golden Hour tokens (glamisrent.com)
INK = (13, 11, 8)           # ink #0d0b08
CREAM = (248, 242, 230)     # text #f8f2e6
MUTED = (214, 205, 187)     # muted #d6cdbb
AMBER = (255, 180, 84)      # amber #ffb454
LINK = (255, 211, 154)      # link #ffd39a
GLASS = (20, 17, 13)        # glass panel over the night scene
HAIR_DARK = (62, 58, 52)    # line rgba(255,255,255,.17) on GLASS
HAIR_PAPER = (214, 205, 187)

STYLES = {
    "night": dict(bg=GLASS, logo="white", brp_color=(255, 255, 255), outfitter=AMBER, hair=HAIR_DARK,
                  name=CREAM, sub=AMBER, label=AMBER, value=CREAM, web=LINK,
                  bar_bg=AMBER, bar_text=INK),
    "paper": dict(bg=CREAM, logo="navy", brp_color=INK, outfitter=INK, hair=HAIR_PAPER,
                  name=INK, sub=INK, label=INK, value=INK, web=INK,
                  bar_bg=INK, bar_text=AMBER),
}

PHONE = "(760) 573-6825"
PHONE_TEL = "+17605736825"
WEB = "glamisrent.com"
WEB_URL = "https://glamisrent.com"

W = 560
TOP_H = 187
LEFT_W = 228
RIGHT_W = W - LEFT_W
TEXT_X = 7
BLOCK_TOP = 36
NAME_H = BLOCK_TOP + 28 + 16 + 9      # 89
LINE_H = 20
BOTTOM_H = TOP_H - NAME_H - 3 * LINE_H
BAR_H = 36
CUT = 11  # the site's corner cut


def font(px, wght=600, wdth=100):
    f = ImageFont.truetype(FONT, int(px * K))
    f.set_variation_by_axes([wght, wdth])
    return f


def canvas(w, h, color):
    return Image.new("RGBA", (w * K, h * K), color + (255,))


def cut_corner(img, corner):
    """Cut a corner off at 45 degrees, like the site's buttons (transparent)."""
    w, h = img.size
    c = CUT * K
    mask = Image.new("L", img.size, 255)
    d = ImageDraw.Draw(mask)
    if corner == "tl":
        d.polygon([(0, 0), (c, 0), (0, c)], fill=0)
    else:
        d.polygon([(w, h), (w - c, h), (w, h - c)], fill=0)
    img.putalpha(Image.composite(img.getchannel("A"), Image.new("L", img.size, 0), mask))
    return img


def tracked(d, x, base, text, f, fill, track=0.0):
    for ch in text:
        d.text((x, base), ch, font=f, fill=fill, anchor="ls")
        x += d.textlength(ch, font=f) + track * K
    return x


def tracked_len(d, text, f, track):
    return sum(d.textlength(ch, font=f) for ch in text) + track * K * len(text)


def baseline(top, line_h, f):
    asc, desc = f.getmetrics()
    return top * K + (line_h * K - (asc + desc)) / 2 + asc


def tint(path, color, width):
    im = Image.open(path).convert("RGBA")
    h = round(im.height * width / im.width)
    im = im.resize((width * K, h * K), Image.LANCZOS)
    solid = Image.new("RGBA", im.size, color + (255,))
    solid.putalpha(im.getchannel("A"))
    return solid


def save(img, rel):
    path = os.path.join(REPO, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, optimize=True)
    return rel


def make_common(style):
    s = STYLES[style]
    base_dir = f"golden/{style}/common"
    out = {}
    img = canvas(LEFT_W, TOP_H, s["bg"])
    if s["logo"] == "white":
        logo = Image.open(LOGOS["white"]).convert("RGBA")
        lw = 168
    else:
        logo = Image.open(LOGOS["navy"]).convert("RGBA")
        lw = 150
    lh = round(logo.height * lw / logo.width)
    logo = logo.resize((lw * K, lh * K), Image.LANCZOS)
    brp = tint(LOGOS["brp"], s["brp_color"], 112)
    d = ImageDraw.Draw(img)
    stack_h = lh + 14 + 1 + 14 + brp.size[1] / K
    top = (TOP_H - stack_h) / 2
    x0 = 24
    img.alpha_composite(logo, (x0 * K, round(top * K)))
    y = top + lh + 14
    d.rectangle([x0 * K, round(y * K), (x0 + lw) * K, round(y * K) + K - 1], fill=s["hair"])
    y += 1 + 14
    img.alpha_composite(brp, (x0 * K, round(y * K)))
    # divider between the columns
    d.rectangle([213 * K, BLOCK_TOP * K, 214 * K - 1, (TOP_H - BLOCK_TOP + 6) * K], fill=s["hair"])
    out["logo"] = save(cut_corner(img, "tl"), f"{base_dir}/logo-block.png")
    out["call"] = save(contact_line(s, "CALL", PHONE, False), f"{base_dir}/call.png")
    out["web"] = save(contact_line(s, "WEB", WEB, True), f"{base_dir}/web.png")
    out["bottom"] = save(canvas(RIGHT_W, BOTTOM_H, s["bg"]), f"{base_dir}/bottom.png")

    bar = canvas(W, BAR_H, s["bar_bg"])
    d = ImageDraw.Draw(bar)
    f = font(12, 800, 112)
    base = baseline(0, BAR_H, f)
    x = tracked(d, 24 * K, base, "START YOUR ADVENTURE", f, s["bar_text"], 2)
    # arrow drawn as a shape (Archivo has no arrow glyph)
    ax, ay = x + 8 * K, base - 4.5 * K
    d.rectangle([ax, ay - 0.9 * K, ax + 11 * K, ay + 0.9 * K], fill=s["bar_text"])
    d.polygon([(ax + 7 * K, ay - 4 * K), (ax + 12.5 * K, ay), (ax + 7 * K, ay + 4 * K)], fill=s["bar_text"])
    fw = font(12, 700, 112)
    tw = tracked_len(d, "GLAMISRENT.COM", fw, 1.5)
    tracked(d, W * K - 28 * K - tw, base, "GLAMISRENT.COM", fw, s["bar_text"], 1.5)
    out["bar"] = save(cut_corner(bar, "br"), f"{base_dir}/bar.png")
    return out


def contact_line(s, label, value, is_web):
    img = canvas(RIGHT_W, LINE_H, s["bg"])
    d = ImageDraw.Draw(img)
    fl = font(9.5, 800, 112)
    fv = font(13, 700 if is_web else 500, 100)
    base = baseline(0, LINE_H, fv)
    tracked(d, TEXT_X * K, base, label, fl, s["label"], 1.5)
    d.text(((TEXT_X + 54) * K, base), value, font=fv, fill=s["web"] if is_web else s["value"], anchor="ls")
    return img


def make_person(style, name, email, slug):
    s = STYLES[style]
    img = canvas(RIGHT_W, NAME_H, s["bg"])
    d = ImageDraw.Draw(img)
    size = 23
    while True:
        fn = font(size, 900, 125)
        if d.textlength(name.upper(), font=fn) <= (RIGHT_W - TEXT_X - 14) * K or size <= 15:
            break
        size -= 1
    d.text((TEXT_X * K, baseline(BLOCK_TOP, 28, fn)), name.upper(), font=fn, fill=s["name"], anchor="ls")
    ft = font(10, 800, 112)
    tracked(d, TEXT_X * K, baseline(BLOCK_TOP + 28, 16, ft), "GLAMIS DUNES RENTALS", ft, s["sub"], 1.8)
    name_rel = save(img, f"golden/{style}/people/{slug}/name.png")
    email_rel = save(contact_line(s, "EMAIL", email, False), f"golden/{style}/people/{slug}/email.png")
    return name_rel, email_rel


def cell_img(rel, w, h, alt, href=None):
    img = (f'<img src="{RAW}/{rel}" width="{w}" height="{h}" alt="{alt}" '
           f'style="display:block;border:0;outline:none;width:{w}px;height:{h}px;">')
    if href:
        img = f'<a href="{href}" target="_blank" style="text-decoration:none;">{img}</a>'
    return f'<td style="padding:0;line-height:0;font-size:0;">{img}</td>'


def signature_html(c, name, email, name_rel, email_rel):
    t = 'cellpadding="0" cellspacing="0" border="0"'
    right = (f'<table {t} width="{RIGHT_W}" style="border-collapse:collapse;width:{RIGHT_W}px;"><tbody>'
             f'<tr>{cell_img(name_rel, RIGHT_W, NAME_H, f"{name} | Glamis Dunes Rentals")}</tr>'
             f'<tr>{cell_img(c["call"], RIGHT_W, LINE_H, "Call " + PHONE, "tel:" + PHONE_TEL)}</tr>'
             f'<tr>{cell_img(email_rel, RIGHT_W, LINE_H, "Email " + email, "mailto:" + email)}</tr>'
             f'<tr>{cell_img(c["web"], RIGHT_W, LINE_H, WEB, WEB_URL)}</tr>'
             f'<tr>{cell_img(c["bottom"], RIGHT_W, BOTTOM_H, "")}</tr>'
             '</tbody></table>')
    return (f'<table {t} width="{W}" style="border-collapse:collapse;width:{W}px;"><tbody>'
            f'<tr>{cell_img(c["logo"], LEFT_W, TOP_H, "Glamis Dunes Rentals | BRP Experiences outfitter", WEB_URL)}'
            f'<td style="padding:0;line-height:0;font-size:0;vertical-align:top;">{right}</td></tr>'
            f'<tr><td colspan="2" style="padding:0;line-height:0;font-size:0;">'
            f'<a href="{WEB_URL}" target="_blank" style="text-decoration:none;">'
            f'<img src="{RAW}/{c["bar"]}" width="{W}" height="{BAR_H}" alt="Start your adventure at glamisrent.com" '
            f'style="display:block;border:0;outline:none;width:{W}px;height:{BAR_H}px;"></a></td></tr>'
            '</tbody></table>')


def compose(c, name_rel, email_rel):
    """The whole card as one picture, for previews."""
    card = Image.new("RGBA", (W * K, (TOP_H + BAR_H) * K), (0, 0, 0, 0))
    card.alpha_composite(Image.open(os.path.join(REPO, c["logo"])), (0, 0))
    y = 0
    for rel in (name_rel, c["call"], email_rel, c["web"], c["bottom"]):
        im = Image.open(os.path.join(REPO, rel)).convert("RGBA")
        card.alpha_composite(im, (LEFT_W * K, y))
        y += im.size[1]
    card.alpha_composite(Image.open(os.path.join(REPO, c["bar"])), (0, TOP_H * K))
    return card


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--style", choices=sorted(STYLES), default="night")
    p.add_argument("--name", required=True)
    p.add_argument("--email", required=True)
    p.add_argument("--preview", help="also save the whole card as one PNG here")
    a = p.parse_args()
    slug = re.sub(r"[^a-z0-9]+", "-", a.name.lower()).strip("-")
    common = make_common(a.style)
    name_rel, email_rel = make_person(a.style, a.name, a.email, slug)
    html = signature_html(common, a.name, a.email, name_rel, email_rel)
    path = os.path.join(REPO, f"golden/{a.style}/people/{slug}/signature.html")
    with open(path, "w") as fh:
        fh.write(html + "\n")
    if a.preview:
        compose(common, name_rel, email_rel).save(a.preview)
    print(path)


if __name__ == "__main__":
    main()
