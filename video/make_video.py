"""Animated explainer for the Amund test report (PIL frames -> ffmpeg MP4)."""

import math
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1280, 720, 24
HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(HERE, "frames")
os.makedirs(FRAMES, exist_ok=True)
BG, INK, MUTED, ACC, RED, GRN = (
    (245, 239, 226),
    (24, 24, 24),
    (110, 104, 95),
    (196, 92, 38),
    (178, 45, 45),
    (40, 130, 70),
)


def font(size, bold=False):
    name = "segoeuib.ttf" if bold else "segoeui.ttf"
    return ImageFont.truetype(os.path.join("C:/Windows/Fonts", name), size)


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def fade(img, draw_fn, t, start, dur=0.5, dy=18):
    """Draw element with fade+slide-in starting at `start` seconds."""
    a = ease((t - start) / dur)
    if a <= 0:
        return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer), int((1 - a) * dy))
    if a < 1:
        alpha = layer.getchannel("A").point(lambda v: int(v * a))
        layer.putalpha(alpha)
    img.alpha_composite(layer)


def base(t, scene_no, total):
    img = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 6, int(W * scene_no / total), H], fill=ACC)
    d.text(
        (40, 24),
        "Amund · hands-on QA review · Aditya Vishwakarma",
        font=font(18),
        fill=MUTED,
    )
    return img


def title_block(img, t, kicker, title):
    fade(
        img,
        lambda d, y: d.text((80, 90 + y), kicker, font=font(26, True), fill=ACC),
        t,
        0.1,
    )
    fade(
        img,
        lambda d, y: d.text((80, 128 + y), title, font=font(46, True), fill=INK),
        t,
        0.3,
    )


def bullets(img, t, items, x=80, y0=250, step=62, start=0.9, gap=0.9, size=28):
    for i, (txt, col) in enumerate(items):

        def fn(d, y, i=i, txt=txt, col=col):
            d.ellipse(
                [x, y0 + i * step + 14 + y, x + 12, y0 + i * step + 26 + y], fill=col
            )
            d.text((x + 30, y0 + i * step + y), txt, font=font(size), fill=INK)

        fade(img, fn, t, start + i * gap)


def screenshot(img, t, path, box, start):
    if not os.path.exists(path):
        return
    shot = Image.open(path).convert("RGBA")
    shot.thumbnail((box[2], box[3]))

    def fn(d, y):
        pass

    a = ease((t - start) / 0.6)
    if a <= 0:
        return
    s = shot.copy()
    s.putalpha(s.getchannel("A").point(lambda v: int(v * a)))
    ImageDraw.Draw(img).rectangle(
        [box[0] - 3, box[1] - 3, box[0] + s.width + 2, box[1] + s.height + 2],
        outline=(200, 190, 170),
    )
    img.alpha_composite(s, (box[0], box[1] + int((1 - a) * 20)))


SHOTS = os.path.join(HERE, "shots")


def s_title(t):
    img = base(t, 1, len(SCENES))
    fade(
        img,
        lambda d, y: d.text(
            (80, 200 + y), "I tested Amund for real.", font=font(64, True), fill=INK
        ),
        t,
        0.2,
    )
    fade(
        img,
        lambda d, y: d.text(
            (80, 290 + y),
            "Built an AI agent · sent 80+ traces · filed 10 bugs",
            font=font(32),
            fill=MUTED,
        ),
        t,
        1.0,
    )
    fade(
        img,
        lambda d, y: d.text(
            (80, 420 + y),
            "Technical Product QA Internship — Morse",
            font=font(28, True),
            fill=ACC,
        ),
        t,
        1.8,
    )
    return img


def s_built(t):
    img = base(t, 2, len(SCENES))
    title_block(img, t, "WHAT I BUILT", "qa-testcase-agent")
    bullets(
        img,
        t,
        [
            ("User story in  →  3–5 manual test cases out (JSON)", INK),
            ("My code checks every answer → Amund outcome (never hard-coded)", INK),
            ("OpenRouter free models via Amund's OpenAI adapter", INK),
            ("Same agent again in Node with the TypeScript SDK", INK),
            ("Used: versions, threads, record keys, prompts, spans, logs", INK),
        ],
    )
    return img


def s_v1v2(t):
    img = base(t, 3, len(SCENES))
    title_block(img, t, "AMUND HELPED ME FIX MY OWN AGENT", "v1  →  v2")

    def bar(d, y, x, label, val, col, start):
        p = ease((t - start) / 1.2) * val / 12
        d.text((x, 250 + y), label, font=font(30, True), fill=INK)
        d.rectangle([x, 300 + y, x + 460, 360 + y], outline=(200, 190, 170), width=2)
        d.rectangle([x, 300 + y, x + int(460 * p), 360 + y], fill=col)
        d.text(
            (x + 10, 375 + y),
            f"{round(p * 12)}/12 passed",
            font=font(40, True),
            fill=col,
        )

    fade(
        img,
        lambda d, y: bar(
            d, y, 80, "v1  ·  1 model, 1500 tokens, no retry", 0, RED, 0.9
        ),
        t,
        0.9,
    )
    fade(
        img,
        lambda d, y: bar(
            d, y, 680, "v2  ·  backoff, fallback, 6000 tokens", 10, GRN, 2.0
        ),
        t,
        2.0,
    )
    fade(
        img,
        lambda d, y: d.text(
            (80, 500 + y),
            "Spans showed empty / cut-off answers with output = max_tokens,",
            font=font(26),
            fill=INK,
        ),
        t,
        3.6,
    )
    fade(
        img,
        lambda d, y: d.text(
            (80, 540 + y),
            "and reasoning_tokens showed the reasoning had used the whole budget.",
            font=font(26),
            fill=INK,
        ),
        t,
        3.9,
    )
    return img


def bug_scene(no, sev, title, lines, shot=None):
    def fn(t):
        img = base(t, SCENE_INDEX[fn], len(SCENES))
        col = RED if sev == "HIGH" else ACC
        fade(
            img,
            lambda d, y: d.text(
                (80, 90 + y), f"{no}  ·  {sev}", font=font(26, True), fill=col
            ),
            t,
            0.1,
        )
        fade(
            img,
            lambda d, y: d.text((80, 128 + y), title, font=font(38, True), fill=INK),
            t,
            0.3,
        )
        width = 560 if shot else 1100
        bullets(
            img, t, [(l, INK) for l in lines], y0=230, step=56, size=23 if shot else 26
        )
        if shot:
            screenshot(img, t, os.path.join(SHOTS, shot), (690, 220, 560, 420), 1.2)
        return img

    return fn


def s_coverage(t):
    img = base(t, len(SCENES) - 1, len(SCENES))
    title_block(img, t, "TEST COVERAGE", "What I covered")
    rows = [
        ("Functional / SDK (Py + TS)", "✔"),
        ("Integration (OpenRouter, 5 models)", "✔"),
        ("Negative: 429s, truncation, empty answers", "✔"),
        ("Privacy: 15 PII formats, end-to-end", "✔"),
        ("AI features: eval judge, Ask Amund", "✔"),
        ("Docs: 89 pages, links, anchors", "✔"),
        ("Lighthouse a11y / headers", "✔"),
        ("Load & attack testing — only with permission", "–"),
    ]
    for i, (a, b) in enumerate(rows):
        fade(
            img,
            lambda d, y, i=i, a=a, b=b: (
                d.text(
                    (100, 230 + i * 50 + y),
                    b,
                    font=font(28, True),
                    fill=GRN if b == "✔" else MUTED,
                ),
                d.text((150, 230 + i * 50 + y), a, font=font(26), fill=INK),
            ),
            t,
            0.8 + i * 0.45,
        )
    return img


def s_end(t):
    img = base(t, len(SCENES), len(SCENES))
    fade(
        img,
        lambda d, y: d.text(
            (80, 190 + y),
            "Fast to adopt. Honest numbers.",
            font=font(52, True),
            fill=INK,
        ),
        t,
        0.2,
    )
    fade(
        img,
        lambda d, y: d.text(
            (80, 260 + y),
            "Biggest wins left: diagnosis, AI accuracy, privacy edge cases.",
            font=font(30),
            fill=MUTED,
        ),
        t,
        1.0,
    )
    fade(
        img,
        lambda d, y: d.text(
            (80, 380 + y),
            "Full report, bug reports, repro scripts & trace IDs attached.",
            font=font(28),
            fill=INK,
        ),
        t,
        1.8,
    )
    fade(
        img,
        lambda d, y: d.text(
            (80, 470 + y),
            "Aditya Vishwakarma · seanvishwakarma@gmail.com · +91 9619955692",
            font=font(28, True),
            fill=ACC,
        ),
        t,
        2.6,
    )
    return img


B1 = bug_scene(
    "BUG-01",
    "HIGH",
    "One password wipes the whole payload",
    [
        "set_input({...'password=hunter2'...})",
        '→ dashboard: "No input recorded"',
        'Secret regex \\S+ eats the closing "}}',
        "→ invalid JSON → everything dropped",
        "Found by bisecting 15 probes; repro locally",
    ],
)
B2 = bug_scene(
    "BUG-02",
    "HIGH",
    "Indian IDs stored unmasked",
    [
        "Masked ✔: phones (+91 too), email, card, SSN, keys",
        "Not masked ✘: Aadhaar, PAN, UPI ID, passport",
        "Checked in SDK and on the server",
        "Bank account masked but labelled credit_card",
        "Idea: an India redaction pack (DPDP Act)",
    ],
)
B3 = bug_scene(
    "BUG-03 / 04",
    "MEDIUM",
    "Cut-off output → judge says Pass",
    [
        "Output 1500/1500 tokens, JSON cut mid-sentence",
        'Summary: "cause may be the agent\'s logic"',
        "Judge: Helpfulness 0.70 PASS on broken output",
        "SDK already has finish_reason + reasoning_tokens",
    ],
    shot="truncated.png",
)
B4 = bug_scene(
    "BUG-05 / 06 / 07",
    "MEDIUM",
    "Parity, naming and Ask Amund",
    [
        'Same OpenRouter call: Python $0 priced, TS "unpriced"',
        '"OpenAI returned 429" — the provider was OpenRouter',
        'Ask Amund: "no evidence of a problem with test cases"',
        "…while 6 runs had failed on cut-off JSON",
        "Docs: broken links/anchors, 7 vs 30 day verdict rule",
    ],
)

SCENES = [
    (s_title, 5),
    (s_built, 7),
    (s_v1v2, 8),
    (B1, 9),
    (B2, 9),
    (B3, 9),
    (B4, 9),
    (s_coverage, 8),
    (s_end, 7),
]
SCENE_INDEX = {fn: i + 1 for i, (fn, _) in enumerate(SCENES)}


def main():
    n = 0
    for fn, secs in SCENES:
        for f in range(secs * FPS):
            t = f / FPS
            img = fn(t)
            if t > secs - 0.4:  # fade out
                k = (t - (secs - 0.4)) / 0.4
                img = Image.blend(img.convert("RGB"), Image.new("RGB", (W, H), BG), k)
            img.convert("RGB").save(os.path.join(FRAMES, f"{n:05d}.png"))
            n += 1
    out = os.path.join(HERE, "Amund_QA_Review_Aditya_Vishwakarma.mp4")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-framerate",
            str(FPS),
            "-i",
            os.path.join(FRAMES, "%05d.png"),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "20",
            out,
        ],
        check=True,
    )
    print("frames", n, "->", out)


if __name__ == "__main__":
    main()

